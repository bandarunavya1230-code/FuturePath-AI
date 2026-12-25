"""End-to-end integration tests for Phase 4:
- PyMuPDF PDF upload, multi-page extraction & source page references
- Strictly grounded Notice Q&A (English & Telugu, plus unsupported refusal)
- Multilingual FuturePath AI Assistant (grounded in profile, roadmap, opportunities & notices)
- Consolidated Student Dashboard page & Chart.js summary API
"""

import io
import os
import tempfile
import unittest

import pymupdf

from backend import create_app
from backend.config import TestConfig


def _build_two_page_sample_pdf() -> bytes:
    """Generate a real 2-page PDF in memory using PyMuPDF for upload testing."""
    doc = pymupdf.open()

    p1 = doc.new_page()
    p1.insert_text(
        (50, 72),
        "SAMPLE CAMPUS CIRCULAR — TRAINING & PLACEMENT CELL\n"
        "Issued by: Training & Placement Cell\n"
        "Subject: Winter Software Engineering Assessment Drive\n"
        "All eligible B.Tech CSE, IT, and ECE 3rd Year and Final Year students\n"
        "with a minimum CGPA of 7.5 and no active backlogs may apply.\n"
        "Application Deadline: 28 January 2027, 5:00 PM IST.\n"
        "Venue: Auditorium Hall B for the mandatory orientation briefing.",
        fontsize=11,
    )

    p2 = doc.new_page()
    p2.insert_text(
        (50, 72),
        "Required Documents and Submission Instructions\n"
        "1. Upload your updated 1-page ATS resume (PDF format) to the portal.\n"
        "2. Attach your latest semester marksheet and bonafide certificate.\n"
        "3. Bring your college ID card on the assessment day.\n"
        "4. Complete online registration before the closing date.",
        fontsize=11,
    )

    data = doc.tobytes()
    doc.close()
    return data


