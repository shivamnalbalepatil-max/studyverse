"""
Centralized Multi-Provider AI Service for StudyVerse AI
Supports: Google Gemini, OpenAI GPT, Anthropic Claude, and OpenRouter
Provides: Real API requests, SSE Streaming, Test Connection, Document Grounding, and Error Handling
"""
import os
import json
import time
import warnings
import httpx
from typing import Generator, List, Dict, Any, Optional

warnings.filterwarnings('ignore', category=FutureWarning)
from config import get_api_key, SUPPORTED_PROVIDERS

# Optional SDK imports with graceful REST fallback
try:
    import google.generativeai as genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    from anthropic import Anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False


class AIModelError(Exception):
    """Raised when an AI model invocation fails or provider is unconfigured."""
    pass


def get_configured_key_or_raise(provider: str, override_key: Optional[str] = None) -> str:
    """Return the active API key or raise an instructive error."""
    key = (override_key if override_key is not None else get_api_key(provider)).strip()
    if not key:
        info = SUPPORTED_PROVIDERS.get(provider, {})
        name = info.get("name", provider.upper())
        url = info.get("key_url", "the provider dashboard")
        raise AIModelError(
            f"API key for {name} is not configured.\n"
            f"To enable real {name} features, please add your API key in AI Settings or get one free at {url}."
        )
    return key


