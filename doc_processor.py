"""
Document Parsing and AI Study Studio Processor for StudyVerse AI
Extracts and structures content from PDF, DOCX, PPTX, TXT, and Images.
Powers Short Notes, Detailed Notes, Questions, Assignments, Exam Prep, and Grounded In-Doc Q&A.
"""
import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from ai_service import generate_ai_response, stream_ai_response

# File parsing libraries
try:
    import pypdf
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

try:
    import docx
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False

try:
    from pptx import Presentation
    HAS_PPTX = True
except ImportError:
    HAS_PPTX = False

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def extract_document_text(file_path: str) -> Dict[str, Any]:
    """
    Extracts text and metadata from uploaded file.
    Returns: {"text": str, "pages": int, "type": str, "filename": str, "word_count": int}
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    ext = path.suffix.lower().lstrip(".")
    text_content = []
    page_count = 1
    
    if ext == "pdf":
        if not HAS_PYPDF:
            raise RuntimeError("pypdf is required to parse PDF files.")
        reader = pypdf.PdfReader(str(path))
        page_count = len(reader.pages)
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                text_content.append(f"--- [Page {i + 1}] ---\n{page_text.strip()}")
                
    elif ext == "docx":
        if not HAS_DOCX:
            raise RuntimeError("python-docx is required to parse DOCX files.")
        doc = docx.Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        # Also extract table text
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    paragraphs.append(row_text)
        text_content.append("\n\n".join(paragraphs))
        page_count = max(1, len(paragraphs) // 15)
        
    elif ext == "pptx":
        if not HAS_PPTX:
            raise RuntimeError("python-pptx is required to parse PPTX files.")
        prs = Presentation(str(path))
        page_count = len(prs.slides)
        for i, slide in enumerate(prs.slides):
            slide_texts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        if paragraph.text.strip():
                            slide_texts.append(paragraph.text.strip())
            if slide_texts:
                text_content.append(f"--- [Slide {i + 1}] ---\n" + "\n".join(slide_texts))
                
    elif ext in ["txt", "md", "csv", "json"]:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            raw = f.read()
            text_content.append(raw)
            page_count = max(1, len(raw.splitlines()) // 40)
            
    elif ext in ["png", "jpg", "jpeg", "webp"]:
        # Image notes or diagram descriptions
        text_content.append(f"[Uploaded Image Note: {path.name} - Ingested for multimodal analysis]")
        page_count = 1
        
    else:
        raise ValueError(f"Unsupported file format: .{ext}")
        
    full_text = "\n\n".join(text_content).strip()
    words = len(full_text.split())
    
    return {
        "text": full_text,
        "pages": page_count,
        "type": ext.upper(),
        "filename": path.name,
        "word_count": words
    }


# -------------------------------------------------------------
# AI NOTES & STUDY STUDIO GENERATORS
# -------------------------------------------------------------

def generate_short_notes(document_text: str, provider: str, model: str) -> str:
    """Generate concise, topic-wise summary notes with definitions and key concepts."""
    system_prompt = (
        "You are StudyVerse AI's Senior Academic Note Generator. "
        "Create concise, clear, and high-impact revision notes from the provided text. "
        "Structure your response with:\n"
        "1. Executive Summary (2-3 sentences)\n"
        "2. Key Definitions & Core Terminology\n"
        "3. Core Concepts Breakdown (with bullet points & simple analogies)\n"
        "4. Practical Real-World Examples\n"
        "5. High-Yield Key Takeaways for Exams.\n"
        "Format cleanly in Markdown with bold headers and bullet points."
    )
    user_prompt = f"Please generate concise revision notes based on the following document content:\n\n{document_text[:18000]}"
    messages = [{"role": "user", "content": user_prompt}]
    return generate_ai_response(provider, model, messages, system_prompt=system_prompt)


def generate_important_questions(document_text: str, provider: str, model: str) -> str:
    """Generate categorized exam questions: short-answer, long descriptive, and MCQs."""
    system_prompt = (
        "You are StudyVerse AI's Exam Question Specialist. "
        "From the source material, generate high-probability examination questions. "
        "Structure your output into:\n"
        "Section A: 5 Short-Answer Questions (with concise 2-3 sentence answers)\n"
        "Section B: 3 Long Descriptive / Analytical Questions (with comprehensive model answer frameworks)\n"
        "Section C: 5 Multiple Choice Questions (MCQs) with options A, B, C, D, the Correct Answer, and a Clear Conceptual Explanation for why it is correct.\n"
        "Format in clear Markdown."
    )
    user_prompt = f"Generate important examination questions and answers for this material:\n\n{document_text[:18000]}"
    messages = [{"role": "user", "content": user_prompt}]
    return generate_ai_response(provider, model, messages, system_prompt=system_prompt)


def generate_assignment(document_text: str, provider: str, model: str, length: str = "medium") -> str:
    """Generate structured assignment questions and academic answers."""
    length_guide = {
        "short": "approx 350 words, concise and direct",
        "medium": "approx 700 words, balanced depth with examples",
        "detailed": "approx 1200 words, comprehensive academic paper format"
    }.get(length.lower(), "approx 700 words")

    system_prompt = (
        f"You are StudyVerse AI's Academic Assignment Architect. "
        f"Generate a university-standard academic assignment based on the provided document. "
        f"Target length: {length_guide}.\n"
        f"Include:\n"
        f"1. Assignment Title & Learning Objectives\n"
        f"2. Core Research/Problem Statement\n"
        f"3. Structured Solution:\n"
        f"   - Introduction: Background & context\n"
        f"   - Detailed Critical Analysis: Key arguments, formulas, or concepts\n"
        f"   - Practical Application / Case Example\n"
        f"   - Conclusion: Summary of findings & future implications\n"
        f"4. Discussion Questions for Further Study\n"
        f"Format in professional academic Markdown."
    )
    user_prompt = f"Please craft an academic assignment and comprehensive solution for:\n\n{document_text[:18000]}"
    messages = [{"role": "user", "content": user_prompt}]
    return generate_ai_response(provider, model, messages, system_prompt=system_prompt)


def generate_exam_prep(document_text: str, provider: str, model: str) -> Dict[str, Any]:
    """Generate complete revision pack: chapter notes, 10 MCQs, and 8 digital flashcards."""
    system_prompt = (
        "You are StudyVerse AI's Exam Prep Coach. "
        "Analyze the provided document and produce a complete exam preparation package in STRICT JSON format.\n"
        "The JSON MUST follow this exact schema:\n"
        "{\n"
        '  "revision_summary": "Concise chapter-wise revision notes in markdown format",\n'
        '  "exam_hotspots": ["Important Topic 1", "Important Topic 2", "Important Topic 3"],\n'
        '  "flashcards": [\n'
        '    {"front": "Question or Key Term", "back": "Clear definition or answer"}\n'
        '  ],\n'
        '  "mcqs": [\n'
        '    {\n'
        '      "question": "Question text",\n'
        '      "options": ["Option A", "Option B", "Option C", "Option D"],\n'
        '      "answer_index": 0,\n'
        '      "explanation": "Why this answer is correct"\n'
        '    }\n'
        '  ]\n'
        "}\n"
        "Return ONLY the valid JSON object. Do not wrap in extra markdown if possible, or use standard ```json."
    )
    user_prompt = f"Create an exam prep pack (summary, 8 flashcards, 6-10 MCQs) from this content:\n\n{document_text[:16000]}"
    messages = [{"role": "user", "content": user_prompt}]
    raw_response = generate_ai_response(provider, model, messages, system_prompt=system_prompt)
    
    # Clean JSON
    cleaned = raw_response.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()
    
    try:
        return json.loads(cleaned)
    except Exception:
        # Fallback dictionary if model output had formatting quirks
        return {
            "revision_summary": raw_response,
            "exam_hotspots": ["Key Concepts from Document"],
            "flashcards": [
                {"front": "Core Principle", "back": "Refer to the summary for key principles."},
                {"front": "Key Terminology", "back": "Refer to document definitions."}
            ],
            "mcqs": [
                {
                    "question": "What is the primary topic of the uploaded document?",
                    "options": ["Overview of Subject", "Practical Implementation", "Analytical Framework", "Comprehensive Study"],
                    "answer_index": 0,
                    "explanation": "The uploaded document centers on fundamental principles and applications."
                }
            ]
        }


def ask_document_question(document_text: str, question: str, provider: str, model: str, chat_history: Optional[List[Dict[str, str]]] = None):
    """
    In-Document Q&A: 'Explain page 5', 'Summarize chapter 2', etc.
    Grounded strictly in source material with clear citation.
    """
    system_prompt = (
        "You are StudyVerse AI's Document Assistant. "
        "Answer the student's question using the provided document as your PRIMARY source.\n"
        "Guidelines:\n"
        "1. Direct Grounding: Base your answer strictly on facts stated in the document.\n"
        "2. Citations: Reference page or slide numbers whenever visible.\n"
        "3. Clear Distinction: If the student asks for something not directly present in the text, "
        "explicitly state: 'Note: The following explanation draws on broader conceptual knowledge beyond the uploaded document:' "
        "before explaining.\n"
        "4. Tone: Encouraging, precise, and academically rigorous."
    )
    
    messages = []
    if chat_history:
        messages.extend(chat_history[-6:])  # Include recent turns for context
        
    messages.append({
        "role": "user",
        "content": f"[DOCUMENT CONTENT]:\n{document_text[:20000]}\n\n[STUDENT QUESTION]:\n{question}"
    })
    
    return stream_ai_response(provider, model, messages, system_prompt=system_prompt)
