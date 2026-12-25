"""REST API routes for the Student-to-Opportunity Intelligence Engine."""

from flask import Blueprint, jsonify, request

from backend.auth_utils import get_current_user
from backend.intelligence import run_intelligence_engine
from backend.validators import clean_str, normalize_string_list

intelligence_bp = Blueprint("intelligence", __name__, url_prefix="/api/intelligence")


def _extract_overrides(data: dict) -> dict:
    overrides = {}
    if data.get("career_goal_slug"):
        overrides["career_goal_slug"] = clean_str(data["career_goal_slug"], 60).lower()
    if "skills" in data or "technical_skills" in data:
        raw_skills = data.get("skills", data.get("technical_skills"))
        overrides["skills_override"] = normalize_string_list(raw_skills, max_items=35)
    if isinstance(data.get("skill_proficiency"), dict):
        overrides["proficiency_override"] = data["skill_proficiency"]
    if "branch" in data and data["branch"]:
        overrides["branch_override"] = clean_str(data["branch"], 100)
    if "academic_year" in data and data["academic_year"]:
        overrides["year_override"] = clean_str(data["academic_year"], 40)
    if "cgpa" in data:
        val = data["cgpa"]
        if val in (None, ""):
            overrides["cgpa_override"] = None
        else:
            try:
                overrides["cgpa_override"] = float(val)
            except (TypeError, ValueError):
                pass
    if "career_interests" in data:
        overrides["interests_override"] = normalize_string_list(data["career_interests"])
    if "career_goals_text" in data:
        overrides["goals_text_override"] = clean_str(data["career_goals_text"], 600)
    if isinstance(data.get("completed_tasks"), list):
        overrides["completed_tasks_override"] = {
            str(code).strip() for code in data["completed_tasks"] if str(code).strip()
        }
    return overrides


@intelligence_bp.route("/analyze", methods=["GET", "POST"])
def analyze():
    """Run full AI Skill Gap Analysis + Opportunity Matching + Personalized Roadmap."""
    user = get_current_user()
    data = request.get_json(silent=True) if request.method == "POST" else {}
    if not isinstance(data, dict):
        data = {}

    overrides = _extract_overrides(data)
    if request.args.get("career_goal_slug"):
        overrides["career_goal_slug"] = clean_str(request.args.get("career_goal_slug"), 60).lower()

    result = run_intelligence_engine(
        user_id=user["id"] if user else None,
        **overrides,
    )
    return jsonify(result)


@intelligence_bp.get("/skill-gap")
def skill_gap():
    user = get_current_user()
    slug = clean_str(request.args.get("career_goal_slug"), 60).lower() or None
    result = run_intelligence_engine(user_id=user["id"] if user else None, career_goal_slug=slug)
    return jsonify(
        {
            "ok": True,
            "engine": result["engine"],
            "skill_gap": result["skill_gap"],
        }
    )


@intelligence_bp.get("/recommendations")
def recommendations():
    user = get_current_user()
    slug = clean_str(request.args.get("career_goal_slug"), 60).lower() or None
    category = clean_str(request.args.get("category"), 40).lower()
    result = run_intelligence_engine(user_id=user["id"] if user else None, career_goal_slug=slug)
    opps = result["opportunities"]
    if category and category != "all":
        opps = [o for o in opps if o["category"].lower() == category]
    return jsonify(
        {
            "ok": True,
            "engine": result["engine"],
            "data_notice": result["data_notice"],
            "opportunities": opps,
        }
    )
