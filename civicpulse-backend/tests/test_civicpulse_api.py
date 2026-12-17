import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.services.ai_engine import ExistingGrievanceSnippet, analyze_grievance_text


class TestAiEngineUnit(unittest.TestCase):
    def test_distressed_safety_classification_and_duplicates(self) -> None:
        existing = [
            ExistingGrievanceSnippet(
                id="CP-2026-1001",
                title="Severe drinking water contamination near Katpadi pipeline",
                description="Muddy foul-smelling tap water causing stomach illness near Katpadi underpass.",
                ward_name="Ward 12 — Katpadi Junction",
                category_name="Water Supply",
                location="3rd Cross Street",
                status="In Progress",
            )
        ]
        res = analyze_grievance_text(
            title="Muddy contaminated tap water near Katpadi underpass",
            description="Tap water is foul-smelling and contaminated for 3 days, children having stomach illness. Immediate help!",
            ward_name="Ward 12 — Katpadi Junction",
            existing_items=existing,
        )
        self.assertEqual(res["predicted_category"], "Water Supply")
        self.assertEqual(res["sentiment"], "Distressed")
        self.assertEqual(res["urgency"], "Critical")
        self.assertGreaterEqual(res["priority_score"], 82)
        self.assertTrue(len(res["explainability_signals"]) >= 4)
        self.assertTrue(len(res["action_recommendations"]) >= 1)
        self.assertTrue(len(res["potential_duplicates"]) >= 1)
        self.assertEqual(res["potential_duplicates"][0]["grievance_id"], "CP-2026-1001")

    def test_positive_sentiment(self) -> None:
        res = analyze_grievance_text(
            title="Thank you for clean streets and punctual garbage van",
            description="Appreciation to the sanitation team for keeping our street spotless and great work.",
            ward_name="Ward 14 — Sathuvachari",
        )
        self.assertEqual(res["predicted_category"], "Sanitation")
        self.assertEqual(res["sentiment"], "Positive")
        self.assertEqual(res["urgency"], "Low")


