-- ==========================================================
-- STUDYVERSE AI - COMPLETE POSTGRESQL & SUPABASE SCHEMA
-- Enables Row Level Security (RLS) & Relational Integrity
-- ==========================================================

-- 1. Student Profiles Table
CREATE TABLE IF NOT EXISTS student_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    full_name TEXT NOT NULL DEFAULT 'Student',
    email TEXT,
    education TEXT NOT NULL DEFAULT 'MBA', -- MBA, MCA, B.Tech, BBA, BCA, M.Tech
    specialization TEXT NOT NULL DEFAULT 'Business Analytics', -- Business Analytics, Finance, Marketing, HR, Computer Science
    semester TEXT NOT NULL DEFAULT 'Semester 1',
    career_goal TEXT NOT NULL DEFAULT 'Business Analyst',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 2. Uploaded Documents Table
CREATE TABLE IF NOT EXISTS uploaded_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_size INT NOT NULL,
    page_count INT DEFAULT 1,
    word_count INT DEFAULT 0,
    extracted_text TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 3. Student Personal Library (Notes, Summaries, Assignments, Questions)
CREATE TABLE IF NOT EXISTS library_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    document_id UUID REFERENCES uploaded_documents(id) ON DELETE SET NULL,
    item_type TEXT NOT NULL, -- 'short_notes', 'detailed_notes', 'assignment', 'questions', 'exam_prep'
    title TEXT NOT NULL,
    subject TEXT DEFAULT 'General',
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}'::jsonb,
    is_bookmarked BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 4. Chat Conversations & Messages
CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT 'New Conversation',
    provider TEXT NOT NULL DEFAULT 'gemini',
    model TEXT NOT NULL DEFAULT 'gemini-2.5-flash',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL, -- 'user', 'assistant', 'system'
    content TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 5. Exam Results & Mock Tests
CREATE TABLE IF NOT EXISTS quiz_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    subject TEXT NOT NULL,
    total_questions INT NOT NULL,
    score INT NOT NULL,
    percentage NUMERIC(5, 2) NOT NULL,
    time_taken_seconds INT DEFAULT 0,
    weak_topics JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 6. AI Study Timetable
CREATE TABLE IF NOT EXISTS study_schedules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    exam_date DATE,
    daily_hours NUMERIC(3, 1) DEFAULT 3.0,
    schedule_data JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 7. Career Roadmaps & Skill Gap Analysis
CREATE TABLE IF NOT EXISTS career_roadmaps (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    target_role TEXT NOT NULL,
    education_track TEXT NOT NULL,
    current_skills JSONB NOT NULL,
    required_skills JSONB NOT NULL,
    gap_percentage INT NOT NULL,
    recommendations JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()) NOT NULL
);

-- 8. Row Level Security Policies (Supabase)
ALTER TABLE student_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE uploaded_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE library_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE quiz_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE study_schedules ENABLE ROW LEVEL SECURITY;
ALTER TABLE career_roadmaps ENABLE ROW LEVEL SECURITY;
