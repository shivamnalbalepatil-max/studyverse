"""
Configuration and Environment Management for StudyVerse AI
"""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

# Load environment variables
load_dotenv(dotenv_path=ENV_PATH)

PORT = int(os.getenv("PORT", 5000))
HOST = os.getenv("HOST", "0.0.0.0")
SECRET_KEY = os.getenv("SECRET_KEY", "studyverse_ai_secure_2026_dev_key")

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/tmp/uploads" if os.getenv("VERCEL") else str(BASE_DIR / "uploads")))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_EXTENSIONS = {"pdf", "docx", "pptx", "txt", "png", "jpg", "jpeg", "webp"}
MAX_CONTENT_LENGTH = 32 * 1024 * 1024  # 32 MB max file size

# Model Catalogs by Provider
SUPPORTED_PROVIDERS = {
    "gemini": {
        "name": "Google Gemini",
        "description": "Google DeepMind's flagship multimodal intelligence with generous free tier",
        "free_tier_available": True,
        "api_key_env": "GEMINI_API_KEY",
        "key_url": "https://aistudio.google.com/app/apikey",
        "models": [
            {"id": "gemini-2.5-flash", "name": "Gemini 2.5 Flash", "badge": "Recommended", "context": "1M tokens"},
            {"id": "gemini-3.8-flash", "name": "Gemini 3.8 Flash", "badge": "Experimental", "context": "1M tokens"},
            {"id": "gemini-1.5-pro", "name": "Gemini 1.5 Pro", "badge": "Deep Reasoning", "context": "2M tokens"},
            {"id": "gemini-1.5-flash", "name": "Gemini 1.5 Flash", "badge": "Standard Flash", "context": "1M tokens"}
        ]
    },
    "openai": {
        "name": "OpenAI GPT",
        "description": "OpenAI's industry-standard GPT-4o reasoning models",
        "free_tier_available": False,
        "api_key_env": "OPENAI_API_KEY",
        "key_url": "https://platform.openai.com/api-keys",
        "models": [
            {"id": "gpt-4o", "name": "GPT-4o", "badge": "Flagship Omni", "context": "128k tokens"},
            {"id": "gpt-4o-mini", "name": "GPT-4o Mini", "badge": "Fast & Efficient", "context": "128k tokens"},
            {"id": "gpt-4-turbo", "name": "GPT-4 Turbo", "badge": "Legacy High Intelligence", "context": "128k tokens"}
        ]
    },
    "anthropic": {
        "name": "Anthropic Claude",
        "description": "Anthropic's safety-first models for nuanced comprehension and coding",
        "free_tier_available": False,
        "api_key_env": "ANTHROPIC_API_KEY",
        "key_url": "https://console.anthropic.com/settings/keys",
        "models": [
            {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet", "badge": "Advanced Intelligence", "context": "200k tokens"},
            {"id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku", "badge": "Rapid Lightweight", "context": "200k tokens"}
        ]
    },
    "openrouter": {
        "name": "OpenRouter AI",
        "description": "Unified gateway providing access to DeepSeek R1, Llama 3.3, and free open-source models",
        "free_tier_available": True,
        "api_key_env": "OPENROUTER_API_KEY",
        "key_url": "https://openrouter.ai/keys",
        "models": [
            {"id": "deepseek/deepseek-r1:free", "name": "DeepSeek R1 (Free)", "badge": "Open Reasoning", "context": "64k tokens"},
            {"id": "meta-llama/llama-3.3-70b-instruct:free", "name": "Llama 3.3 70B (Free)", "badge": "Meta SOTA", "context": "128k tokens"},
            {"id": "google/gemini-2.0-flash-exp:free", "name": "Gemini 2.0 Flash Exp (Free)", "badge": "Experimental Free", "context": "1M tokens"},
            {"id": "mistralai/mistral-7b-instruct:free", "name": "Mistral 7B (Free)", "badge": "Compact Free", "context": "32k tokens"},
            {"id": "qwen/qwen-2.5-72b-instruct", "name": "Qwen 2.5 72B", "badge": "High Benchmark", "context": "128k tokens"}
        ]
    }
}

def get_api_key(provider: str) -> str:
    """Retrieve API key for given provider from environment or .env file."""
    provider_info = SUPPORTED_PROVIDERS.get(provider.lower())
    if not provider_info:
        return ""
    env_var = provider_info["api_key_env"]
    return os.getenv(env_var, "").strip()

def save_api_key(provider: str, key: str) -> bool:
    """Securely write API key into .env file and update active process environment."""
    provider_info = SUPPORTED_PROVIDERS.get(provider.lower())
    if not provider_info:
        return False
    
    env_var = provider_info["api_key_env"]
    key = key.strip()
    os.environ[env_var] = key

    # Read current .env
    lines = []
    if ENV_PATH.exists():
        with open(ENV_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
    
    found = False
    new_lines = []
    for line in lines:
        if line.strip().startswith(f"{env_var}="):
            new_lines.append(f"{env_var}={key}\n")
            found = True
        else:
            new_lines.append(line)
    
    if not found:
        new_lines.append(f"{env_var}={key}\n")
        
    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.writelines(new_lines)
        
    return True

def get_all_providers_status() -> dict:
    """Return status (configured / unconfigured, masked key, available models) for each provider."""
    result = {}
    for pid, pdata in SUPPORTED_PROVIDERS.items():
        key = get_api_key(pid)
        is_configured = bool(key and len(key) > 6)
        masked_key = f"{key[:4]}...{key[-4:]}" if is_configured else ""
        result[pid] = {
            "id": pid,
            "name": pdata["name"],
            "description": pdata["description"],
            "free_tier_available": pdata["free_tier_available"],
            "configured": is_configured,
            "masked_key": masked_key,
            "key_url": pdata["key_url"],
            "models": pdata["models"]
        }
    return result
