"""Domain REST API routes: skills, career goals, opportunities, progress & notices."""

import json
from flask import Blueprint, jsonify, request

from backend.auth_utils import fetch_progress_codes, get_current_user, login_required
from backend.db import get_db, log_activity
from backend.intelligence import run_intelligence_engine
from backend.validators import clean_str

data_bp = Blueprint("data", __name__, url_prefix="/api")


@data_bp.get("/health")
def health():
    db = get_db()
    counts = {}
    for table in (
        "Users",
        "Student_Profiles",
        "Skills",
        "Career_Goals",
        "Opportunities",
        "Opportunity_Requirements",
        "Learning_Tasks",
        "Student_Progress",
        "Uploaded_Notices",
    ):
        counts[table] = db.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"]
    return jsonify({"ok": True, "status": "operational", "tables": counts})


@data_bp.get("/skills")
def list_skills():
    db = get_db()
    rows = db.execute(
        "SELECT id, name, category, description, is_sample FROM Skills ORDER BY category, name"
    ).fetchall()
    return jsonify(
        {
            "ok": True,
            "skills": [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "category": r["category"],
                    "description": r["description"],
                    "is_sample": bool(r["is_sample"]),
                }
                for r in rows
            ],
        }
    )


@data_bp.get("/career-goals")
def list_career_goals():
    db = get_db()
    rows = db.execute(
        "SELECT id, slug, title, subtitle, recommendation, core_skills_json, portfolio_score, is_sample FROM Career_Goals ORDER BY id"
    ).fetchall()
    goals = []
    for r in rows:
        tasks = db.execute(
            """
            SELECT id, task_code, phase, duration_label, title, skill_name, estimated_hours, sort_order
            FROM Learning_Tasks
            WHERE career_goal_id = ?
            ORDER BY sort_order, id
            """,
            (r["id"],),
        ).fetchall()
        goals.append(
            {
                "id": r["id"],
                "slug": r["slug"],
                "title": r["title"],
                "subtitle": r["subtitle"],
                "recommendation": r["recommendation"],
                "core_skills": json.loads(r["core_skills_json"] or "[]"),
                "portfolio_score": r["portfolio_score"],
                "is_sample": bool(r["is_sample"]),
                "learning_tasks": [
                    {
                        "id": t["id"],
                        "task_code": t["task_code"],
                        "phase": t["phase"],
                        "duration": t["duration_label"],
                        "title": t["title"],
                        "skill": t["skill_name"],
                        "hours": t["estimated_hours"],
                    }
                    for t in tasks
                ],
            }
        )
    return jsonify({"ok": True, "career_goals": goals})


@data_bp.get("/opportunities")
def list_opportunities():
    db = get_db()
    category = clean_str(request.args.get("category"), 40)
    search = clean_str(request.args.get("q"), 80).lower()

    query = "SELECT * FROM Opportunities"
    params = []
    if category and category.lower() != "all":
        query += " WHERE lower(category) = lower(?)"
        params.append(category)
    query += " ORDER BY deadline ASC"

    rows = db.execute(query, params).fetchall()
    opportunities = []
    for r in rows:
        reqs = db.execute(
            """
            SELECT s.name, orq.required_level, orq.is_mandatory
            FROM Opportunity_Requirements orq
            JOIN Skills s ON s.id = orq.skill_id
            WHERE orq.opportunity_id = ?
            """,
            (r["id"],),
        ).fetchall()
        skills = [req["name"] for req in reqs]
        if search:
            haystack = " ".join(
                [r["title"], r["organization"], r["category"], " ".join(skills)]
            ).lower()
            if search not in haystack:
                continue
        opportunities.append(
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
                "skills": skills,
                "requirements": [
                    {
                        "skill": req["name"],
                        "level": req["required_level"],
                        "mandatory": bool(req["is_mandatory"]),
                    }
                    for req in reqs
                ],
                "is_sample": bool(r["is_sample"]),
            }
        )
    return jsonify({"ok": True, "opportunities": opportunities})


