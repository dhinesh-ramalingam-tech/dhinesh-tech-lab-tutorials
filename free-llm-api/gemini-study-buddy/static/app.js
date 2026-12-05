// Gemini Study Buddy - front end. The browser never sees the API key:
// it only talks to our Flask server at /api/chat.
const chat = document.getElementById("chat");
const form = document.getElementById("form");
const input = document.getElementById("input");
const send = document.getElementById("send");
let mode = "explain";
let previousId = null; // lets Gemini remember the conversation

document.getElementById("modes").addEventListener("click", (e) => {
  const btn = e.target.closest(".chip");
  if (!btn) return;
  document.querySelectorAll(".chip").forEach((c) => c.classList.toggle("on", c === btn));
  mode = btn.dataset.mode;
});

document.getElementById("newChat").addEventListener("click", () => {
  previousId = null;
  chat.innerHTML = '<div class="msg ai">New chat started ✨ Ask me anything.</div>';
});

// Tiny, safe markdown: escape HTML first, then **bold**, `code` and bullets.
function render(text) {
  const esc = text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  return esc
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/^\s*[-*] /gm, "• ");
}

function addMessage(cls, html) {
  const div = document.createElement("div");
  div.className = "msg " + cls;
  div.innerHTML = html;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = input.value.trim();
  if (!message) return;
  addMessage("user", render(message));
  input.value = "";
  send.disabled = true;
  const thinking = addMessage("ai", '<span class="dots"><span></span><span></span><span></span></span>');

  try {
    let res;
    try {
      res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, mode, previous_id: previousId }),
      });
    } catch {
      throw new Error("Can't reach the server. Is `python app.py` still running?");
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      if (res.status === 400) previousId = null; // a stale conversation can't block new questions
      throw new Error(data.error || `Server error (${res.status})`);
    }
    previousId = data.interaction_id || null;
    thinking.innerHTML = render(data.reply || "(no answer)");
  } catch (err) {
    thinking.classList.add("err");
    thinking.textContent = "⚠️ " + err.message;
  } finally {
    send.disabled = false;
    input.focus();
    chat.scrollTop = chat.scrollHeight;
  }
});