# -------------------------------------------------------------
# GOOGLE GEMINI HANDLER
# -------------------------------------------------------------
def _stream_gemini(model: str, messages: List[Dict[str, str]], api_key: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
    """Stream Gemini response via REST SSE with model fallback and clear quota errors."""
    if model.startswith("models/"):
        model = model.replace("models/", "")

    fallback_models = ["gemini-2.5-flash", "gemini-1.5-flash", "gemini-1.5-pro"]
    if model in fallback_models:
        models_to_try = [model] + [candidate for candidate in fallback_models if candidate != model]
    else:
        models_to_try = [model] + fallback_models

    contents = []
    for msg in messages:
        role = "user" if msg["role"] in ["user", "system"] else "model"
        contents.append({
            "role": role,
            "parts": [{"text": msg["content"]}]
        })

    payload: Dict[str, Any] = {"contents": contents}
    if system_prompt:
        payload["systemInstruction"] = {
            "parts": [{"text": system_prompt}]
        }

    headers = {"Content-Type": "application/json"}

    max_retries = 2
    for model_attempt, current_model in enumerate(models_to_try):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{current_model}:streamGenerateContent?key={api_key}&alt=sse"
        should_try_next_model = model_attempt < len(models_to_try) - 1

        for attempt in range(max_retries):
            try:
                with httpx.Client(timeout=60.0) as client:
                    with client.stream("POST", url, headers=headers, json=payload) as response:
                        if response.status_code in (429, 404, 503):
                            err_text = response.read().decode("utf-8", errors="ignore")
                            if should_try_next_model:
                                break
                            if response.status_code == 429:
                                raise AIModelError(
                                    "Gemini free-tier quota exceeded (429). "
                                    "The daily request limit has been reached. Wait for the quota reset, "
                                    "use another provider such as OpenRouter, or add billing/quota in Google AI Studio."
                                )
                            if response.status_code == 503:
                                raise AIModelError("Google Gemini 503 (Temporary High Demand): Please retry in a moment or switch providers.")
                            raise AIModelError(f"Gemini API Error (404): {err_text}")
                        if response.status_code != 200:
                            err_text = response.read().decode("utf-8", errors="ignore")
                            raise AIModelError(f"Gemini API Error ({response.status_code}): {err_text}")

                        for line in response.iter_lines():
                            if not line:
                                continue
                            if line.startswith("data: "):
                                data_str = line[6:].strip()
                                try:
                                    data = json.loads(data_str)
                                    candidates = data.get("candidates", [])
                                    if candidates:
                                        parts = candidates[0].get("content", {}).get("parts", [])
                                        for p in parts:
                                            if "text" in p:
                                                yield p["text"]
                                except json.JSONDecodeError:
                                    continue
                return
            except httpx.RequestError as req_err:
                if attempt < max_retries - 1:
                    time.sleep(1.5)
                    continue
                if should_try_next_model:
                    break
                raise AIModelError(f"Network error connecting to Gemini API: {str(req_err)}")

        if model_attempt < len(models_to_try) - 1:
            continue


# -------------------------------------------------------------
# OPENAI GPT HANDLER
# -------------------------------------------------------------
def _stream_openai(model: str, messages: List[Dict[str, str]], api_key: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
    """Stream OpenAI response via standard completions endpoint."""
    url = "https://api.openai.com/v1/chat/completions"
    
    formatted_messages = []
    if system_prompt:
        formatted_messages.append({"role": "system", "content": system_prompt})
    formatted_messages.extend(messages)
    
    payload = {
        "model": model,
        "messages": formatted_messages,
        "stream": True,
        "temperature": 0.7
    }
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    with httpx.Client(timeout=60.0) as client:
        with client.stream("POST", url, headers=headers, json=payload) as response:
            if response.status_code != 200:
                err_text = response.read().decode("utf-8", errors="ignore")
                raise AIModelError(f"OpenAI API Error ({response.status_code}): {err_text}")
            
            for line in response.iter_lines():
                if not line or not line.startswith("data: "):
                    continue
                data_str = line[6:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    data = json.loads(data_str)
                    choices = data.get("choices", [])
                    if choices:
                        delta = choices[0].get("delta", {})
                        content = delta.get("content")
                        if content:
                            yield content
                except json.JSONDecodeError:
                    continue


# -------------------------------------------------------------
# ANTHROPIC CLAUDE HANDLER
# -------------------------------------------------------------
def _stream_anthropic(model: str, messages: List[Dict[str, str]], api_key: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
    """Stream Anthropic Claude response via Messages SSE API."""
    url = "https://api.anthropic.com/v1/messages"
    
    formatted_messages = []
    for m in messages:
        if m["role"] != "system":
            formatted_messages.append({"role": m["role"], "content": m["content"]})
    
    payload: Dict[str, Any] = {
        "model": model,
        "messages": formatted_messages,
        "max_tokens": 4096,
        "stream": True,
        "temperature": 0.7
    }
    if system_prompt:
        payload["system"] = system_prompt
        
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json"
    }
    
    with httpx.Client(timeout=60.0) as client:
        with client.stream("POST", url, headers=headers, json=payload) as response:
            if response.status_code != 200:
                err_text = response.read().decode("utf-8", errors="ignore")
                raise AIModelError(f"Anthropic API Error ({response.status_code}): {err_text}")
                
            for line in response.iter_lines():
                if not line or not line.startswith("data: "):
                    continue
                data_str = line[6:].strip()
                try:
                    data = json.loads(data_str)
                    event_type = data.get("type")
                    if event_type == "content_block_delta":
                        delta = data.get("delta", {})
                        if delta.get("type") == "text_delta":
                            yield delta.get("text", "")
                except json.JSONDecodeError:
                    continue


# -------------------------------------------------------------
# OPENROUTER HANDLER (Supports Free Models)
# -------------------------------------------------------------
def _stream_openrouter(model: str, messages: List[Dict[str, str]], api_key: str, system_prompt: Optional[str] = None) -> Generator[str, None, None]:
    """Stream OpenRouter response via OpenRouter chat completions endpoint."""
    url = "https://openrouter.ai/api/v1/chat/completions"
    
    formatted_messages = []
    if system_prompt:
        formatted_messages.append({"role": "system", "content": system_prompt})
    formatted_messages.extend(messages)
    
    payload = {
        "model": model,
        "messages": formatted_messages,
        "stream": True,
        "temperature": 0.7
    }
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "HTTP-Referer": "https://studyverse.ai",
        "X-Title": "StudyVerse AI",
        "Content-Type": "application/json"
    }
    
    with httpx.Client(timeout=60.0) as client:
        with client.stream("POST", url, headers=headers, json=payload) as response:
            if response.status_code != 200:
                err_text = response.read().decode("utf-8", errors="ignore")
                raise AIModelError(f"OpenRouter API Error ({response.status_code}): {err_text}")
                
            for line in response.iter_lines():
                if not line or not line.startswith("data: "):
                    continue
                data_str = line[6:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    data = json.loads(data_str)
                    choices = data.get("choices", [])
                    if choices:
                        delta = choices[0].get("delta", {})
                        content = delta.get("content")
                        if content:
                            yield content
                except json.JSONDecodeError:
                    continue


# -------------------------------------------------------------
# MAIN PUBLIC API
# -------------------------------------------------------------
def stream_ai_response(
    provider: str,
    model: str,
    messages: List[Dict[str, str]],
    system_prompt: Optional[str] = None,
    api_key_override: Optional[str] = None
) -> Generator[str, None, None]:
    """
    Main generator that streams text tokens from the requested provider and model.
    Yields raw text chunks. Raises AIModelError on configuration or API errors.
    """
    provider = provider.lower()
    key = get_configured_key_or_raise(provider, api_key_override)
    
    if provider == "gemini":
        yield from _stream_gemini(model, messages, key, system_prompt)
    elif provider == "openai":
        yield from _stream_openai(model, messages, key, system_prompt)
    elif provider == "anthropic":
        yield from _stream_anthropic(model, messages, key, system_prompt)
    elif provider == "openrouter":
        yield from _stream_openrouter(model, messages, key, system_prompt)
    else:
        raise AIModelError(f"Unsupported AI provider: {provider}")


def generate_ai_response(
    provider: str,
    model: str,
    messages: List[Dict[str, str]],
    system_prompt: Optional[str] = None,
    api_key_override: Optional[str] = None
) -> str:
    """
    Synchronous completion helper that collects streamed tokens and returns full text.
    """
    chunks = []
    for chunk in stream_ai_response(provider, model, messages, system_prompt, api_key_override):
        chunks.append(chunk)
    return "".join(chunks)


def test_provider_connection(provider: str, test_key: Optional[str] = None) -> Dict[str, Any]:
    """
    Live test an AI provider connection by issuing a minimal test request.
    Returns: {"success": bool, "latency_ms": int, "model": str, "message": str}
    """
    provider = provider.lower()
    info = SUPPORTED_PROVIDERS.get(provider)
    if not info:
        return {"success": False, "message": f"Unknown provider {provider}"}
    
    # Pick first model
    model = info["models"][0]["id"]
    start_time = time.time()
    
    try:
        key = get_configured_key_or_raise(provider, test_key)
        test_messages = [{"role": "user", "content": "Respond with exactly: 'StudyVerse AI Connected!'"}]
        response = generate_ai_response(provider, model, test_messages, api_key_override=key)
        latency = int((time.time() - start_time) * 1000)
        return {
            "success": True,
            "latency_ms": latency,
            "model": model,
            "response": response.strip(),
            "message": f"Successfully connected to {info['name']} ({model}) in {latency}ms!"
        }
    except Exception as e:
        return {
            "success": False,
            "latency_ms": int((time.time() - start_time) * 1000),
            "model": model,
            "message": str(e)
        }