@data_bp.get("/progress")
@login_required
def get_progress(user):
    return jsonify({"ok": True, "progress": fetch_progress_codes(user["id"])})


@data_bp.post("/progress")
@login_required
def update_progress(user):
    data = request.get_json(silent=True) or {}
    task_code = clean_str(data.get("task_code"), 40)
    is_completed = 1 if data.get("is_completed") else 0
    notes = clean_str(data.get("notes"), 300)

    if not task_code:
        return jsonify({"ok": False, "message": "task_code is required."}), 400

    db = get_db()
    task_row = db.execute(
        "SELECT id FROM Learning_Tasks WHERE task_code = ?", (task_code,)
    ).fetchone()
    if not task_row:
        return jsonify({"ok": False, "message": f"Unknown learning task '{task_code}'."}), 404

    db.execute(
        """
        INSERT INTO Student_Progress (user_id, task_id, is_completed, notes, updated_at)
        VALUES (?, ?, ?, ?, datetime('now'))
        ON CONFLICT(user_id, task_id)
        DO UPDATE SET is_completed = excluded.is_completed,
                      notes = excluded.notes,
                      updated_at = datetime('now')
        """,
        (user["id"], task_row["id"], is_completed, notes),
    )
    db.commit()
    log_activity(
        user["id"],
        "roadmap_progress",
        f"{'Completed' if is_completed else 'Reopened'} learning task {task_code}",
    )

    # Progress-based live recalculation of skill gaps, opportunity rankings & roadmap
    recalculated = run_intelligence_engine(user_id=user["id"])

    return jsonify(
        {
            "ok": True,
            "message": "Learning progress saved and recommendations recalculated!",
            "progress": fetch_progress_codes(user["id"]),
            "intelligence": recalculated,
        }
    )


@data_bp.get("/notices")
def list_notices():
    db = get_db()
    user = get_current_user()
    if user:
        rows = db.execute(
            """
            SELECT * FROM Uploaded_Notices
            WHERE is_sample = 1 OR user_id = ?
            ORDER BY id DESC
            LIMIT 20
            """,
            (user["id"],),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM Uploaded_Notices WHERE is_sample = 1 ORDER BY id DESC LIMIT 10"
        ).fetchall()

    return jsonify(
        {
            "ok": True,
            "notices": [
                {
                    "id": r["id"],
                    "title": r["title"],
                    "category": r["category"],
                    "priority": r["priority"],
                    "deadline": r["deadline"],
                    "department": r["department"],
                    "eligibility": r["eligibility"],
                    "actions": json.loads(r["action_items_json"] or "[]"),
                    "is_sample": bool(r["is_sample"]),
                    "created_at": r["created_at"],
                }
                for r in rows
            ],
        }
    )


@data_bp.post("/notices")
@login_required
def save_notice(user):
    data = request.get_json(silent=True) or {}
    title = clean_str(data.get("title"), 180)
    raw_text = clean_str(data.get("raw_text"), 8000)

    if len(title) < 3 or len(raw_text) < 10:
        return (
            jsonify(
                {
                    "ok": False,
                    "message": "Notice title and raw notice text are required.",
                }
            ),
            400,
        )

    actions = data.get("actions") if isinstance(data.get("actions"), list) else []
    clean_actions = [clean_str(a, 240) for a in actions[:8] if clean_str(a, 240)]

    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO Uploaded_Notices (
            user_id, title, raw_text, category, priority, deadline,
            department, eligibility, action_items_json, is_sample
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        """,
        (
            user["id"],
            title,
            raw_text,
            clean_str(data.get("category") or "Campus Notice", 60),
            clean_str(data.get("priority") or "Standard", 40),
            clean_str(data.get("deadline"), 120),
            clean_str(data.get("department"), 120),
            clean_str(data.get("eligibility"), 200),
            json.dumps(clean_actions),
        ),
    )
    db.commit()

    return (
        jsonify(
            {
                "ok": True,
                "message": "Notice saved to your campus archive.",
                "notice_id": cursor.lastrowid,
            }
        ),
        201,
    )
