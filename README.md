# 🎓 StudyVerse AI — Your Personal AI Learning Companion

> **Commercial-Grade EdTech SaaS Platform** powered by real multi-model artificial intelligence (Google Gemini, OpenAI GPT, Anthropic Claude, and OpenRouter), built with a premium Cognify-inspired design aesthetic, crisp white and sky-blue theme, and dark mode toggle.

---

## 🌟 Overview & Key Architecture

StudyVerse AI is designed to help students study smarter, understand academic curriculum deeply, master critical corporate skills beyond their college syllabus, and prepare for high-impact careers.

### 🎨 Design & Aesthetic
- **Theme**: Crisp White background with vibrant Sky-Blue (`#0284c7`, `#0ea5e9`, `#38bdf8`) and Light-Cyan (`#06b6d4`, `#e0f2fe`) accents.
- **Cognify SaaS Dashboard**: Collapsible sidebar navigation, elevated metric cards, interactive charts, subtle shadows, and smooth transitions.
- **Light & Dark Mode**: Persistent theme switcher in the topbar header.
- **Responsive**: Fully responsive across desktop workstations, tablets, and mobile devices.

---

## 🚀 Two Flagship Modules

### 1. Student AI Hub
* **AI Notes Generator & Study Studio**:
  - Ingests **PDF, DOCX, PPTX, TXT**, and image notes.
  - Generates:
    1. **Short Notes & Key Definitions**: High-yield summaries, formulas, and real-world examples.
    2. **Detailed Chapter Revision**: Comprehensive structural notes.
    3. **Important Exam Questions**: Categorized into Short-Answer, Long-Analytical, and MCQs with answers.
    4. **Academic Assignments**: Structured Introduction, Critical Body, and Conclusion with configurable lengths.
    5. **Exam Packs**: Digital flashcards and 10-question practice test sets.
* **PDF Summarizer & In-Document Q&A**:
  - Chapter breakdown and definition extraction.
  - Grounded question-answering strictly referencing document sections with clear distinctions from external knowledge.
* **AI Doubt Solver Workspace**:
  - Multi-model live chat with dynamic switcher (**Google Gemini, GPT-4o, Claude 3.5, OpenRouter DeepSeek R1**).
  - Step-by-step derivations, analogies, streaming responses, and conversation history.
* **Exam Preparation & Timed Mock Simulator**:
  - Timed 10-question MCQ test with a live countdown timer.
  - Automatic scoring, weak topic identification, and review answers.
  - Interactive 3D flip flashcards.
* **AI Study Timetable**:
  - Personalized 7-day schedule with daily study hour allocation and checkable tasks.

---

### 2. CareerPath AI
* **Profile-Driven Career Suggestions**:
  - Tailored to student profile: **MBA in Business Analytics, MBA Finance, MBA Marketing, MCA, B.Tech CS**, etc.
  - Shows core job responsibilities, essential industry tools, and career progression ladders.
* **Realistic Salary & Market Data**:
  - Tiered compensation benchmarks: Fresher, 1–3 years, 3–5 years, Senior/Lead.
  - Sourced citations (Glassdoor, AmbitionBox, LinkedIn Talent Insights).
* **AI Resume & ATS Optimizer**:
  - Audits resume bullet points, calculates ATS compatibility score, and upgrades bullet points to the STAR framework (Situation, Task, Action, Result).
* **AI Mock Interview Studio**:
  - Realistic role-based technical and behavioral questions.
  - Live AI evaluation of student answers with a score (/10), strengths, areas for improvement, and model answers.
* **Personalized Skill Gap Analyzer**:
  - Interactive dual-bar comparison chart (Current Academic Knowledge vs. Industry Target Benchmark).
  - Prioritized gap-closing roadmap.
* **Additional Knowledge Learning System (Beyond the Syllabus)**:
  - Corporate-critical skills not taught in college syllabi: **Advanced Excel, SQL for BI & Warehousing, Power BI & DAX, Python Data Analytics, and DCF Financial Modeling**.
  - Interactive masterclass generator with real-world case studies, hands-on exercises, and portfolio mini-projects.

---

## 🛠️ Tech Stack & Zero-Cost Architecture

- **Backend**: Python 3.14 (Flask, Async Multi-threading, Server-Sent Events SSE).
- **Frontend**: Single-Page Application (HTML5, Tailwind CSS, FontAwesome 6, Chart.js, Marked.js, KaTeX).
- **Document Processing**: `pypdf`, `python-docx`, `python-pptx`, `Pillow`.
- **Database**: Zero-cost persistent SQLite (`studyverse.db`) + complete PostgreSQL/Supabase schema (`schema.sql`).
- **AI Integrations**:
  - Google Gemini API (`gemini-2.5-flash`, `gemini-1.5-pro`, `gemini-1.5-flash`)
  - OpenAI GPT API (`gpt-4o`, `gpt-4o-mini`, `gpt-4-turbo`)
  - Anthropic Claude API (`claude-3-5-sonnet`, `claude-3-5-haiku`)
  - OpenRouter API (`deepseek/deepseek-r1:free`, `meta-llama/llama-3.3-70b-instruct:free`)

---

## ⚡ Running the Platform Locally

### 1. Launch Server
Simply double-click `start.bat` or run:
```bash
python run_studyverse.py
```
Open **`http://127.0.0.1:5000`** on this computer. The launcher also prints a Wi-Fi/LAN URL; open that URL on a phone or tablet connected to the same network. If Windows Firewall prompts, allow access on private networks.

The Wi-Fi/LAN URL is only reachable on your local network. Public internet access requires deploying the app to a hosting provider.

### 2. Connect Your Free AI API Key
1. Click the **Key icon** (or **AI Provider Settings** in the sidebar).
2. Paste your free **Google Gemini API Key** (from [aistudio.google.com](https://aistudio.google.com/app/apikey)) or free **OpenRouter Key** (from [openrouter.ai](https://openrouter.ai/keys)).
3. Click **Test** to verify connection latency, then click **Save**.
4. All AI features across the platform will now respond with real AI intelligence!
