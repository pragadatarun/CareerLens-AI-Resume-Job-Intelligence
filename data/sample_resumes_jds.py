"""Built-in demonstration resumes and job descriptions for beginners and testing.

All profiles are clearly labeled as demonstration examples and are kept strictly
separate from real user uploads and evaluation benchmarks.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SampleProfile:
    """A demonstration resume + matching target job description."""

    profile_id: str
    label: str
    audience: str
    description: str
    resume_text: str
    jd_text: str
    is_demo: bool = True


SAMPLE_PROFILES: tuple[SampleProfile, ...] = (
    SampleProfile(
        profile_id="cs_fresher",
        label="Computer Science Fresher (Demo)",
        audience="Final-year B.Tech / B.Sc CS student",
        description="Good fit for entry-level Python & web backend roles with college projects and internship.",
        resume_text="""Ananya Deshmukh
Email: ananya.demo@example.com | github.com/ananya-demo | linkedin.com/in/ananya-demo

Professional Summary
Final-year Computer Science undergraduate with hands-on project experience in Python, SQL, REST APIs, and Git. Seeking an entry-level Software Engineer role to build reliable backend services.

Technical Skills
Programming Languages: Python, Java, C++, SQL
Web & Backend: Flask, REST APIs, HTML, CSS, JavaScript
Databases & Tools: MySQL, SQLite, Git, GitHub, Linux, Pytest

Projects
- Student Course Portal Backend: Built a REST API using Flask and SQLite for course registration and attendance tracking across 250 test records.
- Expense Tracker Web App: Developed a responsive frontend in HTML, CSS, and JavaScript connected to a MySQL backend.

Work Experience
- Software Engineering Intern (Summer 2026): Collaborated with a 4-person team to write unit tests in pytest and fix 14 API validation bugs.

Education
B.Tech in Computer Science and Engineering (Expected 2027) — CGPA 8.4/10""",
        jd_text="""Job Title: Junior Software Engineer (Entry-Level / Fresher)

Required Skills:
- Bachelor's degree in Computer Science or related field (2026/2027 graduates welcome)
- Strong programming fundamentals in Python or Java and Data Structures & Algorithms
- Experience building REST APIs using Flask or FastAPI
- Working knowledge of SQL databases (MySQL or PostgreSQL) and Git version control
- Familiarity with writing automated unit tests (pytest or unittest)

Responsibilities:
- Build, test, and maintain backend API endpoints
- Collaborate in code reviews and sprint planning with senior engineers

Preferred Qualifications:
- Exposure to Docker containers or CI/CD workflows with GitHub Actions is a plus""",
    ),
    SampleProfile(
        profile_id="aiml_student",
        label="AI / ML Student (Demo)",
        audience="AI & Data Science student",
        description="Strong academic projects in NLP, PyTorch, Sentence Transformers, and Streamlit.",
        resume_text="""Karthik Rao
Email: karthik.demo@example.com | github.com/karthik-ml-demo

Professional Summary
AI & Machine Learning undergraduate specializing in Natural Language Processing, semantic text retrieval, and applied PyTorch modeling.

Technical Skills
Languages & Data: Python, SQL, NumPy, Pandas, Scikit-learn
AI & Deep Learning: PyTorch, Hugging Face Transformers, Sentence Transformers, NLP, Machine Learning, Deep Learning
Deployment & Tools: Streamlit, FastAPI, Docker, Git, GitHub

Projects
- Semantic Resume Matcher: Engineered a CPU-optimized text similarity pipeline using all-MiniLM-L6-v2 embeddings and cosine similarity, benchmarking against TF-IDF on 200+ text pairs.
- News Topic Classifier: Trained a scikit-learn and PyTorch text classification pipeline achieving 89% validation F1 across 4 categories.

Education
B.E. in Artificial Intelligence & Data Science (2023 - 2027)""",
        jd_text="""Job Title: Machine Learning / NLP Intern

Required Skills:
- Strong Python skills along with NumPy, Pandas, and Scikit-learn
- Hands-on experience with Natural Language Processing (NLP) and text embeddings
- Familiarity with PyTorch and Hugging Face Transformers
- Ability to compare ML models against baselines like TF-IDF and evaluate metrics honestly

Responsibilities:
- Prototype semantic search and text matching workflows on CPU
- Build clean interactive demos using Streamlit or FastAPI

Preferred Qualifications:
- Experience with Docker and writing unit tests with pytest""",
    ),
    SampleProfile(
        profile_id="python_dev",
        label="Python Backend Developer (Demo)",
        audience="Junior/Mid Python Developer",
        description="Backend-focused developer with FastAPI, PostgreSQL, Redis, and Docker.",
        resume_text="""Meera Iyer
Email: meera.demo@example.com | github.com/meera-py-demo

Professional Summary
Backend Python Developer with 2 years of experience building scalable REST APIs, async services, and containerized deployments.

