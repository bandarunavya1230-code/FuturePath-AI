"""Automated integration tests for the FuturePath AI Flask + SQLite backend."""

import os
import sqlite3
import tempfile
import unittest

from backend import create_app
from backend.config import TestConfig

EXPECTED_TABLES = {
    "Users",
    "Student_Profiles",
    "Skills",
    "Career_Goals",
    "Opportunities",
    "Opportunity_Requirements",
    "Learning_Tasks",
    "Student_Progress",
    "Uploaded_Notices",
}


class FuturePathAPITestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_futurepath.db")

        class IsolatedTestConfig(TestConfig):
            DATABASE_PATH = self.db_path

        self.app = create_app(IsolatedTestConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmpdir.cleanup()

    def _register_user(self, email="rohan.patel@campus.edu", with_profile=False):
        payload = {
            "name": "Rohan Patel",
            "email": email,
            "password": "Password123",
            "confirm_password": "Password123",
        }
        if with_profile:
            payload["profile"] = {
                "full_name": "Rohan Patel",
                "branch": "Computer Science",
                "academic_year": "3rd Year",
                "cgpa": 8.6,
                "technical_skills": ["Python", "SQL & Databases", "JavaScript"],
                "skill_proficiency": {
                    "Python": "Advanced",
                    "SQL & Databases": "Intermediate",
                    "JavaScript": "Beginner",
                },
                "career_interests": ["Backend Systems", "Applied AI"],
                "career_goal_slug": "fullstack",
                "career_goals_text": "Secure a product engineering internship by summer 2027.",
                "preferred_language": "Hindi",
                "learning_preferences": ["Hands-on Projects", "Interactive Labs"],
            }
        return self.client.post("/api/auth/register", json=payload)

    def test_01_all_nine_tables_and_sample_data_initialized(self):
        conn = sqlite3.connect(self.db_path)
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        }
        conn.close()
        self.assertTrue(EXPECTED_TABLES.issubset(tables), f"Missing tables: {EXPECTED_TABLES - tables}")

        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        counts = res.get_json()["tables"]
        for table in EXPECTED_TABLES:
            self.assertGreaterEqual(counts[table], 1, f"Expected sample data in {table}")

    def test_02_phase1_landing_page_and_assets_served(self):
        with self.client.get("/") as res:
            self.assertEqual(res.status_code, 200)
            self.assertIn(b"Your Campus Journey", res.data)
        for asset in ("/assets/js/api.js", "/assets/js/app.js", "/assets/css/styles.css"):
            with self.client.get(asset) as a_res:
                self.assertEqual(a_res.status_code, 200)

    def test_03_registration_validation_errors(self):
        bad_email = self.client.post(
            "/api/auth/register",
            json={"name": "A", "email": "not-an-email", "password": "weak"},
        )
        self.assertEqual(bad_email.status_code, 400)
        errors = bad_email.get_json()["errors"]
        self.assertIn("name", errors)
        self.assertIn("email", errors)
        self.assertIn("password", errors)

        mismatch = self.client.post(
            "/api/auth/register",
            json={
                "name": "Meera Nair",
                "email": "meera@campus.edu",
                "password": "Password123",
                "confirm_password": "Password999",
            },
        )
        self.assertEqual(mismatch.status_code, 400)
        self.assertIn("confirm_password", mismatch.get_json()["errors"])

    def test_04_register_hashes_password_and_persists_profile(self):
        res = self._register_user(with_profile=True)
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["user"]["email"], "rohan.patel@campus.edu")
        self.assertEqual(data["profile"]["preferred_language"], "Hindi")
        self.assertEqual(data["profile"]["skill_proficiency"]["Python"], "Advanced")

        # Confirm password is securely hashed in SQLite
        conn = sqlite3.connect(self.db_path)
        stored_hash = conn.execute(
            "SELECT password_hash FROM Users WHERE email = ?",
            ("rohan.patel@campus.edu",),
        ).fetchone()[0]
        conn.close()
        self.assertNotEqual(stored_hash, "Password123")
        self.assertNotIn("Password123", stored_hash)

        # Duplicate email rejected
        dup = self._register_user(with_profile=False)
        self.assertEqual(dup.status_code, 409)

        # Session cookie has HttpOnly
        set_cookie = res.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", set_cookie)

    def test_05_login_logout_and_protected_endpoints(self):
        # Unauthenticated profile request must be rejected
        self.assertEqual(self.client.get("/api/profile").status_code, 401)

        # Seeded demo student login
        bad = self.client.post(
            "/api/auth/login",
            json={"email": "ananya.verma@campus.edu", "password": "WrongPassword1"},
        )
        self.assertEqual(bad.status_code, 401)

        ok = self.client.post(
            "/api/auth/login",
            json={"email": "ananya.verma@campus.edu", "password": "FuturePath@2026"},
        )
        self.assertEqual(ok.status_code, 200)
        self.assertTrue(ok.get_json()["profile"]["is_sample"])

        me = self.client.get("/api/auth/me")
        self.assertTrue(me.get_json()["authenticated"])

        # Logout clears session
        out = self.client.post("/api/auth/logout")
        self.assertEqual(out.status_code, 200)
        self.assertFalse(self.client.get("/api/auth/me").get_json()["authenticated"])
        self.assertEqual(self.client.get("/api/profile").status_code, 401)

    def test_06_profile_create_update_patch_and_validation(self):
        # Register without initial profile
        reg = self._register_user(email="priya.k@campus.edu", with_profile=False)
        self.assertEqual(reg.status_code, 201)
        self.assertIsNone(reg.get_json()["profile"])

        # Invalid profile input rejected with field errors
        bad_prof = self.client.post(
            "/api/profile",
            json={
                "full_name": "Priya K",
                "branch": "Data Science",
                "academic_year": "10th Year",
                "cgpa": 12.5,
                "skill_proficiency": {"Python": "Ninja"},
                "preferred_language": "Klingon",
            },
        )
        self.assertEqual(bad_prof.status_code, 400)
        errs = bad_prof.get_json()["errors"]
        self.assertIn("academic_year", errs)
        self.assertIn("cgpa", errs)
        self.assertIn("skill_proficiency", errs)
        self.assertIn("preferred_language", errs)

        # Create profile
        created = self.client.post(
            "/api/profile",
            json={
                "full_name": "Priya Kulkarni",
                "branch": "Data Science",
                "academic_year": "2nd Year",
                "cgpa": 8.9,
                "technical_skills": ["Python", "SQL & Databases"],
                "skill_proficiency": {"Python": "Intermediate", "SQL & Databases": "Beginner"},
                "career_interests": ["Analytics", "Forecasting"],
                "career_goal_slug": "data",
                "career_goals_text": "Build 3 public analytics dashboards.",
                "preferred_language": "English",
                "learning_preferences": ["Visual Roadmaps", "Hands-on Projects"],
            },
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.get_json()["profile"]["branch"], "Data Science")

        # Duplicate POST returns 409
        dup_post = self.client.post(
            "/api/profile",
            json={"full_name": "Priya Kulkarni", "branch": "DS", "academic_year": "2nd Year"},
        )
        self.assertEqual(dup_post.status_code, 409)

        # Full update via PUT
        updated = self.client.put(
            "/api/profile",
            json={
                "full_name": "Priya Kulkarni",
                "branch": "Computer Science",
                "academic_year": "3rd Year",
                "cgpa": 9.1,
                "technical_skills": ["Python", "SQL & Databases", "Machine Learning"],
                "skill_proficiency": {
                    "Python": "Advanced",
                    "SQL & Databases": "Intermediate",
                    "Machine Learning": "Intermediate",
                },
                "career_interests": ["Machine Learning", "Data Engineering"],
                "career_goal_slug": "ml",
                "career_goals_text": "Publish an undergraduate ML research paper.",
                "preferred_language": "Marathi",
                "learning_preferences": ["Interactive Labs", "Peer Study Groups"],
            },
        )
        self.assertEqual(updated.status_code, 200)
        prof = updated.get_json()["profile"]
        self.assertEqual(prof["branch"], "Computer Science")
        self.assertEqual(prof["career_goal_slug"], "ml")
        self.assertEqual(prof["preferred_language"], "Marathi")
        self.assertEqual(prof["skill_proficiency"]["Python"], "Advanced")

        # Partial update via PATCH
        patched = self.client.patch(
            "/api/profile",
            json={"preferred_language": "Telugu", "career_goals_text": "Win national hackathon."},
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.get_json()["profile"]["preferred_language"], "Telugu")
        self.assertEqual(patched.get_json()["profile"]["branch"], "Computer Science")

    def test_07_opportunities_progress_and_notices_apis(self):
        opps = self.client.get("/api/opportunities?category=Scholarship")
        self.assertEqual(opps.status_code, 200)
        items = opps.get_json()["opportunities"]
        self.assertGreaterEqual(len(items), 1)
        self.assertTrue(all(o["category"] == "Scholarship" for o in items))

        # Login to save progress and notice
        self.client.post(
            "/api/auth/login",
            json={"email": "ananya.verma@campus.edu", "password": "FuturePath@2026"},
        )
        prog = self.client.post(
            "/api/progress",
            json={"task_code": "fs-3", "is_completed": True, "notes": "Completed dashboard"},
        )
        self.assertEqual(prog.status_code, 200)
        self.assertTrue(prog.get_json()["progress"]["fs-3"])

        notice = self.client.post(
            "/api/notices",
            json={
                "title": "Test Campus Workshop Notice",
                "raw_text": "Workshop on Cloud APIs. Deadline: 20 January 2027.",
                "category": "Campus Notice",
                "priority": "Actionable",
                "deadline": "20 January 2027",
                "department": "CSE Dept",
                "eligibility": "All CSE students",
                "actions": ["Register online before deadline."],
            },
        )
        self.assertEqual(notice.status_code, 201)
        listed = self.client.get("/api/notices").get_json()["notices"]
        self.assertTrue(any(n["title"] == "Test Campus Workshop Notice" for n in listed))


if __name__ == "__main__":
    unittest.main(verbosity=2)
