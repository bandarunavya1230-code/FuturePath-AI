"""Clearly labelled sample data loader for FuturePath AI.

IMPORTANT:
All seeded opportunities, tasks, goals, and notices are DEMONSTRATION
SAMPLE DATA (`is_sample = 1`). No real external opportunities, stipends,
or official deadlines are claimed or invented here.
"""

import json
from werkzeug.security import generate_password_hash
from backend.db import get_db

SAMPLE_SKILLS = [
    ("HTML & CSS", "Frontend", "Semantic markup, responsive layouts, CSS Grid & Flexbox"),
    ("JavaScript", "Frontend", "ES6+, async programming, DOM & REST API integration"),
    ("React / Next.js", "Frontend", "Component architecture, hooks, state & routing"),
    ("Node.js & APIs", "Backend", "Express REST APIs, middleware & auth flows"),
    ("SQL & Databases", "Data", "Relational modeling, joins, CTEs & indexing"),
    ("Git & CI/CD", "DevOps", "Version control, branching & automated pipelines"),
    ("Testing & Security", "Engineering", "Unit/integration tests, OWASP basics & validation"),
    ("Python", "Programming", "Scripting, automation, backend & data analysis"),
    ("Excel & Modeling", "Analytics", "Pivot tables, formulas & KPI dashboards"),
    ("Data Visualization", "Analytics", "Charts, Power BI, Tableau & dashboard design"),
    ("Statistics", "Data Science", "Probability, hypothesis testing & regression"),
    ("Data Cleaning", "Data Science", "Handling missing data, pandas & ETL pipelines"),
    ("Storytelling", "Communication", "Executive memos, case studies & clear presentations"),
    ("Machine Learning", "AI / ML", "Supervised/unsupervised models & cross-validation"),
    ("Deep Learning", "AI / ML", "Neural networks, PyTorch & transformer fine-tuning"),
    ("MLOps & APIs", "AI / ML", "Model serving with FastAPI, logging & monitoring"),
    ("Feature Engineering", "Data Science", "Encoding, scaling, feature selection & leakage prevention"),
    ("A/B Testing", "Data Science", "Experiment design, p-values, lift & power analysis"),
    ("Data Structures & DSA", "Engineering", "Arrays, trees, graphs, dynamic programming & complexity"),
    ("System Design", "Engineering", "Scalability, caching, API architecture & databases"),
    ("Java / C++", "Programming", "Object-oriented programming, concurrency & performance"),
    ("Cloud Basics", "DevOps", "Containers, deployment, monitoring & managed services"),
    ("User Research", "Design", "Interviews, usability testing & synthesis"),
    ("Wireframing", "Design", "Low-fidelity flows & information architecture"),
    ("Figma & Prototyping", "Design", "Auto-layout, interactive prototypes & handoff"),
    ("Design Systems", "Design", "Reusable tokens, typography & component libraries"),
    ("Accessibility", "Design", "WCAG contrast, keyboard support & ARIA patterns"),
]

