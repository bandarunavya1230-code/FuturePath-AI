# FuturePath AI

> **"Find Your Direction. Build Your Future. Discover Opportunities. Take the Next Step."**

An end-to-end academic career intelligence platform combining a modern responsive landing page, a full **Student Dashboard** with **Chart.js**, a modular **Python Flask + SQLite** backend, a **TF-IDF + Cosine Similarity** recommendation engine, **PyMuPDF** PDF Notice Intelligence with source page citations, and a strictly grounded **English & Telugu FuturePath AI Assistant**.

---

## Core Architecture & Features

### 1. Landing Page ([index.html](index.html))
- Navy blue (`#0B1F3A`), white, and teal (`#0D9488` / `#2DD4BF`) academic-tech design.
- Original FuturePath AI vector logo ([futurepath-logo.svg](assets/images/futurepath-logo.svg) & [futurepath-icon.svg](assets/images/futurepath-icon.svg)).
- Interactive Hero Workspace Console, 5-pillar Features & live Feature Lab, How It Works spotlight, About Problem/Solution section, CTA digest signup, and responsive footer.
- Connected Login & 3-step Registration / Profile Editor modals synced with Flask + SQLite.

### 2. Student Dashboard ([dashboard.html](dashboard.html))
- Consistent sidebar navigation across **Overview**, **Skill Gap Analysis**, **Opportunities**, **Learning Roadmap**, **Notice Intelligence**, **FuturePath AI Assistant**, and **Profile Settings**.
- Live **English / Telugu (`EN | తెలుగు`)** language toggle.
- **Chart.js** visualizations: Skill Proficiency Bar Chart, Roadmap Completion Doughnut Chart, and Opportunity Match Scores Chart.
- Personalized welcome message, profile summary, upcoming verified deadlines, interactive roadmap checklist, and live SQLite Recent Activities timeline.
- Loading indicators and clear error banners across all async operations.

### 3. Student-to-Opportunity Intelligence Engine ([backend/intelligence.py](backend/intelligence.py))
- **AI Skill Gap Analyzer:** Compares declared skills (+ proficiency weights + completed roadmap tasks from `Student_Progress`) against target career goals (`AI/ML Engineer`, `Data Scientist`, `Full Stack Developer`, `Software Engineer`, `Data Analyst`, plus `Product Designer`). Computes skill development %, missing skills, and a prerequisite-ordered learning sequence.
- **Smart Opportunity Matcher:** Evaluates **Internships, Scholarships, Workshops, and Hackathons** (all clearly labelled **`SAMPLE DATA`** — no real opportunities or deadlines invented). Returns hybrid matching score, TF-IDF cosine similarity breakdown, eligibility status, missing requirements, and recommendation reasons.
- **Progress-Based Recalculation:** Marking a roadmap task complete in SQLite immediately recalculates skill gaps, effective proficiency, and opportunity rankings.

### 4. How TF-IDF & Cosine Similarity Are Used
1. **Weighted Text Profiles:** Student profile documents combine branch, year, career goal, interests, goals text, and technical skills (weighted by proficiency & boosted by completed roadmap tasks). Opportunity documents combine title, category, summary, eligibility, and required skills (`mandatory ×2`).
2. **TF-IDF Vectorization (`ngram_range=(1, 2)`, `sublinear_tf=True`, smooth IDF):** Highlights distinctive multi-word skills like `"machine learning"`, `"node js"`, and `"sql databases"` while dampening common stopwords.
3. **Cosine Similarity:** Measures directional alignment between normalized vectors (`0–100%`), blended with required-skill coverage (`50%`) + TF-IDF similarity (`35%`) + eligibility fit (`15%`).
   - Primary backend: **`scikit-learn`** (`TfidfVectorizer` + `cosine_similarity`).
   - Fallback backend: Mathematically identical pure-Python TF-IDF + Cosine Similarity (automatically used if OS Application Control blocks `scikit-learn` compiled `.pyd` binaries, reported transparently via `engine_backend`).

### 5. PyMuPDF Notice Intelligence ([backend/notice_engine.py](backend/notice_engine.py))
- Accepts real `.pdf` uploads (`POST /api/notices/upload`, max 5 MB / 30 pages) and validates file header/encryption/readability.
- Extracts text page-by-page using **`pymupdf`** and identifies **Deadlines**, **Eligibility**, **Required Documents**, and **Instructions** — each tagged with its exact **`Page N` source citation**.
- Grounded Q&A (`POST /api/notices/<id>/ask`) in **English & Telugu**. Refuses unsupported questions clearly instead of hallucinating.

### 6. Grounded Multilingual FuturePath AI Assistant ([backend/assistant_engine.py](backend/assistant_engine.py))
- Answers in **English & Telugu** strictly from SQLite records: `Student_Profiles`, `intelligence.py`, `Learning_Tasks` / `Student_Progress`, `Opportunities`, and verified `Uploaded_Notices` (with source badges and page citations).
- Clearly states when requested information is unavailable rather than producing generic hardcoded advice.

---

## Database Setup & Sample Data

SQLite initializes automatically on first startup at `instance/futurepath.db` with foreign keys enabled (`PRAGMA foreign_keys = ON`):
- Core tables: `Users`, `Student_Profiles`, `Skills`, `Career_Goals`, `Opportunities`, `Opportunity_Requirements`, `Learning_Tasks`, `Student_Progress`, `Uploaded_Notices`
- Activity feed table: `Activity_Logs`

**Seeded Sample Demo Account (`is_sample = 1`):**
- **Email:** `ananya.verma@campus.edu`
- **Password:** `FuturePath@2026`

*(All seeded opportunities, rewards, and schedules are clearly labelled `SAMPLE DATA`.)*

---

## Installation & Execution

```bash
pip install -r requirements.txt
python app.py
```

- **Landing Page:** `http://127.0.0.1:5000`
- **Student Dashboard:** `http://127.0.0.1:5000/dashboard`

Optional manual DB init:
```bash
flask --app app.py init-db
```

---

## Automated Testing

Run all Phase 2, Phase 3, and Phase 4 integration test suites:
```bash
python -m unittest tests/test_api.py tests/test_intelligence.py tests/test_phase4.py -v
```

### Current Known Limitations / Pending Items
- **Windows Application Control & `scikit-learn` DLLs:** On Windows environments where Smart App Control / WDAC blocks `scikit-learn`'s compiled `.pyd` files (`_vector_sentinel` / `_datasets_pair`), the backend automatically switches to the mathematically identical pure-Python TF-IDF + Cosine Similarity fallback. Using Linux/macOS or an unblocked Python 3.12/3.13 environment runs `scikit-learn` directly.
- **Scanned Image PDFs:** PyMuPDF extracts embedded PDF text; scanned image-only PDFs without an OCR text layer return a clear validation message explaining OCR is required (future enhancement: Tesseract OCR).
- **Chart.js CDN:** Requires internet access to fetch Chart.js from jsDelivr; gracefully displays an offline notice if unavailable.
- **Production Deployment:** Intended for local/hackathon demonstration; deploy behind a production WSGI server (e.g., Gunicorn/Waitress) with `FUTUREPATH_SECURE_COOKIES=1` and HTTPS.
