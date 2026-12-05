"""Offline tests for app.py. No API key or network needed: Gemini is mocked.

Run:  python -m unittest discover -s tests -v
"""

import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("GEMINI_API_KEY", "test-key-not-real")

import app


class FakeAPIError(Exception):
    def __init__(self, status_code):
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


class APIConnectionError(Exception):  # same class name as the SDK's connection error
    pass


def fake_client(result=None, exc=None):
    create = mock.Mock(side_effect=exc) if exc else mock.Mock(return_value=result)
    return SimpleNamespace(interactions=SimpleNamespace(create=create)), create


class ChatApiTests(unittest.TestCase):
    def setUp(self):
        self.http = app.app.test_client()
        self.ok = SimpleNamespace(output_text="Hello from Gemini", id="v1_abc123")

    def post(self, payload, client=None, **kwargs):
        client = client or fake_client(self.ok)[0]
        with mock.patch.object(app, "get_client", return_value=client):
            return self.http.post("/api/chat", json=payload, **kwargs)

    # ---------- happy paths ----------
    def test_index_page_renders(self):
        res = self.http.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Gemini Study Buddy", res.data)

    def test_chat_returns_reply_and_id(self):
        client, create = fake_client(self.ok)
        res = self.post({"message": "  What is an API?  ", "mode": "explain"}, client)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(
            res.get_json(), {"reply": "Hello from Gemini", "interaction_id": "v1_abc123"}
        )
        kwargs = create.call_args.kwargs
        self.assertEqual(kwargs["input"], "What is an API?")  # stripped
        self.assertEqual(kwargs["model"], app.MODEL)
        self.assertEqual(kwargs["system_instruction"], app.MODES["explain"])
        self.assertNotIn("previous_interaction_id", kwargs)

    def test_follow_up_passes_previous_interaction_id(self):
        client, create = fake_client(self.ok)
        self.post({"message": "Quiz me", "mode": "quiz", "previous_id": "v1_abc123"}, client)
        self.assertEqual(create.call_args.kwargs["previous_interaction_id"], "v1_abc123")
        self.assertEqual(create.call_args.kwargs["system_instruction"], app.MODES["quiz"])

    def test_unknown_mode_falls_back_to_explain(self):
        client, create = fake_client(self.ok)
        self.post({"message": "hi", "mode": "hack"}, client)
        self.assertEqual(create.call_args.kwargs["system_instruction"], app.MODES["explain"])

    def test_malformed_previous_id_is_ignored(self):
        for bad in ["../../etc", "a b", "", 123, {"x": 1}, "x" * 500]:
            client, create = fake_client(self.ok)
            res = self.post({"message": "hi", "previous_id": bad}, client)
            self.assertEqual(res.status_code, 200, bad)
            self.assertNotIn("previous_interaction_id", create.call_args.kwargs, bad)

    def test_empty_output_text_returns_empty_string(self):
        client, _ = fake_client(SimpleNamespace(output_text=None, id="v1_x"))
        res = self.post({"message": "hi"}, client)
        self.assertEqual(res.get_json()["reply"], "")

    # ---------- input validation ----------
    def test_rejects_bad_payloads(self):
        cases = [
            ({"message": ""}, 400),
            ({"message": "   "}, 400),
            ({"message": 42}, 400),
            ({"message": None}, 400),
            ({}, 400),
            (["not", "an", "object"], 400),
            ("just a string", 400),
            ({"message": "x" * (app.MAX_MESSAGE_CHARS + 1)}, 400),
        ]
        for payload, status in cases:
            client, create = fake_client(self.ok)
            res = self.post(payload, client)
            self.assertEqual(res.status_code, status, payload)
            self.assertIn("error", res.get_json())
            create.assert_not_called()

    def test_rejects_non_json_body(self):
        res = self.http.post("/api/chat", data="hello", content_type="text/plain")
        self.assertEqual(res.status_code, 400)

    def test_rejects_huge_body(self):
        res = self.http.post("/api/chat", data="x" * (70 * 1024), content_type="application/json")
        self.assertEqual(res.status_code, 413)
        self.assertIn("error", res.get_json())

    def test_missing_api_key_returns_500(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "", "GOOGLE_API_KEY": ""}):
            res = self.post({"message": "hi"})
        self.assertEqual(res.status_code, 500)
        self.assertIn("GEMINI_API_KEY", res.get_json()["error"])

    # ---------- Gemini errors ----------
    def test_api_errors_map_to_friendly_messages(self):
        cases = {429: 429, 401: 401, 403: 401, 400: 400, 404: 502, 500: 503, 503: 503}
        for api_status, expected in cases.items():
            client, _ = fake_client(exc=FakeAPIError(api_status))
            with self.assertLogs("study-buddy", level="ERROR"):
                res = self.post({"message": "hi"}, client)
            self.assertEqual(res.status_code, expected, api_status)
            self.assertIn("error", res.get_json())

    def test_connection_error_maps_to_503(self):
        client, _ = fake_client(exc=APIConnectionError("offline"))
        with self.assertLogs("study-buddy", level="ERROR"):
            res = self.post({"message": "hi"}, client)
        self.assertEqual(res.status_code, 503)

    def test_unexpected_error_maps_to_502_without_leaking_details(self):
        client, _ = fake_client(exc=RuntimeError("secret internal detail"))
        with self.assertLogs("study-buddy", level="ERROR"):
            res = self.post({"message": "hi"}, client)
        self.assertEqual(res.status_code, 502)
        self.assertNotIn("secret internal detail", res.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