SAMPLE_CAREER_GOALS = [
    {
        "slug": "ml",
        "title": "AI/ML Engineer",
        "subtitle": "Design, evaluate, and deploy reliable machine learning and deep learning systems.",
        "recommendation": "Wrap one trained model behind a fast REST API with evaluation metrics, latency checks, and reproducible training notes.",
        "core_skills": [
            "Python",
            "Statistics",
            "Data Cleaning",
            "SQL & Databases",
            "Machine Learning",
            "Deep Learning",
            "MLOps & APIs",
        ],
        "portfolio_score": 59,
    },
    {
        "slug": "datascientist",
        "title": "Data Scientist",
        "subtitle": "Combine statistical inference, experimentation, and machine learning to solve complex questions.",
        "recommendation": "Publish one end-to-end case study covering exploratory analysis, feature engineering, A/B testing assumptions, and clear business storytelling.",
        "core_skills": [
            "Python",
            "SQL & Databases",
            "Statistics",
            "Data Cleaning",
            "Feature Engineering",
            "Machine Learning",
            "A/B Testing",
            "Data Visualization",
        ],
        "portfolio_score": 64,
    },
    {
        "slug": "fullstack",
        "title": "Full Stack Developer",
        "subtitle": "Build scalable web products from responsive interfaces to REST APIs and databases.",
        "recommendation": "Ship one deployed full-stack app with authentication, automated unit tests, and clean API documentation.",
        "core_skills": [
            "HTML & CSS",
            "JavaScript",
            "React / Next.js",
            "Node.js & APIs",
            "SQL & Databases",
            "Git & CI/CD",
            "Testing & Security",
        ],
        "portfolio_score": 68,
    },
    {
        "slug": "software",
        "title": "Software Engineer",
        "subtitle": "Engineer reliable, maintainable backend services and high-performance software systems.",
        "recommendation": "Pair consistent DSA problem-solving with one clean backend service demonstrating unit testing, Git workflows, and basic system design.",
        "core_skills": [
            "Java / C++",
            "Python",
            "Data Structures & DSA",
            "SQL & Databases",
            "Git & CI/CD",
            "System Design",
            "Testing & Security",
            "Cloud Basics",
        ],
        "portfolio_score": 66,
    },
    {
        "slug": "data",
        "title": "Data Analyst",
        "subtitle": "Transform raw institutional and business datasets into clear dashboards and insights.",
        "recommendation": "Build an interactive KPI dashboard paired with a concise insight memo answering a measurable decision question.",
        "core_skills": [
            "SQL & Databases",
            "Excel & Modeling",
            "Data Cleaning",
            "Python",
            "Statistics",
            "Data Visualization",
            "Storytelling",
        ],
        "portfolio_score": 62,
    },
    {
        "slug": "product",
        "title": "Product Designer",
        "subtitle": "Craft intuitive, research-backed digital experiences across devices.",
        "recommendation": "Strengthen case studies with real usability test metrics and accessible component tokens in Figma.",
        "core_skills": [
            "User Research",
            "Wireframing",
            "Figma & Prototyping",
            "Design Systems",
            "Accessibility",
            "HTML & CSS",
            "Storytelling",
        ],
        "portfolio_score": 71,
    },
]

