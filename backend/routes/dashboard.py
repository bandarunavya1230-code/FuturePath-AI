"""Consolidated Student Dashboard REST API."""

import json
from flask import Blueprint, jsonify, request

from backend.auth_utils import fetch_profile_for_user, get_current_user, serialize_profile
from backend.db import get_db
from backend.intelligence import PROFICIENCY_WEIGHT, run_intelligence_engine
from backend.validators import clean_str

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("/summary")
def summary():
    user = get_current_user()
    goal_override = clean_str(request.args.get("career_goal_slug"), 60).lower() or None
    db = get_db()

    profile_row = fetch_profile_for_user(user["id"]) if user else None
    profile_data = serialize_profile(profile_row)

    intel = run_intelligence_engine(
        user_id=user["id"] if user else None,
        career_goal_slug=goal_override,
    )

    # Upcoming verified notices (student uploads first, then clearly marked samples)
    if user:
        notice_rows = db.execute(
            """
            SELECT id, title, filename, page_count, category, priority, deadline,
                   department, verified, is_sample, created_at
            FROM Uploaded_Notices
            WHERE user_id = ? OR is_sample = 1
            ORDER BY is_sample ASC, id DESC
            LIMIT 6
            """,
            (user["id"],),
        ).fetchall()
    else:
        notice_rows = db.execute(
            """
            SELECT id, title, filename, page_count, category, priority, deadline,
                   department, verified, is_sample, created_at
            FROM Uploaded_Notices
            WHERE is_sample = 1
            ORDER BY id DESC
            LIMIT 6
            """
        ).fetchall()

    deadlines = [
        {
            "id": r["id"],
            "title": r["title"],
            "filename": r["filename"],
            "page_count": r["page_count"],
            "category": r["category"],
            "priority": r["priority"],
            "deadline": r["deadline"] or "Not specified",
            "department": r["department"],
            "verified": bool(r["verified"]),
            "is_sample": bool(r["is_sample"]),
            "created_at": r["created_at"],
        }
        for r in notice_rows
    ]

    # Recent activities from SQLite Activity_Logs
    activities = []
    if user:
        act_rows = db.execute(
            """
            SELECT action_type, description, created_at
            FROM Activity_Logs
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 8
            """,
            (user["id"],),
        ).fetchall()
        activities = [
            {
                "type": r["action_type"],
                "description": r["description"],
                "created_at": r["created_at"],
            }
            for r in act_rows
        ]
    if not activities:
        activities = [
            {
                "type": "info",
                "description": "Intelligence Engine ready — complete roadmap tasks or upload a notice PDF to build your timeline.",
                "created_at": "Ready",
            }
        ]

    # Build clean Chart.js datasets
    sg = intel["skill_gap"]
    rm = intel["roadmap"]
    opps = intel["opportunities"]

    matched_map = {m["skill"]: m["proficiency"] for m in sg["matched_skills"]}
    all_goal_skills = [m["skill"] for m in sg["matched_skills"]] + sg["missing_skills"]
    skill_chart_labels = all_goal_skills
    skill_chart_values = [
        PROFICIENCY_WEIGHT.get(matched_map[s], 0) * 25 if s in matched_map else 0
        for s in all_goal_skills
    ]

    high_priority_remaining = sum(
        1 for t in rm["tasks"] if not t["is_completed"] and "High Priority" in t["priority"]
    )
    other_remaining = max(0, rm["total_count"] - rm["completed_count"] - high_priority_remaining)

    return jsonify(
        {
            "ok": True,
            "authenticated": bool(user),
            "welcome_name": (
                profile_data["full_name"].split()[0]
                if profile_data and profile_data.get("full_name")
                else (user["name"].split()[0] if user else "Student")
            ),
            "profile": profile_data,
            "engine": intel["engine"],
            "engine_backend": intel["engine_backend"],
            "skill_gap": sg,
            "opportunities": opps,
            "roadmap": rm,
            "deadlines": deadlines,
            "activities": activities,
            "charts": {
                "skills": {
                    "labels": skill_chart_labels,
                    "values": skill_chart_values,
                },
                "roadmap": {
                    "labels": ["Completed", "High-Priority Gaps", "Planned"],
                    "values": [rm["completed_count"], high_priority_remaining, other_remaining],
                },
                "opportunities": {
                    "labels": [o["title"].replace("[SAMPLE DATA] ", "")[:26] for o in opps[:5]],
                    "values": [o["matching_score"] for o in opps[:5]],
                },
            },
        }
    )
