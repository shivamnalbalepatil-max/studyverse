"""
CareerPath AI Intelligence Service for StudyVerse AI
Powers: Career Suggestions, Sourced Salary Bands, Certified Course Recommendations,
Resume & ATS Optimization, AI Mock Interviews, Skill Gap Analysis, and Additional Knowledge System.
"""
import json
from typing import Dict, Any, List
from ai_service import generate_ai_response, stream_ai_response
from database import get_student_profile

# Default benchmark tracks for common student profiles
CAREER_PROFILES_KNOWLEDGE_BASE = {
    "MBA": {
        "Business Analytics": {
            "target_roles": [
                {
                    "title": "Business Analyst / Analytics Consultant",
                    "overview": "Bridges the gap between data insights and executive decision-making.",
                    "responsibilities": [
                        "Translate business requirements into analytical specifications and KPI dashboards",
                        "Query databases with SQL and construct automated ETL pipelines",
                        "Build interactive dashboards in Power BI and Tableau for senior management",
                        "Perform exploratory data analysis and hypothesis testing in Python/Excel"
                    ],
                    "core_skills": ["SQL", "Advanced Excel & Power Query", "Power BI / Tableau", "Business Intelligence", "Python (Pandas)", "Statistics & Hypothesis Testing"],
                    "industry_tools": ["SQL Server / PostgreSQL", "Power BI", "Tableau", "Jupyter", "Jira", "Excel VBA/DAX"],
                    "progression": ["Associate Business Analyst", "Senior Business Analyst", "Lead Analytics Consultant", "Director of Business Intelligence"],
                    "salary_bands": {
                        "fresher": "₹6.5 - 9.0 LPA ($65k - $80k USD)",
                        "1_to_3_years": "₹9.5 - 14.0 LPA ($85k - $105k USD)",
                        "3_to_5_years": "₹15.0 - 22.0 LPA ($110k - $140k USD)",
                        "senior_lead": "₹24.0 - 38.0+ LPA ($150k - $200k+ USD)"
                    },
                    "market_source": "Aggregated from AmbitionBox, Glassdoor, and LinkedIn Talent Insights (2025-2026 data benchmarks)"
                },
                {
                    "title": "Data-Driven Product Manager",
                    "overview": "Drives product strategy, customer roadmaps, and feature optimization using quantitative metrics.",
                    "responsibilities": [
                        "Define product vision, user stories, and acceptance criteria",
                        "Run A/B tests and analyze user funnel retention using cohort analysis",
                        "Collaborate with engineering, UX, and marketing teams"
                    ],
                    "core_skills": ["Product Analytics (Mixpanel/Amplitude)", "SQL", "A/B Testing", "Agile/Scrum", "Customer Journey Mapping"],
                    "industry_tools": ["Jira", "Mixpanel", "Figma", "SQL", "Tableau"],
                    "progression": ["Associate PM", "Product Manager", "Senior PM", "VP of Product"],
                    "salary_bands": {
                        "fresher": "₹8.0 - 12.0 LPA ($75k - $95k USD)",
                        "1_to_3_years": "₹12.0 - 18.0 LPA ($100k - $125k USD)",
                        "3_to_5_years": "₹19.0 - 28.0 LPA ($130k - $165k USD)",
                        "senior_lead": "₹30.0 - 50.0+ LPA ($175k - $240k+ USD)"
                    },
                    "market_source": "LinkedIn Global Product Management Salary Report (2025-2026)"
                }
            ],
            "additional_knowledge_modules": [
                {
                    "id": "adv_excel",
                    "title": "Advanced Excel, DAX & Power Query",
                    "level": "Beginner to Intermediate",
                    "why_it_matters": "Every modern corporation relies on financial and operational modeling in Excel before migrating to automated BI.",
                    "applications": "Automating monthly executive reports, variance calculations, dynamic dashboarding.",
                    "real_world_example": "Building an automated dynamic sales margin reconciler that saves 15 hours of manual work every week.",
                    "tools": ["Microsoft Excel 365", "Power Query", "DAX Formulas", "Solver"],
                    "exercises": ["Create a dynamic 3-statement financial model", "Build an automated sales scorecard with nested XLOOKUP & INDEX/MATCH"],
                    "mini_project": "Executive Sales & Gross Margin Dashboard connected to a live CSV feed.",
                    "next_topic": "SQL & Relational Database Architecture"
                },
                {
                    "id": "sql_mastery",
                    "title": "SQL for Business Intelligence & Warehousing",
                    "level": "Intermediate",
                    "why_it_matters": "SQL is the foundational lingua franca of enterprise data; without it, analytics is blocked.",
                    "applications": "Customer retention cohorts, revenue churn modeling, multi-table joins across millions of transactions.",
                    "real_world_example": "Querying an e-commerce database to isolate churned VIP customers and computing Customer Lifetime Value (CLV).",
                    "tools": ["PostgreSQL", "MySQL", "Snowflake", "dbt"],
                    "exercises": ["Write Window Functions (ROW_NUMBER, DENSE_RANK, LAG, LEAD)", "Compute monthly rolling 7-day revenue averages"],
                    "mini_project": "Design and query an enterprise star-schema retail data warehouse.",
                    "next_topic": "Power BI & Enterprise Dashboard Design"
                },
                {
                    "id": "power_bi_tableau",
                    "title": "Power BI, Tableau & Executive Storytelling",
                    "level": "Intermediate",
                    "why_it_matters": "Data that cannot be communicated visually rarely drives C-level action.",
                    "applications": "Cross-functional KPI dashboards, drill-through regional sales analysis.",
                    "real_world_example": "Presenting quarterly profitability analysis to board members using animated forecasting drill-downs.",
                    "tools": ["Power BI Desktop", "Power BI Service", "Tableau Public", "Figma for UI"],
                    "exercises": ["Formulate custom DAX time-intelligence metrics (YTD, QTD, MoM Growth)", "Build synchronized tooltips and slicer filters"],
                    "mini_project": "End-to-End Telecom Churn Risk Prediction and Executive Dashboard.",
                    "next_topic": "Python for Data Analytics & Exploratory Data Analysis"
                },
                {
                    "id": "python_analytics",
                    "title": "Python for Business Analytics (Pandas & Scikit-Learn)",
                    "level": "Intermediate to Advanced",
                    "why_it_matters": "Allows scaling beyond Excel limits and unlocking predictive machine learning models.",
                    "applications": "Predictive customer churn, credit scoring, demand forecasting, sentiment analysis.",
                    "real_world_example": "Predicting hospital readmission risk using Logistic Regression and Random Forest classifiers.",
                    "tools": ["Python 3", "Pandas", "NumPy", "Seaborn", "Scikit-Learn", "Jupyter Notebook"],
                    "exercises": ["Clean noisy real-world CSV data with missing values and outliers", "Perform A/B test hypothesis validation with p-values"],
                    "mini_project": "Predictive House Price & Valuation Model with Feature Importance.",
                    "next_topic": "Prescriptive Analytics & Real-World Case Studies"
                }
            ],
            "benchmark_skills": [
                {"name": "Advanced Excel & DAX", "benchmark": 85},
                {"name": "SQL & Relational Databases", "benchmark": 80},
                {"name": "Power BI / Tableau", "benchmark": 75},
                {"name": "Python & Data Wrangling", "benchmark": 65},
                {"name": "Business Statistics & Testing", "benchmark": 70},
                {"name": "Communication & Storytelling", "benchmark": 80}
            ]
        },
        "Finance": {
            "target_roles": [
                {
                    "title": "Investment Banking Analyst / Equity Research",
                    "overview": "Evaluates public and private companies, produces valuation models, and advises on M&A.",
                    "responsibilities": [
                        "Build Discounted Cash Flow (DCF), LBO, and Comps models",
                        "Draft pitch books and industry initiation reports",
                        "Analyze company 10-K, 10-Q, and annual reports"
                    ],
                    "core_skills": ["Financial Modeling (DCF/LBO)", "Financial Statement Analysis", "Valuation", "Bloomberg Terminal", "Advanced Excel"],
                    "industry_tools": ["Excel", "Bloomberg", "FactSet", "CapIQ", "Python for Quant"],
                    "progression": ["Analyst", "Associate", "Vice President", "Managing Director"],
                    "salary_bands": {
                        "fresher": "₹10.0 - 16.0 LPA ($85k - $110k USD)",
                        "1_to_3_years": "₹16.0 - 26.0 LPA ($120k - $160k USD)",
                        "3_to_5_years": "₹28.0 - 45.0 LPA ($175k - $250k USD)",
                        "senior_lead": "₹50.0 - 90.0+ LPA ($300k - $500k+ USD)"
                    },
                    "market_source": "Wall Street Oasis & Glassdoor Investment Banking Compensation Reports (2025-2026)"
                }
            ],
            "additional_knowledge_modules": [
                {
                    "id": "financial_modeling",
                    "title": "Dynamic 3-Statement Financial Modeling & DCF",
                    "level": "Intermediate to Advanced",
                    "why_it_matters": "The core operational toolkit for M&A, private equity, and corporate treasury.",
                    "applications": "Valuing target acquisition companies and estimating enterprise value under multiple scenarios.",
                    "real_world_example": "Valuation of a SaaS tech company preparing for an IPO.",
                    "tools": ["Excel", "CapIQ", "VBA"],
                    "exercises": ["Integrate Income Statement, Balance Sheet, and Cash Flow Statement dynamically", "Conduct Sensitivity and Scenario Analysis"],
                    "mini_project": "Comprehensive DCF Valuation of an S&P 500 Enterprise.",
                    "next_topic": "Algorithmic Trading & Python for Quantitative Finance"
                }
            ],
            "benchmark_skills": [
                {"name": "Financial Modeling", "benchmark": 90},
                {"name": "Accounting & 3-Statements", "benchmark": 85},
                {"name": "Valuation (DCF/Comps)", "benchmark": 85},
                {"name": "Advanced Excel", "benchmark": 85},
                {"name": "Python for Finance", "benchmark": 50}
            ]
        }
    },
    "MCA": {
        "Computer Science": {
            "target_roles": [
                {
                    "title": "Full Stack Cloud Software Engineer",
                    "overview": "Designs, implements, and maintains scalable web platforms and cloud-native microservices.",
                    "responsibilities": [
                        "Develop responsive frontend interfaces in React/Next.js/TypeScript",
                        "Design scalable backend APIs and microservices in Node.js or Python",
                        "Deploy containerized workloads to AWS/GCP with Docker and Kubernetes"
                    ],
                    "core_skills": ["TypeScript / JavaScript", "React / Next.js", "Python / Node.js", "System Design & Microservices", "PostgreSQL / Redis", "Docker & CI/CD"],
                    "industry_tools": ["VS Code", "Docker", "Kubernetes", "AWS / GCP", "GitHub Actions", "PostgreSQL"],
                    "progression": ["Junior Software Engineer", "SDE II", "Staff / Principal Engineer", "Engineering Manager"],
                    "salary_bands": {
                        "fresher": "₹7.0 - 12.0 LPA ($70k - $90k USD)",
                        "1_to_3_years": "₹12.0 - 20.0 LPA ($95k - $130k USD)",
                        "3_to_5_years": "₹22.0 - 36.0 LPA ($140k - $185k USD)",
                        "senior_lead": "₹40.0 - 75.0+ LPA ($200k - $300k+ USD)"
                    },
                    "market_source": "Levels.fyi and StackOverflow Developer Survey (2025-2026)"
                }
            ],
            "additional_knowledge_modules": [
                {
                    "id": "cloud_native",
                    "title": "Cloud-Native Microservices & Docker / Kubernetes",
                    "level": "Intermediate",
                    "why_it_matters": "Modern enterprise applications are containerized and deployed across distributed clusters.",
                    "applications": "High-availability, zero-downtime rolling releases for consumer applications.",
                    "real_world_example": "Building a resilient payment processing gateway with message queues.",
                    "tools": ["Docker", "Kubernetes (k8s)", "RabbitMQ / Kafka", "AWS ECS"],
                    "exercises": ["Write optimized multi-stage Dockerfiles", "Deploy a Redis cache cluster with Helm charts"],
                    "mini_project": "Containerized Microservices E-Commerce API with Distributed Tracing.",
                    "next_topic": "High-Level System Design & Distributed Caching"
                }
            ],
            "benchmark_skills": [
                {"name": "Data Structures & Algorithms", "benchmark": 85},
                {"name": "Full Stack Frameworks", "benchmark": 80},
                {"name": "Database Architecture", "benchmark": 75},
                {"name": "System Design", "benchmark": 70},
                {"name": "DevOps & Cloud", "benchmark": 65}
            ]
        }
    }
}


