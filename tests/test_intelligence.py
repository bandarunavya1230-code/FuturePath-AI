"""Tests for the Phase 3 Student-to-Opportunity Intelligence Engine (TF-IDF + Cosine Similarity)."""

import os
import tempfile
import unittest

from backend import create_app
from backend.config import TestConfig


class IntelligenceEngineTestCase(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_intel.db")

        class IsolatedTestConfig(TestConfig):
            DATABASE_PATH = self.db_path

        self.app = create_app(IsolatedTestConfig)
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_01_required_career_goals_and_sample_opportunity_categories(self):
        goals_res = self.client.get("/api/career-goals")
        self.assertEqual(goals_res.status_code, 200)
        slugs = {g["slug"] for g in goals_res.get_json()["career_goals"]}
        required = {"ml", "datascientist", "fullstack", "software", "data"}
        self.assertTrue(required.issubset(slugs), f"Missing career goals: {required - slugs}")

        opps_res = self.client.get("/api/opportunities")
        self.assertEqual(opps_res.status_code, 200)
        opps = opps_res.get_json()["opportunities"]
        cats = {o["category"] for o in opps}
        for needed in ("Internship", "Scholarship", "Workshop", "Hackathon"):
            self.assertIn(needed, cats)
        for o in opps:
            self.assertTrue(o["is_sample"])
            self.assertIn("SAMPLE DATA", o["title"])

    def test_02_different_student_profiles_produce_tailored_rankings(self):
        # Profile A: AI/ML Student
        ml_res = self.client.post(
            "/api/intelligence/analyze",
            json={
                "career_goal_slug": "ml",
                "branch": "Data Science",
                "academic_year": "3rd Year",
                "cgpa": 8.7,
                "technical_skills": ["Python", "Statistics", "Machine Learning", "Deep Learning", "Feature Engineering", "MLOps & APIs"],
                "skill_proficiency": {
                    "Python": "Advanced",
                    "Machine Learning": "Advanced",
                    "Deep Learning": "Intermediate",
                    "Statistics": "Intermediate",
                    "Feature Engineering": "Intermediate",
                    "MLOps & APIs": "Beginner",
                },
                "career_interests": ["Machine Learning", "AI deployment"],
            },
        )
        self.assertEqual(ml_res.status_code, 200)
        ml_data = ml_res.get_json()
        ml_top_ids = [o["id"] for o in ml_data["opportunities"][:3]]
        self.assertIn("opp-5", ml_top_ids)  # ML & MLOps Workshop
        self.assertGreaterEqual(ml_data["skill_gap"]["skill_development_percentage"], 55)
        self.assertGreater(ml_data["skill_gap"]["tfidf_similarity"], 0)

        # Profile B: Full Stack Developer Student
        fs_res = self.client.post(
            "/api/intelligence/analyze",
            json={
                "career_goal_slug": "fullstack",
                "branch": "Computer Science",
                "academic_year": "Final Year",
                "cgpa": 8.2,
                "technical_skills": ["HTML & CSS", "JavaScript", "React / Next.js", "Node.js & APIs", "SQL & Databases", "Git & CI/CD"],
                "skill_proficiency": {
                    "HTML & CSS": "Advanced",
                    "JavaScript": "Advanced",
                    "React / Next.js": "Intermediate",
                    "Node.js & APIs": "Intermediate",
                    "SQL & Databases": "Intermediate",
                    "Git & CI/CD": "Intermediate",
                },
                "career_interests": ["Web Engineering", "APIs"],
            },
        )
        self.assertEqual(fs_res.status_code, 200)
        fs_data = fs_res.get_json()
        self.assertEqual(fs_data["opportunities"][0]["id"], "opp-1")  # Full-Stack Web Internship
        self.assertEqual(fs_data["opportunities"][0]["eligibility_status"], "Eligible")
        self.assertTrue(len(fs_data["opportunities"][0]["reasons"]) >= 2)
        self.assertIn("Testing & Security", fs_data["skill_gap"]["missing_skills"])

        # Profile C: First-year ECE student with lower CGPA
        jr_res = self.client.post(
            "/api/intelligence/analyze",
            json={
                "career_goal_slug": "software",
                "branch": "Electronics & ECE",
                "academic_year": "1st Year",
                "cgpa": 6.4,
                "technical_skills": ["Java / C++", "Data Structures & DSA"],
                "skill_proficiency": {"Java / C++": "Beginner", "Data Structures & DSA": "Beginner"},
            },
        )
        self.assertEqual(jr_res.status_code, 200)
        jr_opps = {o["id"]: o for o in jr_res.get_json()["opportunities"]}
        # High-bar final-year internships should flag missing eligibility criteria
        self.assertNotEqual(jr_opps["opp-7"]["eligibility_status"], "Eligible")
        self.assertTrue(any("CGPA" in m or "Year" in m for m in jr_opps["opp-7"]["missing_requirements"]))
        # Open campus workshop/hackathon should remain Eligible
        self.assertEqual(jr_opps["opp-6"]["eligibility_status"], "Eligible")

        # Profile D: Data Analyst Student
        da_res = self.client.post(
            "/api/intelligence/analyze",
            json={
                "career_goal_slug": "data",
                "branch": "Business & Analytics",
                "academic_year": "3rd Year",
                "cgpa": 8.0,
                "technical_skills": ["SQL & Databases", "Excel & Modeling", "Data Visualization", "Storytelling", "A/B Testing"],
                "career_interests": ["BI dashboards", "data storytelling"],
            },
        )
        self.assertEqual(da_res.status_code, 200)
        da_top_ids = [o["id"] for o in da_res.get_json()["opportunities"][:2]]
        self.assertIn("opp-9", da_top_ids)  # Data Storytelling & BI Hackathon

        # Print diagnostic comparison table for visibility in test output
        print("\n--- INTELLIGENCE ENGINE PROFILE COMPARISON ---")
        print(f"ML Student Top Match: {ml_data['opportunities'][0]['title']} ({ml_data['opportunities'][0]['matching_score']}%, TF-IDF {ml_data['opportunities'][0]['score_breakdown']['tfidf_similarity']}%)")
        print(f"FS Student Top Match: {fs_data['opportunities'][0]['title']} ({fs_data['opportunities'][0]['matching_score']}%, TF-IDF {fs_data['opportunities'][0]['score_breakdown']['tfidf_similarity']}%)")
        print(f"1st Yr ECE Top Match: {jr_res.get_json()['opportunities'][0]['title']} ({jr_res.get_json()['opportunities'][0]['matching_score']}%, Elig: {jr_res.get_json()['opportunities'][0]['eligibility_status']})")
        print(f"DA Student Top Match: {da_res.get_json()['opportunities'][0]['title']} ({da_res.get_json()['opportunities'][0]['matching_score']}%, TF-IDF {da_res.get_json()['opportunities'][0]['score_breakdown']['tfidf_similarity']}%)")

    def test_03_progress_updates_recalculate_skill_gaps_and_matches(self):
        # Register a student with only basic web skills
        self.client.post(
            "/api/auth/register",
            json={
                "name": "Kabir Mehta",
                "email": "kabir@campus.edu",
                "password": "Password123",
                "confirm_password": "Password123",
                "profile": {
                    "full_name": "Kabir Mehta",
                    "branch": "Computer Science",
                    "academic_year": "3rd Year",
                    "cgpa": 8.0,
                    "technical_skills": ["HTML & CSS", "JavaScript"],
                    "skill_proficiency": {"HTML & CSS": "Intermediate", "JavaScript": "Intermediate"},
                    "career_interests": ["Full stack web apps"],
                    "career_goal_slug": "fullstack",
                    "career_goals_text": "Learn backend APIs and React.",
                    "preferred_language": "English",
                    "learning_preferences": ["Hands-on Projects"],
                },
            },
        )

        before = self.client.get("/api/intelligence/analyze").get_json()
        pct_before = before["skill_gap"]["skill_development_percentage"]
        missing_before = set(before["skill_gap"]["missing_skills"])
        opp1_before = next(o for o in before["opportunities"] if o["id"] == "opp-1")["matching_score"]

        # Complete React (fs-3) and Node.js & APIs (fs-5) tasks in SQLite
        p1 = self.client.post("/api/progress", json={"task_code": "fs-3", "is_completed": True})
        self.assertEqual(p1.status_code, 200)
        p2 = self.client.post("/api/progress", json={"task_code": "fs-5", "is_completed": True})
        self.assertEqual(p2.status_code, 200)

        after = p2.get_json()["intelligence"]
        pct_after = after["skill_gap"]["skill_development_percentage"]
        missing_after = set(after["skill_gap"]["missing_skills"])
        opp1_after = next(o for o in after["opportunities"] if o["id"] == "opp-1")["matching_score"]

        print(f"\n--- PROGRESS RECALCULATION ---")
        print(f"Skill Dev %: {pct_before}% -> {pct_after}%")
        print(f"Missing Skills: {len(missing_before)} -> {len(missing_after)}")
        print(f"opp-1 Match Score: {opp1_before}% -> {opp1_after}%")

        self.assertGreater(pct_after, pct_before)
        self.assertNotIn("React / Next.js", missing_after)
        self.assertNotIn("Node.js & APIs", missing_after)
        self.assertGreater(opp1_after, opp1_before)
        self.assertIn("React / Next.js", after["skill_gap"]["progress_boosted_skills"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
