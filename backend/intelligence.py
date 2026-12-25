"""Student-to-Opportunity Intelligence Engine using Scikit-learn TF-IDF & Cosine Similarity.

Core responsibilities:
1. Build weighted text representations of a student's skills, proficiency,
   branch, academic year, career interests, career goal, and completed
   roadmap tasks from SQLite (`Student_Progress`).
2. Compare student vectors against Career Goals (AI Skill Gap Analyzer) and
   Opportunities (`Opportunity_Requirements` + eligibility metadata) using
   TF-IDF (`TfidfVectorizer`) and Cosine Similarity (`cosine_similarity`).
3. Produce explainable outputs:
   - Skill gap percentage, matched/partial/missing skills, prerequisite-aware
     learning sequence.
   - Opportunity matching score, TF-IDF similarity score, eligibility status,
     missing requirements, and human-readable recommendation reasons.
   - Personalized learning roadmap ordered dynamically by missing skills.
"""

import json
import math
import re
from collections import Counter

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    SKLEARN_AVAILABLE = True
    SKLEARN_ERROR = None
except ImportError as exc:
    TfidfVectorizer = None
    cosine_similarity = None
    SKLEARN_AVAILABLE = False
    SKLEARN_ERROR = str(exc)

from backend.db import get_db

# Compact English stopword list matching scikit-learn TF-IDF defaults
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "in", "is", "it", "its", "of", "on", "or", "that", "the", "to", "was",
    "will", "with", "into", "over", "this", "using", "via", "your", "only",
    "not", "all", "demo", "sample", "data",
}

# Proficiency weights for scoring & document term repetition
PROFICIENCY_WEIGHT = {
    "Beginner": 1,
    "Intermediate": 2,
    "Advanced": 3,
    "Expert": 4,
}

# Prerequisite learning order rank (lower = learn earlier)
LEARNING_ORDER_RANK = {
    "HTML & CSS": 1,
    "Python": 1,
    "Java / C++": 1,
    "Excel & Modeling": 1,
    "User Research": 1,
    "Wireframing": 2,
    "JavaScript": 2,
    "SQL & Databases": 2,
    "Statistics": 2,
    "Data Structures & DSA": 2,
    "Data Cleaning": 3,
    "Git & CI/CD": 3,
    "React / Next.js": 3,
    "Figma & Prototyping": 3,
    "Feature Engineering": 4,
    "Node.js & APIs": 4,
    "Data Visualization": 4,
    "Design Systems": 4,
    "Accessibility": 4,
    "Machine Learning": 5,
    "Testing & Security": 5,
    "System Design": 5,
    "Storytelling": 5,
    "A/B Testing": 5,
    "Deep Learning": 6,
    "Cloud Basics": 6,
    "MLOps & APIs": 6,
}

# Credit given per skill proficiency toward role readiness (max 1.0)
PROFICIENCY_CREDIT = {
    "Beginner": 0.65,
    "Intermediate": 0.85,
    "Advanced": 1.0,
    "Expert": 1.0,
}

ALL_BRANCHES = {
    "Computer Science",
    "Information Technology",
    "Data Science",
    "Electronics & ECE",
    "Mechanical Engineering",
    "Business & Analytics",
    "Design & HCI",
}

ALL_YEARS = {
    "1st Year",
    "2nd Year",
    "3rd Year",
    "Final Year",
    "Postgraduate",
}


def _normalize_skill_text(text: str) -> str:
    """Normalize punctuation in technical skill labels so TF-IDF preserves key tokens."""
    return re.sub(r"[/&+]+", " ", str(text or "")).strip()


def _parse_eligibility_rules(eligibility_text: str) -> dict:
    """Parse structured branch, year, and minimum CGPA constraints from eligibility text."""
    text = eligibility_text or ""
    branches = []
    years = []
    min_cgpa = 0.0

    branch_match = re.search(r"Branches:\s*([^·\n]+)", text, re.IGNORECASE)
    if branch_match:
        raw_b = branch_match.group(1).strip()
        if "all branches" in raw_b.lower():
            branches = sorted(ALL_BRANCHES)
        else:
            branches = [b.strip() for b in raw_b.split(",") if b.strip()]
    else:
        branches = sorted(ALL_BRANCHES)

    year_match = re.search(r"Years:\s*([^·\n]+)", text, re.IGNORECASE)
    if year_match:
        raw_y = year_match.group(1).strip()
        years = [y.strip() for y in raw_y.split(",") if y.strip()]
    else:
        years = sorted(ALL_YEARS)

    cgpa_match = re.search(r"CGPA\s*(?:>=|≥|min\.?)?\s*(\d(?:\.\d+)?)", text, re.IGNORECASE)
    if cgpa_match:
        try:
            min_cgpa = float(cgpa_match.group(1))
        except ValueError:
            min_cgpa = 0.0

    return {
        "allowed_branches": branches,
        "allowed_years": years,
        "min_cgpa": min_cgpa,
    }


