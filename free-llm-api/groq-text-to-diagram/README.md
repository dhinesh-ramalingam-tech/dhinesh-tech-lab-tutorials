# 🗺️ Text → Diagram: type anything, AI draws it (FREE Groq API)

A small AI web app (Python + Flask) built on the **Groq API free tier**.
Type a topic like *"How UPI payment works"*, pick a diagram type, and about a second later
you get a diagram. You can download it as SVG or copy its code.

| Diagram type | Try |
|---|---|
| 🔀 Flowchart | How UPI payment works |
| 🧠 Mind map | Python learning roadmap |
| ↔️ Sequence | How login with Google works |

**How it works:** Groq (model `llama-3.3-70b-versatile`) writes the diagram as
[Mermaid](https://mermaid.js.org/) code, a simple text format for diagrams, and
**Mermaid.js** draws it in your browser. Groq's API is **OpenAI-compatible**. Your API key stays
in an **environment variable** and never reaches the browser.

```
Browser (Mermaid.js draws)  ◄─code─  Flask server (app.py, GROQ_API_KEY)  ◄──  Groq API
```

---

## 1. Get your free Groq API key

1. Go to **https://console.groq.com/keys** and sign in (Google, GitHub, SSO or email).
2. On the **API Keys** page, click **Create API Key**.
3. Enter a **Display Name** and choose an **Expiration** (a short expiry, like 7 days, is
   safer for demos), then click **Submit**.
4. Click **Copy**. ⚠️ Groq shows the full key **only once**. If you lose it, delete it and
   create a new one.

> ⚠️ **Disclaimer: make sure you're on the Free plan.** The Free plan needs no credit card.
> If you go over its rate limits, the API returns **HTTP 429** (try again later); you are not
> charged. The paid **Developer** tier has higher limits and is billed by usage (per token,
> in US dollars). Check your plan and limits in the console under **Settings**.
>
> Rate limits apply to your whole **organization**, so creating more keys does **not** give
> you more free quota.

🔒 Treat the key like a password. Don't paste it in code, screenshots or GitHub.

---

## 2. Store the key in an environment variable

The Groq SDK reads `GROQ_API_KEY` automatically.

**Windows (PowerShell or CMD)**
```powershell
setx GROQ_API_KEY "paste_your_key_here"
```
Then **close and reopen** the terminal.

**macOS (zsh)**
```bash
echo 'export GROQ_API_KEY="paste_your_key_here"' >> ~/.zshrc
source ~/.zshrc
```

**Linux (bash)**
```bash
echo 'export GROQ_API_KEY="paste_your_key_here"' >> ~/.bashrc
source ~/.bashrc
```

**Or use a `.env` file (per project)**: copy `.env.example` to `.env` and paste your key.
`.env` is already listed in `.gitignore`, so it won't be committed.

---

## 3. Test the API directly (no SDK)

**macOS / Linux / Git Bash:** `bash test_api.sh`. This runs:
```bash
curl -sS "https://api.groq.com/openai/v1/chat/completions" \
  -H "Authorization: Bearer ${GROQ_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": "Explain AI in one line"}]}'
```
The answer is in `choices[0].message.content`.

**Windows PowerShell:** `powershell -ExecutionPolicy Bypass -File .\test_api.ps1`

**Postman**
1. Click **Import** and select both files in the `postman/` folder.
2. Pick the **Groq** environment (top right) and paste your key into `GROQ_API_KEY`.
   It's a *secret* variable, so Postman masks it on screen.
3. Open **1. Explain AI in one line** and click **Send**. You should see `200 OK`.
   The collection uses **Bearer Token** auth with `{{GROQ_API_KEY}}`.

---

## 4. Set up and run the app

Requires **Python 3.10 or newer**. Check with `python --version`.

```bash
cd free-groq-api

python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

pip install -U -r requirements.txt

copy .env.example .env          # Windows
cp .env.example .env            # macOS / Linux
#    then open .env and paste your key

python quickstart.py            # first API call with the Python SDK
python app.py                   # start the web app
```

Open **http://127.0.0.1:5000** in your browser. 🎉

Optional settings (in `.env` or the environment):

| Variable | Default | What it does |
|---|---|---|
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Which model to use (see the [models page](https://console.groq.com/docs/models)) |
| `PORT` | `5000` | Port for the web app |
| `FLASK_DEBUG` | `0` | Set to `1` for auto-reload while developing. Keep it off otherwise |

## Run the tests

The tests mock Groq, so they need **no API key and no internet**:

```bash
python -m unittest discover -s tests -v
```

---

## How it works (the important part of `app.py`)

```python
DIAGRAM_TYPES = {"flowchart": ..., "mindmap": ..., "sequence": ...}   # rules for each type

completion = client.chat.completions.create(
    model=MODEL,                                          # llama-3.3-70b-versatile
    messages=[
        {"role": "system", "content": SYSTEM_PROMPT},     # "reply with ONLY Mermaid code"
        {"role": "user", "content": f"Topic: {topic}\nDraw {rules}"},
    ],
    temperature=0.5,
)
code = clean_mermaid(completion.choices[0].message.content, headers)
return jsonify(mermaid=code, seconds=seconds)             # the browser draws it
```

- **Rules per type**: the prompt tells the model exactly how to write a flowchart, mind map or
  sequence diagram, which keeps the Mermaid syntax valid.
- **`clean_mermaid()`**: removes markdown fences, chatter and HTML tags, and checks that the
  reply really is the requested diagram type.
- **Auto-retry**: if Mermaid can't draw the AI's code, the browser asks once more, telling the model
  its previous answer had a syntax error.
- **Security**: AI output is untrusted. The server strips HTML tags, Mermaid runs in `strict` mode,
  and the browser sanitizes the SVG again before showing it.
- **Timer**: every call is timed with `time.perf_counter()` and shown in the UI.

## Project structure

```
free-groq-api/
├── app.py              # Flask server: /api/diagram → Groq → Mermaid code
├── quickstart.py       # smallest possible Python call to Groq
├── test_api.sh         # raw REST call with curl (macOS/Linux)
├── test_api.ps1        # raw REST call with PowerShell (Windows)
├── postman/            # Postman collection + environment (import both)
├── templates/index.html
├── static/style.css
├── static/app.js       # UI + Mermaid.js (talks only to Flask, never to Groq)
├── tests/test_app.py   # offline tests (Groq mocked)
├── requirements.txt
├── pyproject.toml
├── .env.example        # copy to .env and add your key
├── .gitattributes      # keeps correct line endings for scripts
└── .gitignore          # keeps .env out of Git
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `GROQ_API_KEY is not set` | Set the variable (step 2) and **open a new terminal**, or create `.env` |
| `429 Too Many Requests` | Free-tier rate limit. Wait and retry. More keys won't help (limits are per organization) |
| `401 Invalid API Key` | The key is wrong, deleted or **expired**. Create a new one in the console |
| Model not found / decommissioned | Pick a current model from the [models page](https://console.groq.com/docs/models) and set `GROQ_MODEL` |
| `pip` can't install `groq>=1.7.0` | Your Python is too old. Install Python 3.10+ and recreate `.venv` |
| "Can't reach the server" in the app | The Flask server stopped. Run `python app.py` again |
| "The AI's diagram had a syntax error" | Click **Draw it** again, or make the topic simpler/more specific |
| Diagram never appears | The page loads Mermaid.js from cdn.jsdelivr.net, so you need internet access |
| PowerShell won't run `.ps1` | Use `powershell -ExecutionPolicy Bypass -File .\test_api.ps1` |

## Links

- API keys: https://console.groq.com/keys
- Quickstart: https://console.groq.com/docs/quickstart
- Models: https://console.groq.com/docs/models
- Rate limits: https://console.groq.com/docs/rate-limits
- Mermaid docs: https://mermaid.js.org/
- 🎥 Previous video (Gemini API + Study Buddy): https://youtu.be/Y06bdVt2qdA