class Phase4TestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_phase4.db")

        class IsolatedTestConfig(TestConfig):
            DATABASE_PATH = self.db_path

        self.app = create_app(IsolatedTestConfig)
        self.client = self.app.test_client()

        # Sign in as seeded demo student
        res = self.client.post(
            "/api/auth/login",
            json={"email": "ananya.verma@campus.edu", "password": "FuturePath@2026"},
        )
        self.assertEqual(res.status_code, 200)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_01_pdf_upload_extraction_and_page_references(self):
        # Reject non-PDF
        bad_ext = self.client.post(
            "/api/notices/upload",
            data={"file": (io.BytesIO(b"hello world"), "notes.txt")},
            content_type="multipart/form-data",
        )
        self.assertEqual(bad_ext.status_code, 400)

        # Reject fake PDF bytes
        fake_pdf = self.client.post(
            "/api/notices/upload",
            data={"file": (io.BytesIO(b"not a real pdf"), "fake.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(fake_pdf.status_code, 400)

        # Upload real 2-page PDF
        pdf_bytes = _build_two_page_sample_pdf()
        up = self.client.post(
            "/api/notices/upload",
            data={"file": (io.BytesIO(pdf_bytes), "winter_drive_sample.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(up.status_code, 201)
        notice = up.get_json()["notice"]
        self.assertEqual(notice["page_count"], 2)
        self.assertIn("28 January 2027", notice["deadline"])
        self.assertTrue(any(r["page"] == 1 for r in notice["deadline_refs"]))
        self.assertTrue(any(r["page"] == 1 for r in notice["eligibility_refs"]))
        self.assertTrue(any(r["page"] == 2 for r in notice["required_documents"]))
        self.assertTrue(any(r["page"] == 2 for r in notice["instructions"]))

        nid = notice["id"]

        # Grounded English Q&A (deadline on Page 1)
        q1 = self.client.post(
            f"/api/notices/{nid}/ask",
            json={"question": "What is the application deadline?", "language": "en"},
        ).get_json()
        self.assertTrue(q1["supported"])
        self.assertIn("Page 1", q1["answer"])
        self.assertIn("28 January 2027", q1["answer"])

        # Grounded Telugu Q&A (required documents on Page 2)
        q2 = self.client.post(
            f"/api/notices/{nid}/ask",
            json={"question": "అవసరమైన పత్రాలు ఏమిటి?", "language": "te"},
        ).get_json()
        self.assertTrue(q2["supported"])
        self.assertIn("Page 2", q2["answer"])

        # Unsupported questions MUST be clearly refused (including partial noise word "fee")
        for bad_q in (
            "What is the hostel bus route number?",
            "What is the parking fee for bicycles?",
        ):
            q3 = self.client.post(
                f"/api/notices/{nid}/ask",
                json={"question": bad_q, "language": "en"},
            ).get_json()
            self.assertFalse(q3["supported"], f"Should refuse unsupported query: {bad_q} -> {q3}")
            self.assertIn("not available", q3["answer"].lower())

    def test_02_multilingual_grounded_campus_assistant(self):
        # Upload PDF first so assistant can cite it
        pdf_bytes = _build_two_page_sample_pdf()
        self.client.post(
            "/api/notices/upload",
            data={"file": (io.BytesIO(pdf_bytes), "drive.pdf")},
            content_type="multipart/form-data",
        )

        # 1. Profile query (English)
        prof_q = self.client.post(
            "/api/assistant/chat",
            json={"question": "Show my profile and CGPA", "language": "en"},
        ).get_json()
        self.assertTrue(prof_q["grounded"])
        self.assertIn("Ananya Verma", prof_q["answer"])
        self.assertIn("8.4", prof_q["answer"])
        self.assertTrue(len(prof_q["sources"]) >= 1)

        # 2. Skill gap query (Telugu)
        te_gap = self.client.post(
            "/api/assistant/chat",
            json={"question": "నా నైపుణ్య లోటు ఏమిటి?", "language": "te"},
        ).get_json()
        self.assertTrue(te_gap["grounded"])
        self.assertEqual(te_gap["language"], "te")
        self.assertIn("నైపుణ్య", te_gap["answer"])
        self.assertIn("%", te_gap["answer"])

        # 3. Roadmap progress query
        rm_q = self.client.post(
            "/api/assistant/chat",
            json={"question": "Show my roadmap progress and next tasks", "language": "en"},
        ).get_json()
        self.assertTrue(rm_q["grounded"])
        self.assertIn("Roadmap Progress", rm_q["answer"])

        # 4. Uploaded notice query via FuturePath AI Assistant
        n_q = self.client.post(
            "/api/assistant/chat",
            json={"question": "When is the deadline for Winter Software Engineering Assessment Drive?", "language": "en"},
        ).get_json()
        self.assertTrue(n_q["grounded"])
        self.assertIn("Page 1", n_q["answer"])
        self.assertTrue(any("Page 1" in s for s in n_q["sources"]))

        # 5. Unsupported query refused honestly
        unsup = self.client.post(
            "/api/assistant/chat",
            json={"question": "What is the hostel cafeteria menu today?", "language": "en"},
        ).get_json()
        self.assertFalse(unsup["grounded"])
        self.assertIn("not available", unsup["answer"].lower())

    def test_03_dashboard_page_and_summary_api(self):
        page = self.client.get("/dashboard")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"chartSkills", page.data)
        self.assertIn(b"chartRoadmap", page.data)
        self.assertIn(b"chartOpportunities", page.data)
        self.assertIn(b"FuturePath AI", page.data)

        summary = self.client.get("/api/dashboard/summary")
        self.assertEqual(summary.status_code, 200)
        data = summary.get_json()
        self.assertTrue(data["ok"])
        self.assertTrue(data["authenticated"])
        self.assertEqual(data["welcome_name"], "Ananya")
        self.assertIn("skills", data["charts"])
        self.assertIn("roadmap", data["charts"])
        self.assertIn("opportunities", data["charts"])
        self.assertGreaterEqual(len(data["activities"]), 1)
        self.assertGreaterEqual(len(data["deadlines"]), 1)
        page.close()

    def test_04_private_notice_access_control(self):
        # Ananya uploads a private notice PDF
        pdf_bytes = _build_two_page_sample_pdf()
        up = self.client.post(
            "/api/notices/upload",
            data={"file": (io.BytesIO(pdf_bytes), "private_ananya.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(up.status_code, 201)
        private_id = up.get_json()["notice"]["id"]

        # Log out and register a different student
        self.client.post("/api/auth/logout")
        self.client.post(
            "/api/auth/register",
            json={
                "name": "Other Student",
                "email": "other.student@campus.edu",
                "password": "Password123",
                "confirm_password": "Password123",
            },
        )
        # Other student must be denied (403) reading or querying Ananya's private notice
        self.assertEqual(self.client.get(f"/api/notices/{private_id}").status_code, 403)
        self.assertEqual(
            self.client.post(
                f"/api/notices/{private_id}/ask",
                json={"question": "What is the deadline?", "language": "en"},
            ).status_code,
            403,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