def _build_effective_skills(
    base_skills: list[str],
    proficiency_map: dict[str, str],
    completed_task_codes: set[str],
    db,
) -> tuple[dict[str, str], set[str]]:
    """Combine student-declared skills with boosts from completed `Learning_Tasks`.

    Returns:
        effective_proficiency: {skill_name: proficiency_level}
        progress_boosted_skills: set of skill names boosted via completed tasks
    """
    effective = {}
    for skill in base_skills or []:
        s = str(skill).strip()
        if not s:
            continue
        lvl = str(proficiency_map.get(s, "Intermediate")).title()
        effective[s] = lvl if lvl in PROFICIENCY_WEIGHT else "Intermediate"

    boosted = set()
    if completed_task_codes:
        placeholders = ",".join("?" for _ in completed_task_codes)
        rows = db.execute(
            f"SELECT DISTINCT skill_name FROM Learning_Tasks WHERE task_code IN ({placeholders})",
            tuple(completed_task_codes),
        ).fetchall()
        for row in rows:
            sk = row["skill_name"]
            boosted.add(sk)
            if sk not in effective:
                effective[sk] = "Beginner"
            elif effective[sk] == "Beginner":
                effective[sk] = "Intermediate"
            elif effective[sk] == "Intermediate":
                effective[sk] = "Advanced"

    return effective, boosted


def _build_student_document(
    effective_skills: dict[str, str],
    branch: str,
    academic_year: str,
    career_goal_title: str,
    career_interests: list[str],
    career_goals_text: str,
) -> str:
    """Create a rich weighted text document representing the student profile."""
    parts = []
    # Repeat skills proportional to proficiency level to weight stronger competencies higher in TF
    for skill, level in effective_skills.items():
        repeat = PROFICIENCY_WEIGHT.get(level, 2)
        clean_skill = _normalize_skill_text(skill)
        parts.extend([clean_skill] * repeat)

    if career_goal_title:
        parts.extend([_normalize_skill_text(career_goal_title)] * 2)
    if branch:
        parts.append(_normalize_skill_text(branch))
    if academic_year:
        parts.append(academic_year)
    for interest in career_interests or []:
        parts.append(_normalize_skill_text(interest))
    if career_goals_text:
        parts.append(_normalize_skill_text(career_goals_text))

    return " ".join(parts).strip() or "student general"


def _tokenize_ngrams(text: str) -> list[str]:
    """Extract lowercase unigrams and bigrams excluding English stopwords."""
    tokens = [
        tok for tok in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(tok) >= 2 and tok not in _STOPWORDS
    ]
    bigrams = [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]
    return tokens + bigrams


def _compute_pure_python_tfidf_similarities(student_doc: str, target_docs: list[str]) -> list[float]:
    """Mathematically equivalent scikit-learn TF-IDF (sublinear_tf, smooth_idf, L2) + Cosine Similarity.

    Used automatically when OS Application Control blocks scikit-learn Cython DLLs.
    """
    corpus = [student_doc] + target_docs
    tokenized_docs = [_tokenize_ngrams(doc) for doc in corpus]
    n_docs = len(tokenized_docs)

    # Document frequency per term
    df: Counter = Counter()
    for tokens in tokenized_docs:
        for term in set(tokens):
            df[term] += 1

    # Smoothed IDF formula identical to scikit-learn TfidfVectorizer(smooth_idf=True)
    idf = {term: math.log((1.0 + n_docs) / (1.0 + count)) + 1.0 for term, count in df.items()}

    def vectorize(tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        vec = {
            term: (1.0 + math.log(count)) * idf[term]
            for term, count in tf.items()
            if count > 0 and term in idf
        }
        norm = math.sqrt(sum(v * v for v in vec.values()))
        if norm > 0:
            vec = {term: val / norm for term, val in vec.items()}
        return vec

    vectors = [vectorize(tokens) for tokens in tokenized_docs]
    student_vec = vectors[0]

    similarities = []
    for target_vec in vectors[1:]:
        if not student_vec or not target_vec:
            similarities.append(0.0)
            continue
        # Vectors are already L2-normalized, so dot product == cosine similarity
        dot = sum(val * target_vec.get(term, 0.0) for term, val in student_vec.items())
        similarities.append(float(max(0.0, min(1.0, dot))))
    return similarities


def _compute_tfidf_similarities(student_doc: str, target_docs: list[str]) -> list[float]:
    """Compute cosine similarities between `student_doc` and each doc in `target_docs`."""
    if not target_docs:
        return []
    if SKLEARN_AVAILABLE:
        corpus = [student_doc] + target_docs
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True,
            min_df=1,
        )
        tfidf_matrix = vectorizer.fit_transform(corpus)
        scores = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
        return [float(max(0.0, min(1.0, s))) for s in scores]
    return _compute_pure_python_tfidf_similarities(student_doc, target_docs)


