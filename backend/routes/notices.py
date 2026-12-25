"""Notice Intelligence API: PyMuPDF PDF upload, extraction & grounded Q&A."""

import json
from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from backend.auth_utils import get_current_user, login_required
from backend.db import get_db, log_activity
from backend.notice_engine import (
    PDFExtractionError,
    analyze_notice_pages,
    answer_notice_question,
    extract_pages_from_pdf,
)
from backend.validators import clean_str

notices_bp = Blueprint("notices_v2", __name__, url_prefix="/api/notices")


def _serialize_notice(row, include_pages: bool = False) -> dict:
    def _loads(raw, fallback):
        if not raw:
            return fallback
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return fallback

    pages = _loads(row["pages_json"], []) if "pages_json" in row.keys() else []
    payload = {
        "id": row["id"],
        "title": row["title"],
        "filename": row["filename"] if "filename" in row.keys() else "",
        "page_count": row["page_count"] if "page_count" in row.keys() else max(1, len(pages)),
        "category": row["category"],
        "priority": row["priority"],
        "deadline": row["deadline"],
        "department": row["department"],
        "eligibility": row["eligibility"],
        "actions": _loads(row["action_items_json"], []),
        "required_documents": _loads(row["required_documents_json"], []) if "required_documents_json" in row.keys() else [],
        "instructions": _loads(row["instructions_json"], []) if "instructions_json" in row.keys() else [],
        "verified": bool(row["verified"]) if "verified" in row.keys() else True,
        "is_sample": bool(row["is_sample"]),
        "created_at": row["created_at"],
    }
    if include_pages:
        payload["pages"] = pages
        payload["raw_text"] = row["raw_text"]
    return payload


@notices_bp.post("/upload")
def upload_pdf_notice():
    """Accept a multipart PDF upload, extract text with PyMuPDF, and persist with page citations."""
    user = get_current_user()
    if "file" not in request.files:
        return jsonify({"ok": False, "message": "Please attach a PDF file using the 'file' field."}), 400

    uploaded = request.files["file"]
    if not uploaded or not uploaded.filename:
        return jsonify({"ok": False, "message": "No file selected. Please choose a PDF document."}), 400

    safe_name = secure_filename(uploaded.filename) or "campus_notice.pdf"
    if not safe_name.lower().endswith(".pdf"):
        return jsonify({"ok": False, "message": "Only PDF files (.pdf) are supported for extraction."}), 400

    pdf_bytes = uploaded.read()
    try:
        pages = extract_pages_from_pdf(pdf_bytes)
    except PDFExtractionError as exc:
        return jsonify({"ok": False, "message": str(exc)}), 400

    fallback_title = safe_name.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").title()
    parsed = analyze_notice_pages(pages, fallback_title=fallback_title)

    # Extract deadline/eligibility ref objects for rich UI display
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO Uploaded_Notices (
            user_id, title, raw_text, filename, page_count, pages_json,
            category, priority, deadline, department, eligibility,
            action_items_json, required_documents_json, instructions_json,
            verified, is_sample
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0)
        """,
        (
            user["id"] if user else None,
            parsed["title"],
            parsed["raw_text"],
            safe_name,
            parsed["page_count"],
            json.dumps(parsed["pages"]),
            parsed["category"],
            parsed["priority"],
            parsed["deadline"],
            parsed["department"],
            parsed["eligibility"],
            json.dumps(parsed["action_items"]),
            json.dumps(parsed["required_documents"]),
            json.dumps(parsed["instructions"]),
        ),
    )
    notice_id = cursor.lastrowid
    db.commit()

    if user:
        log_activity(user["id"], "notice_upload", f"Uploaded PDF notice: {parsed['title']} ({parsed['page_count']} pages)")

    row = db.execute("SELECT * FROM Uploaded_Notices WHERE id = ?", (notice_id,)).fetchone()
    serialized = _serialize_notice(row, include_pages=True)
    serialized["deadline_refs"] = parsed["deadline_refs"]
    serialized["eligibility_refs"] = parsed["eligibility_refs"]

    return (
        jsonify(
            {
                "ok": True,
                "message": f"Extracted {parsed['page_count']} page(s) using PyMuPDF.",
                "notice": serialized,
            }
        ),
        201,
    )


@notices_bp.post("/analyze-text")
def analyze_text_notice():
    """Analyze pasted raw notice text and persist as a grounded single-page notice."""
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    raw_text = clean_str(data.get("raw_text"), 15000)
    if len(raw_text) < 15:
        return jsonify({"ok": False, "message": "Please paste at least 15 characters of notice text."}), 400

    parsed = analyze_notice_pages([{"page": 1, "text": raw_text}], fallback_title=clean_str(data.get("title"), 120))
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO Uploaded_Notices (
            user_id, title, raw_text, filename, page_count, pages_json,
            category, priority, deadline, department, eligibility,
            action_items_json, required_documents_json, instructions_json,
            verified, is_sample
        )
        VALUES (?, ?, ?, 'pasted_notice.txt', 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0)
        """,
        (
            user["id"] if user else None,
            parsed["title"],
            parsed["raw_text"],
            json.dumps(parsed["pages"]),
            parsed["category"],
            parsed["priority"],
            parsed["deadline"],
            parsed["department"],
            parsed["eligibility"],
            json.dumps(parsed["action_items"]),
            json.dumps(parsed["required_documents"]),
            json.dumps(parsed["instructions"]),
        ),
    )
    notice_id = cursor.lastrowid
    db.commit()

    if user:
        log_activity(user["id"], "notice_analyze", f"Analyzed notice text: {parsed['title']}")

    row = db.execute("SELECT * FROM Uploaded_Notices WHERE id = ?", (notice_id,)).fetchone()
    serialized = _serialize_notice(row, include_pages=True)
    serialized["deadline_refs"] = parsed["deadline_refs"]
    serialized["eligibility_refs"] = parsed["eligibility_refs"]

    return jsonify({"ok": True, "message": "Notice analyzed and saved.", "notice": serialized}), 201