# Clearly labelled demonstration records — NO real opportunities or deadlines invented.
SAMPLE_OPPORTUNITIES = [
    {
        "code": "opp-1",
        "title": "[SAMPLE DATA] Full-Stack Web Engineering Internship",
        "organization": "Demo Tech Partner (Sample)",
        "category": "Internship",
        "location": "Hybrid · Sample Location",
        "deadline": "2027-12-31",
        "deadline_label": "Sample Schedule (Demo)",
        "stipend_or_reward": "Sample Stipend — Demo Only",
        "eligibility": "Branches: Computer Science, Information Technology, Data Science · Years: 3rd Year, Final Year · Min CGPA 7.0",
        "summary": "Demonstration internship profile for building responsive React dashboards, Node.js REST APIs, SQL schemas, and automated testing workflows.",
        "skills": [
            ("JavaScript", "Intermediate", 1),
            ("React / Next.js", "Intermediate", 1),
            ("Node.js & APIs", "Intermediate", 1),
            ("SQL & Databases", "Beginner", 1),
            ("Git & CI/CD", "Beginner", 0),
        ],
    },
    {
        "code": "opp-2",
        "title": "[SAMPLE DATA] STEM Merit Academic Scholarship",
        "organization": "Demo Academic Foundation (Sample)",
        "category": "Scholarship",
        "location": "All Campuses · Sample",
        "deadline": "2027-12-31",
        "deadline_label": "Sample Schedule (Demo)",
        "stipend_or_reward": "Sample Grant — Demo Only",
        "eligibility": "Branches: All Branches · Years: 2nd Year, 3rd Year, Final Year · Min CGPA 7.5",
        "summary": "Demonstration merit scholarship record for undergraduate STEM and design students maintaining strong academic performance and quantitative skills.",
        "skills": [
            ("Statistics", "Beginner", 1),
            ("Python", "Beginner", 0),
            ("Storytelling", "Beginner", 0),
        ],
    },
    {
        "code": "opp-3",
        "title": "[SAMPLE DATA] Smart Campus AI Innovation Hackathon",
        "organization": "Demo Student Innovation Hub (Sample)",
        "category": "Hackathon",
        "location": "Campus + Online · Sample",
        "deadline": "2027-12-31",
        "deadline_label": "Sample Schedule (Demo)",
        "stipend_or_reward": "Sample Recognition — Demo Only",
        "eligibility": "Branches: All Branches · Years: 1st Year, 2nd Year, 3rd Year, Final Year, Postgraduate · Min CGPA 0.0",
        "summary": "Demonstration 48-hour team hackathon focused on campus automation, machine learning prototypes, accessibility, and interactive web apps.",
        "skills": [
            ("Python", "Beginner", 1),
            ("Machine Learning", "Beginner", 0),
            ("React / Next.js", "Beginner", 0),
            ("Git & CI/CD", "Beginner", 0),
        ],
    },
    {
        "code": "opp-4",
        "title": "[SAMPLE DATA] Applied Data Science & Analytics Internship",
        "organization": "Demo Analytics Lab (Sample)",
        "category": "Internship",
        "location": "Remote · Sample Location",
        "deadline": "2027-12-31",
        "deadline_label": "Sample Schedule (Demo)",
        "stipend_or_reward": "Sample Stipend — Demo Only",
        "eligibility": "Branches: Data Science, Computer Science, Information Technology, Business & Analytics · Years: 2nd Year, 3rd Year, Final Year, Postgraduate · Min CGPA 7.2",
        "summary": "Demonstration internship analyzing structured datasets with SQL, Python, pandas data cleaning, statistical testing, and interactive visualizations.",
        "skills": [
            ("SQL & Databases", "Intermediate", 1),
            ("Python", "Intermediate", 1),
            ("Data Cleaning", "Intermediate", 1),
            ("Statistics", "Intermediate", 1),
            ("Data Visualization", "Beginner", 0),
        ],
    },
    {
        "code": "opp-5",
        "title": "[SAMPLE DATA] Machine Learning & MLOps Hands-on Workshop",
        "organization": "Demo Campus AI Club (Sample)",
        "category": "Workshop",
        "location": "Innovation Lab · Sample",
        "deadline": "2027-12-31",
        "deadline_label": "Sample Schedule (Demo)",
        "stipend_or_reward": "Sample Certificate — Demo Only",
        "eligibility": "Branches: All Branches · Years: 1st Year, 2nd Year, 3rd Year, Final Year, Postgraduate · Min CGPA 0.0",
        "summary": "Demonstration practical workshop covering feature engineering, model evaluation, deep learning basics, and deploying inference APIs.",
        "skills": [
            ("Python", "Beginner", 1),
            ("Machine Learning", "Beginner", 1),
            ("Feature Engineering", "Beginner", 0),
            ("MLOps & APIs", "Beginner", 0),
        ],
    },
    {
        "code": "opp-6",
        "title": "[SAMPLE DATA] Backend Systems & DSA Bootcamp Workshop",
        "organization": "Demo Engineering Society (Sample)",
        "category": "Workshop",
        "location": "Seminar Hall · Sample",
        "deadline": "2027-12-31",
        "deadline_label": "Sample Schedule (Demo)",
        "stipend_or_reward": "Sample Certificate — Demo Only",
        "eligibility": "Branches: Computer Science, Information Technology, Electronics & ECE · Years: 1st Year, 2nd Year, 3rd Year, Final Year · Min CGPA 0.0",
        "summary": "Demonstration coding workshop teaching data structures, object-oriented Java/C++, REST API security, Git CI/CD, and system design patterns.",
        "skills": [
            ("Data Structures & DSA", "Beginner", 1),
            ("Java / C++", "Beginner", 0),
            ("System Design", "Beginner", 0),
            ("Testing & Security", "Beginner", 0),
        ],
    },
    {
        "code": "opp-7",
        "title": "[SAMPLE DATA] Software Engineering Core Internship",
        "organization": "Demo Cloud Systems (Sample)",
        "category": "Internship",
        "location": "Hybrid · Sample Location",
        "deadline": "2027-12-31",
        "deadline_label": "Sample Schedule (Demo)",
        "stipend_or_reward": "Sample Stipend — Demo Only",
        "eligibility": "Branches: Computer Science, Information Technology, Electronics & ECE · Years: 3rd Year, Final Year, Postgraduate · Min CGPA 7.5",
        "summary": "Demonstration software engineering internship focused on algorithms, scalable backend services, SQL databases, cloud deployment, and automated testing.",
        "skills": [
            ("Data Structures & DSA", "Intermediate", 1),
            ("Java / C++", "Intermediate", 0),
            ("Python", "Intermediate", 1),
            ("System Design", "Beginner", 1),
            ("Cloud Basics", "Beginner", 0),
        ],
    },
    {
        "code": "opp-8",
        "title": "[SAMPLE DATA] Women & Emerging Leaders Tech Scholarship",
        "organization": "Demo Scholars Network (Sample)",
        "category": "Scholarship",
        "location": "Virtual · Sample",
        "deadline": "2027-12-31",
        "deadline_label": "Sample Schedule (Demo)",
        "stipend_or_reward": "Sample Grant + Mentorship — Demo",
        "eligibility": "Branches: All Branches · Years: 2nd Year, 3rd Year, Final Year, Postgraduate · Min CGPA 7.0",
        "summary": "Demonstration scholarship program highlighting leadership, technical project impact, storytelling, and collaborative open-source work.",
        "skills": [
            ("Git & CI/CD", "Beginner", 0),
            ("Storytelling", "Intermediate", 1),
            ("Python", "Beginner", 0),
        ],
    },
    {
        "code": "opp-9",
        "title": "[SAMPLE DATA] Data Storytelling & BI Dashboard Hackathon",
        "organization": "Demo Analytics Guild (Sample)",
        "category": "Hackathon",
        "location": "Online · Sample",
        "deadline": "2027-12-31",
        "deadline_label": "Sample Schedule (Demo)",
        "stipend_or_reward": "Sample Recognition — Demo Only",
        "eligibility": "Branches: All Branches · Years: 1st Year, 2nd Year, 3rd Year, Final Year, Postgraduate · Min CGPA 0.0",
        "summary": "Demonstration analytics hackathon challenging student teams to turn sample open datasets into compelling SQL insights, A/B tests, and BI dashboards.",
        "skills": [
            ("SQL & Databases", "Beginner", 1),
            ("Excel & Modeling", "Beginner", 0),
            ("Data Visualization", "Beginner", 1),
            ("A/B Testing", "Beginner", 0),
            ("Storytelling", "Beginner", 0),
        ],
    },
]