class TestFastApiIntegration(unittest.TestCase):
    port = 8123
    base_url = f"http://127.0.0.1:{port}/api/v1"
    proc: subprocess.Popen | None = None
    temp_dir: tempfile.TemporaryDirectory | None = None

    @classmethod
    def setUpClass(cls) -> None:
        cls.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(cls.temp_dir.name) / "test_civicpulse.db"
        env = os.environ.copy()
        env["ALLOW_SQLITE_FALLBACK"] = "true"
        env["DATABASE_URL"] = "postgresql+psycopg2://invalid:invalid@127.0.0.1:59999/unused"
        env["SQLITE_FALLBACK_URL"] = f"sqlite:///{db_path.as_posix()}"
        env["JWT_SECRET_KEY"] = "test-suite-jwt-secret-key-at-least-32-chars"
        env["DEMO_USER_PASSWORD"] = "CivicPulse@2026"

        cls.proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(cls.port),
            ],
            cwd=str(BACKEND_DIR),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        # Wait until /health responds
        for _ in range(30):
            try:
                status_code, data = cls._request("GET", "/health")
                if status_code == 200 and data.get("database_connected"):
                    return
            except Exception:
                time.sleep(0.4)
        raise RuntimeError("FastAPI test server failed to start in time.")

    @classmethod
    def tearDownClass(cls) -> None:
        if cls.proc:
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
        if cls.temp_dir:
            cls.temp_dir.cleanup()

    @classmethod
    def _request(
        cls, method: str, path: str, body: dict | None = None, token: str | None = None
    ) -> tuple[int, dict | list]:
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        raw = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            f"{cls.base_url}{path}", data=raw, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def _login(self, email: str, password: str = "CivicPulse@2026") -> str:
        code, data = self._request("POST", "/auth/login", {"email": email, "password": password})
        self.assertEqual(code, 200)
        return data["access_token"]

    def test_01_health_and_seeded_data(self) -> None:
        code, health = self._request("GET", "/health")
        self.assertEqual(code, 200)
        self.assertEqual(health["status"], "healthy")

        code, items = self._request("GET", "/grievances")
        self.assertEqual(code, 200)
        self.assertGreaterEqual(len(items), 16)

    def test_02_auth_and_rbac_enforcement(self) -> None:
        bad_code, _ = self._request(
            "POST", "/auth/login", {"email": "admin@civicpulse.demo", "password": "wrong-password"}
        )
        self.assertEqual(bad_code, 401)

        citizen_token = self._login("citizen@civicpulse.demo")
        officer_token = self._login("officer.water@civicpulse.demo")
        admin_token = self._login("admin@civicpulse.demo")

        # Citizen creates a grievance
        code, created = self._request(
            "POST",
            "/grievances",
            {
                "title": "Sparking street transformer cable near Thorapadi school",
                "description": "Exposed cable sparking after rain near school gate for 2 hours. Extreme danger!",
                "category": "Auto-Detect",
                "ward": "Ward 18 — Thorapadi",
                "location": "Thorapadi High School Gate",
                "anonymous": False,
            },
            token=citizen_token,
        )
        self.assertEqual(code, 201)
        gid = created["id"]
        self.assertEqual(created["category"], "Electricity")
        self.assertEqual(created["urgency"], "Critical")

        # Citizen cannot update grievance status or assign officer
        code_forbid_status, _ = self._request(
            "PATCH",
            f"/grievances/{gid}/status",
            {"status": "Resolved", "resolution_note": "Citizen attempt"},
            token=citizen_token,
        )
        self.assertEqual(code_forbid_status, 403)

        code_forbid_assign, _ = self._request(
            "POST",
            f"/grievances/{gid}/assign",
            {"officer_id": "OFF-104"},
            token=officer_token,
        )
        self.assertEqual(code_forbid_assign, 403)

        # Admin assigns to officer
        code_assign, assigned = self._request(
            "POST",
            f"/grievances/{gid}/assign",
            {"officer_id": "OFF-104", "note": "Urgent dispatch"},
            token=admin_token,
        )
        self.assertEqual(code_assign, 200)
        self.assertEqual(assigned["assigned_officer_id"], "OFF-104")

        # Officer updates status + adds resolution note
        code_status, updated = self._request(
            "PATCH",
            f"/grievances/{gid}/status",
            {"status": "In Progress", "resolution_note": "Feeder isolated and crew en route."},
            token=officer_token,
        )
        self.assertEqual(code_status, 200)
        self.assertEqual(updated["status"], "In Progress")
        self.assertTrue(len(updated["resolution_notes"]) >= 1)

    def test_03_ai_analyze_and_analytics_endpoints(self) -> None:
        code, ai_res = self._request(
            "POST",
            "/ai/analyze",
            {
                "title": "Blocked sewage drain overflowing onto street",
                "description": "Sewage water flooding the lane for 4 days causing terrible stink.",
                "ward": "Ward 14 — Sathuvachari",
                "category": "Auto-Detect",
            },
        )
        self.assertEqual(code, 200)
        self.assertEqual(ai_res["predicted_category"], "Drainage")

        code_dash, dash = self._request("GET", "/analytics/dashboard")
        self.assertEqual(code_dash, 200)
        self.assertGreaterEqual(dash["total_grievances"], 16)
        self.assertIn("distressed", dash["sentiment_distribution"])
        self.assertIn("weekly_trends", dash)
        self.assertEqual(len(dash["weekly_trends"]), 4)

        code_wards, wards = self._request("GET", "/analytics/wards")
        self.assertEqual(code_wards, 200)
        self.assertEqual(len(wards), 8)
        self.assertIn("civic_risk_score", wards[0])

        code_hot, hotspots = self._request("GET", "/analytics/hotspots")
        self.assertEqual(code_hot, 200)
        self.assertIn("duplicate_clusters", hotspots)
        self.assertGreaterEqual(len(hotspots["duplicate_clusters"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
