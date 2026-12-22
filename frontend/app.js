const API = "";
let lastIngestedKey = "";
let chatHistory = [];

function setStatus(text, type = "") {
  const pill = document.getElementById("status-pill");
  pill.textContent = text;
  pill.className = type ? `status-pill ${type}` : "status-pill";
}

function getVideoId(url) {
  const match = url.match(/(?:v=|\/|youtu\.be\/)([0-9A-Za-z_-]{11})/);
  return match ? match[1] : null;
}

async function parseResponse(res) {
  const raw = await res.text();
  try {
    return { data: JSON.parse(raw), raw };
  } catch {
    return { data: null, raw };
  }
}

function escapeHtml(str) {
  return str
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatText(text) {
  const safe = escapeHtml(text);
  return safe
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\n/g, "<br>");
}

function updateVideoPreview(url, isLoaded = false, chunksCount = null) {
  const id = getVideoId(url);
  const preview = document.getElementById("preview");
  const iframe = document.getElementById("yt-iframe");
  const placeholder = document.getElementById("player-placeholder");

  if (!id) {
    preview.classList.add("hidden");
    iframe.classList.add("hidden");
    iframe.src = "";
    placeholder.classList.remove("hidden");
    return;
  }

  document.getElementById("thumb").src = `https://img.youtube.com/vi/${id}/hqdefault.jpg`;
  document.getElementById("preview-title").textContent = `Video ID: ${id}`;
  document.getElementById("preview-sub").textContent = isLoaded
    ? `Loaded (${chunksCount ?? 0} chunks)`
    : "Ready to load";
  preview.classList.remove("hidden");

  iframe.src = `https://www.youtube.com/embed/${id}`;
  iframe.classList.remove("hidden");
  placeholder.classList.add("hidden");
}

document.getElementById("url").addEventListener("input", (e) => {
  updateVideoPreview(e.target.value.trim(), false);
});

document.getElementById("question").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    executeAll();
  }
});

function appendMessage(role, content) {
  const empty = document.getElementById("empty-chat");
  if (empty) empty.remove();

  const container = document.getElementById("chat-history");
  const wrapper = document.createElement("div");
  wrapper.className = `msg ${role}`;

  const label = document.createElement("div");
  label.className = "msg-label";
  label.textContent = role === "user" ? "You" : role === "error" ? "Error" : "YouTube RAG";

  const body = document.createElement("div");
  body.className = "msg-body";
  body.innerHTML = formatText(content);

  wrapper.appendChild(label);
  wrapper.appendChild(body);
  container.appendChild(wrapper);
  container.scrollTop = container.scrollHeight;
}

function clearChat() {
  chatHistory = [];
  document.getElementById("chat-history").innerHTML =
    '<div class="yt-empty-chat" id="empty-chat">Load a video or transcript, then ask a question such as <i>"Summarize the video"</i>.</div>';
  setStatus("Chat cleared", "");
}

function clearTranscript() {
  document.getElementById("transcript").value = "";
  lastIngestedKey = "";
}

async function ingest() {
  const url = document.getElementById("url").value.trim();
  const transcript = document.getElementById("transcript").value.trim();

  if (!url && !transcript) {
    setStatus("Paste a YouTube link or transcript", "err");
    return false;
  }

  setStatus("Loading video...", "loading");
  document.getElementById("ingest-btn").disabled = true;

  try {
    const payload = { url };
    if (transcript) {
      payload.transcript = transcript;
    }

    const res = await fetch(`${API}/ingest`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const { data, raw } = await parseResponse(res);
    if (!res.ok) {
      throw new Error((data && data.detail) || raw || `HTTP ${res.status}`);
    }

    const currentKey = `${url}::${transcript.length}`;
    if (currentKey !== lastIngestedKey) {
      chatHistory = [];
      clearChat();
    }
    lastIngestedKey = currentKey;

    const chunks = data?.chunks_added ?? 0;
    if (url) {
      updateVideoPreview(url, true, chunks);
    }
    setStatus(transcript ? "Transcript loaded" : "Video loaded", "ok");
    return true;
  } catch (err) {
    setStatus("Error", "err");
    appendMessage("error", err.message || "Failed to load video.");
    return false;
  } finally {
    document.getElementById("ingest-btn").disabled = false;
  }
}

async function executeAll() {
  const url = document.getElementById("url").value.trim();
  const transcript = document.getElementById("transcript").value.trim();
  const questionEl = document.getElementById("question");
  const question = questionEl.value.trim();

  if (!url && !transcript) {
    setStatus("Paste a YouTube link or transcript", "err");
    return;
  }
  if (!question) {
    setStatus("Enter a question", "err");
    return;
  }

  const runBtn = document.getElementById("run-btn");
  runBtn.disabled = true;

  try {
    const currentKey = `${url}::${transcript.length}`;
    if (currentKey !== lastIngestedKey) {
      const ok = await ingest();
      if (!ok) return;
    }

    appendMessage("user", question);
    setStatus("Thinking...", "loading");

    const res = await fetch(`${API}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, history: chatHistory }),
    });
    const { data, raw } = await parseResponse(res);
    if (!res.ok) {
      throw new Error((data && data.detail) || raw || `HTTP ${res.status}`);
    }

    const answer = data?.answer || "No answer returned.";
    appendMessage("assistant", answer);
    chatHistory.push({ role: "user", content: question });
    chatHistory.push({ role: "assistant", content: answer });
    questionEl.value = "";
    setStatus("Done", "ok");
  } catch (err) {
    setStatus("Error", "err");
    appendMessage("error", err.message || "Request failed.");
  } finally {
    runBtn.disabled = false;
  }
} 