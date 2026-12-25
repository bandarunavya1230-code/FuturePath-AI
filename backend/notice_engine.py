"""Notice Intelligence Engine powered by PyMuPDF (`pymupdf`).

Capabilities:
- Safe PDF text extraction page-by-page with page count & format checks.
- Structured identification of deadlines, eligibility criteria, instructions,
  and required documents — EVERY item retains its exact source page number.
- Strictly grounded question answering over uploaded notices with source page
  references. Never invents unsupported facts.
"""

import json
import re

import pymupdf

MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_PDF_PAGES = 30

DATE_PATTERN = re.compile(
    r"\b(\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December|"
    r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[.,]?\s+\d{4}(?:[,\s]+\d{1,2}:\d{2}\s*(?:AM|PM)(?:\s*IST)?)?|"
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b",
    re.IGNORECASE,
)

DEADLINE_KEYWORDS = re.compile(
    r"(deadline|last date|due date|submit(?:ted)? by|on or before|closes? on|closing date|before\s+\d|extended till)",
    re.IGNORECASE,
)

ELIGIBILITY_KEYWORDS = re.compile(
    r"(eligib|cgpa|gpa|percentage|backlog|b\.?tech|m\.?tech|b\.?sc|m\.?sc|mca|bba|mba|"
    r"semester|final[- ]year|pre[- ]final|year(?:s)?\s+\d|\d(?:st|nd|rd|th)\s+year|branch|students\s+enrolled|open\s+to)",
    re.IGNORECASE,
)

DOC_KEYWORDS = re.compile(
    r"(resume|cv|marksheet|mark sheet|transcript|grade sheet|certificate|income\s+(?:proof|certificate)|"
    r"fee\s+receipt|id\s+card|identity|passbook|bank\s+details|photograph|photo|noc|bonafide|"
    r"portfolio|pitch\s+deck|proposal|letter\s+of\s+recommendation|lor|aadhaar|pan\s+card)",
    re.IGNORECASE,
)

INSTRUCTION_KEYWORDS = re.compile(
    r"(upload|submit|register|fill|attend|complete|send|email|report|bring|attach|verify|login|log in|must|mandatory|required to)",
    re.IGNORECASE,
)

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "to", "of", "in", "on", "at",
    "for", "from", "by", "with", "as", "or", "and", "that", "this", "it", "what", "when",
    "where", "who", "which", "how", "do", "does", "did", "can", "about", "tell", "me",
    "please", "give", "show", "notice", "pdf", "document", "circular", "have", "has",
}


class PDFExtractionError(ValueError):
    """Raised when an uploaded file cannot be safely parsed as a readable PDF."""


def extract_pages_from_pdf(pdf_bytes: bytes) -> list[dict]:
    """Extract clean text page-by-page using PyMuPDF."""
    if not pdf_bytes:
        raise PDFExtractionError("The uploaded file is empty.")
    if len(pdf_bytes) > MAX_PDF_BYTES:
        raise PDFExtractionError("PDF file exceeds the 5 MB upload limit.")
    if not pdf_bytes.lstrip().startswith(b"%PDF-"):
        raise PDFExtractionError("Invalid file format. Please upload a valid PDF document.")

    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFExtractionError(f"Could not open PDF document: {exc}") from exc

    try:
        if doc.is_encrypted:
            raise PDFExtractionError("Password-protected PDFs are not supported. Please upload an unlocked PDF.")
        if doc.page_count == 0:
            raise PDFExtractionError("The PDF contains zero pages.")
        if doc.page_count > MAX_PDF_PAGES:
            raise PDFExtractionError(f"PDF has {doc.page_count} pages (maximum supported is {MAX_PDF_PAGES}).")

        pages = []
        for idx in range(doc.page_count):
            page_text = doc[idx].get_text("text") or ""
            # Normalize excessive whitespace while preserving line breaks
            lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in page_text.splitlines()]
            cleaned = "\n".join(ln for ln in lines if ln)
            pages.append({"page": idx + 1, "text": cleaned})

        total_chars = sum(len(p["text"]) for p in pages)
        if total_chars < 15:
            raise PDFExtractionError(
                "No readable text was found inside this PDF (it may be a scanned image without OCR text)."
            )
        return pages
    finally:
        doc.close()


