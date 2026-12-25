"""Student profile CRUD REST API routes."""

import json
from flask import Blueprint, jsonify, request

from backend.auth_utils import (
    fetch_profile_for_user,
    login_required,
    serialize_profile,
)
from backend.db import get_db, log_activity
from backend.validators import validate_profile

profile_bp = Blueprint("profile", __name__, url_prefix="/api/profile")


def _resolve_career_goal_id(db, cleaned: dict):
    """Resolve career_goal_id from either slug or numeric ID."""
    if cleaned.get("career_goal_slug"):
        row = db.execute(
            "SELECT id FROM Career_Goals WHERE slug = ?", (cleaned["career_goal_slug"],)
        ).fetchone()
        return row["id"] if row else None
    if cleaned.get("career_goal_id"):
        row = db.execute(
            "SELECT id FROM Career_Goals WHERE id = ?", (cleaned["career_goal_id"],)
        ).fetchone()
        return row["id"] if row else None
    return None


@profile_bp.get("")
@login_required
def get_profile(user):
    row = fetch_profile_for_user(user["id"])
    return jsonify(
        {
            "ok": True,
            "exists": row is not None,
            "profile": serialize_profile(row),
        }
    )


@profile_bp.post("")
@login_required
def create_profile(user):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "message": "Invalid JSON request body."}), 400

    db = get_db()
    existing = db.execute(
        "SELECT id FROM Student_Profiles WHERE user_id = ?", (user["id"],)
    ).fetchone()
    if existing:
        return (
            jsonify(
                {
                    "ok": False,
                    "message": "Profile already exists for this account. Use PUT to update it.",
                }
            ),
            409,
        )

    payload = {**data}
    payload.setdefault("full_name", user["name"])
    cleaned, errors = validate_profile(payload, partial=False)
    if errors:
        return (
            jsonify(
                {
                    "ok": False,
                    "message": next(iter(errors.values())),
                    "errors": errors,
                }
            ),
            400,
        )

    goal_id = _resolve_career_goal_id(db, cleaned)
    db.execute(
        """
        INSERT INTO Student_Profiles (
            user_id, full_name, branch, academic_year, cgpa,
            technical_skills, skill_proficiency, career_interests,
            career_goal_id, career_goals_text, preferred_language,
            learning_preferences, bio, is_sample
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        """,
        (
            user["id"],
            cleaned["full_name"],
            cleaned["branch"],
            cleaned["academic_year"],
            cleaned.get("cgpa"),
            json.dumps(cleaned["technical_skills"]),
            json.dumps(cleaned["skill_proficiency"]),
            json.dumps(cleaned["career_interests"]),
            goal_id,
            cleaned["career_goals_text"],
            cleaned["preferred_language"],
            json.dumps(cleaned["learning_preferences"]),
            cleaned.get("bio", ""),
        ),
    )
    # Keep Users.name aligned with profile full_name
    db.execute(
        "UPDATE Users SET name = ?, updated_at = datetime('now') WHERE id = ?",
        (cleaned["full_name"], user["id"]),
    )
    db.commit()
    log_activity(user["id"], "profile_create", f"Created student profile ({cleaned['full_name']})")

    return (
        jsonify(
            {
                "ok": True,
                "message": "Student profile created successfully!",
                "profile": serialize_profile(fetch_profile_for_user(user["id"])),
            }
        ),
        201,
    )


@profile_bp.route("", methods=["PUT", "PATCH"])
@login_required
def update_profile(user):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "message": "Invalid JSON request body."}), 400

    db = get_db()
    existing_row = db.execute(
        "SELECT * FROM Student_Profiles WHERE user_id = ?", (user["id"],)
    ).fetchone()

    # Upsert neatly if a newly registered user calls PUT before POST
    is_partial = request.method == "PATCH" and existing_row is not None
    payload = {**data}
    if not existing_row:
        payload.setdefault("full_name", user["name"])

    cleaned, errors = validate_profile(payload, partial=is_partial)
    if errors:
        return (
            jsonify(
                {
                    "ok": False,
                    "message": next(iter(errors.values())),
                    "errors": errors,
                }
            ),
            400,
        )

    goal_id = (
        _resolve_career_goal_id(db, cleaned)
        if ("career_goal_slug" in cleaned or "career_goal_id" in cleaned)
        else (existing_row["career_goal_id"] if existing_row else None)
    )

    if not existing_row:
        db.execute(
            """
            INSERT INTO Student_Profiles (
                user_id, full_name, branch, academic_year, cgpa,
                technical_skills, skill_proficiency, career_interests,
                career_goal_id, career_goals_text, preferred_language,
                learning_preferences, bio, is_sample
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                user["id"],
                cleaned["full_name"],
                cleaned["branch"],
                cleaned["academic_year"],
                cleaned.get("cgpa"),
                json.dumps(cleaned.get("technical_skills", [])),
                json.dumps(cleaned.get("skill_proficiency", {})),
                json.dumps(cleaned.get("career_interests", [])),
                goal_id,
                cleaned.get("career_goals_text", ""),
                cleaned.get("preferred_language", "English"),
                json.dumps(cleaned.get("learning_preferences", [])),
                cleaned.get("bio", ""),
            ),
        )
        new_name = cleaned["full_name"]
    else:
        full_name = cleaned.get("full_name", existing_row["full_name"])
        branch = cleaned.get("branch", existing_row["branch"])
        academic_year = cleaned.get("academic_year", existing_row["academic_year"])
        cgpa = cleaned["cgpa"] if "cgpa" in cleaned else existing_row["cgpa"]
        tech_skills = (
            json.dumps(cleaned["technical_skills"])
            if "technical_skills" in cleaned
            else existing_row["technical_skills"]
        )
        proficiency = (
            json.dumps(cleaned["skill_proficiency"])
            if "skill_proficiency" in cleaned
            else existing_row["skill_proficiency"]
        )
        interests = (
            json.dumps(cleaned["career_interests"])
            if "career_interests" in cleaned
            else existing_row["career_interests"]
        )
        goals_text = cleaned.get("career_goals_text", existing_row["career_goals_text"])
        pref_lang = cleaned.get("preferred_language", existing_row["preferred_language"])
        learn_prefs = (
            json.dumps(cleaned["learning_preferences"])
            if "learning_preferences" in cleaned
            else existing_row["learning_preferences"]
        )
        bio = cleaned.get("bio", existing_row["bio"])

        db.execute(
            """
            UPDATE Student_Profiles
            SET full_name = ?,
                branch = ?,
                academic_year = ?,
                cgpa = ?,
                technical_skills = ?,
                skill_proficiency = ?,
                career_interests = ?,
                career_goal_id = ?,
                career_goals_text = ?,
                preferred_language = ?,
                learning_preferences = ?,
                bio = ?,
                updated_at = datetime('now')
            WHERE user_id = ?
            """,
            (
                full_name,
                branch,
                academic_year,
                cgpa,
                tech_skills,
                proficiency,
                interests,
                goal_id,
                goals_text,
                pref_lang,
                learn_prefs,
                bio,
                user["id"],
            ),
        )
        new_name = full_name

    db.execute(
        "UPDATE Users SET name = ?, updated_at = datetime('now') WHERE id = ?",
        (new_name, user["id"]),
    )
    db.commit()
    log_activity(user["id"], "profile_update", f"Updated student profile ({new_name})")

    return jsonify(
        {
            "ok": True,
            "message": "Profile updated successfully!",
            "profile": serialize_profile(fetch_profile_for_user(user["id"])),
        }
    )