SAMPLE_LEARNING_TASKS = [
    # Full Stack Developer
    ("fs-1", "fullstack", "Phase 1 · Foundations", "Weeks 1–2", "Build a semantic, accessible responsive layout using CSS Grid & Flexbox", "HTML & CSS", "4h", 1),
    ("fs-2", "fullstack", "Phase 1 · Foundations", "Weeks 1–2", "Master async JavaScript, closures, fetch API, and error handling patterns", "JavaScript", "6h", 2),
    ("fs-3", "fullstack", "Phase 2 · Frontend & State", "Weeks 3–4", "Create a modular React dashboard with reusable hooks and routing", "React / Next.js", "8h", 3),
    ("fs-4", "fullstack", "Phase 2 · Frontend & State", "Weeks 3–4", "Integrate live API filters, pagination, and optimistic UI states", "React / Next.js", "5h", 4),
    ("fs-5", "fullstack", "Phase 3 · Backend & Data", "Weeks 5–6", "Design normalized SQL schemas and build a REST API with Node.js & Express", "Node.js & APIs", "9h", 5),
    ("fs-6", "fullstack", "Phase 3 · Backend & Data", "Weeks 5–6", "Implement authentication, input validation, and security checks", "Testing & Security", "6h", 6),
    ("fs-7", "fullstack", "Phase 4 · Launch & Readiness", "Weeks 7–8", "Add automated integration tests and deploy with a GitHub Actions CI pipeline", "Git & CI/CD", "5h", 7),
    ("fs-8", "fullstack", "Phase 4 · Launch & Readiness", "Weeks 7–8", "Model normalized relational tables and optimize key SQL queries", "SQL & Databases", "4h", 8),

    # AI/ML Engineer
    ("ml-1", "ml", "Phase 1 · Foundations", "Weeks 1–2", "Refresh linear algebra, probability distributions, and hypothesis testing", "Statistics", "6h", 1),
    ("ml-2", "ml", "Phase 1 · Foundations", "Weeks 1–2", "Write clean Python pipelines with NumPy, pandas, and modular functions", "Python", "5h", 2),
    ("ml-3", "ml", "Phase 2 · Data Prep", "Weeks 3–4", "Build a leak-free data cleaning & preprocessing pipeline in scikit-learn", "Data Cleaning", "6h", 3),
    ("ml-4", "ml", "Phase 2 · Data Prep", "Weeks 3–4", "Practice SQL aggregations and joins to extract ML training datasets", "SQL & Databases", "5h", 4),
    ("ml-5", "ml", "Phase 3 · Core Modeling", "Weeks 5–6", "Train and cross-validate tree ensembles with precision/recall metrics", "Machine Learning", "8h", 5),
    ("ml-6", "ml", "Phase 3 · Core Modeling", "Weeks 5–6", "Fine-tune a compact neural network or transformer model in PyTorch", "Deep Learning", "10h", 6),
    ("ml-7", "ml", "Phase 4 · Deployment", "Weeks 7–8", "Serve model predictions behind a validated Flask/FastAPI endpoint", "MLOps & APIs", "7h", 7),

    # Data Scientist
    ("ds-1", "datascientist", "Phase 1 · Foundations", "Weeks 1–2", "Master Python data wrangling with pandas, vectorization, and notebooks", "Python", "6h", 1),
    ("ds-2", "datascientist", "Phase 1 · Foundations", "Weeks 1–2", "Practice SQL window functions, CTEs, and cohort queries on sample tables", "SQL & Databases", "6h", 2),
    ("ds-3", "datascientist", "Phase 2 · Statistics & Prep", "Weeks 3–4", "Apply confidence intervals, p-values, and regression diagnostics", "Statistics", "7h", 3),
    ("ds-4", "datascientist", "Phase 2 · Statistics & Prep", "Weeks 3–4", "Handle missing values, outliers, and skewed distributions cleanly", "Data Cleaning", "5h", 4),
    ("ds-5", "datascientist", "Phase 3 · Feature & Modeling", "Weeks 5–6", "Design reusable feature encoding, scaling, and TF-IDF pipelines", "Feature Engineering", "6h", 5),
    ("ds-6", "datascientist", "Phase 3 · Feature & Modeling", "Weeks 5–6", "Build and interpret supervised classification & regression models", "Machine Learning", "8h", 6),
    ("ds-7", "datascientist", "Phase 4 · Experimentation & Impact", "Weeks 7–8", "Design an A/B experiment calculating sample size, power, and lift", "A/B Testing", "5h", 7),
    ("ds-8", "datascientist", "Phase 4 · Experimentation & Impact", "Weeks 7–8", "Create an executive visual report communicating model insights", "Data Visualization", "4h", 8),

    # Software Engineer
    ("se-1", "software", "Phase 1 · Core Programming", "Weeks 1–2", "Master OOP, memory basics, and clean code structure in Java or C++", "Java / C++", "7h", 1),
    ("se-2", "software", "Phase 1 · Core Programming", "Weeks 1–2", "Build CLI utilities and automated scripts using modular Python", "Python", "5h", 2),
    ("se-3", "software", "Phase 2 · Algorithms & Data", "Weeks 3–4", "Solve 30 graded problems covering trees, graphs, heaps, and DP", "Data Structures & DSA", "10h", 3),
    ("se-4", "software", "Phase 2 · Algorithms & Data", "Weeks 3–4", "Design relational schemas with transactions, indexes, and constraints", "SQL & Databases", "6h", 4),
    ("se-5", "software", "Phase 3 · Engineering Craft", "Weeks 5–6", "Practice branching, code reviews, and automated CI test pipelines", "Git & CI/CD", "4h", 5),
    ("se-6", "software", "Phase 3 · Engineering Craft", "Weeks 5–6", "Add unit tests, input sanitization, and auth hardening to a REST API", "Testing & Security", "6h", 6),
    ("se-7", "software", "Phase 4 · Scale & Architecture", "Weeks 7–8", "Diagram load balancing, caching, queues, and API rate limits", "System Design", "7h", 7),
    ("se-8", "software", "Phase 4 · Scale & Architecture", "Weeks 7–8", "Containerize and deploy a sample service with health monitoring", "Cloud Basics", "5h", 8),

    # Data Analyst
    ("da-1", "data", "Phase 1 · Query & Spreadsheet Mastery", "Weeks 1–2", "Practice SQL joins, CTEs, and window functions on sample datasets", "SQL & Databases", "6h", 1),
    ("da-2", "data", "Phase 1 · Query & Spreadsheet Mastery", "Weeks 1–2", "Build a KPI tracker in Excel using pivot tables and dynamic lookups", "Excel & Modeling", "4h", 2),
    ("da-3", "data", "Phase 2 · Python Analysis", "Weeks 3–4", "Clean and transform multi-table CSVs using pandas and NumPy", "Data Cleaning", "7h", 3),
    ("da-4", "data", "Phase 2 · Python Analysis", "Weeks 3–4", "Apply descriptive stats, correlation, and hypothesis testing", "Statistics", "6h", 4),
    ("da-5", "data", "Phase 3 · Visual Storytelling", "Weeks 5–6", "Design a clean BI dashboard with drill-down filters and KPIs", "Data Visualization", "8h", 5),
    ("da-6", "data", "Phase 3 · Visual Storytelling", "Weeks 5–6", "Write a 1-page insight memo summarizing actionable recommendations", "Storytelling", "3h", 6),
    ("da-7", "data", "Phase 3 · Python Automation", "Weeks 5–6", "Automate weekly CSV reporting scripts using Python", "Python", "4h", 7),

    # Product Designer
    ("pd-1", "product", "Phase 1 · Discovery & Research", "Weeks 1–2", "Conduct 5 structured student interviews and synthesize an affinity map", "User Research", "5h", 1),
    ("pd-2", "product", "Phase 1 · Discovery & Research", "Weeks 1–2", "Sketch low-fidelity user flows solving one measurable friction point", "Wireframing", "4h", 2),
    ("pd-3", "product", "Phase 2 · Systems & Craft", "Weeks 3–5", "Create a reusable Figma token system (type scale, color roles, auto-layout)", "Design Systems", "8h", 3),
    ("pd-4", "product", "Phase 2 · Systems & Craft", "Weeks 3–5", "Audit prototypes for WCAG AA contrast, keyboard navigation, and focus states", "Accessibility", "4h", 4),
    ("pd-5", "product", "Phase 3 · Case Study Launch", "Weeks 6–7", "Prototype interactive micro-states and test with 3 peer users", "Figma & Prototyping", "6h", 5),
    ("pd-6", "product", "Phase 3 · Case Study Launch", "Weeks 6–7", "Publish a concise portfolio case study highlighting problem → impact", "Storytelling", "5h", 6),
]

