"""Text → Diagram: type any topic, get a diagram in about a second (free Groq API).

Run:  python app.py   then open http://127.0.0.1:5000

Groq writes the diagram as Mermaid code; the browser draws it with Mermaid.js.
The API key is read from the GROQ_API_KEY environment variable (or a .env file).
It is never sent to the browser.
"""

from __future__ import annotations

import html
import logging
import os
import re
import sys
import time
from functools import lru_cache

import groq
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

load_dotenv()  # copies values from .env into the environment (if the file exists)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("text-to-diagram")

MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
MAX_TOPIC_CHARS = 500
MAX_DIAGRAM_CHARS = 6000

# Each diagram type: the first-line keywords we accept + the rules we give the model.
DIAGRAM_TYPES = {
    "flowchart": (
        ("flowchart", "graph"),
        "a top-down flowchart. First line: flowchart TD. Use 5 to 12 nodes with short ids "
        '(A, B, C...). Put every label in double quotes, like A["Boil water"] or a decision '
        'B{"Is it ready?"}. Edge labels look like -->|"Yes"|. Labels: at most 6 words.',
    ),
    "mindmap": (
        ("mindmap",),
        "a mind map. First line: mindmap. Second line: the root, like root((Topic)). "
        "Indent children with 2 spaces per level. Use 3 to 5 branches with 2 to 4 leaves each. "
        "Node text: plain words only, no quotes, brackets, colons or special characters.",
    ),
    "sequence": (
        ("sequenceDiagram",),
        "a sequence diagram. First line: sequenceDiagram. Declare 2 to 5 participants like "
        "participant U as User. Then 5 to 12 messages like U->>A: Short text (use -->> for "
        "replies). Message text: short, no semicolons and no # characters.",
    ),
}

SYSTEM_PROMPT = (
    "You turn any topic into a clear, accurate Mermaid diagram. "
    "Reply with ONLY the Mermaid code: no explanation, no markdown code fences, no comments."
)

FENCE_RE = re.compile(r"^```[a-zA-Z]*\s*$")
# HTML tags like <img ...> or <br/>. Mermaid arrows (-->, ->>, <-->) don't start with a letter.
TAG_RE = re.compile(r"<\s*/?\s*[A-Za-z][^<>]*>")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # reject request bodies over 16 KB


def has_api_key() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


@lru_cache(maxsize=1)
def get_client() -> groq.Groq:
    """Create the Groq client once. It reads GROQ_API_KEY from the environment."""
    return groq.Groq()


def error(message: str, status: int):
    return jsonify(error=message), status


def clean_mermaid(text: str | None, headers: tuple[str, ...]) -> str | None:
    """Extract the Mermaid code from the model's reply.

    Removes markdown fences, chatter before the diagram, %% directive/comment lines and any
    HTML tags (labels never need HTML, and AI output is untrusted).
    Returns None if no line starts with one of the expected diagram keywords.
    """
    if not text:
        return None
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    lines = [
        ln for ln in lines if not FENCE_RE.match(ln.strip()) and not ln.lstrip().startswith("%%")
    ]
    start = next(
        (i for i, ln in enumerate(lines) if ln.strip().split(" ")[0] in headers),
        None,
    )
    if start is None:
        return None
    code = TAG_RE.sub(" ", html.unescape("\n".join(lines[start:]))).strip()
    return code if len(code) <= MAX_DIAGRAM_CHARS else None


def friendly_api_error(exc: Exception) -> tuple[str, int]:
    """Turn a Groq SDK exception into a short message for the user + an HTTP status."""
    if isinstance(exc, groq.RateLimitError):
        return "Free-tier rate limit reached. Wait a minute and try again.", 429
    if isinstance(exc, (groq.AuthenticationError, groq.PermissionDeniedError)):
        return "Your API key was rejected. Check GROQ_API_KEY (see README).", 401
    if isinstance(exc, groq.NotFoundError):
        return f"Model '{MODEL}' was not found. Check GROQ_MODEL in your .env file.", 502
    if isinstance(exc, groq.BadRequestError):
        return "Groq could not process that request. Try different words.", 400
    if isinstance(exc, groq.APIConnectionError):  # also covers timeouts
        return "Could not reach the Groq API. Check your internet connection.", 503
    if isinstance(exc, groq.APIStatusError) and exc.status_code >= 500:
        return "Groq is having trouble right now. Please try again shortly.", 503
    return "Something went wrong while calling Groq. See the server log.", 502


@app.get("/")
def index():
    return render_template("index.html", model=MODEL)


@app.post("/api/diagram")
def diagram():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error('Send a JSON object like {"topic": "..."}.', 400)

    topic = data.get("topic")
    if not isinstance(topic, str) or not topic.strip():
        return error("Type a topic first, e.g. How UPI payment works.", 400)
    topic = " ".join(topic.split())  # trim + collapse whitespace/newlines
    if len(topic) > MAX_TOPIC_CHARS:
        return error(f"Keep it short (max {MAX_TOPIC_CHARS} characters).", 400)

    kind = data.get("type")
    kind = kind if kind in DIAGRAM_TYPES else "flowchart"
    headers, rules = DIAGRAM_TYPES[kind]
    retry = data.get("retry") is True  # the browser retries once if Mermaid can't draw it

    if not has_api_key():
        return error("GROQ_API_KEY is not set on the server. See README.md.", 500)

    prompt = f"Topic: {topic}\nDraw {rules}"
    if retry:
        prompt += "\nYour previous answer had a syntax error. Follow the rules exactly."

    client = get_client()  # keep a reference while the request runs
    started = time.perf_counter()
    try:
        completion = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2 if retry else 0.5,
            max_completion_tokens=1024,
        )
    except groq.GroqError as exc:
        log.exception("Groq request failed")
        text, status = friendly_api_error(exc)
        return error(text, status)
    seconds = round(time.perf_counter() - started, 2)

    choices = completion.choices or []
    raw = choices[0].message.content if choices else None
    code = clean_mermaid(raw, headers)
    if not code:
        log.warning("Model reply was not a %s diagram: %r", kind, (raw or "")[:200])
        return error("The AI didn't return a valid diagram. Please try again.", 502)

    return jsonify(mermaid=code, type=kind, seconds=seconds, model=MODEL)


@app.errorhandler(413)
def too_large(_exc):
    return error("Request is too large.", 413)


def main() -> None:
    if not has_api_key():
        sys.exit(
            "\n[!] GROQ_API_KEY is not set.\n"
            "    1. Create a free key at https://console.groq.com/keys\n"
            "    2. Copy .env.example to .env and paste your key, OR set the\n"
            "       GROQ_API_KEY environment variable (see README.md).\n"
        )
    port = int(os.getenv("PORT", "5000"))
    # Debug mode is off by default; turn it on with FLASK_DEBUG=1 while developing.
    debug = os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")
    print(f"Text → Diagram running on http://127.0.0.1:{port}  (model: {MODEL})")
    app.run(host="127.0.0.1", port=port, debug=debug)


if __name__ == "__main__":
    main()
