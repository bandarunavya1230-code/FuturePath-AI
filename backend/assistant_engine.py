"""Grounded Multilingual Campus Assistant (English & Telugu) — FuturePath AI.

Answers student questions ONLY using verified data stored in SQLite:
- Student profile (`Student_Profiles`)
- Live TF-IDF / Cosine Similarity skill gap & opportunities (`intelligence.py`)
- Personalized learning roadmap & progress (`Learning_Tasks`, `Student_Progress`)
- Verified uploaded campus notices (`Uploaded_Notices` with source page citations)

Clearly states when requested information is NOT available instead of inventing generic answers.
"""

import json
import re
from backend.db import get_db
from backend.intelligence import run_intelligence_engine
from backend.notice_engine import answer_notice_question


def _is_telugu_text(text: str) -> bool:
    return bool(re.search(r"[\u0C00-\u0C7F]", text or ""))


def _fetch_student_bundle(user_id: int | None):
    db = get_db()
    profile = None
    if user_id:
        profile = db.execute(
            """
            SELECT sp.*, cg.slug AS goal_slug, cg.title AS goal_title
            FROM Student_Profiles sp
            LEFT JOIN Career_Goals cg ON cg.id = sp.career_goal_id
            WHERE sp.user_id = ?
            """,
            (user_id,),
        ).fetchone()
    if user_id:
        notices = db.execute(
            """
            SELECT * FROM Uploaded_Notices
            WHERE user_id = ? OR is_sample = 1
            ORDER BY is_sample ASC, id DESC
            LIMIT 8
            """,
            (user_id,),
        ).fetchall()
    else:
        notices = db.execute(
            "SELECT * FROM Uploaded_Notices WHERE is_sample = 1 ORDER BY id DESC LIMIT 5"
        ).fetchall()
    return profile, notices