def _split_lines_with_pages(pages: list[dict]) -> list[dict]:
    items = []
    for p in pages:
        for line in (p.get("text") or "").splitlines():
            stripped = line.strip()
            if len(stripped) >= 4:
                items.append({"page": p["page"], "text": stripped})
    return items


def _dedupe_refs(refs: list[dict], limit: int = 8) -> list[dict]:
    seen = set()
    out = []
    for item in refs:
        key = (item["page"], item["text"].lower()[:80])
        if key not in seen:
            seen.add(key)
            out.append(item)
        if len(out) >= limit:
            break
    return out


def analyze_notice_pages(pages: list[dict], fallback_title: str = "") -> dict:
    """Extract structured facts with exact source page references from PDF/text pages."""
    lines = _split_lines_with_pages(pages)
    full_text = "\n\n".join(p["text"] for p in pages if p.get("text"))
    lower_full = full_text.lower()

    # Category & priority detection
    if re.search(r"placement|recruit|drive|interview|ctc|package|internship", lower_full):
        category = "Placement Drive"
    elif re.search(r"scholarship|grant|stipend|merit-cum-means|financial aid|fee waiver", lower_full):
        category = "Scholarship"
    elif re.search(r"hackathon|pitch|sprint|prize pool|innovation challenge", lower_full):
        category = "Hackathon"
    elif re.search(r"workshop|bootcamp|seminar|webinar|training session", lower_full):
        category = "Workshop"
    elif re.search(r"exam|mid-sem|end-sem|timetable|assessment|viva|hall ticket", lower_full):
        category = "Examination"
    else:
        category = "Campus Notice"

    if re.search(r"mandatory|urgent|final call|strictly|last date|deadline", lower_full):
        priority = "High Priority"
    elif re.search(r"open|invited|register|apply|renewal", lower_full):
        priority = "Actionable"
    else:
        priority = "Standard"

    # Title / Subject
    title = ""
    for item in lines:
        m = re.match(r"^(?:subject|title|notice)\s*[:\-]\s*(.+)", item["text"], re.IGNORECASE)
        if m:
            title = m.group(1).strip()
            break
    if not title:
        title = fallback_title or next(
            (ln["text"] for ln in lines if len(ln["text"]) >= 12 and not ln["text"].isupper()),
            lines[0]["text"] if lines else "Uploaded Campus Notice",
        )
    title = title[:160]

    # Department
    department = "Campus Administration"
    for item in lines:
        m = re.match(
            r"^(?:issued by|office of the|department of|from)\s*[:\-]?\s*(.+)",
            item["text"],
            re.IGNORECASE,
        )
        if m:
            department = m.group(1).strip()[:120]
            break

    # Deadlines with source page refs
    deadline_refs = []
    for item in lines:
        if DEADLINE_KEYWORDS.search(item["text"]) or DATE_PATTERN.search(item["text"]):
            if DEADLINE_KEYWORDS.search(item["text"]):
                deadline_refs.append({"page": item["page"], "text": item["text"][:220]})
    if not deadline_refs:
        for item in lines:
            if DATE_PATTERN.search(item["text"]) and "date:" not in item["text"].lower()[:10]:
                deadline_refs.append({"page": item["page"], "text": item["text"][:220]})
    deadline_refs = _dedupe_refs(deadline_refs, limit=6)
    primary_deadline = deadline_refs[0]["text"] if deadline_refs else "Not specified in notice"
    if deadline_refs:
        dm = DATE_PATTERN.search(deadline_refs[0]["text"])
        if dm:
            primary_deadline = dm.group(1)

    # Eligibility with source page refs
    eligibility_refs = [
        {"page": item["page"], "text": item["text"][:240]}
        for item in lines
        if ELIGIBILITY_KEYWORDS.search(item["text"])
    ]
    eligibility_refs = _dedupe_refs(eligibility_refs, limit=6)
    primary_eligibility = (
        eligibility_refs[0]["text"]
        if eligibility_refs
        else "Not explicitly specified in notice"
    )

    # Required Documents with source page refs
    document_refs = [
        {"page": item["page"], "text": item["text"][:220]}
        for item in lines
        if DOC_KEYWORDS.search(item["text"])
    ]
    document_refs = _dedupe_refs(document_refs, limit=8)

    # Instructions / Action Items with source page refs
    instruction_refs = []
    for item in lines:
        t = item["text"]
        is_bullet = bool(re.match(r"^(?:\d+[.)]|[-•*])\s+", t))
        if is_bullet or INSTRUCTION_KEYWORDS.search(t):
            cleaned_t = re.sub(r"^(?:\d+[.)]|[-•*])\s+", "", t).strip()
            if len(cleaned_t) >= 12:
                instruction_refs.append({"page": item["page"], "text": cleaned_t[:240]})
    instruction_refs = _dedupe_refs(instruction_refs, limit=8)

    return {
        "title": title,
        "raw_text": full_text,
        "page_count": len(pages),
        "pages": pages,
        "category": category,
        "priority": priority,
        "department": department,
        "deadline": primary_deadline,
        "deadline_refs": deadline_refs,
        "eligibility": primary_eligibility,
        "eligibility_refs": eligibility_refs,
        "required_documents": document_refs,
        "instructions": instruction_refs,
        "action_items": [f"{r['text']} (Page {r['page']})" for r in instruction_refs[:5]],
    }


