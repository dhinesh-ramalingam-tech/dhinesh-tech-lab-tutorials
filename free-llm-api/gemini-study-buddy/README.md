# ✦ Gemini Study Buddy: build an AI app with the FREE Gemini API

A small AI web app (Python + Flask) that uses Google's **Gemini API free tier**.
Pick a mode, ask a question, and Gemini answers:

| Mode | What it does |
|---|---|
| 💡 Explain simply | Explains any topic like you're 10, using an analogy |
| 🧠 Quiz me | Asks multiple-choice questions on what you're learning |
| 📝 Summarize | Turns a topic or pasted text into bullet points |

It uses the **Gemini Interactions API**, which Google now recommends for new projects,
with the model `gemini-3.8-flash` (free tier). Your API key stays in an
**environment variable** and never appears in the code or in the browser.

```
Browser (HTML/JS)  ──►  Flask server (app.py, reads GEMINI_API_KEY)  ──►  Gemini API
```

---

## 1. Get your free Gemini API key

1. Go to **https://aistudio.google.com/apikey** and sign in with your Google account.
2. **New to AI Studio?** Accept the Terms of Service. AI Studio creates a default
   Google Cloud project and a key for you automatically.
   **Already use Google Cloud?** No default project is created. Open **Dashboard → Projects →
   Import projects**, select your project and click **Import**.
3. Open **Dashboard → API Keys** and click **Create API key**. Name the key, choose
   your project and confirm.
4. Click **Copy key**. New keys are *auth keys* (they start with `AQ.`), which are more secure.
   The key details dialog also has a **Copy cURL quickstart** button for a quick test.

> 🔒 Treat the key like a password. Don't paste it in code, screenshots or GitHub.
> If it leaks, delete it in AI Studio and create a new one.

> ⚠️ **Disclaimer: make sure you're on the Free Tier.** If you enable billing on your
> Google Cloud project, it moves to the **paid tier** and every request is charged by usage
> (tokens), billed in **US dollars**. In AI Studio, check that the **Billing Tier** column on the
> API Keys page says *Free*, and keep an eye on **Usage** and **Spend**.

No credit card is needed for the free tier. Free-tier limits apply (see
[Rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)). On the free tier,
Google may use your prompts to improve its products, so don't send private data.

---

## 2. Store the key in an environment variable

The Gemini SDK reads `GEMINI_API_KEY` automatically.

**Windows (PowerShell or CMD)**
```powershell
setx GEMINI_API_KEY "paste_your_key_here"
```
Then **close and reopen** the terminal. You can also use *Start → search "Environment
Variables" → Environment Variables… → New…*.

**macOS (zsh)**
```bash
echo 'export GEMINI_API_KEY="paste_your_key_here"' >> ~/.zshrc
source ~/.zshrc
```

**Linux (bash)**
```bash
echo 'export GEMINI_API_KEY="paste_your_key_here"' >> ~/.bashrc
source ~/.bashrc
```

**Or use a `.env` file (per project)**: copy `.env.example` to `.env` and paste your key.
`.env` is already listed in `.gitignore`, so it won't be committed.

Check that it's set:
```bash
# macOS / Linux
echo $GEMINI_API_KEY
# Windows PowerShell
echo $env:GEMINI_API_KEY
```

---

## 3. Test the API directly (no SDK)

**macOS / Linux / Git Bash**
```bash
bash test_api.sh
```
This runs:
```bash
curl -X POST "https://generativelanguage.googleapis.com/v1beta/interactions" \
  -H "x-goog-api-key: $GEMINI_API_KEY" \
  -H "Content-Type: application/json" \
  -H "Api-Revision: 2026-05-20" \
  -d '{"model": "gemini-3.8-flash", "input": "Explain AI in one line"}'
```
The answer is in the JSON under `steps` → `model_output` → `content` → `text`.

**Windows PowerShell**
```powershell
powershell -ExecutionPolicy Bypass -File .\test_api.ps1
```

**Postman**
1. In Postman, click **Import** and select both files in the `postman/` folder.
2. Pick the **Gemini** environment (top right) and paste your key into `GEMINI_API_KEY`.
   It's a *secret* variable, so Postman masks it on screen.
3. Open **1. Explain AI in one line** and click **Send**. You should see `200 OK` and the answer.
4. **2. Follow-up** reuses the id from request 1 (`previous_interaction_id`), so Gemini remembers the chat.

