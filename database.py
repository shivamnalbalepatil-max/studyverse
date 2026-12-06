"""
Database Storage and Student Data Layer for StudyVerse AI
Built with zero-cost persistent SQLite, complete with schema mirroring Supabase PostgreSQL.
Provides relational integrity, automatic migrations, and full student profile management.
"""
import os
import sqlite3
import json
import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

DB_PATH = Path(os.getenv("DB_PATH", "/tmp/studyverse.db" if os.getenv("VERCEL") else str(Path(__file__).resolve().parent / "studyverse.db")))

def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def get_db_connection() -> sqlite3.Connection:
    """Establish connection with row factory enabled for dict-like access."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Create all required tables if they do not exist and seed default student profile."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Student Profiles
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS student_profiles (
        id TEXT PRIMARY KEY,
        user_id TEXT UNIQUE NOT NULL,
        full_name TEXT NOT NULL DEFAULT 'Shivam Patil',
        email TEXT DEFAULT 'student@studyverse.ai',
        education TEXT NOT NULL DEFAULT 'MBA',
        specialization TEXT NOT NULL DEFAULT 'Business Analytics',
        semester TEXT NOT NULL DEFAULT 'Semester 1',
        career_goal TEXT NOT NULL DEFAULT 'Senior Business Analyst',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """)
    
    # 2. Uploaded Documents
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS uploaded_documents (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        filename TEXT NOT NULL,
        file_type TEXT NOT NULL,
        file_size INTEGER NOT NULL,
        page_count INTEGER DEFAULT 1,
        word_count INTEGER DEFAULT 0,
        extracted_text TEXT,
        created_at TEXT NOT NULL
    )
    """)
    
    # 3. Student Personal Library Items
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS library_items (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        document_id TEXT,
        item_type TEXT NOT NULL,
        title TEXT NOT NULL,
        subject TEXT DEFAULT 'General',
        content TEXT NOT NULL,
        metadata TEXT DEFAULT '{}',
        is_bookmarked INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        FOREIGN KEY (document_id) REFERENCES uploaded_documents(id) ON DELETE SET NULL
    )
    """)
    
    # 4. Conversations
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        title TEXT NOT NULL DEFAULT 'New Conversation',
        provider TEXT NOT NULL DEFAULT 'gemini',
        model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',
        created_at TEXT NOT NULL
    )
    """)
    
    # 5. Chat Messages
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_messages (
        id TEXT PRIMARY KEY,
        conversation_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
    )
    """)
    
    # 6. Quiz & Exam Results
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quiz_results (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        subject TEXT NOT NULL,
        total_questions INTEGER NOT NULL,
        score INTEGER NOT NULL,
        percentage REAL NOT NULL,
        time_taken_seconds INTEGER DEFAULT 0,
        weak_topics TEXT DEFAULT '[]',
        created_at TEXT NOT NULL
    )
    """)
    
    # 7. AI Study Timetable
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS study_schedules (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        title TEXT NOT NULL,
        exam_date TEXT,
        daily_hours REAL DEFAULT 3.0,
        schedule_data TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)
    
    # 8. Career Roadmaps & Skill Gap Analyzers
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS career_roadmaps (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        target_role TEXT NOT NULL,
        education_track TEXT NOT NULL,
        current_skills TEXT NOT NULL,
        required_skills TEXT NOT NULL,
        gap_percentage INTEGER NOT NULL,
        recommendations TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)
    
    # 9. Additional Knowledge Topic Progress
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS additional_learning_progress (
        id TEXT PRIMARY KEY,
        user_id TEXT NOT NULL,
        track_id TEXT NOT NULL,
        topic_name TEXT NOT NULL,
        level TEXT NOT NULL, -- Beginner, Intermediate, Advanced
        is_completed INTEGER DEFAULT 0,
        notes TEXT,
        updated_at TEXT NOT NULL
    )
    """)
    
    # Seed default user if not exists
    cursor.execute("SELECT id FROM student_profiles WHERE user_id = 'default_student'")
    if not cursor.fetchone():
        now = _utcnow_iso()
        cursor.execute("""
        INSERT INTO student_profiles (id, user_id, full_name, email, education, specialization, semester, career_goal, created_at, updated_at)
        VALUES (?, 'default_student', 'Shivam Patil', 'shivam@studyverse.ai', 'MBA', 'Business Analytics', 'Semester 1', 'Business Analyst', ?, ?)
        """, (str(uuid.uuid4()), now, now))
        
    conn.commit()
    conn.close()