def ask_campus_assistant(
    question: str,
    user_id: int | None = None,
    language: str = "en",
    career_goal_slug: str | None = None,
) -> dict:
    """Generate a grounded, source-cited answer in English or Telugu."""
    q = (question or "").strip()
    use_te = language == "te" or _is_telugu_text(q)
    lang_code = "te" if use_te else "en"
    q_low = q.lower()

    if len(q) < 2:
        return {
            "ok": False,
            "language": lang_code,
            "grounded": False,
            "answer": (
                "దయచేసి మీ ప్రశ్నను నమోదు చేయండి."
                if use_te
                else "Please enter a question to ask FuturePath AI."
            ),
            "sources": [],
        }

    profile, notices = _fetch_student_bundle(user_id)
    intel = run_intelligence_engine(
        user_id=user_id,
        career_goal_slug=career_goal_slug,
    )
    sg = intel["skill_gap"]
    rm = intel["roadmap"]
    opps = intel["opportunities"]
    sources = []

    # 1. Explicit Profile Questions
    if any(k in q_low for k in ("my profile", "who am i", "my branch", "my cgpa", "my language", "my year", "నా ప్రొఫైల్", "నా బ్రాంచ్", "నా సిజిపిఎ", "నా పేరు")):
        if not profile:
            return {
                "ok": True,
                "language": lang_code,
                "grounded": False,
                "answer": (
                    "మీ ప్రొఫైల్ వివరాలు అందుబాటులో లేవు. దయచేసి ముందుగా సైన్ ఇన్ చేసి మీ విద్యార్థి ప్రొఫైల్‌ను పూర్తి చేయండి."
                    if use_te
                    else "Your personal profile information is not available yet because you are not signed in with a saved profile."
                ),
                "sources": [],
            }
        skills = json.loads(profile["technical_skills"] or "[]")
        cgpa_txt = f"{profile['cgpa']}" if profile["cgpa"] is not None else ("నమోదు కాలేదు" if use_te else "Not provided")
        prefs = json.loads(profile["learning_preferences"] or "[]")
        sources.append("Student_Profiles (SQLite)")
        if use_te:
            ans = (
                f"మీ సేవ్ చేసిన విద్యార్థి ప్రొఫైల్:\n"
                f"• పేరు: {profile['full_name']}\n"
                f"• బ్రాంచ్: {profile['branch']} ({profile['academic_year']})\n"
                f"• CGPA: {cgpa_txt}\n"
                f"• కెరీర్ లక్ష్యం: {sg['career_goal']['title']}\n"
                f"• భాష: {profile['preferred_language']}\n"
                f"• నైపుణ్యాలు ({len(skills)}): {', '.join(skills) if skills else 'ఇంకా జోడించలేదు'}\n"
                f"• నేర్చుకునే విధానం: {', '.join(prefs) if prefs else 'నమోదు కాలేదు'}"
            )
        else:
            ans = (
                f"Here is your saved student profile:\n"
                f"• Name: {profile['full_name']}\n"
                f"• Branch & Year: {profile['branch']} ({profile['academic_year']})\n"
                f"• CGPA: {cgpa_txt}\n"
                f"• Target Career Goal: {sg['career_goal']['title']}\n"
                f"• Preferred Language: {profile['preferred_language']}\n"
                f"• Technical Skills ({len(skills)}): {', '.join(skills) if skills else 'None added yet'}\n"
                f"• Learning Preferences: {', '.join(prefs) if prefs else 'Not specified'}"
            )
        return {"ok": True, "language": lang_code, "grounded": True, "answer": ans, "sources": sources}

    # 2. Skill Gap & Readiness Questions
    if any(k in q_low for k in ("skill gap", "missing skill", "readiness", "skills should i", "learn next", "focus", "నైపుణ్య", "తక్కువ నైపుణ్యాలు", "ఏమి నేర్చుకోవాలి")):
        sources.append(f"Intelligence Engine ({sg['career_goal']['title']})")
        if user_id:
            sources.append("Student_Progress (SQLite)")
        missing = sg["missing_skills"]
        matched_names = [m["skill"] for m in sg["matched_skills"]]
        order = [f"{item['order']}. {item['skill']} ({item['status']})" for item in sg["suggested_learning_order"][:4]]
        if use_te:
            ans = (
                f"{sg['career_goal']['title']} కోసం మీ నైపుణ్య విశ్లేషణ:\n"
                f"• ప్రస్తుత అభివృద్ధి శాతం: {sg['skill_development_percentage']}% ({sg['tier']})\n"
                f"• TF-IDF సారూప్యత: {sg['tfidf_similarity']}%\n"
                f"• ఉన్న నైపుణ్యాలు ({len(matched_names)}): {', '.join(matched_names) if matched_names else 'లేవు'}\n"
                f"• లోటుగా ఉన్న నైపుణ్యాలు ({len(missing)}): {', '.join(missing) if missing else 'ఏవీ లేవు — అన్నీ ఉన్నాయి!'}\n"
                f"• సిఫార్సు చేసిన నేర్చుకునే క్రమం: {' → '.join(order) if order else 'ప్రాజెక్ట్ & ఇంటర్వ్యూ సిద్ధత'}"
            )
        else:
            ans = (
                f"Skill Gap Analysis for {sg['career_goal']['title']}:\n"
                f"• Skill Development: {sg['skill_development_percentage']}% ({sg['tier']})\n"
                f"• TF-IDF Cosine Similarity: {sg['tfidf_similarity']}%\n"
                f"• Matched Skills ({len(matched_names)}): {', '.join(matched_names) if matched_names else 'None yet'}\n"
                f"• Missing Skills ({len(missing)}): {', '.join(missing) if missing else 'None — all core skills covered!'}\n"
                f"• Recommended Learning Order: {' → '.join(order) if order else 'Capstone project & interview prep'}"
            )
        return {"ok": True, "language": lang_code, "grounded": True, "answer": ans, "sources": sources}

    # 3. Learning Roadmap & Progress Questions
    if any(k in q_low for k in ("roadmap", "task", "progress", "milestone", "study plan", "prep plan", "రోడ్‌మ్యాప్", "పురోగతి", "లక్ష్యం", "ప్రణాళిక")):
        sources.append("Learning_Tasks & Student_Progress (SQLite)")
        next_tasks = rm["recommended_next"]
        task_lines = [f"• {t['title']} [{t['skill']} · {t['hours']} — {t['priority']}]" for t in next_tasks]
        if use_te:
            ans = (
                f"{rm['career_goal_title']} రోడ్‌మ్యాప్ పురోగతి: {rm['completed_count']}/{rm['total_count']} పనులు పూర్తయ్యాయి.\n"
                + (
                    "తదుపరి సిఫార్సు చేసిన పనులు:\n" + "\n".join(task_lines)
                    if task_lines
                    else "అభినందనలు! ఈ రోడ్‌మ్యాప్‌లోని అన్ని పనులు పూర్తయ్యాయి."
                )
            )
        else:
            ans = (
                f"{rm['career_goal_title']} Roadmap Progress: {rm['completed_count']} of {rm['total_count']} tasks completed.\n"
                + (
                    "Priority Next Tasks:\n" + "\n".join(task_lines)
                    if task_lines
                    else "All roadmap tasks are marked complete!"
                )
            )
        return {"ok": True, "language": lang_code, "grounded": True, "answer": ans, "sources": sources}

    # 4. Recommended Opportunities Questions (Internships / Scholarships / Workshops / Hackathons)
    if any(k in q_low for k in ("opportunit", "internship", "scholarship", "workshop", "hackathon", "match", "recommend", "ఇంటర్న్‌షిప్", "స్కాలర్‌షిప్", "వర్క్‌షాప్", "హ్యాకథాన్", "అవకాశ")):
        cat_filter = None
        if "internship" in q_low or "ఇంటర్న్‌షిప్" in q_low:
            cat_filter = "Internship"
        elif "scholarship" in q_low or "స్కాలర్‌షిప్" in q_low:
            cat_filter = "Scholarship"
        elif "workshop" in q_low or "వర్క్‌షాప్" in q_low:
            cat_filter = "Workshop"
        elif "hackathon" in q_low or "హ్యాకథాన్" in q_low:
            cat_filter = "Hackathon"

        filtered = [o for o in opps if not cat_filter or o["category"] == cat_filter][:3]
        if not filtered:
            return {
                "ok": True,
                "language": lang_code,
                "grounded": False,
                "answer": (
                    "ప్రస్తుతం డేటాబేస్‌లో సంబంధిత అవకాశాలు అందుబాటులో లేవు."
                    if use_te
                    else "No matching opportunities are currently available in the database."
                ),
                "sources": [],
            }
        sources.append("Opportunities & TF-IDF Matcher (SAMPLE DATA)")
        lines = [
            f"• {o['title']} — {o['matching_score']}% match ({o['eligibility_status']})"
            + (f" | Missing: {', '.join(o['missing_requirements'][:2])}" if o['missing_requirements'] else "")
            for o in filtered
        ]
        if use_te:
            ans = (
                "మీ ప్రొఫైల్ ఆధారంగా సిఫార్సు చేసిన అవకాశాలు (SAMPLE DATA — డెమో మాత్రమే):\n"
                + "\n".join(lines)
            )
        else:
            ans = (
                "Top recommended opportunities matched to your profile (SAMPLE DATA — demo only):\n"
                + "\n".join(lines)
            )
        return {"ok": True, "language": lang_code, "grounded": True, "answer": ans, "sources": sources}

    # 5. Search ALL verified Uploaded Notices for grounded facts
    notice_hits = []
    for n in notices:
        res = answer_notice_question(n, q, language=lang_code)
        if res.get("supported"):
            notice_hits.append((n, res))

    if notice_hits:
        top_notice, top_res = notice_hits[0]
        pages_cited = sorted({c["page"] for c in top_res["citations"]})
        page_label = ", ".join(f"Page {p}" for p in pages_cited)
        sources.append(f"Uploaded Notice: {top_notice['title']} ({page_label})")
        return {
            "ok": True,
            "language": lang_code,
            "grounded": True,
            "answer": top_res["answer"],
            "sources": sources,
        }

    # 6. Notice summary shortcut when asking generally about deadlines/notices
    if any(k in q_low for k in ("notice", "deadline", "circular", "pdf", "నోటీసు", "గడువు", "చివరి తేదీ")):
        if not notices:
            return {
                "ok": True,
                "language": lang_code,
                "grounded": False,
                "answer": (
                    "ఇంకా ఏ ధృవీకరించిన నోటీసు PDF అప్‌లోడ్ చేయబడలేదు."
                    if use_te
                    else "No verified campus notice PDFs have been uploaded yet."
                ),
                "sources": [],
            }
        sources.append("Uploaded_Notices (SQLite)")
        summary_lines = [
            f"• {n['title']} — Deadline: {n['deadline'] or 'Not specified'} ({n['category']})"
            for n in notices[:3]
        ]
        ans = (
            ("డేటాబేస్‌లోని తాజా ధృవీకరించిన నోటీసులు:\n" if use_te else "Latest verified notices in your archive:\n")
            + "\n".join(summary_lines)
        )
        return {"ok": True, "language": lang_code, "grounded": True, "answer": ans, "sources": sources}

    # 7. Honest fallback — clearly indicate unavailable information (NO generic hallucinated advice!)
    return {
        "ok": True,
        "language": lang_code,
        "grounded": False,
        "answer": (
            "క్షమించండి — మీ ప్రొఫైల్, లెర్నింగ్ రోడ్‌మ్యాప్, అవకాశాలు లేదా అప్‌లోడ్ చేసిన నోటీసులలో ఈ సమాచారం అందుబాటులో లేదు. "
            "దయచేసి నైపుణ్య లోటు, రోడ్‌మ్యాప్, అవకాశాలు లేదా అప్‌లోడ్ చేసిన PDF నోటీసుల గురించి అడగండి."
            if use_te
            else "This information is not available in your student profile, learning roadmap, opportunities database, or verified uploaded notices. "
                 "I can only answer using verified FuturePath AI records—try asking about your profile, skill gaps, roadmap progress, recommended opportunities, or an uploaded notice PDF."
        ),
        "sources": [],
    }