---

## 4. Set up and run the app

Requires **Python 3.11 or newer** (the `google-genai` SDK needs it). Check with `python --version`.

```bash
# 1. go into the project folder
cd gemini-study-buddy

# 2. create a virtual environment
python -m venv .venv

# 3. activate it
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

# 4. install dependencies
pip install -U -r requirements.txt

# 5. add your key (skip if you already set the environment variable)
copy .env.example .env          # Windows
cp .env.example .env            # macOS / Linux
#    then open .env and paste your key

# 6. first API call with the Python SDK
python quickstart.py

# 7. start the web app
python app.py
```

Open **http://127.0.0.1:5000** in your browser. 🎉

Optional settings (in `.env` or the environment):

| Variable | Default | What it does |
|---|---|---|
| `GEMINI_MODEL` | `gemini-3.8-flash` | Which model to use |
| `PORT` | `5000` | Port for the web app |
| `FLASK_DEBUG` | `0` | Set to `1` for auto-reload while developing. Keep it off otherwise |

## Run the tests

The tests mock Gemini, so they need **no API key and no internet**:

```bash
python -m unittest discover -s tests -v
```

They also run automatically on GitHub (Actions) on every push.

---

## Project structure

```
gemini-study-buddy/
├── app.py              # Flask server: /api/chat → Gemini Interactions API
├── quickstart.py       # smallest possible Python call to Gemini
├── test_api.sh         # raw REST call with curl (macOS/Linux)
├── test_api.ps1        # raw REST call with PowerShell (Windows)
├── postman/            # Postman collection + environment (import both)
├── templates/index.html
├── static/style.css
├── static/app.js       # chat UI (talks only to Flask, never to Gemini directly)
├── tests/test_app.py   # offline tests (Gemini mocked)
├── .github/workflows/  # runs the tests on every push
├── requirements.txt
├── .env.example        # copy to .env and add your key
├── .gitattributes      # keeps correct line endings for scripts
└── .gitignore          # keeps .env out of Git
```

## How it works (the important part of `app.py`)

```python
client = get_client()  # genai.Client(), created once; reads GEMINI_API_KEY

extra = {"previous_interaction_id": previous_id} if previous_id else {}
interaction = client.interactions.create(
    model=MODEL,                        # gemini-3.8-flash (set in .env)
    input=message,                      # the user's question
    system_instruction=MODES[mode],     # gives the AI its role
    **extra,                            # remembers the conversation
)
return jsonify(reply=interaction.output_text, interaction_id=interaction.id)
```

- **System instruction**: tells Gemini how to behave in each mode.
- **previous_interaction_id**: the Interactions API keeps the chat history on the server,
  so follow-up questions work without resending the whole conversation.
- **Errors**: rate limits, bad keys and network problems become friendly messages in the
  chat. The SDK automatically retries rate-limit (429) and server (5xx) errors a few times first.
- **Model in `.env`**: change `GEMINI_MODEL` to try another model without editing code.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `GEMINI_API_KEY is not set` | Set the variable (step 2) and **open a new terminal**, or create `.env` |
| `429 RESOURCE_EXHAUSTED` | You hit a free-tier rate limit. Wait a minute and retry |
| `API key not valid` / 401 / 403 | Copy the key again from AI Studio. Old *standard* keys may be rejected, so create a new key |
| `AttributeError: ... interactions` | Upgrade the SDK: `pip install -U google-genai` |
| `pip` can't find `google-genai>=3.7.0` | Your Python is too old. Install Python 3.11+ and recreate `.venv` |
| "Can't reach the server" in the chat | The Flask server stopped. Run `python app.py` again |
| Model not found | Check the current model names in the [docs](https://ai.google.dev/gemini-api/docs) and update `GEMINI_MODEL` in `.env` |
| PowerShell won't run `.ps1` | Use `powershell -ExecutionPolicy Bypass -File .\test_api.ps1` |

## Links

- Get an API key: https://aistudio.google.com/apikey
- API key docs: https://ai.google.dev/gemini-api/docs/api-key
- Quickstart: https://ai.google.dev/gemini-api/docs/quickstart
- Pricing (free tier): https://ai.google.dev/gemini-api/docs/pricing