# -------------------------------------------------------------
# STUDENT PROFILE OPERATIONS
# -------------------------------------------------------------
def get_student_profile(user_id: str = "default_student") -> Dict[str, Any]:
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM student_profiles WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    if row:
        return dict(row)
    return {
        "user_id": user_id,
        "full_name": "Student",
        "education": "MBA",
        "specialization": "Business Analytics",
        "semester": "Semester 1",
        "career_goal": "Business Analyst"
    }

def update_student_profile(user_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    conn = get_db_connection()
    now = _utcnow_iso()
    conn.execute("""
    UPDATE student_profiles
    SET full_name = COALESCE(?, full_name),
        education = COALESCE(?, education),
        specialization = COALESCE(?, specialization),
        semester = COALESCE(?, semester),
        career_goal = COALESCE(?, career_goal),
        updated_at = ?
    WHERE user_id = ?
    """, (
        data.get("full_name"),
        data.get("education"),
        data.get("specialization"),
        data.get("semester"),
        data.get("career_goal"),
        now,
        user_id
    ))
    conn.commit()
    conn.close()
    return get_student_profile(user_id)


# -------------------------------------------------------------
# UPLOADED DOCUMENTS OPERATIONS
# -------------------------------------------------------------
def save_uploaded_document(user_id: str, filename: str, file_type: str, file_size: int, page_count: int, word_count: int, text: str) -> str:
    doc_id = str(uuid.uuid4())
    now = _utcnow_iso()
    conn = get_db_connection()
    conn.execute("""
    INSERT INTO uploaded_documents (id, user_id, filename, file_type, file_size, page_count, word_count, extracted_text, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (doc_id, user_id, filename, file_type, file_size, page_count, word_count, text, now))
    conn.commit()
    conn.close()
    return doc_id

def get_uploaded_document(doc_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM uploaded_documents WHERE id = ?", (doc_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def list_uploaded_documents(user_id: str = "default_student") -> List[Dict[str, Any]]:
    conn = get_db_connection()
    rows = conn.execute("SELECT id, filename, file_type, file_size, page_count, word_count, created_at FROM uploaded_documents WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# -------------------------------------------------------------
# STUDENT PERSONAL LIBRARY OPERATIONS
# -------------------------------------------------------------
def save_library_item(user_id: str, item_type: str, title: str, content: str, subject: str = "General", document_id: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> str:
    item_id = str(uuid.uuid4())
    now = _utcnow_iso()
    meta_json = json.dumps(metadata or {})
    conn = get_db_connection()
    conn.execute("""
    INSERT INTO library_items (id, user_id, document_id, item_type, title, subject, content, metadata, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (item_id, user_id, document_id, item_type, title, subject, content, meta_json, now))
    conn.commit()
    conn.close()
    return item_id

def list_library_items(user_id: str = "default_student", item_type: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    if item_type and item_type != "all":
        rows = conn.execute("SELECT * FROM library_items WHERE user_id = ? AND item_type = ? ORDER BY created_at DESC", (user_id, item_type)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM library_items WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
    conn.close()
    
    result = []
    for r in rows:
        d = dict(r)
        try:
            d["metadata"] = json.loads(d["metadata"])
        except Exception:
            d["metadata"] = {}
        result.append(d)
    return result

def get_library_item(item_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM library_items WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    try:
        d["metadata"] = json.loads(d["metadata"])
    except Exception:
        d["metadata"] = {}
    return d

def delete_library_item(item_id: str) -> bool:
    conn = get_db_connection()
    conn.execute("DELETE FROM library_items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return True

def toggle_bookmark_library_item(item_id: str) -> bool:
    conn = get_db_connection()
    conn.execute("UPDATE library_items SET is_bookmarked = 1 - is_bookmarked WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return True


# -------------------------------------------------------------
# CONVERSATIONS & CHAT HISTORY OPERATIONS
# -------------------------------------------------------------
def create_conversation(user_id: str, title: str, provider: str, model: str) -> str:
    conv_id = str(uuid.uuid4())
    now = _utcnow_iso()
    conn = get_db_connection()
    conn.execute("""
    INSERT INTO conversations (id, user_id, title, provider, model, created_at)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (conv_id, user_id, title, provider, model, now))
    conn.commit()
    conn.close()
    return conv_id

def list_conversations(user_id: str = "default_student") -> List[Dict[str, Any]]:
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM conversations WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_conversation_messages(conversation_id: str) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    rows = conn.execute("SELECT id, role, content, created_at FROM chat_messages WHERE conversation_id = ? ORDER BY created_at ASC", (conversation_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def add_chat_message(conversation_id: str, role: str, content: str) -> str:
    msg_id = str(uuid.uuid4())
    now = _utcnow_iso()
    conn = get_db_connection()
    conn.execute("""
    INSERT INTO chat_messages (id, conversation_id, role, content, created_at)
    VALUES (?, ?, ?, ?, ?)
    """, (msg_id, conversation_id, role, content, now))
    conn.commit()
    conn.close()
    return msg_id

def delete_conversation(conversation_id: str) -> bool:
    conn = get_db_connection()
    conn.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
    conn.commit()
    conn.close()
    return True


# -------------------------------------------------------------
# QUIZ RESULTS & ANALYTICS
# -------------------------------------------------------------
def save_quiz_result(user_id: str, subject: str, total: int, score: int, time_seconds: int, weak_topics: List[str]) -> str:
    quiz_id = str(uuid.uuid4())
    now = _utcnow_iso()
    percentage = round((score / total) * 100, 1) if total > 0 else 0.0
    conn = get_db_connection()
    conn.execute("""
    INSERT INTO quiz_results (id, user_id, subject, total_questions, score, percentage, time_taken_seconds, weak_topics, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (quiz_id, user_id, subject, total, score, percentage, time_seconds, json.dumps(weak_topics), now))
    conn.commit()
    conn.close()
    return quiz_id

def list_quiz_results(user_id: str = "default_student") -> List[Dict[str, Any]]:
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM quiz_results WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
    conn.close()
    results = []
    for r in rows:
        d = dict(r)
        try:
            d["weak_topics"] = json.loads(d["weak_topics"])
        except Exception:
            d["weak_topics"] = []
        results.append(d)
    return results


# -------------------------------------------------------------
# STUDY SCHEDULE & TIMETABLE
# -------------------------------------------------------------
def save_study_schedule(user_id: str, title: str, exam_date: str, daily_hours: float, schedule_data: Dict[str, Any]) -> str:
    sched_id = str(uuid.uuid4())
    now = _utcnow_iso()
    conn = get_db_connection()
    conn.execute("""
    INSERT INTO study_schedules (id, user_id, title, exam_date, daily_hours, schedule_data, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (sched_id, user_id, title, exam_date, daily_hours, json.dumps(schedule_data), now))
    conn.commit()
    conn.close()
    return sched_id

def get_latest_study_schedule(user_id: str = "default_student") -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM study_schedules WHERE user_id = ? ORDER BY created_at DESC LIMIT 1", (user_id,)).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    try:
        d["schedule_data"] = json.loads(d["schedule_data"])
    except Exception:
        d["schedule_data"] = {}
    return d


# Initialize DB on load
init_db()
