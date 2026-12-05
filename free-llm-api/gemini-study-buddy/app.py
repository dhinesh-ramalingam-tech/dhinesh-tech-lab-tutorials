"""Gemini Study Buddy: a small AI-powered web app built on the free Gemini API.

Run:  python app.py   then open http://127.0.0.1:5000

The API key is read from the GEMINI_API_KEY environment variable (or a .env file).
It is never sent to the browser.
"""

from __future__ import annotations

import logging
import os
import re
import sys
from functools import lru_cache

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from google import genai

load_dotenv()  # copies values from .env into the environment (if the file exists)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("study-buddy")

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
MAX_MESSAGE_CHARS = 4000
# Interaction ids are short opaque tokens; reject anything unexpected from the browser.
INTERACTION_ID_RE = re.compile(r"^[A-Za-z0-9_\-.]{1,200}$")

# A system instruction gives the model its role for each mode.
MODES = {
    "explain": (
        "You are Study Buddy, a friendly tutor. Explain the topic simply, as if "
        "to a curious 10-year-old. Use one relatable analogy, short sentences, "
        "and at most 120 words."
    ),
    "quiz": (
        "You are Study Buddy, a quiz master. Ask ONE multiple-choice question "
        "(options A-D) about the topic we are discussing. Do not reveal the answer "
        "until the user replies. When they answer, say if it is right, explain in "
        "one or two lines, then ask the next question."
    ),
    "summarize": (
        "You are Study Buddy. Summarize the given text or topic as 3-5 crisp "
        "bullet points, then add a one-line key takeaway."
    ),
}
DEFAULT_MODE = "explain"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # reject request bodies over 64 KB


def has_api_key() -> bool:
    return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))


@lru_cache(maxsize=1)
def get_client() -> genai.Client:
    """Create the Gemini client once. It reads GEMINI_API_KEY from the environment."""
    return genai.Client()


def error(message: str, status: int):
    return jsonify(error=message), status


def friendly_api_error(exc: Exception) -> tuple[str, int]:
    """Turn an SDK exception into a short message for the user + an HTTP status."""
    status = getattr(exc, "status_code", None)
    if status == 429:
        return "Free-tier rate limit reached. Wait a minute and try again.", 429
    if status in (401, 403):
        return "Your API key was rejected. Check GEMINI_API_KEY (see README).", 401
    if status == 400:
        return "Gemini could not process that request. Try rephrasing, or start a new chat.", 400
    if status == 404:
        return f"Model '{MODEL}' was not found. Check GEMINI_MODEL in your .env file.", 502
    if isinstance(status, int) and status >= 500:
        return "Gemini is having trouble right now. Please try again shortly.", 503
    if type(exc).__name__.endswith(("ConnectionError", "TimeoutError")):
        return "Could not reach the Gemini API. Check your internet connection.", 503
    return "Something went wrong while calling Gemini. See the server log.", 502


@app.get("/")
def index():
    return render_template("index.html", model=MODEL)


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error('Send a JSON object like {"message": "..."}.', 400)

    message = data.get("message")
    if not isinstance(message, str) or not message.strip():
        return error("Please type a message.", 400)
    message = message.strip()
    if len(message) > MAX_MESSAGE_CHARS:
        return error(f"Message is too long (max {MAX_MESSAGE_CHARS} characters).", 400)

    mode = data.get("mode")
    if mode not in MODES:
        mode = DEFAULT_MODE

    previous_id = data.get("previous_id")
    if previous_id is not None and (
        not isinstance(previous_id, str) or not INTERACTION_ID_RE.fullmatch(previous_id)
    ):
        previous_id = None  # ignore anything malformed and start a fresh conversation

    if not has_api_key():
        return error("GEMINI_API_KEY is not set on the server. See README.md.", 500)

    # previous_interaction_id lets Gemini remember the conversation server-side.
    extra = {"previous_interaction_id": previous_id} if previous_id else {}

    # Keep a reference to the client while the request runs: an SDK client that is
    # garbage-collected closes its HTTP connection, even in the middle of a call.
    client = get_client()
    try:
        interaction = client.interactions.create(
            model=MODEL,
            input=message,
            system_instruction=MODES[mode],
            **extra,
        )
    except Exception as exc:
        log.exception("Gemini request failed")
        text, status = friendly_api_error(exc)
        return error(text, status)

    return jsonify(reply=interaction.output_text or "", interaction_id=interaction.id)


@app.errorhandler(413)
def too_large(_exc):
    return error("Request is too large.", 413)


def main() -> None:
    if not has_api_key():
        sys.exit(
            "\n[!] GEMINI_API_KEY is not set.\n"
            "    1. Create a free key at https://aistudio.google.com/apikey\n"
            "    2. Copy .env.example to .env and paste your key, OR set the\n"
            "       GEMINI_API_KEY environment variable (see README.md).\n"
        )
    port = int(os.getenv("PORT", "5000"))
    # Debug mode is off by default; turn it on with FLASK_DEBUG=1 while developing.
    debug = os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    print(f"Gemini Study Buddy running on http://127.0.0.1:{port}  (model: {MODEL})")
    app.run(host="127.0.0.1", port=port, debug=debug)


if __name__ == "__main__":
    main()