def _tokenize(text: str) -> list[str]:
    return [
        w for w in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(w) >= 2 and w not in STOPWORDS
    ]


def _detect_telugu(text: str) -> bool:
    return bool(re.search(r"[\u0C00-\u0C7F]", text or ""))


def _translate_intent_keywords(question: str) -> list[str]:
    """Map Telugu question terms (and narrow English synonyms) for PDF grounding."""
    extras = []
    q = question or ""
    q_low = q.lower()
    if any(k in q for k in ("గడువు", "చివరి తేదీ", "తేదీ")) or any(
        k in q_low for k in ("deadline", "last date", "due date", "closing date")
    ):
        extras += ["deadline", "last date", "due", "closing"]
    if any(k in q for k in ("అర్హత", "సిజిపిఎ", "బ్రాంచ్")) or any(
        k in q_low for k in ("eligible", "eligibility")
    ):
        extras += ["eligible", "eligibility", "cgpa", "branch"]
    if any(k in q for k in ("పత్రాలు", "డాక్యుమెంట్లు", "సర్టిఫికెట్")) or any(
        k in q_low for k in ("document", "documents")
    ):
        extras += ["resume", "marksheet", "transcript", "certificate", "receipt", "document", "income", "id", "passbook"]
    if any(k in q for k in ("సూచనలు", "ఏమి చేయాలి", "ఎలా దరఖాస్తు")):
        extras += ["upload", "submit", "register", "portal", "attend", "verify", "mandatory"]
    if any(k in q for k in ("స్టైఫండ్", "డబ్బు", "స్కాలర్‌షిప్ మొత్తం")):
        extras += ["stipend", "grant", "prize", "amount", "fee"]
    if any(k in q for k in ("ఎక్కడ", "వేదిక", "సమయం")):
        extras += ["hall", "auditorium", "block", "portal", "online", "venue", "room"]
    return extras


