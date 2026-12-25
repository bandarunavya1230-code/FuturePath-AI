"""Input validation helpers returning meaningful, field-level errors."""

import re

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")

VALID_PROFICIENCY_LEVELS = {"Beginner", "Intermediate", "Advanced", "Expert"}
VALID_ACADEMIC_YEARS = {
    "1st Year",
    "2nd Year",
    "3rd Year",
    "Final Year",
    "Postgraduate",
}
VALID_LANGUAGES = {
    "English",
    "Hindi",
    "Telugu",
    "Tamil",
    "Kannada",
    "Marathi",
    "Bengali",
    "Malayalam",
    "Other",
}
VALID_LEARNING_PREFERENCES = {
    "Hands-on Projects",
    "Interactive Labs",
    "Video Tutorials",
    "Reading & Notes",
    "Visual Roadmaps",
    "Peer Study Groups",
}


def clean_str(value, max_len=200) -> str:
    if value is None:
        return ""
    return str(value).strip()[:max_len]


def normalize_string_list(value, max_items=25, item_max_len=80) -> list[str]:
    """Accept either a list of strings or a comma-separated string."""
    if value is None:
        return []
    if isinstance(value, str):
        raw_items = [part.strip() for part in value.split(",")]
    elif isinstance(value, list):
        raw_items = [str(item).strip() for item in value if item is not None]
    else:
        return []

    seen = set()
    cleaned = []
    for item in raw_items:
        trimmed = item[:item_max_len]
        key = trimmed.lower()
        if trimmed and key not in seen:
            seen.add(key)
            cleaned.append(trimmed)
        if len(cleaned) >= max_items:
            break
    return cleaned


def validate_registration(data: dict) -> tuple[dict, dict]:
    errors = {}
    name = clean_str(data.get("name"), 120)
    email = clean_str(data.get("email"), 160).lower()
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password")

    if len(name) < 2:
        errors["name"] = "Please enter your full name (at least 2 characters)."

    if not email or not EMAIL_REGEX.match(email):
        errors["email"] = "Please enter a valid campus email address."

    if not isinstance(password, str) or len(password) < 8:
        errors["password"] = "Password must be at least 8 characters long."
    elif not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        errors["password"] = "Password must include at least one letter and one number."

    if confirm_password is not None and password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."

    return {"name": name, "email": email, "password": password}, errors


def validate_login(data: dict) -> tuple[dict, dict]:
    errors = {}
    email = clean_str(data.get("email"), 160).lower()
    password = data.get("password") or ""
    remember = bool(data.get("remember", True))

    if not email or not EMAIL_REGEX.match(email):
        errors["email"] = "Please enter a valid email address."

    if not isinstance(password, str) or not password:
        errors["password"] = "Please enter your password."

    return {"email": email, "password": password, "remember": remember}, errors


def validate_profile(data: dict, partial: bool = False) -> tuple[dict, dict]:
    """Validate student profile fields; returns (cleaned_data, errors)."""
    errors = {}
    cleaned = {}

    # Name
    if not partial or "full_name" in data or "name" in data:
        raw_name = data.get("full_name", data.get("name"))
        full_name = clean_str(raw_name, 120)
        if len(full_name) < 2:
            errors["full_name"] = "Full name must be at least 2 characters."
        cleaned["full_name"] = full_name

    # Branch
    if not partial or "branch" in data:
        branch = clean_str(data.get("branch"), 100)
        if len(branch) < 2:
            errors["branch"] = "Please select or enter your branch / major."
        cleaned["branch"] = branch

    # Academic Year
    if not partial or "academic_year" in data:
        year = clean_str(data.get("academic_year"), 40)
        if year not in VALID_ACADEMIC_YEARS:
            errors["academic_year"] = (
                "Academic year must be one of: " + ", ".join(sorted(VALID_ACADEMIC_YEARS)) + "."
            )
        cleaned["academic_year"] = year

    # CGPA (optional)
    if "cgpa" in data:
        raw_cgpa = data.get("cgpa")
        if raw_cgpa in (None, ""):
            cleaned["cgpa"] = None
        else:
            try:
                val = float(raw_cgpa)
                if val < 0 or val > 10:
                    errors["cgpa"] = "CGPA must be between 0.0 and 10.0."
                else:
                    cleaned["cgpa"] = round(val, 2)
            except (TypeError, ValueError):
                errors["cgpa"] = "CGPA must be a valid number."

    # Technical skills
    if not partial or "technical_skills" in data:
        cleaned["technical_skills"] = normalize_string_list(
            data.get("technical_skills"), max_items=30, item_max_len=60
        )

    # Skill proficiency map
    if not partial or "skill_proficiency" in data:
        raw_prof = data.get("skill_proficiency")
        prof_map = {}
        if raw_prof is None:
            prof_map = {}
        elif isinstance(raw_prof, dict):
            for skill_name, level in raw_prof.items():
                sk = clean_str(skill_name, 60)
                lv = clean_str(level, 30).title()
                if not sk:
                    continue
                if lv not in VALID_PROFICIENCY_LEVELS:
                    errors["skill_proficiency"] = (
                        f"Invalid proficiency '{lv}' for '{sk}'. "
                        "Use Beginner, Intermediate, Advanced, or Expert."
                    )
                    break
                prof_map[sk] = lv
        else:
            errors["skill_proficiency"] = "Skill proficiency must be an object mapping skill names to levels."
        cleaned["skill_proficiency"] = prof_map

    # Ensure every selected technical skill has a proficiency entry (default Intermediate)
    if "technical_skills" in cleaned and "skill_proficiency" in cleaned:
        for skill in cleaned["technical_skills"]:
            cleaned["skill_proficiency"].setdefault(skill, "Intermediate")

    # Career interests
    if not partial or "career_interests" in data:
        cleaned["career_interests"] = normalize_string_list(
            data.get("career_interests"), max_items=15, item_max_len=60
        )

    # Career goal slug / id + free-text goals
    if "career_goal_slug" in data:
        cleaned["career_goal_slug"] = clean_str(data.get("career_goal_slug"), 60).lower()
    if "career_goal_id" in data:
        cleaned["career_goal_id"] = data.get("career_goal_id")
    if not partial or "career_goals_text" in data or "career_goals" in data:
        cleaned["career_goals_text"] = clean_str(
            data.get("career_goals_text", data.get("career_goals")), 600
        )

    # Preferred language
    if not partial or "preferred_language" in data:
        lang = clean_str(data.get("preferred_language") or "English", 40)
        if lang not in VALID_LANGUAGES:
            errors["preferred_language"] = (
                "Unsupported language. Choose from: " + ", ".join(sorted(VALID_LANGUAGES)) + "."
            )
        cleaned["preferred_language"] = lang

    # Learning preferences
    if not partial or "learning_preferences" in data:
        prefs = normalize_string_list(
            data.get("learning_preferences"), max_items=10, item_max_len=60
        )
        invalid = [p for p in prefs if p not in VALID_LEARNING_PREFERENCES]
        if invalid:
            errors["learning_preferences"] = (
                f"Unknown learning preference(s): {', '.join(invalid)}."
            )
        cleaned["learning_preferences"] = prefs

    # Bio (optional)
    if "bio" in data:
        cleaned["bio"] = clean_str(data.get("bio"), 500)

    return cleaned, errors