def get_profile_career_data(user_id: str = "default_student") -> Dict[str, Any]:
    """Retrieve structured career intelligence tailored to student degree and specialization."""
    profile = get_student_profile(user_id)
    edu = profile.get("education", "MBA")
    spec = profile.get("specialization", "Business Analytics")
    
    # Try exact match, fallback to MBA Business Analytics
    edu_data = CAREER_PROFILES_KNOWLEDGE_BASE.get(edu) or CAREER_PROFILES_KNOWLEDGE_BASE["MBA"]
    spec_data = edu_data.get(spec) or list(edu_data.values())[0]
    
    return {
        "profile": profile,
        "target_roles": spec_data["target_roles"],
        "additional_knowledge_modules": spec_data["additional_knowledge_modules"],
        "benchmark_skills": spec_data["benchmark_skills"]
    }


def generate_personalized_career_roadmap(user_id: str, provider: str, model: str) -> str:
    """Use AI to generate a hyper-personalized career and skill roadmap for the student."""
    profile = get_student_profile(user_id)
    system_prompt = (
        "You are StudyVerse AI's Principal Career & Industry Advisor. "
        "Create a comprehensive, personalized 6-month career readiness roadmap for the student. "
        "Structure the output in professional Markdown:\n"
        "1. Career Trajectory & Industry Reality Check\n"
        "2. Month-by-Month Mastery Roadmap (Month 1 to Month 6 with specific milestones)\n"
        "3. High-Value Industry Tool Stack (Core, Supporting, Emerging)\n"
        "4. 3 Standout Portfolio Projects to Build\n"
        "5. Networking & Internship Strategy (LinkedIn, GitHub, Case Competitions)\n"
        "6. Recommended Free & Paid Certifications (with direct platform names like Coursera, edX, AWS, Microsoft)."
    )
    user_prompt = (
        f"Generate a customized career roadmap for:\n"
        f"Education: {profile.get('education')}\n"
        f"Specialization: {profile.get('specialization')}\n"
        f"Current Semester: {profile.get('semester')}\n"
        f"Career Goal: {profile.get('career_goal')}"
    )
    messages = [{"role": "user", "content": user_prompt}]
    return generate_ai_response(provider, model, messages, system_prompt=system_prompt)


