"""Session authentication helpers and safe JSON serializers."""

import json
from functools import wraps
from flask import jsonify, session
from backend.db import get_db


def get_current_user():
    """Return the authenticated User row or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    db = get_db()
    return db.execute(
        "SELECT id, name, email, role, is_sample, created_at, updated_at FROM Users WHERE id = ?",
        (user_id,),
    ).fetchone()


def login_required(fn):
    """Protect API routes that require an authenticated student session."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return (
                jsonify(
                    {
                        "ok": False,
                        "message": "Authentication required. Please sign in to continue.",
                    }
                ),
                401,
            )
        return fn(user, *args, **kwargs)

    return wrapper


def serialize_user(row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "role": row["role"],
        "is_sample": bool(row["is_sample"]),
        "created_at": row["created_at"],
    }


def _safe_json_loads(raw, fallback):
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        return fallback


def serialize_profile(row) -> dict | None:
    if not row:
        return None
    return {
        "id": row["id"],
        "user_id": row["user_id"],
        "full_name": row["full_name"],
        "branch": row["branch"],
        "academic_year": row["academic_year"],
        "cgpa": row["cgpa"],
        "technical_skills": _safe_json_loads(row["technical_skills"], []),
        "skill_proficiency": _safe_json_loads(row["skill_proficiency"], {}),
        "career_interests": _safe_json_loads(row["career_interests"], []),
        "career_goal_id": row["career_goal_id"],
        "career_goal_slug": row["career_goal_slug"] if "career_goal_slug" in row.keys() else None,
        "career_goal_title": row["career_goal_title"] if "career_goal_title" in row.keys() else None,
        "career_goals_text": row["career_goals_text"],
        "preferred_language": row["preferred_language"],
        "learning_preferences": _safe_json_loads(row["learning_preferences"], []),
        "bio": row["bio"],
        "is_sample": bool(row["is_sample"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def fetch_profile_for_user(user_id: int):
    db = get_db()
    return db.execute(
        """
        SELECT sp.*,
               cg.slug AS career_goal_slug,
               cg.title AS career_goal_title
        FROM Student_Profiles sp
        LEFT JOIN Career_Goals cg ON cg.id = sp.career_goal_id
        WHERE sp.user_id = ?
        """,
        (user_id,),
    ).fetchone()


def fetch_progress_codes(user_id: int) -> dict[str, bool]:
    db = get_db()
    rows = db.execute(
        """
        SELECT lt.task_code, sp.is_completed
        FROM Student_Progress sp
        JOIN Learning_Tasks lt ON lt.id = sp.task_id
        WHERE sp.user_id = ?
        """,
        (user_id,),
    ).fetchall()
    return {row["task_code"]: bool(row["is_completed"]) for row in rows}