SAMPLE_NOTICES = [
    {
        "title": "[SAMPLE DATA] Pre-Placement Briefing Circular",
        "raw_text": (
            "SAMPLE CIRCULAR — FOR DEMONSTRATION ONLY\n"
            "Issued by: Training & Placement Cell (Sample)\n"
            "Subject: Pre-Placement Briefing Circular\n"
            "Eligible final-year and pre-final-year B.Tech (CSE, ECE, IT) students "
            "with CGPA >= 7.5 are invited to review the sample checklist.\n"
            "Note: This is demonstration sample text, not a real deadline."
        ),
        "category": "Placement Drive",
        "priority": "Actionable",
        "deadline": "Sample Schedule (Demo Only)",
        "department": "Training & Placement Cell (Sample)",
        "eligibility": "B.Tech (CSE, ECE, IT) · Min CGPA 7.5",
        "action_items": [
            "Prepare an updated 1-page resume (PDF format).",
            "Verify semester grade sheets and project links.",
            "Review skill gaps inside FuturePath AI before applying.",
        ],
    },
    {
        "title": "[SAMPLE DATA] Academic Merit Scholarship Circular",
        "raw_text": (
            "SAMPLE CIRCULAR — FOR DEMONSTRATION ONLY\n"
            "Office of the Dean — Student Affairs (Sample)\n"
            "Subject: Academic Merit Scholarship Circular\n"
            "Students in Undergraduate Years 2 to 4 with CGPA >= 7.5 are eligible for review."
        ),
        "category": "Scholarship",
        "priority": "Standard",
        "deadline": "Sample Schedule (Demo Only)",
        "department": "Office of the Dean (Sample)",
        "eligibility": "UG Years 2–4 · Min CGPA 7.5",
        "action_items": [
            "Attach latest semester marksheet copy.",
            "Prepare income verification document if applicable.",
        ],
    },
]


