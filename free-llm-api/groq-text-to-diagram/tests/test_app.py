"""Offline tests for app.py. No API key or network needed: Groq is mocked.

Run:  python -m unittest discover -s tests -v
"""

import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import groq
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("GROQ_API_KEY", "test-key-not-real")

import app

REQ = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
FLOW = 'flowchart TD\n  A["Scan QR"] --> B["Pay"]'


def status_error(cls, code):
    """Build a real Groq SDK exception, exactly like the SDK raises it."""
    return cls(f"HTTP {code}", response=httpx.Response(code, request=REQ), body=None)


def completion(text):
    msg = SimpleNamespace(content=text)
    return SimpleNamespace(choices=[SimpleNamespace(message=msg)])


def fake_client(result=None, exc=None):
    create = mock.Mock(side_effect=exc) if exc else mock.Mock(return_value=result)
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    return client, create


class CleanMermaidTests(unittest.TestCase):
    FLOW_HEADERS = app.DIAGRAM_TYPES["flowchart"][0]

    def test_plain_code_is_kept(self):
        self.assertEqual(app.clean_mermaid(FLOW, self.FLOW_HEADERS), FLOW)

    def test_strips_fences_and_chatter(self):
        reply = f"Sure! Here is your diagram:\n```mermaid\n{FLOW}\n```\nHope it helps."
        cleaned = app.clean_mermaid(reply, self.FLOW_HEADERS)
        self.assertTrue(cleaned.startswith("flowchart TD"))
        self.assertNotIn("```", cleaned)
        self.assertNotIn("Sure!", cleaned)

    def test_strips_directives_and_comments(self):
        reply = '%%{init: {"securityLevel": "loose"}}%%\n' + FLOW + "\n  %% a comment"
        cleaned = app.clean_mermaid(reply, self.FLOW_HEADERS)
        self.assertNotIn("%%", cleaned)

    def test_strips_html_but_keeps_arrows(self):
        reply = (
            'flowchart TD\n  A["Hi <img src=x onerror=alert(1)>"] <--> B["Line<br/>two"]\n'
            '  B --> C["&lt;script&gt;bad&lt;/script&gt; ok"]'
        )
        cleaned = app.clean_mermaid(reply, self.FLOW_HEADERS)
        self.assertNotIn("<img", cleaned)
        self.assertNotIn("<br", cleaned)
        self.assertNotIn("<script", cleaned)
        self.assertIn("<-->", cleaned)
        self.assertIn("-->", cleaned)
        seq = "sequenceDiagram\n  U->>A: Hi\n  A-->>U: Bye"
        self.assertEqual(app.clean_mermaid(seq, app.DIAGRAM_TYPES["sequence"][0]), seq)

    def test_accepts_graph_keyword_and_windows_newlines(self):
        self.assertIsNotNone(app.clean_mermaid("graph LR\r\n  A --> B", self.FLOW_HEADERS))

    def test_rejects_wrong_type_empty_or_huge(self):
        self.assertIsNone(app.clean_mermaid("sequenceDiagram\n  A->>B: hi", self.FLOW_HEADERS))
        self.assertIsNone(app.clean_mermaid("I can't draw that.", self.FLOW_HEADERS))
        self.assertIsNone(app.clean_mermaid("", self.FLOW_HEADERS))
        self.assertIsNone(app.clean_mermaid(None, self.FLOW_HEADERS))
        huge = "flowchart TD\n" + "  A --> B\n" * 2000
        self.assertIsNone(app.clean_mermaid(huge, self.FLOW_HEADERS))

    def test_mindmap_and_sequence(self):
        mm = "mindmap\n  root((Python))\n    Basics"
        sq = "sequenceDiagram\n  participant U as User\n  U->>A: Hi"
        self.assertEqual(app.clean_mermaid(mm, app.DIAGRAM_TYPES["mindmap"][0]), mm)
        self.assertEqual(app.clean_mermaid(sq, app.DIAGRAM_TYPES["sequence"][0]), sq)