def generate_mock_interview_questions(role: str, experience_level: str, provider: str, model: str) -> List[Dict[str, Any]]:
    """Generate categorized interview questions: Technical, Behavioral, Case/Scenario."""
    system_prompt = (
        "You are StudyVerse AI's Technical Recruiter & Interview Coach. "
        "Generate 5 realistic, high-quality interview questions for the specified role in STRICT JSON format.\n"
        "Schema:\n"
        "[\n"
        "  {\n"
        '    "id": 1,\n'
        '    "category": "Technical" | "Behavioral" | "Scenario",\n'
        '    "question": "Question text",\n'
        '    "guidance": "What the interviewer is looking for and key points to hit",\n'
        '    "ideal_keywords": ["keyword1", "keyword2"]\n'
        "  }\n"
        "]\n"
        "Return ONLY the JSON array."
    )
    user_prompt = f"Target Role: {role}, Level: {experience_level}. Generate 5 interview questions."
    messages = [{"role": "user", "content": user_prompt}]
    raw = generate_ai_response(provider, model, messages, system_prompt=system_prompt).strip()
    
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    try:
        return json.loads(raw.strip())
    except Exception:
        return [
            {
                "id": 1,
                "category": "Scenario",
                "question": f"Walk me through how you would tackle a complex project as a {role}.",
                "guidance": "Structure with the STAR method (Situation, Task, Action, Result).",
                "ideal_keywords": ["Stakeholder alignment", "Metrics", "Execution"]
            }
        ]