def _can_access_notice(row, user) -> bool:
    """Allow access to sample notices, guest notices, or notices owned by the signed-in user."""
    if row["is_sample"]:
        return True
    if row["user_id"] is None:
        return True
    return user is not None and row["user_id"] == user["id"]


@notices_bp.get("/<int:notice_id>")
def get_notice(notice_id: int):
    user = get_current_user()
    db = get_db()
    row = db.execute("SELECT * FROM Uploaded_Notices WHERE id = ?", (notice_id,)).fetchone()
    if not row:
        return jsonify({"ok": False, "message": "Notice not found."}), 404
    if not _can_access_notice(row, user):
        return jsonify({"ok": False, "message": "You do not have permission to view this notice."}), 403
    parsed = analyze_notice_pages(
        json.loads(row["pages_json"] or "[]") if row["pages_json"] else [{"page": 1, "text": row["raw_text"]}]
    )
    serialized = _serialize_notice(row, include_pages=True)
    serialized["deadline_refs"] = parsed["deadline_refs"]
    serialized["eligibility_refs"] = parsed["eligibility_refs"]
    return jsonify({"ok": True, "notice": serialized})


@notices_bp.post("/<int:notice_id>/ask")
def ask_about_notice(notice_id: int):
    """Answer a question strictly grounded in the uploaded notice with source page citations."""
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    question = clean_str(data.get("question"), 400)
    language = "te" if str(data.get("language", "en")).lower() == "te" else "en"

    db = get_db()
    row = db.execute("SELECT * FROM Uploaded_Notices WHERE id = ?", (notice_id,)).fetchone()
    if not row:
        return jsonify({"ok": False, "message": "Uploaded notice not found."}), 404
    if not _can_access_notice(row, user):
        return jsonify({"ok": False, "message": "You do not have permission to query this notice."}), 403

    result = answer_notice_question(row, question, language=language)
    return jsonify(result), (200 if result.get("ok") else 400)