class DiagramApiTests(unittest.TestCase):
    def setUp(self):
        self.http = app.app.test_client()

    def post(self, payload, client=None):
        client = client or fake_client(completion(FLOW))[0]
        with mock.patch.object(app, "get_client", return_value=client):
            return self.http.post("/api/diagram", json=payload)

    # ---------- happy paths ----------
    def test_index_page_renders(self):
        res = self.http.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Text", res.data)
        self.assertIn(b"mermaid", res.data.lower() + self.http.get("/static/app.js").data.lower())

    def test_returns_mermaid_speed_and_model(self):
        client, create = fake_client(completion("```mermaid\n" + FLOW + "\n```"))
        res = self.post({"topic": "  How UPI \n works ", "type": "flowchart"}, client)
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["mermaid"], FLOW)
        self.assertEqual(body["type"], "flowchart")
        self.assertEqual(body["model"], app.MODEL)
        self.assertIsInstance(body["seconds"], float)
        kwargs = create.call_args.kwargs
        self.assertEqual(kwargs["messages"][0], {"role": "system", "content": app.SYSTEM_PROMPT})
        user = kwargs["messages"][1]["content"]
        self.assertIn("Topic: How UPI works", user)  # whitespace collapsed
        self.assertIn("flowchart TD", user)
        self.assertEqual(kwargs["temperature"], 0.5)

    def test_each_type_uses_its_rules(self):
        replies = {
            "mindmap": "mindmap\n  root((Python))\n    Basics",
            "sequence": "sequenceDiagram\n  U->>A: Hi",
        }
        for kind, reply in replies.items():
            client, create = fake_client(completion(reply))
            res = self.post({"topic": "x", "type": kind}, client)
            self.assertEqual(res.status_code, 200, kind)
            self.assertEqual(res.get_json()["type"], kind)
            self.assertIn(
                app.DIAGRAM_TYPES[kind][1], create.call_args.kwargs["messages"][1]["content"]
            )

    def test_retry_is_stricter(self):
        client, create = fake_client(completion(FLOW))
        self.post({"topic": "x", "retry": True}, client)
        self.assertEqual(create.call_args.kwargs["temperature"], 0.2)
        self.assertIn("syntax error", create.call_args.kwargs["messages"][1]["content"])
        client, create = fake_client(completion(FLOW))
        self.post({"topic": "x", "retry": "yes"}, client)  # only a real true counts
        self.assertEqual(create.call_args.kwargs["temperature"], 0.5)

    def test_unknown_type_falls_back_to_flowchart(self):
        client, create = fake_client(completion(FLOW))
        res = self.post({"topic": "x", "type": "<script>"}, client)
        self.assertEqual(res.get_json()["type"], "flowchart")
        self.assertIn("flowchart TD", create.call_args.kwargs["messages"][1]["content"])

    def test_non_diagram_answer_is_an_error(self):
        for result in [
            completion("Sorry, I can't."),
            completion(None),
            SimpleNamespace(choices=[]),
        ]:
            client, _ = fake_client(result)
            with self.assertLogs("text-to-diagram", level="WARNING"):
                res = self.post({"topic": "x"}, client)
            self.assertEqual(res.status_code, 502)

    # ---------- input validation ----------
    def test_rejects_bad_payloads(self):
        cases = [
            {"topic": ""},
            {"topic": "   "},
            {"topic": 42},
            {"topic": None},
            {},
            ["not", "an", "object"],
            "just a string",
            {"topic": "x" * (app.MAX_TOPIC_CHARS + 1)},
        ]
        for payload in cases:
            client, create = fake_client(completion(FLOW))
            res = self.post(payload, client)
            self.assertEqual(res.status_code, 400, payload)
            self.assertIn("error", res.get_json())
            create.assert_not_called()

    def test_rejects_non_json_body(self):
        res = self.http.post("/api/diagram", data="hello", content_type="text/plain")
        self.assertEqual(res.status_code, 400)

    def test_rejects_huge_body(self):
        res = self.http.post(
            "/api/diagram", data="x" * (20 * 1024), content_type="application/json"
        )
        self.assertEqual(res.status_code, 413)
        self.assertIn("error", res.get_json())

    def test_missing_api_key_returns_500(self):
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            res = self.post({"topic": "x"})
        self.assertEqual(res.status_code, 500)
        self.assertIn("GROQ_API_KEY", res.get_json()["error"])

    # ---------- Groq errors (real SDK exception classes) ----------
    def test_api_errors_map_to_friendly_messages(self):
        cases = [
            (status_error(groq.RateLimitError, 429), 429),
            (status_error(groq.AuthenticationError, 401), 401),
            (status_error(groq.PermissionDeniedError, 403), 401),
            (status_error(groq.BadRequestError, 400), 400),
            (status_error(groq.NotFoundError, 404), 502),
            (status_error(groq.InternalServerError, 500), 503),
            (status_error(groq.InternalServerError, 503), 503),
            (groq.APIConnectionError(request=REQ), 503),
            (groq.APITimeoutError(request=REQ), 503),
        ]
        for exc, expected in cases:
            client, _ = fake_client(exc=exc)
            with self.assertLogs("text-to-diagram", level="ERROR"):
                res = self.post({"topic": "x"}, client)
            self.assertEqual(res.status_code, expected, type(exc).__name__)
            self.assertIn("error", res.get_json())


if __name__ == "__main__":
    unittest.main()
