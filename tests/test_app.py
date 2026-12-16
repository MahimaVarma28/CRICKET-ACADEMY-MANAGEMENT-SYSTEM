import unittest
from unittest.mock import patch

from app import app
from werkzeug.security import generate_password_hash


class FakeCursor:
    def __init__(self, row):
        self.row = row

    def execute(self, *_args):
        return None

    def fetchone(self):
        return self.row

    def close(self):
        return None


class FakeConnection:
    def __init__(self, row):
        self.row = row

    def cursor(self, **_kwargs):
        return FakeCursor(self.row)

    def close(self):
        return None


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def test_admin_pages_and_api_require_sign_in(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        response = self.client.get("/api/players")
        self.assertEqual(response.status_code, 401)

    def test_admin_can_sign_in_and_open_dashboard(self):
        row = {
            "user_id": 7,
            "email": "admin@academy.test",
            "password_hash": generate_password_hash("secure-test-password"),
            "role": "admin",
        }
        with patch("app.mysql.connector.connect", return_value=FakeConnection(row)):
            response = self.client.post(
                "/api/login",
                json={"email": "ADMIN@academy.test", "password": "secure-test-password"},
            )
        self.assertEqual(response.status_code, 200)
        dashboard = self.client.get("/")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(b'name="csrf-token"', dashboard.data)

    def test_mutation_requires_csrf_token(self):
        with self.client.session_transaction() as state:
            state["role"] = "admin"
        with patch("app.mysql.connector.connect", side_effect=AssertionError("unexpected database access")):
            response = self.client.post("/api/players", json={"name": "A Player"})
        self.assertEqual(response.status_code, 403)

    def test_create_validates_required_fields_before_database_access(self):
        with self.client.session_transaction() as state:
            state["role"] = "admin"
            state["csrf_token"] = "test-token"
        headers = {"X-CSRF-Token": "test-token"}
        with patch("app.mysql.connector.connect", side_effect=AssertionError("unexpected database access")):
            response = self.client.post(
                "/api/players",
                json={"name": "A Player"},
                headers=headers,
            )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Required fields", response.get_json()["error"])

    def test_invalid_date_is_rejected(self):
        with self.client.session_transaction() as state:
            state["role"] = "admin"
            state["csrf_token"] = "test-token"
        payload = {
            "name": "A Player",
            "date_of_birth": "not-a-date",
            "gender": "Other",
            "phone": "555-0100",
            "playing_role": "Batter",
        }
        with patch("app.mysql.connector.connect", side_effect=AssertionError("unexpected database access")):
            response = self.client.post(
                "/api/players",
                json=payload,
                headers={"X-CSRF-Token": "test-token"},
            )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Date of birth", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
