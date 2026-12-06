// Text → Diagram - front end. The browser never sees the API key:
// it asks our Flask server for Mermaid code, then draws it with Mermaid.js.
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@12.4.1/dist/mermaid.esm.min.mjs";

mermaid.initialize({
  startOnLoad: false,
  securityLevel: "strict", // AI output is untrusted: no HTML, no click handlers in diagrams
  theme: "base",
  flowchart: { wrappingWidth: 260 },
  themeVariables: {
    darkMode: true, background: "#11111a", primaryColor: "#2a1a3a", primaryTextColor: "#f1f1f6",
    primaryBorderColor: "#f55036", lineColor: "#ffb547", secondaryColor: "#1c2a4a",
    tertiaryColor: "#16213a", fontFamily: "Inter, Segoe UI, sans-serif", fontSize: "18px",
    actorBkg: "#2a1a3a", actorBorder: "#f55036", actorTextColor: "#f1f1f6",
    signalColor: "#ffb547", signalTextColor: "#f1f1f6",
    cScale0: "#f55036", cScale1: "#3b82f6", cScale2: "#a855f7",
    cScale3: "#10b981", cScale4: "#f59e0b", cScale5: "#ec4899",
  },
});

const $ = (id) => document.getElementById(id);
const form = $("form"), topic = $("topic"), go = $("go");
const result = $("result"), statusEl = $("status"), diagramEl = $("diagram"), codeEl = $("code");
let type = "flowchart";
let renderCount = 0;
let lastCode = "";

function setType(t) {
  type = t;
  document.querySelectorAll("#types .chip").forEach((c) => c.classList.toggle("on", c.dataset.type === t));
}
$("types").addEventListener("click", (e) => {
  const btn = e.target.closest(".chip");
  if (btn) setType(btn.dataset.type);
});
document.querySelectorAll(".ex").forEach((btn) =>
  btn.addEventListener("click", () => {
    topic.value = btn.textContent;
    setType(btn.dataset.type);
    form.requestSubmit();
  })
);

function showError(message, code = "") {
  result.hidden = false;
  result.classList.add("err");
  statusEl.textContent = "⚠️ " + message;
  diagramEl.innerHTML = "";
  codeEl.textContent = code;
}

async function askServer(retry) {
  let res;
  try {
    res = await fetch("/api/diagram", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic: topic.value.trim(), type, retry }),
    });
  } catch {
    throw new Error("Can't reach the server. Is `python app.py` still running?");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Server error (${res.status})`);
  return data;
}

// Returns the SVG, or null if Mermaid can't parse the code.
async function tryRender(code) {
  try {
    const { svg } = await mermaid.render(`d${++renderCount}`, code);
    return svg;
  } catch {
    document.getElementById(`dd${renderCount}`)?.remove(); // Mermaid may leave an error element behind
    return null;
  }
}

// Defense in depth on top of Mermaid's "strict" mode: build the SVG inside an inert
// <template> (nothing loads or runs there) and drop anything that could fetch or navigate.
function safeSvg(svg) {
  const tpl = document.createElement("template");
  tpl.innerHTML = svg;
  tpl.content.querySelectorAll("img, image, iframe, object, embed, script, video, audio").forEach((el) => el.remove());
  tpl.content.querySelectorAll("a").forEach((a) => {
    a.removeAttribute("href");
    a.removeAttribute("xlink:href");
  });
  return tpl.content;
}

// Reveal the diagram piece by piece, top to bottom, so it looks like it's drawing itself.
function reveal(svg) {
  const parts = [...svg.querySelectorAll(
    ".node, .flowchart-link, .edgeLabel, path.edge, .actor-top, .actor-line, .messageLine0, .messageLine1, .messageText, .actor-bottom"
  )];
  const box = (el) => el.getBoundingClientRect();
  parts.sort((a, b) => box(a).top - box(b).top || box(a).left - box(b).left);
  parts.forEach((el, i) => {
    el.classList.add("pop");
    el.style.animationDelay = `${Math.min(i * 45, 1500)}ms`;
  });
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!topic.value.trim()) {
    showError("Type a topic first, e.g. How UPI payment works.");
    return;
  }
  go.disabled = true;
  go.textContent = "Drawing… ⚡";
  try {
    lastCode = "";
    let data = await askServer(false);
    lastCode = data.mermaid;
    let svg = await tryRender(data.mermaid);
    if (!svg) {
      data = await askServer(true); // AI made a syntax mistake: ask once more, more strictly
      lastCode = data.mermaid;
      svg = await tryRender(data.mermaid);
    }
    if (!svg) throw new Error("The AI's diagram had a syntax error. Please try again.");
    result.hidden = false;
    result.classList.remove("err");
    diagramEl.replaceChildren(safeSvg(svg)); // Mermaid "strict" output, sanitized again
    codeEl.textContent = data.mermaid;
    statusEl.textContent = `⚡ ${data.seconds}s · ${data.model}`;
    reveal(diagramEl.querySelector("svg"));
  } catch (err) {
    showError(err.message || "Something went wrong. Please try again.", lastCode);
  } finally {
    go.disabled = false;
    go.textContent = "Draw it ⚡";
  }
});

$("copy").addEventListener("click", async (e) => {
  try {
    await navigator.clipboard.writeText(codeEl.textContent);
    e.target.textContent = "Copied ✓";
  } catch {
    e.target.textContent = "Copy failed";
  }
  setTimeout(() => (e.target.textContent = "Copy code"), 1500);
});

$("download").addEventListener("click", () => {
  const svg = diagramEl.querySelector("svg");
  if (!svg) return;
  const blob = new Blob([svg.outerHTML], { type: "image/svg+xml" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = (topic.value.trim() || "diagram").replace(/[^\w\- ]+/g, "").slice(0, 60) + ".svg";
  a.click();
  URL.revokeObjectURL(a.href);
});