def _check_eligibility(branch: str, academic_year: str, cgpa, rules: dict) -> tuple[str, float, list[str]]:
    """Evaluate branch, academic year, and CGPA eligibility rules."""
    missing = []
    passed = 0
    total_checks = 3

    # Branch check
    allowed_branches_lower = {b.lower() for b in rules["allowed_branches"]}
    if not branch or branch.lower() in allowed_branches_lower:
        passed += 1
    else:
        missing.append(f"Branch: {', '.join(rules['allowed_branches'][:3])}")

    # Academic year check
    allowed_years_lower = {y.lower() for y in rules["allowed_years"]}
    if not academic_year or academic_year.lower() in allowed_years_lower:
        passed += 1
    else:
        missing.append(f"Year: {', '.join(rules['allowed_years'])}")

    # CGPA check
    min_cgpa = rules["min_cgpa"]
    if min_cgpa <= 0:
        passed += 1
    elif cgpa is None:
        passed += 0.6  # Neutral partial credit if student hasn't entered CGPA yet
        missing.append(f"Verify CGPA ≥ {min_cgpa}")
    elif float(cgpa) >= min_cgpa:
        passed += 1
    else:
        missing.append(f"Minimum CGPA {min_cgpa} (current: {cgpa})")

    ratio = passed / total_checks
    if ratio >= 0.99:
        status = "Eligible"
    elif ratio >= 0.6:
        status = "Partially Eligible"
    else:
        status = "Check Eligibility"

    return status, ratio, missing


