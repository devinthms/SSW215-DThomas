import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from openai import OpenAIError
from pydantic import ValidationError


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from schemas.organized_notes import OrganizedNotes
from services.ai_service import REPOSITORY_ROOT, SYSTEM_PROMPT


real_sqlite_connect = sqlite3.connect
with tempfile.TemporaryDirectory() as bootstrap_directory:
    bootstrap_database = Path(bootstrap_directory) / "bootstrap.sqlite3"

    def connect_to_bootstrap_database(*args, **kwargs):
        return real_sqlite_connect(bootstrap_database, *args[1:], **kwargs)

    with patch.object(sqlite3, "connect", side_effect=connect_to_bootstrap_database):
        import app as app_module


class AIRouteTests(unittest.TestCase):
    def setUp(self):
        self.original_database_file = app_module.DATABASE_FILE
        self.temporary_directory = tempfile.TemporaryDirectory()
        app_module.DATABASE_FILE = Path(self.temporary_directory.name) / "sessions.sqlite3"
        self.assertNotEqual(app_module.DATABASE_FILE, BACKEND_DIR / "notes.db")
        app_module.init_db()
        self.client = app_module.app.test_client()

    def tearDown(self):
        app_module.DATABASE_FILE = self.original_database_file
        self.temporary_directory.cleanup()

    @patch("services.ai_service.OpenAI")
    @patch("services.ai_service.os.getenv", return_value="unit-test-key")
    @patch("services.ai_service.load_dotenv")
    def test_valid_preview_calls_sdk_once_without_creating_a_session(
        self, load_dotenv, get_env, openai
    ):
        raw_notes = "Lecture notes with an important formula."
        organized = OrganizedNotes(
            summary="The lecture introduces a formula.",
            key_points=["The formula is important."],
            questions=["How is the formula applied?"],
            follow_up_items=["Review the example problem."],
        )
        sdk_response = SimpleNamespace(status="completed", output_parsed=organized)
        openai.return_value.responses.parse.return_value = sdk_response
        response = self.client.post("/api/ai/organize", json={"raw_notes": raw_notes})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(),
            {
                "summary": organized.summary,
                "key_points": organized.key_points,
                "questions": organized.questions,
                "follow_up_items": organized.follow_up_items,
            },
        )
        openai.assert_called_once_with(
            api_key="unit-test-key",
            timeout=20,
            max_retries=0,
        )
        openai.return_value.responses.parse.assert_called_once_with(
            model="gpt-4o-mini",
            input=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": raw_notes},
            ],
            text_format=OrganizedNotes,
            store=False,
        )
        get_env.assert_called_once_with("OPENAI_API_KEY")
        load_dotenv.assert_called_once_with(REPOSITORY_ROOT / ".env")
        self.assertEqual(self.client.get("/api/sessions").get_json(), [])

    def test_key_points_cannot_be_longer_than_the_summary(self):
        with self.assertRaises(ValidationError):
            OrganizedNotes(
                summary="Short summary.",
                key_points=["This study point has too many words."],
            )

    @patch("services.ai_service.OpenAI")
    @patch("services.ai_service.os.getenv", return_value="unit-test-key")
    @patch("services.ai_service.load_dotenv")
    def test_invalid_input_makes_zero_sdk_calls(self, load_dotenv, get_env, openai):
        malformed = self.client.post(
            "/api/ai/organize",
            data="{",
            content_type="application/json",
        )
        missing = self.client.post("/api/ai/organize", json={})
        blank = self.client.post("/api/ai/organize", json={"raw_notes": "  "})
        oversized = self.client.post(
            "/api/ai/organize",
            json={"raw_notes": "x" * 12001},
        )

        for response in (malformed, missing, blank, oversized):
            self.assertEqual(response.status_code, 400)
            self.assertIn("error", response.get_json())
            self.assertIn("field", response.get_json())
        openai.assert_not_called()
        load_dotenv.assert_not_called()
        get_env.assert_not_called()
        self.assertEqual(self.client.get("/api/sessions").get_json(), [])

    @patch("services.ai_service.OpenAI")
    @patch("services.ai_service.os.getenv", return_value="unit-test-key")
    @patch("services.ai_service.load_dotenv")
    def test_missing_session_returns_404(self, load_dotenv, get_env, openai):
        response = self.client.get("/api/sessions/999999")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json(), {"error": "Session not found."})
        openai.assert_not_called()
        load_dotenv.assert_not_called()
        get_env.assert_not_called()

    @patch("services.ai_service.OpenAI")
    @patch("services.ai_service.os.getenv", return_value="unit-test-key")
    @patch("services.ai_service.load_dotenv")
    def test_provider_failure_returns_safe_502(self, load_dotenv, get_env, openai):
        with self.assertLogs(app_module.app.logger, level="WARNING") as logs:
            provider_error = OpenAIError("simulated provider details")
            provider_error.status_code = 401
            provider_error.code = "invalid_api_key"
            openai.return_value.responses.parse.side_effect = provider_error
            response = self.client.post(
                "/api/ai/organize",
                json={"raw_notes": "Lecture notes."},
            )

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.get_json(),
            {"error": "AI organization failed. Please try again."},
        )
        self.assertNotIn("simulated provider details", response.get_data(as_text=True))
        self.assertIn("exception_type=OpenAIError", logs.output[0])
        self.assertIn("provider_status=401", logs.output[0])
        self.assertIn("provider_code=invalid_api_key", logs.output[0])
        self.assertNotIn("simulated provider details", logs.output[0])
        self.assertNotIn("Lecture notes.", logs.output[0])
        openai.return_value.responses.parse.assert_called_once()
        get_env.assert_called_once_with("OPENAI_API_KEY")
        load_dotenv.assert_called_once_with(REPOSITORY_ROOT / ".env")

    def test_edited_output_persists_on_create_and_update(self):
        initial_organized = {
            "summary": "Edited first summary.",
            "key_points": ["Edited first point."],
        }
        updated_organized = {
            "summary": "Edited replacement summary.",
            "key_points": ["Replacement point one.", "Replacement point two."],
            "questions": ["What does the replacement formula show?"],
            "follow_up_items": ["Practice the replacement example."],
        }

        with (
            patch("services.ai_service.load_dotenv") as load_dotenv,
            patch("services.ai_service.os.getenv", return_value="unit-test-key"),
            patch("services.ai_service.OpenAI") as openai,
        ):
            created = self.client.post(
                "/api/sessions",
                json={
                    "title": "Lecture",
                    "raw_notes": "Original raw notes.",
                    "organized": initial_organized,
                },
            )
            self.assertEqual(created.status_code, 201)
            created_data = created.get_json()
            self.assertEqual(created_data["raw_notes"], "Original raw notes.")
            self.assertEqual(
                created_data["organized"],
                {**initial_organized, "questions": [], "follow_up_items": []},
            )
            self.assertEqual(created_data["status"], "organized")

            updated = self.client.put(
                f"/api/sessions/{created_data['id']}",
                json={
                    "title": "Updated lecture",
                    "raw_notes": "Updated raw notes.",
                    "organized": updated_organized,
                },
            )
            self.assertEqual(updated.status_code, 200)
            updated_data = updated.get_json()
            self.assertEqual(updated_data["raw_notes"], "Updated raw notes.")
            self.assertEqual(updated_data["organized"], updated_organized)
            self.assertEqual(updated_data["status"], "organized")

            reopened = self.client.get(f"/api/sessions/{created_data['id']}")

        self.assertEqual(reopened.status_code, 200)
        self.assertEqual(reopened.get_json()["raw_notes"], "Updated raw notes.")
        self.assertEqual(reopened.get_json()["organized"], updated_organized)
        openai.assert_not_called()
        load_dotenv.assert_not_called()

    def test_ordinary_save_works_without_organized_preview(self):
        with (
            patch("services.ai_service.load_dotenv") as load_dotenv,
            patch("services.ai_service.os.getenv", return_value="unit-test-key"),
            patch("services.ai_service.OpenAI") as openai,
        ):
            created = self.client.post(
                "/api/sessions",
                json={"title": "Ordinary save", "raw_notes": "Unorganized notes."},
            )

        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.get_json()["status"], "saved")
        self.assertIsNone(created.get_json()["organized"])
        openai.assert_not_called()
        load_dotenv.assert_not_called()


if __name__ == "__main__":
    unittest.main()
