"""
StudyVerse AI - Commercial EdTech SaaS Backend Server
Serves full-stack API routes, SSE streaming, document parsing, database access, and UI dashboard.
"""
import os
import json
import time
from pathlib import Path
from flask import Flask, request, jsonify, render_template, Response, stream_with_context, send_from_directory, send_file
from werkzeug.utils import secure_filename
try:
    from flask_cors import CORS
    HAS_CORS = True
except ImportError:
    HAS_CORS = False

import config
import ai_service
import doc_processor
import database
import career_service

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = config.SECRET_KEY

if HAS_CORS:
    CORS(app)
else:
    @app.after_request
    def add_cors_headers(response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET,POST,PUT,DELETE,OPTIONS"
        return response

# Ensure upload directory exists
config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@app.route("/health")
def health_check():
    return jsonify({"status": "ok", "service": "StudyVerse AI"}), 200


# -------------------------------------------------------------
# MAIN DASHBOARD ROUTE
# -------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/download/project-report")
def download_project_report():
    report_path = config.BASE_DIR / "StudyVerse_AI_MCA_FY_Project_Report.docx"
    if not report_path.exists():
        return jsonify({"success": False, "message": "Project report not found."}), 404
    return send_file(
        str(report_path),
        as_attachment=True,
        download_name="StudyVerse_AI_MCA_FY_Project_Report.docx",
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


# -------------------------------------------------------------
# AI SETTINGS & PROVIDER DIAGNOSTICS
# -------------------------------------------------------------
@app.route("/api/ai/status", methods=["GET"])
def api_ai_status():
    """Return status of all AI providers (configured, masked keys, models)."""
    return jsonify({
        "success": True,
        "providers": config.get_all_providers_status()
    })

@app.route("/api/ai/save-key", methods=["POST"])
def api_save_key():
    """Securely save API key to environment and .env file."""
    data = request.get_json() or {}
    provider = data.get("provider", "").lower()
    key = data.get("key", "").strip()
    
    if not provider or not key:
        return jsonify({"success": False, "message": "Provider and API key are required."}), 400
    
    success = config.save_api_key(provider, key)
    if success:
        return jsonify({
            "success": True,
            "message": f"Successfully updated API key for {provider.upper()}."
        })
    return jsonify({"success": False, "message": "Failed to save API key."}), 500

@app.route("/api/ai/test", methods=["POST"])
def api_test_key():
    """Live test a provider connection."""
    data = request.get_json() or {}
    provider = data.get("provider", "").lower()
    test_key = data.get("key", "").strip() or None
    
    result = ai_service.test_provider_connection(provider, test_key)
    return jsonify(result)


# -------------------------------------------------------------
# STUDENT PROFILE ROUTES
# -------------------------------------------------------------
@app.route("/api/profile", methods=["GET", "POST"])
def api_profile():
    user_id = "default_student"
    if request.method == "POST":
        data = request.get_json() or {}
        updated = database.update_student_profile(user_id, data)
        return jsonify({"success": True, "profile": updated})
    profile = database.get_student_profile(user_id)
    return jsonify({"success": True, "profile": profile})


# -------------------------------------------------------------
# DOCUMENT UPLOAD & PARSING
# -------------------------------------------------------------
@app.route("/api/upload", methods=["POST"])
def api_upload_document():
    if "file" not in request.files:
        return jsonify({"success": False, "message": "No file uploaded."}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"success": False, "message": "Empty filename."}), 400
        
    safe_name = secure_filename(file.filename)
    ext = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if ext not in config.ALLOWED_EXTENSIONS:
        return jsonify({"success": False, "message": f"File type .{ext} not supported. Use PDF, DOCX, PPTX, TXT, or Image."}), 400
        
    save_path = config.UPLOAD_DIR / f"{int(time.time())}_{safe_name}"
    file.save(str(save_path))
    file_size = os.path.getsize(str(save_path))
    
    try:
        parsed = doc_processor.extract_document_text(str(save_path))
        doc_id = database.save_uploaded_document(
            user_id="default_student",
            filename=safe_name,
            file_type=ext.upper(),
            file_size=file_size,
            page_count=parsed["pages"],
            word_count=parsed["word_count"],
            text=parsed["text"]
        )
        return jsonify({
            "success": True,
            "document_id": doc_id,
            "filename": safe_name,
            "file_type": ext.upper(),
            "pages": parsed["pages"],
            "word_count": parsed["word_count"],
            "preview": parsed["text"][:600] + ("..." if len(parsed["text"]) > 600 else "")
        })
    except Exception as e:
        return jsonify({"success": False, "message": f"Failed to parse document: {str(e)}"}), 500

@app.route("/api/documents", methods=["GET"])
def api_list_documents():
    docs = database.list_uploaded_documents("default_student")
    return jsonify({"success": True, "documents": docs})

@app.route("/api/documents/<doc_id>", methods=["GET"])
def api_get_document(doc_id):
    doc = database.get_uploaded_document(doc_id)
    if not doc:
        return jsonify({"success": False, "message": "Document not found"}), 404
    return jsonify({"success": True, "document": doc})


# -------------------------------------------------------------
# STUDENT AI HUB: NOTES GENERATOR & STUDY STUDIO
# -------------------------------------------------------------
@app.route("/api/notes/generate", methods=["POST"])
def api_generate_notes():
    data = request.get_json() or {}
    doc_id = data.get("document_id")
    raw_text = data.get("text", "")
    gen_type = data.get("type", "short") # short, detailed, questions, assignment, exam_prep
    provider = data.get("provider", "gemini")
    model = data.get("model", "gemini-2.5-flash")
    length = data.get("length", "medium")
    
    document_text = raw_text
    doc_title = "Uploaded Study Notes"
    if doc_id:
        doc = database.get_uploaded_document(doc_id)
        if doc and doc.get("extracted_text"):
            document_text = doc["extracted_text"]
            doc_title = doc["filename"]
            
    if not document_text.strip():
        return jsonify({"success": False, "message": "No document content provided."}), 400
        
    try:
        if gen_type == "short":
            content = doc_processor.generate_short_notes(document_text, provider, model)
            item_id = database.save_library_item("default_student", "short_notes", f"Short Notes: {doc_title}", content, document_id=doc_id)
            return jsonify({"success": True, "content": content, "item_id": item_id, "type": "short_notes"})
            
        elif gen_type == "detailed":
            content = doc_processor.generate_short_notes(document_text, provider, model) # in-depth
            item_id = database.save_library_item("default_student", "detailed_notes", f"Comprehensive Revision: {doc_title}", content, document_id=doc_id)
            return jsonify({"success": True, "content": content, "item_id": item_id, "type": "detailed_notes"})
            
        elif gen_type == "questions":
            content = doc_processor.generate_important_questions(document_text, provider, model)
            item_id = database.save_library_item("default_student", "questions", f"Important Questions: {doc_title}", content, document_id=doc_id)
            return jsonify({"success": True, "content": content, "item_id": item_id, "type": "questions"})
            
        elif gen_type == "assignment":
            content = doc_processor.generate_assignment(document_text, provider, model, length=length)
            item_id = database.save_library_item("default_student", "assignment", f"Assignment Solution: {doc_title}", content, document_id=doc_id, metadata={"length": length})
            return jsonify({"success": True, "content": content, "item_id": item_id, "type": "assignment"})
            
        elif gen_type == "exam_prep":
            prep_data = doc_processor.generate_exam_prep(document_text, provider, model)
            item_id = database.save_library_item("default_student", "exam_prep", f"Exam Pack: {doc_title}", json.dumps(prep_data), document_id=doc_id, metadata=prep_data)
            return jsonify({"success": True, "data": prep_data, "item_id": item_id, "type": "exam_prep"})
            
        else:
            return jsonify({"success": False, "message": f"Unknown generation type: {gen_type}"}), 400
            
    except ai_service.AIModelError as e:
        return jsonify({"success": False, "message": str(e), "is_config_error": True}), 400
    except Exception as e:
        return jsonify({"success": False, "message": f"Generation failed: {str(e)}"}), 500


# -------------------------------------------------------------
# STUDENT AI HUB: GROUNDED IN-DOCUMENT Q&A (STREAMING)
# -------------------------------------------------------------
@app.route("/api/doc/ask", methods=["POST"])
def api_ask_doc():
    data = request.get_json() or {}
    doc_id = data.get("document_id")
    raw_text = data.get("text", "")
    question = data.get("question", "").strip()
    provider = data.get("provider", "gemini")
    model = data.get("model", "gemini-2.5-flash")
    chat_history = data.get("history", [])
    
    if not question:
        return jsonify({"success": False, "message": "Question is required."}), 400
        
    document_text = raw_text
    if doc_id:
        doc = database.get_uploaded_document(doc_id)
        if doc and doc.get("extracted_text"):
            document_text = doc["extracted_text"]
            
    if not document_text.strip():
        return jsonify({"success": False, "message": "Document content is empty."}), 400
        
    def generate():
        try:
            for chunk in doc_processor.ask_document_question(document_text, question, provider, model, chat_history):
                payload = json.dumps({"text": chunk, "done": False})
                yield f"data: {payload}\n\n"
            yield f"data: {json.dumps({'text': '', 'done': True})}\n\n"
        except Exception as e:
            err_payload = json.dumps({"error": str(e), "done": True})
            yield f"data: {err_payload}\n\n"
            
    return Response(stream_with_context(generate()), mimetype="text/event-stream")


# -------------------------------------------------------------
# STUDENT AI HUB: DOUBT SOLVER CHAT (STREAMING)
# -------------------------------------------------------------
@app.route("/api/chat/stream", methods=["POST"])
def api_chat_stream():
    data = request.get_json() or {}
    conversation_id = data.get("conversation_id")
    provider = data.get("provider", "gemini")
    model = data.get("model", "gemini-2.5-flash")
    messages = data.get("messages", [])
    user_id = "default_student"
    
    if not messages:
        return jsonify({"success": False, "message": "No messages provided."}), 400
        
    # Persist conversation if not already created
    if not conversation_id:
        title = messages[0]["content"][:36] + ("..." if len(messages[0]["content"]) > 36 else "")
        conversation_id = database.create_conversation(user_id, title, provider, model)
        
    latest_user_message = messages[-1]["content"]
    database.add_chat_message(conversation_id, "user", latest_user_message)
    
    system_prompt = (
        "You are StudyVerse AI's Real Academic Companion & Doubt Solver. "
        "Support the student with intuitive step-by-step mathematical and conceptual derivations, "
        "real-world analogies, code snippets where relevant, and clear explanations. "
        "Format cleanly in Markdown with KaTeX math syntax ($...$ or $$...$$) where applicable."
    )
    
    def generate():
        collected_chunks = []
        try:
            for chunk in ai_service.stream_ai_response(provider, model, messages, system_prompt=system_prompt):
                collected_chunks.append(chunk)
                payload = json.dumps({"text": chunk, "conversation_id": conversation_id, "done": False})
                yield f"data: {payload}\n\n"
                
            full_response = "".join(collected_chunks)
            database.add_chat_message(conversation_id, "assistant", full_response)
            yield f"data: {json.dumps({'text': '', 'conversation_id': conversation_id, 'done': True})}\n\n"
        except Exception as e:
            err_payload = json.dumps({"error": str(e), "conversation_id": conversation_id, "done": True})
            yield f"data: {err_payload}\n\n"
            
    return Response(stream_with_context(generate()), mimetype="text/event-stream")


@app.route("/api/conversations", methods=["GET", "POST"])
def api_conversations():
    user_id = "default_student"
    if request.method == "POST":
        data = request.get_json() or {}
        conv_id = database.create_conversation(
            user_id,
            data.get("title", "New Conversation"),
            data.get("provider", "gemini"),
            data.get("model", "gemini-2.5-flash")
        )
        return jsonify({"success": True, "conversation_id": conv_id})
    convs = database.list_conversations(user_id)
    return jsonify({"success": True, "conversations": convs})

@app.route("/api/conversations/<conv_id>/messages", methods=["GET"])
def api_conversation_messages(conv_id):
    messages = database.get_conversation_messages(conv_id)
    return jsonify({"success": True, "messages": messages})

@app.route("/api/conversations/<conv_id>", methods=["DELETE"])
def api_delete_conversation(conv_id):
    database.delete_conversation(conv_id)
    return jsonify({"success": True, "message": "Conversation deleted."})


# -------------------------------------------------------------
# STUDENT AI HUB: EXAM & MOCK QUIZ ENGINE
# -------------------------------------------------------------
@app.route("/api/exam/submit", methods=["POST"])
def api_submit_exam():
    data = request.get_json() or {}
    subject = data.get("subject", "General Knowledge")
    total = int(data.get("total_questions", 10))
    score = int(data.get("score", 0))
    time_seconds = int(data.get("time_taken_seconds", 0))
    weak_topics = data.get("weak_topics", [])
    
    quiz_id = database.save_quiz_result("default_student", subject, total, score, time_seconds, weak_topics)
    return jsonify({"success": True, "quiz_id": quiz_id, "percentage": round((score / total) * 100, 1)})

@app.route("/api/exam/history", methods=["GET"])
def api_exam_history():
    results = database.list_quiz_results("default_student")
    return jsonify({"success": True, "results": results})


# -------------------------------------------------------------
# STUDENT AI HUB: AI STUDY TIMETABLE
# -------------------------------------------------------------
@app.route("/api/timetable/generate", methods=["POST"])
def api_generate_timetable():
    data = request.get_json() or {}
    subjects = data.get("subjects", ["Business Statistics", "Advanced Excel", "Database Management"])
    exam_date = data.get("exam_date", "2026-12-15")
    daily_hours = float(data.get("daily_hours", 3.5))
    difficult_topics = data.get("difficult_topics", "SQL Joins and Hypothesis Testing")
    provider = data.get("provider", "gemini")
    model = data.get("model", "gemini-2.5-flash")
    
    system_prompt = (
        "You are StudyVerse AI's Academic Time-Management Strategist. "
        "Produce an intelligent 7-day study timetable in STRICT JSON format:\n"
        "{\n"
        '  "title": "Study Strategy for Upcoming Exams",\n'
        '  "total_weekly_hours": 24,\n'
        '  "days": [\n'
        "    {\n"
        '      "day_name": "Monday",\n'
        '      "focus_subject": "Business Statistics",\n'
        '      "hours": 3.5,\n'
        '      "tasks": ["Review Normal Distribution", "Solve 10 hypothesis testing problems", "Flashcard drill"],\n'
        '      "break_guidance": "10-minute walk after 50 minutes of deep focus"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "Return ONLY the valid JSON."
    )
    user_prompt = (
        f"Subjects: {', '.join(subjects)}\n"
        f"Target Exam Date: {exam_date}\n"
        f"Daily Hours Available: {daily_hours}\n"
        f"Difficult Topics: {difficult_topics}"
    )
    messages = [{"role": "user", "content": user_prompt}]
    raw = ai_service.generate_ai_response(provider, model, messages, system_prompt=system_prompt).strip()
    
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    try:
        schedule_json = json.loads(raw.strip())
    except Exception:
        schedule_json = {
            "title": "Structured 7-Day Study Blueprint",
            "total_weekly_hours": daily_hours * 7,
            "days": [
                {
                    "day_name": "Monday",
                    "focus_subject": subjects[0] if subjects else "Core Subject",
                    "hours": daily_hours,
                    "tasks": ["Theory Revision", "Solve Practice Exercises", "Review Mistakes"],
                    "break_guidance": "Pomodoro 25/5 technique"
                }
            ]
        }
        
    sched_id = database.save_study_schedule("default_student", schedule_json.get("title", "Exam Plan"), exam_date, daily_hours, schedule_json)
    return jsonify({"success": True, "schedule_id": sched_id, "data": schedule_json})

@app.route("/api/timetable", methods=["GET"])
def api_get_timetable():
    sched = database.get_latest_study_schedule("default_student")
    return jsonify({"success": True, "timetable": sched})


# -------------------------------------------------------------
# CAREERPATH AI ROUTES
# -------------------------------------------------------------
@app.route("/api/career/overview", methods=["GET"])
def api_career_overview():
    data = career_service.get_profile_career_data("default_student")
    return jsonify({"success": True, "data": data})

@app.route("/api/career/roadmap", methods=["POST"])
def api_career_roadmap():
    data = request.get_json() or {}
    provider = data.get("provider", "gemini")
    model = data.get("model", "gemini-2.5-flash")
    roadmap_text = career_service.generate_personalized_career_roadmap("default_student", provider, model)
    item_id = database.save_library_item("default_student", "career_roadmap", "Personalized Career Roadmap (6 Months)", roadmap_text)
    return jsonify({"success": True, "roadmap": roadmap_text, "item_id": item_id})

@app.route("/api/career/interview/questions", methods=["POST"])
def api_interview_questions():
    data = request.get_json() or {}
    role = data.get("role", "Business Analyst")
    level = data.get("level", "Fresher / Associate")
    provider = data.get("provider", "gemini")
    model = data.get("model", "gemini-2.5-flash")
    questions = career_service.generate_mock_interview_questions(role, level, provider, model)
    return jsonify({"success": True, "questions": questions})

@app.route("/api/career/interview/evaluate", methods=["POST"])
def api_interview_evaluate():
    data = request.get_json() or {}
    question = data.get("question", "")
    answer = data.get("answer", "")
    role = data.get("role", "Business Analyst")
    provider = data.get("provider", "gemini")
    model = data.get("model", "gemini-2.5-flash")
    evaluation = career_service.evaluate_interview_answer(question, answer, role, provider, model)
    return jsonify({"success": True, "evaluation": evaluation})

@app.route("/api/career/resume/optimize", methods=["POST"])
def api_resume_optimize():
    data = request.get_json() or {}
    resume_text = data.get("resume_text", "")
    target_role = data.get("target_role", "Business Analyst")
    provider = data.get("provider", "gemini")
    model = data.get("model", "gemini-2.5-flash")
    optimized = career_service.optimize_resume_text(resume_text, target_role, provider, model)
    item_id = database.save_library_item("default_student", "resume_critique", f"Resume Audit: {target_role}", optimized)
    return jsonify({"success": True, "analysis": optimized, "item_id": item_id})

@app.route("/api/career/additional-knowledge/explain", methods=["POST"])
def api_explain_additional_topic():
    data = request.get_json() or {}
    topic_title = data.get("title", "SQL for Business Intelligence")
    provider = data.get("provider", "gemini")
    model = data.get("model", "gemini-2.5-flash")
    
    system_prompt = (
        "You are StudyVerse AI's Out-of-Syllabus Industry Mentor. "
        "Teach this critical corporate skill in depth so students master industry demands beyond college curriculum:\n"
        "1. Simple Intuitive Explanation & Why College Syllabi Miss It\n"
        "2. Why It Matters in Corporate Practice\n"
        "3. Real-World Applications & Case Studies\n"
        "4. Industry Tools & Workflows\n"
        "5. 3 Hands-On Practice Exercises with Step-by-Step Solutions\n"
        "6. An Industry Mini-Project Specification for their Resume\n"
        "7. Recommended Next Topic to Master."
    )
    user_prompt = f"Provide a complete industry masterclass on: {topic_title}"
    messages = [{"role": "user", "content": user_prompt}]
    content = ai_service.generate_ai_response(provider, model, messages, system_prompt=system_prompt)
    item_id = database.save_library_item("default_student", "additional_learning", f"Industry Masterclass: {topic_title}", content)
    return jsonify({"success": True, "content": content, "item_id": item_id})


# -------------------------------------------------------------
# STUDENT PERSONAL LIBRARY
# -------------------------------------------------------------
@app.route("/api/library", methods=["GET"])
def api_list_library():
    item_type = request.args.get("type", "all")
    items = database.list_library_items("default_student", item_type=item_type)
    return jsonify({"success": True, "items": items})

@app.route("/api/library/<item_id>", methods=["GET", "DELETE"])
def api_library_item_detail(item_id):
    if request.method == "DELETE":
        database.delete_library_item(item_id)
        return jsonify({"success": True, "message": "Item deleted."})
    item = database.get_library_item(item_id)
    if not item:
        return jsonify({"success": False, "message": "Item not found"}), 404
    return jsonify({"success": True, "item": item})

@app.route("/api/library/<item_id>/bookmark", methods=["POST"])
def api_toggle_bookmark(item_id):
    database.toggle_bookmark_library_item(item_id)
    return jsonify({"success": True})


if __name__ == "__main__":
    print(f"==================================================")
    print(f"🚀 STUDYVERSE AI PLATFORM RUNNING ON http://{config.HOST}:{config.PORT}")
    print(f"==================================================")
    app.run(host=config.HOST, port=config.PORT, debug=False)