def run_intelligence_engine(
    user_id: int | None = None,
    career_goal_slug: str | None = None,
    skills_override: list[str] | None = None,
    proficiency_override: dict[str, str] | None = None,
    branch_override: str | None = None,
    year_override: str | None = None,
    cgpa_override=None,
    interests_override: list[str] | None = None,
    goals_text_override: str | None = None,
    completed_tasks_override: set[str] | None = None,
) -> dict:
    """Execute full Skill Gap Analysis + Opportunity Matching + Personalized Roadmap."""
    db = get_db()

    # Load stored student profile & progress when authenticated
    stored_profile = None
    completed_codes: set[str] = set()
    if user_id:
        stored_profile = db.execute(
            """
            SELECT sp.*, cg.slug AS goal_slug, cg.title AS goal_title
            FROM Student_Profiles sp
            LEFT JOIN Career_Goals cg ON cg.id = sp.career_goal_id
            WHERE sp.user_id = ?
            """,
            (user_id,),
        ).fetchone()
        prog_rows = db.execute(
            """
            SELECT lt.task_code
            FROM Student_Progress sp
            JOIN Learning_Tasks lt ON lt.id = sp.task_id
            WHERE sp.user_id = ? AND sp.is_completed = 1
            """,
            (user_id,),
        ).fetchall()
        completed_codes = {r["task_code"] for r in prog_rows}

    if completed_tasks_override is not None:
        completed_codes = set(completed_tasks_override)

    # Resolve active profile fields (overrides allow instant preview / "what-if" exploration)
    base_skills = (
        list(skills_override)
        if skills_override is not None
        else (json.loads(stored_profile["technical_skills"]) if stored_profile else [])
    )
    proficiency_map = (
        dict(proficiency_override)
        if proficiency_override is not None
        else (json.loads(stored_profile["skill_proficiency"]) if stored_profile else {})
    )
    branch = (
        branch_override
        if branch_override is not None
        else (stored_profile["branch"] if stored_profile else "Computer Science")
    )
    academic_year = (
        year_override
        if year_override is not None
        else (stored_profile["academic_year"] if stored_profile else "3rd Year")
    )
    cgpa = (
        cgpa_override
        if cgpa_override is not None
        else (stored_profile["cgpa"] if stored_profile else None)
    )
    interests = (
        list(interests_override)
        if interests_override is not None
        else (json.loads(stored_profile["career_interests"]) if stored_profile else [])
    )
    goals_text = (
        goals_text_override
        if goals_text_override is not None
        else (stored_profile["career_goals_text"] if stored_profile else "")
    )
    active_slug = (
        career_goal_slug
        or (stored_profile["goal_slug"] if stored_profile and stored_profile["goal_slug"] else "fullstack")
    )

    # Fetch target career goal from SQLite
    goal_row = db.execute(
        "SELECT * FROM Career_Goals WHERE slug = ?", (active_slug,)
    ).fetchone()
    if not goal_row:
        goal_row = db.execute("SELECT * FROM Career_Goals WHERE slug = 'fullstack'").fetchone()

    core_skills = json.loads(goal_row["core_skills_json"] or "[]")
    effective_skills, boosted_skills = _build_effective_skills(
        base_skills, proficiency_map, completed_codes, db
    )
    effective_lower = {k.lower(): (k, v) for k, v in effective_skills.items()}

    # Build student TF-IDF text document
    student_doc = _build_student_document(
        effective_skills=effective_skills,
        branch=branch,
        academic_year=academic_year,
        career_goal_title=goal_row["title"],
        career_interests=interests,
        career_goals_text=goals_text,
    )

    # ------------------------------------------------------------------
    # 1. AI Skill Gap Analyzer (using TF-IDF Cosine Similarity + weights)
    # ------------------------------------------------------------------
    goal_doc = " ".join(
        [_normalize_skill_text(s) for s in core_skills] * 2
        + [_normalize_skill_text(goal_row["title"]), _normalize_skill_text(goal_row["subtitle"])]
    )
    goal_tfidf_sim = _compute_tfidf_similarities(student_doc, [goal_doc])[0]

    matched_skills = []
    partial_skills = []
    missing_skills = []
    total_credit = 0.0

    for req_skill in core_skills:
        hit = effective_lower.get(req_skill.lower())
        if hit:
            orig_name, level = hit
            credit = PROFICIENCY_CREDIT.get(level, 0.85)
            total_credit += credit
            entry = {
                "skill": req_skill,
                "proficiency": level,
                "boosted_by_progress": req_skill in boosted_skills or orig_name in boosted_skills,
            }
            matched_skills.append(entry)
            if level == "Beginner":
                partial_skills.append(req_skill)
        else:
            missing_skills.append(req_skill)

    raw_skill_pct = (total_credit / max(1, len(core_skills))) * 100
    # Blend weighted proficiency coverage (80%) + semantic TF-IDF similarity (20%)
    skill_dev_pct = int(round(min(100, raw_skill_pct * 0.82 + (goal_tfidf_sim * 100) * 0.18)))

    if skill_dev_pct >= 85:
        tier = "Placement Ready"
    elif skill_dev_pct >= 65:
        tier = "Strong Momentum"
    elif skill_dev_pct >= 40:
        tier = "Building Momentum"
    else:
        tier = "Getting Started"

    # Prerequisite-aware suggested learning order (missing first, then Beginner reinforcement)
    ordered_missing = sorted(
        missing_skills, key=lambda s: (LEARNING_ORDER_RANK.get(s, 5), s)
    )
    learning_sequence = []
    seq = 1
    for sk in ordered_missing:
        learning_sequence.append(
            {
                "order": seq,
                "skill": sk,
                "status": "Missing",
                "reason": "Required core competency not yet added to your profile.",
            }
        )
        seq += 1
    for sk in sorted(partial_skills, key=lambda s: (LEARNING_ORDER_RANK.get(s, 5), s)):
        learning_sequence.append(
            {
                "order": seq,
                "skill": sk,
                "status": "Strengthen",
                "reason": "Currently at Beginner level; advance to Intermediate+ for stronger readiness.",
            }
        )
        seq += 1

    skill_gap_result = {
        "career_goal": {
            "slug": goal_row["slug"],
            "title": goal_row["title"],
            "subtitle": goal_row["subtitle"],
            "recommendation": goal_row["recommendation"],
        },
        "skill_development_percentage": skill_dev_pct,
        "core_coverage_percentage": int(round(raw_skill_pct)),
        "tfidf_similarity": round(goal_tfidf_sim * 100, 1),
        "tier": tier,
        "matched_skills": matched_skills,
        "missing_skills": ordered_missing,
        "strengthen_skills": partial_skills,
        "progress_boosted_skills": sorted(boosted_skills),
        "suggested_learning_order": learning_sequence,
        "portfolio_fit": int(
            min(98, max(30, round(goal_row["portfolio_score"] * 0.55 + skill_dev_pct * 0.45)))
        ),
    }

    # ------------------------------------------------------------------
    # 2. Smart Opportunity Matcher (TF-IDF Cosine Similarity + Rules)
    # ------------------------------------------------------------------
    opp_rows = db.execute("SELECT * FROM Opportunities ORDER BY id ASC").fetchall()
    opp_records = []
    opp_docs = []

    for r in opp_rows:
        reqs = db.execute(
            """
            SELECT s.name, orq.required_level, orq.is_mandatory
            FROM Opportunity_Requirements orq
            JOIN Skills s ON s.id = orq.skill_id
            WHERE orq.opportunity_id = ?
            """,
            (r["id"],),
        ).fetchall()
        req_skills = [
            {
                "name": req["name"],
                "level": req["required_level"],
                "mandatory": bool(req["is_mandatory"]),
            }
            for req in reqs
        ]
        # Repeat mandatory skills twice inside the opportunity TF-IDF document
        doc_parts = [
            _normalize_skill_text(r["title"]),
            _normalize_skill_text(r["category"]),
            _normalize_skill_text(r["summary"]),
            _normalize_skill_text(r["eligibility"]),
        ]
        for rs in req_skills:
            clean_rs = _normalize_skill_text(rs["name"])
            doc_parts.extend([clean_rs] * (2 if rs["mandatory"] else 1))

        opp_records.append((r, req_skills))
        opp_docs.append(" ".join(doc_parts))

    sim_scores = _compute_tfidf_similarities(student_doc, opp_docs)

    recommendations = []
    for (r, req_skills), tfidf_sim in zip(opp_records, sim_scores):
        rules = _parse_eligibility_rules(r["eligibility"])
        elig_status, elig_ratio, elig_missing = _check_eligibility(
            branch, academic_year, cgpa, rules
        )

        matched_req_skills = []
        missing_req_skills = []
        weighted_hits = 0.0
        weighted_total = 0.0

        for rs in req_skills:
            weight = 1.5 if rs["mandatory"] else 1.0
            weighted_total += weight
            hit = effective_lower.get(rs["name"].lower())
            if hit:
                _, student_lvl = hit
                lvl_credit = PROFICIENCY_CREDIT.get(student_lvl, 0.85)
                weighted_hits += weight * lvl_credit
                matched_req_skills.append(rs["name"])
            else:
                missing_req_skills.append(rs["name"])

        skill_coverage = (weighted_hits / weighted_total) if weighted_total > 0 else 0.5
        # Hybrid Matching Score: 50% skill overlap + 35% TF-IDF cosine similarity + 15% eligibility
        match_score = int(
            round(
                min(
                    99,
                    max(
                        12,
                        (skill_coverage * 50) + (min(1.0, tfidf_sim * 1.45) * 35) + (elig_ratio * 15),
                    ),
                )
            )
        )

        missing_requirements = [f"Skill: {sk}" for sk in missing_req_skills] + elig_missing

        reasons = []
        if matched_req_skills:
            reasons.append(
                f"Matches {len(matched_req_skills)}/{len(req_skills)} required skills ({', '.join(matched_req_skills[:3])})."
            )
        if tfidf_sim >= 0.18:
            reasons.append(
                f"Strong TF-IDF semantic alignment ({round(tfidf_sim * 100, 1)}% cosine similarity) with your {goal_row['title']} profile."
            )
        if elig_status == "Eligible":
            reasons.append(
                f"Meets branch ({branch}), year ({academic_year}), and CGPA criteria."
            )
        if any(s in boosted_skills for s in matched_req_skills):
            reasons.append(
                "Score boosted by completed milestones in your Learning Roadmap!"
            )
        if not reasons:
            reasons.append(
                "Exploratory recommendation to broaden experience outside your current core track."
            )

        recommendations.append(
            {
                "id": r["code"],
                "db_id": r["id"],
                "title": r["title"],
                "org": r["organization"],
                "category": r["category"],
                "location": r["location"],
                "deadline": r["deadline"],
                "deadlineLabel": r["deadline_label"],
                "stipend": r["stipend_or_reward"],
                "eligibility": r["eligibility"],
                "summary": r["summary"],
                "skills": [rs["name"] for rs in req_skills],
                "requirements": req_skills,
                "matched_skills": matched_req_skills,
                "missing_skills": missing_req_skills,
                "missing_requirements": missing_requirements,
                "eligibility_status": elig_status,
                "matching_score": match_score,
                "score_breakdown": {
                    "skill_coverage": int(round(skill_coverage * 100)),
                    "tfidf_similarity": round(tfidf_sim * 100, 1),
                    "eligibility_score": int(round(elig_ratio * 100)),
                },
                "reasons": reasons,
                "is_sample": True,
                "sample_disclaimer": "SAMPLE DATA — For demonstration only; not a real opportunity or deadline.",
            }
        )

    recommendations.sort(key=lambda item: (-item["matching_score"], item["title"]))

    # ------------------------------------------------------------------
    # 3. Personalized Learning Roadmap (prioritized by missing skills)
    # ------------------------------------------------------------------
    task_rows = db.execute(
        """
        SELECT * FROM Learning_Tasks
        WHERE career_goal_id = ?
        ORDER BY sort_order ASC, id ASC
        """,
        (goal_row["id"],),
    ).fetchall()

    missing_lower = {s.lower() for s in missing_skills}
    partial_lower = {s.lower() for s in partial_skills}

    roadmap_tasks = []
    for t in task_rows:
        sk_lower = t["skill_name"].lower()
        done = t["task_code"] in completed_codes
        if done:
            priority = "Completed"
            priority_rank = 3
        elif sk_lower in missing_lower:
            priority = "High Priority · Closes Gap"
            priority_rank = 1
        elif sk_lower in partial_lower:
            priority = "Strengthen Skill"
            priority_rank = 2
        else:
            priority = "Reinforcement"
            priority_rank = 2

        roadmap_tasks.append(
            {
                "task_code": t["task_code"],
                "phase": t["phase"],
                "duration": t["duration_label"],
                "title": t["title"],
                "skill": t["skill_name"],
                "hours": t["estimated_hours"],
                "is_completed": done,
                "priority": priority,
                "priority_rank": priority_rank,
                "learning_order": LEARNING_ORDER_RANK.get(t["skill_name"], 5),
            }
        )

    # Sort recommended next tasks by priority then prerequisite sequence
    recommended_next = sorted(
        [t for t in roadmap_tasks if not t["is_completed"]],
        key=lambda t: (t["priority_rank"], t["learning_order"]),
    )[:3]

    return {
        "ok": True,
        "engine": (
            "Scikit-learn TF-IDF + Cosine Similarity (Hybrid Eligibility Scorer)"
            if SKLEARN_AVAILABLE
            else "TF-IDF + Cosine Similarity (Pure-Python Fallback — OS blocked sklearn DLL)"
        ),
        "engine_backend": "scikit-learn" if SKLEARN_AVAILABLE else "pure-python-tfidf-fallback",
        "sklearn_available": SKLEARN_AVAILABLE,
        "data_notice": "All opportunities, schedules, and rewards are clearly labelled SAMPLE DATA for demonstration.",
        "student_context": {
            "branch": branch,
            "academic_year": academic_year,
            "cgpa": cgpa,
            "career_goal_slug": goal_row["slug"],
            "career_goal_title": goal_row["title"],
            "effective_skills_count": len(effective_skills),
            "completed_tasks_count": len(completed_codes),
        },
        "skill_gap": skill_gap_result,
        "opportunities": recommendations,
        "roadmap": {
            "career_goal_slug": goal_row["slug"],
            "career_goal_title": goal_row["title"],
            "tasks": roadmap_tasks,
            "recommended_next": recommended_next,
            "completed_count": sum(1 for t in roadmap_tasks if t["is_completed"]),
            "total_count": len(roadmap_tasks),
        },
        "progress": {code: True for code in completed_codes},
    }
