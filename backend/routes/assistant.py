"""Grounded Multilingual Campus Assistant API (English & Telugu)."""

from flask import Blueprint, jsonify, request

from backend.assistant_engine import ask_campus_assistant
from backend.auth_utils import get_current_user
from backend.validators import clean_str

assistant_bp = Blueprint("assistant", __name__, url_prefix="/api/assistant")


@assistant_bp.post("/chat")
def chat():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    question = clean_str(data.get("question") or data.get("message"), 500)
    language = "te" if str(data.get("language", "en")).lower() == "te" else "en"
    goal_slug = clean_str(data.get("career_goal_slug"), 60).lower() or None

    result = ask_campus_assistant(
        question=question,
        user_id=user["id"] if user else None,
        language=language,
        career_goal_slug=goal_slug,
    )
    status = 200 if result.get("ok") else 400
    return jsonify(result), status