def seed_sample_data() -> None:
    """Idempotently insert clearly labelled SAMPLE DATA across all 9 tables."""
    db = get_db()

    # 1. Skills
    for name, category, description in SAMPLE_SKILLS:
        db.execute(
            """
            INSERT OR IGNORE INTO Skills (name, category, description, is_sample)
            VALUES (?, ?, ?, 1)
            """,
            (name, category, description),
        )

    # 2. Career Goals (upsert core skills & titles so Phase 3 upgrades existing DB cleanly)
    for goal in SAMPLE_CAREER_GOALS:
        db.execute(
            """
            INSERT INTO Career_Goals
                (slug, title, subtitle, recommendation, core_skills_json, portfolio_score, is_sample)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            ON CONFLICT(slug) DO UPDATE SET
                title = excluded.title,
                subtitle = excluded.subtitle,
                recommendation = excluded.recommendation,
                core_skills_json = excluded.core_skills_json,
                portfolio_score = excluded.portfolio_score
            """,
            (
                goal["slug"],
                goal["title"],
                goal["subtitle"],
                goal["recommendation"],
                json.dumps(goal["core_skills"]),
                goal["portfolio_score"],
            ),
        )

    skill_id_map = {
        row["name"]: row["id"]
        for row in db.execute("SELECT id, name FROM Skills").fetchall()
    }
    goal_id_map = {
        row["slug"]: row["id"]
        for row in db.execute("SELECT id, slug FROM Career_Goals").fetchall()
    }

    # 3. Opportunities + 4. Opportunity_Requirements (clearly labelled SAMPLE DATA)
    for opp in SAMPLE_OPPORTUNITIES:
        db.execute(
            """
            INSERT INTO Opportunities
                (code, title, organization, category, location, deadline,
                 deadline_label, stipend_or_reward, eligibility, summary, is_sample)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            ON CONFLICT(code) DO UPDATE SET
                title = excluded.title,
                organization = excluded.organization,
                category = excluded.category,
                location = excluded.location,
                deadline = excluded.deadline,
                deadline_label = excluded.deadline_label,
                stipend_or_reward = excluded.stipend_or_reward,
                eligibility = excluded.eligibility,
                summary = excluded.summary
            """,
            (
                opp["code"],
                opp["title"],
                opp["organization"],
                opp["category"],
                opp["location"],
                opp["deadline"],
                opp["deadline_label"],
                opp["stipend_or_reward"],
                opp["eligibility"],
                opp["summary"],
            ),
        )
        opp_row = db.execute(
            "SELECT id FROM Opportunities WHERE code = ?", (opp["code"],)
        ).fetchone()
        if opp_row:
            for skill_name, level, is_mandatory in opp["skills"]:
                sid = skill_id_map.get(skill_name)
                if sid:
                    db.execute(
                        """
                        INSERT INTO Opportunity_Requirements
                            (opportunity_id, skill_id, required_level, is_mandatory)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(opportunity_id, skill_id) DO UPDATE SET
                            required_level = excluded.required_level,
                            is_mandatory = excluded.is_mandatory
                        """,
                        (opp_row["id"], sid, level, is_mandatory),
                    )

    # 5. Learning_Tasks
    for code, goal_slug, phase, duration, title, skill_name, hours, order in SAMPLE_LEARNING_TASKS:
        gid = goal_id_map.get(goal_slug)
        if gid:
            db.execute(
                """
                INSERT INTO Learning_Tasks
                    (task_code, career_goal_id, phase, duration_label, title,
                     skill_name, estimated_hours, sort_order, is_sample)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
                ON CONFLICT(task_code) DO UPDATE SET
                    career_goal_id = excluded.career_goal_id,
                    phase = excluded.phase,
                    duration_label = excluded.duration_label,
                    title = excluded.title,
                    skill_name = excluded.skill_name,
                    estimated_hours = excluded.estimated_hours,
                    sort_order = excluded.sort_order
                """,
                (code, gid, phase, duration, title, skill_name, hours, order),
            )

    # 6. Sample Demo Student User + Profile + Progress
    demo_email = "ananya.verma@campus.edu"
    existing_demo = db.execute(
        "SELECT id FROM Users WHERE email = ?", (demo_email,)
    ).fetchone()
    if not existing_demo:
        cursor = db.execute(
            """
            INSERT INTO Users (name, email, password_hash, role, is_sample)
            VALUES (?, ?, ?, 'student', 1)
            """,
            (
                "Ananya Verma",
                demo_email,
                generate_password_hash("FuturePath@2026"),
            ),
        )
        demo_user_id = cursor.lastrowid
        demo_skills = [
            "HTML & CSS",
            "JavaScript",
            "React / Next.js",
            "SQL & Databases",
            "Git & CI/CD",
        ]
        demo_proficiency = {
            "HTML & CSS": "Advanced",
            "JavaScript": "Intermediate",
            "React / Next.js": "Intermediate",
            "SQL & Databases": "Intermediate",
            "Git & CI/CD": "Beginner",
        }
        db.execute(
            """
            INSERT OR IGNORE INTO Student_Profiles (
                user_id, full_name, branch, academic_year, cgpa,
                technical_skills, skill_proficiency, career_interests,
                career_goal_id, career_goals_text, preferred_language,
                learning_preferences, bio, is_sample
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                demo_user_id,
                "Ananya Verma",
                "Computer Science",
                "3rd Year",
                8.4,
                json.dumps(demo_skills),
                json.dumps(demo_proficiency),
                json.dumps(["Web Engineering", "Cloud Systems", "Open Source"]),
                goal_id_map.get("fullstack"),
                "Build strong full-stack skills and qualify for software engineering internships.",
                "English",
                json.dumps(["Hands-on Projects", "Interactive Labs", "Visual Roadmaps"]),
                "Sample student profile seeded for demonstrating FuturePath AI login, recommendations, and profile management.",
            ),
        )

        for task_code in ("fs-1", "fs-2"):
            t_row = db.execute(
                "SELECT id FROM Learning_Tasks WHERE task_code = ?", (task_code,)
            ).fetchone()
            if t_row:
                db.execute(
                    """
                    INSERT OR IGNORE INTO Student_Progress (user_id, task_id, is_completed, notes)
                    VALUES (?, ?, 1, 'Completed in sample demo profile')
                    """,
                    (demo_user_id, t_row["id"]),
                )
    else:
        demo_user_id = existing_demo["id"]

    # 7. Sample Uploaded_Notices
    existing_sample_notices = db.execute(
        "SELECT COUNT(*) AS cnt FROM Uploaded_Notices WHERE is_sample = 1"
    ).fetchone()["cnt"]
    if existing_sample_notices == 0:
        for notice in SAMPLE_NOTICES:
            db.execute(
                """
                INSERT INTO Uploaded_Notices
                    (user_id, title, raw_text, category, priority, deadline,
                     department, eligibility, action_items_json, is_sample)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    demo_user_id,
                    notice["title"],
                    notice["raw_text"],
                    notice["category"],
                    notice["priority"],
                    notice["deadline"],
                    notice["department"],
                    notice["eligibility"],
                    json.dumps(notice["action_items"]),
                ),
            )

    db.commit()