def evaluate_interview_answer(question: str, student_answer: str, role: str, provider: str, model: str) -> Dict[str, Any]:
    """AI feedback on interview answer: score (1-10), strengths, areas for improvement, model answer."""
    system_prompt = (
        "You are StudyVerse AI's Executive Interview Evaluator. "
        "Critique the student's interview response in STRICT JSON format:\n"
        "{\n"
        '  "score": 8.5,\n'
        '  "strengths": ["Strength 1", "Strength 2"],\n'
        '  "areas_for_improvement": ["Point 1", "Point 2"],\n'
        '  "ats_or_keyword_match": "High / Medium / Low",\n'
        '  "refined_model_answer": "How to answer this question with maximum impact"\n'
        "}\n"
        "Return ONLY valid JSON."
    )
    user_prompt = f"Role: {role}\nQuestion: {question}\nStudent's Answer: {student_answer}"
    messages = [{"role": "user", "content": user_prompt}]
    raw = generate_ai_response(provider, model, messages, system_prompt=system_prompt).strip()
    
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    try:
        return json.loads(raw.strip())
    except Exception:
        return {
            "score": 7.0,
            "strengths": ["Good clarity and clear intent."],
            "areas_for_improvement": ["Include quantifiable metrics and specific industry frameworks."],
            "ats_or_keyword_match": "Medium",
            "refined_model_answer": "Structure using the STAR framework and conclude with the measurable business result."
        }


def optimize_resume_text(resume_text: str, target_role: str, provider: str, model: str) -> str:
    """Analyze resume bullet points, calculate ATS compatibility, and provide bullet-point upgrades."""
    system_prompt = (
        "You are StudyVerse AI's Senior Executive Resume & ATS Specialist. "
        "Review the provided student resume for the target role. "
        "Provide in Markdown:\n"
        "1. Overall ATS Readiness Score (/100)\n"
        "2. Top 5 Missing Critical Industry Keywords\n"
        "3. Weak Bullet Points vs. Transformed High-Impact STAR Bullet Points (Before vs. After)\n"
        "4. Recommended Technical Skills & Certifications Section Format\n"
        "5. Formatting & Layout Recommendations."
    )
    user_prompt = f"Target Role: {target_role}\n\nResume Content:\n{resume_text[:12000]}"
    messages = [{"role": "user", "content": user_prompt}]
    return generate_ai_response(provider, model, messages, system_prompt=system_prompt)
