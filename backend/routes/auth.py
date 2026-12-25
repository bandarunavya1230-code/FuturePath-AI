"""Authentication API routes: register, login, logout, and current session."""

import json
import sqlite3
from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from backend.auth_utils import (
    fetch_profile_for_user,
    fetch_progress_codes,
    get_current_user,
    serialize_profile,
    serialize_user,
)
from backend.db import get_db, log_activity
from backend.validators import validate_login, validate_profile, validate_registration

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "message": "Invalid JSON request body."}), 400

    cleaned_auth, auth_errors = validate_registration(data)
    if auth_errors:
        return (
            jsonify(
                {
                    "ok": False,
                    "message": next(iter(auth_errors.values())),
                    "errors": auth_errors,
                }
            ),
            400,
        )

    db = get_db()
    existing = db.execute(
        "SELECT id FROM Users WHERE email = ?", (cleaned_auth["email"],)
    ).fetchone()
    if existing:
        return (
            jsonify(
                {
                    "ok": False,
                    "message": "An account with this campus email already exists. Please sign in instead.",
                    "errors": {"email": "This email is already registered."},
                }
            ),
            409,
        )

    # Optionally validate & create Student_Profiles in the same transaction
    profile_payload = data.get("profile")
    cleaned_profile = None
    if isinstance(profile_payload, dict):
        profile_payload = {**profile_payload}
        profile_payload.setdefault("full_name", cleaned_auth["name"])
        cleaned_profile, profile_errors = validate_profile(profile_payload, partial=False)
        if profile_errors:
            return (
                jsonify(
                    {
                        "ok": False,
                        "message": next(iter(profile_errors.values())),
                        "errors": profile_errors,
                    }
                ),
                400,
            )

    try:
        cursor = db.execute(
            """
            INSERT INTO Users (name, email, password_hash, role, is_sample)
            VALUES (?, ?, ?, 'student', 0)
            """,
            (
                cleaned_auth["name"],
                cleaned_auth["email"],
                generate_password_hash(cleaned_auth["password"]),
            ),
        )
        user_id = cursor.lastrowid

        if cleaned_profile:
            goal_id = None
            goal_slug = cleaned_profile.get("career_goal_slug")
            if goal_slug:
                goal_row = db.execute(
                    "SELECT id FROM Career_Goals WHERE slug = ?", (goal_slug,)
                ).fetchone()
                goal_id = goal_row["id"] if goal_row else None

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
                    user_id,
                    cleaned_profile["full_name"],
                    cleaned_profile["branch"],
                    cleaned_profile["academic_year"],
                    cleaned_profile.get("cgpa"),
                    json.dumps(cleaned_profile["technical_skills"]),
                    json.dumps(cleaned_profile["skill_proficiency"]),
                    json.dumps(cleaned_profile["career_interests"]),
                    goal_id,
                    cleaned_profile["career_goals_text"],
                    cleaned_profile["preferred_language"],
                    json.dumps(cleaned_profile["learning_preferences"]),
                    cleaned_profile.get("bio", ""),
                ),
            )

        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return (
            jsonify(
                {
                    "ok": False,
                    "message": "Could not register account because that email is already in use.",
                }
            ),
            409,
        )

    # Establish clean session
    session.clear()
    session.permanent = True
    session["user_id"] = user_id
    log_activity(user_id, "register", f"Registered FuturePath AI account ({cleaned_auth['email']})")

    user_row = db.execute(
        "SELECT id, name, email, role, is_sample, created_at, updated_at FROM Users WHERE id = ?",
        (user_id,),
    ).fetchone()
    profile_row = fetch_profile_for_user(user_id)

    return (
        jsonify(
            {
                "ok": True,
                "message": "Account created successfully!",
                "user": serialize_user(user_row),
                "profile": serialize_profile(profile_row),
                "progress": {},
            }
        ),
        201,
    )


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "message": "Invalid JSON request body."}), 400

    cleaned, errors = validate_login(data)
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

    db = get_db()
    user_row = db.execute(
        """
        SELECT id, name, email, password_hash, role, is_sample, created_at, updated_at
        FROM Users
        WHERE email = ?
        """,
        (cleaned["email"],),
    ).fetchone()

    if not user_row or not check_password_hash(user_row["password_hash"], cleaned["password"]):
        return (
            jsonify(
                {
                    "ok": False,
                    "message": "Invalid email or password. Please try again.",
                }
            ),
            401,
        )

    session.clear()
    session.permanent = cleaned["remember"]
    session["user_id"] = user_row["id"]
    log_activity(user_row["id"], "login", "Signed in to student workspace")

    profile_row = fetch_profile_for_user(user_row["id"])
    progress = fetch_progress_codes(user_row["id"])

    return jsonify(
        {
            "ok": True,
            "message": f"Welcome back, {user_row['name'].split()[0]}!",
            "user": serialize_user(user_row),
            "profile": serialize_profile(profile_row),
            "progress": progress,
        }
    )


@auth_bp.post("/logout")
def logout():
    session.clear()
    return jsonify({"ok": True, "message": "You have been signed out safely."})


@auth_bp.get("/me")
def me():
    user = get_current_user()
    if not user:
        return jsonify({"ok": True, "authenticated": False, "user": None, "profile": None})

    profile_row = fetch_profile_for_user(user["id"])
    return jsonify(
        {
            "ok": True,
            "authenticated": True,
            "user": serialize_user(user),
            "profile": serialize_profile(profile_row),
            "progress": fetch_progress_codes(user["id"]),
        }
    )