Technical Skills
Backend: Python, FastAPI, Django, REST APIs, PostgreSQL, Redis
DevOps & Testing: Docker, CI/CD, GitHub Actions, Pytest, Linux, Git

Work Experience
- Backend Developer, FinLedger Systems (2024 - 2026):
  - Designed and deployed 18 FastAPI microservices backed by PostgreSQL and Redis caching, cutting p95 API latency by 38%.
  - Automated CI/CD test suites using GitHub Actions and pytest, maintaining 92% test coverage across core billing endpoints.
  - Containerized legacy Django reporting workers with Docker for consistent staging deployments.

Education
B.Tech in Information Technology (2024)""",
        jd_text="""Job Title: Python Backend Engineer

Required Skills:
- 2+ years of production Python development experience
- Proficiency with FastAPI or Django REST Framework and RESTful API design
- Strong PostgreSQL query optimization and Redis caching experience
- Hands-on Docker containerization and CI/CD automation (GitHub Actions)
- Automated testing discipline using pytest

Preferred Qualifications:
- Experience with Kubernetes orchestration or AWS cloud services (EC2, S3, Lambda)""",
    ),
    SampleProfile(
        profile_id="data_analyst",
        label="Data Analyst (Demo)",
        audience="Fresh graduate / junior analyst",
        description="SQL, Excel, Pandas, Power BI, and A/B testing profile.",
        resume_text="""Rishabh Kulkarni
Email: rishabh.demo@example.com | linkedin.com/in/rishabh-da-demo

Professional Summary
Detail-oriented Data Analyst skilled in SQL, Excel, Python (Pandas), and interactive BI dashboards to turn raw operational data into clear business insights.

Technical Skills
Analytics & BI: SQL, Microsoft Excel (Pivot Tables, XLOOKUP), Power BI, Tableau, Data Visualization
Programming & Stats: Python, Pandas, NumPy, Statistics, Exploratory Data Analysis (EDA)

Projects & Experience
- E-Commerce Churn & Funnel Analysis: Cleaned 120,000 order records using Pandas and SQL window functions, identifying a 14% checkout drop-off on mobile.
- Sales KPI Dashboard: Built an executive Power BI report with automated weekly refresh tracking regional revenue and conversion rates.

Education
B.Sc in Statistics and Data Analytics (2025)""",
        jd_text="""Job Title: Junior Data Analyst

Required Skills:
- Strong SQL querying (JOINs, CTEs, aggregations) and Microsoft Excel (Pivot Tables, lookup formulas)
- Experience building dashboards in Power BI or Tableau
- Proficiency in Python (Pandas, NumPy) for data cleaning and exploratory data analysis
- Solid foundation in Statistics and A/B testing interpretation

Responsibilities:
- Clean, validate, and analyze customer product usage datasets
- Present weekly KPI trends clearly to non-technical stakeholders

Preferred Qualifications:
- Experience with PostgreSQL or automated reporting scripts""",
    ),
    SampleProfile(
        profile_id="experienced_swe",
        label="Experienced Software Developer (Demo)",
        audience="Experienced engineer (4+ years)",
        description="Full-stack & cloud engineer with Python, React, TypeScript, AWS, and Kubernetes.",
        resume_text="""Siddharth Menon
Email: siddharth.demo@example.com | github.com/sid-swe-demo

Professional Summary
Senior Software Engineer with 5 years of experience architecting cloud-native web platforms, high-throughput Python/Node.js APIs, and React/TypeScript frontends.

Technical Skills
Languages: Python, TypeScript, JavaScript, Go, SQL
Frameworks: FastAPI, Node.js, React, Next.js, REST APIs
Cloud & Infrastructure: AWS (EC2, S3, Lambda), Docker, Kubernetes, PostgreSQL, Redis, CI/CD, GitHub Actions, Pytest

Work Experience
- Senior Software Engineer, CloudPulse Tech (2023 - 2026):
  - Architected multi-tenant analytics APIs in FastAPI and Go serving 1.2M daily requests on AWS EKS (Kubernetes) and PostgreSQL.
  - Led frontend migration to React and TypeScript, reducing bundle load time by 32% and improving team release velocity via CI/CD.
- Software Engineer, NovaApps (2021 - 2023):
  - Built Node.js and PostgreSQL billing services integrated with Redis rate limiting and automated integration tests.

Education
B.E. in Computer Science (2021)""",
        jd_text="""Job Title: Senior Full-Stack Software Engineer

Required Skills:
- 4+ years building production web applications with React, TypeScript, and Python or Node.js
- Deep experience designing REST APIs, PostgreSQL databases, and Redis caching
- Production deployment experience with Docker, Kubernetes, and AWS cloud infrastructure
- Strong CI/CD, automated testing, and Agile code review leadership

Responsibilities:
- Architect scalable backend services and responsive frontend components
- Mentor junior engineers and drive system reliability improvements""",
    ),
)

SAMPLE_PROFILE_MAP: dict[str, SampleProfile] = {p.profile_id: p for p in SAMPLE_PROFILES}