def answer_notice_question(notice_row, question: str, language: str = "en") -> dict:
    """Strictly grounded Q&A over a single uploaded notice with page citations.

    Never fabricates unsupported information.
    """
    use_te = language == "te" or _detect_telugu(question)
    q = (question or "").strip()
    if len(q) < 2:
        return {
            "ok": False,
            "supported": False,
            "language": "te" if use_te else "en",
            "answer": (
                "దయచేసి నోటీసుపై మీ ప్రశ్నను నమోదు చేయండి."
                if use_te
                else "Please enter a question about the uploaded notice."
            ),
            "citations": [],
        }

    try:
        pages = json.loads(notice_row["pages_json"] or "[]")
    except (TypeError, ValueError):
        pages = []
    if not pages and notice_row["raw_text"]:
        pages = [{"page": 1, "text": notice_row["raw_text"]}]

    # Collect searchable lines/sentences with exact page numbers
    segments = []
    for p in pages:
        for line in (p.get("text") or "").splitlines():
            clean = line.strip()
            if len(clean) >= 6:
                segments.append({"page": int(p["page"]), "text": clean})

    direct_tokens = set(_tokenize(q))
    synonym_tokens = set(_translate_intent_keywords(q))
    # Remove single-word generic noise from direct tokens if synonyms also exist
    all_terms = direct_tokens | synonym_tokens

    if not segments or not all_terms:
        return {
            "ok": True,
            "supported": False,
            "language": "te" if use_te else "en",
            "answer": (
                "అప్‌లోడ్ చేసిన నోటీసులో ఈ ప్రశ్నకు మద్దతు ఇచ్చే సమాచారం అందుబాటులో లేదు."
                if use_te
                else "This information is not available in the uploaded notice."
            ),
            "citations": [],
        }

    scored = []
    for seg in segments:
        seg_lower = seg["text"].lower()
        seg_tokens = set(_tokenize(seg["text"]))
        direct_hits = sum(1 for term in direct_tokens if term in seg_tokens)
        synonym_hits = sum(1 for term in synonym_tokens if term not in direct_tokens and term in seg_tokens)

        # For English queries, require at least one DIRECT token match from the actual question
        # so synonym expansion never invents false positives on unrelated queries (e.g. "parking fee").
        if not use_te and direct_tokens and direct_hits == 0:
            continue

        # Also boost exact substring matches of multi-character direct tokens
        exact_phrase_bonus = sum(
            0.5 for term in direct_tokens if len(term) >= 4 and term in seg_lower
        )
        score = (direct_hits * 2.0) + (synonym_hits * 0.9) + exact_phrase_bonus

        # Require higher confidence for multi-word English queries that don't share the core noun
        min_threshold = 2.0 if (not use_te and direct_tokens) else 0.9
        if score >= min_threshold:
            scored.append((score, seg))

    scored.sort(key=lambda pair: -pair[0])
    top_refs = _dedupe_refs([seg for _, seg in scored], limit=3)

    if not top_refs:
        return {
            "ok": True,
            "supported": False,
            "language": "te" if use_te else "en",
            "answer": (
                f"'{notice_row['title']}' నోటీసులో ఈ ప్రశ్నకు సంబంధించిన సమాచారం కనుగొనబడలేదు. ఊహించిన సమాధానాలను ఇవ్వడం లేదు."
                if use_te
                else f"This information is not available in '{notice_row['title']}'. I do not generate unsupported answers outside the uploaded notice text."
            ),
            "citations": [],
        }

    lines_formatted = "\n".join(f"• {r['text']} (Page {r['page']})" for r in top_refs)
    if use_te:
        answer = (
            f"అప్‌లోడ్ చేసిన నోటీసు ('{notice_row['title']}') ఆధారంగా కనుగొనబడిన వివరాలు:\n"
            f"{lines_formatted}"
        )
    else:
        answer = (
            f"Based strictly on '{notice_row['title']}':\n"
            f"{lines_formatted}"
        )

    return {
        "ok": True,
        "supported": True,
        "language": "te" if use_te else "en",
        "answer": answer,
        "citations": top_refs,
    }
