const form = document.getElementById("chatForm");
const input = document.getElementById("input");
const messages = document.getElementById("messages");
const badges = document.getElementById("badges");
const statusEl = document.getElementById("status");
const clearBtn = document.getElementById("clearBtn");

let sessionId = localStorage.getItem("ai_session_id") || crypto.randomUUID();
localStorage.setItem("ai_session_id", sessionId);

function addMessage(role, text) {
  const el = document.createElement("div");
  el.className = `message ${role}`;
  el.textContent = text;
  messages.appendChild(el);
  messages.scrollTop = messages.scrollHeight;
  return el;
}

function addBadge(name) {
  const el = document.createElement("span");
  el.className = "badge";
  el.textContent = `🔧 ${name}`;
  badges.appendChild(el);
}

async function sendMessage(text) {
  if (!text.trim()) return;

  addMessage("user", text);
  const aiEl = addMessage("assistant", "🤖 Đang suy nghĩ...");
  badges.innerHTML = "";
  statusEl.textContent = "● Thinking...";

  const pageContext = {
    url: window.location.href,
    title: document.title,
  };

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        message: text,
        session_id: sessionId,
        page_context: pageContext,
      }),
    });

    if (!response.ok || !response.body) {
      throw new Error("Server không trả về stream.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let fullText = "";

    aiEl.textContent = "";

    while (true) {
      const {value, done} = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, {stream: true});
      const events = buffer.split("\n\n");
      buffer = events.pop();

      for (const event of events) {
        const line = event.split("\n").find(x => x.startsWith("data: "));
        if (!line) continue;

        const raw = line.slice(6).trim();
        if (raw === "[DONE]") continue;

        const data = JSON.parse(raw);

        if (data.type === "session") {
          sessionId = data.session_id;
          localStorage.setItem("ai_session_id", sessionId);
        } else if (data.type === "tool") {
          addBadge(data.content);
        } else if (data.type === "text_delta") {
          fullText += data.content;
          aiEl.textContent = fullText;
          messages.scrollTop = messages.scrollHeight;
        } else if (data.type === "error") {
          aiEl.textContent = "❌ " + data.content;
        }
      }
    }

    statusEl.textContent = "● Ready";
  } catch (error) {
    aiEl.textContent = "❌ Lỗi kết nối AI Server: " + error.message;
    statusEl.textContent = "● Error";
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = input.value.trim();
  input.value = "";
  await sendMessage(text);
});

input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    form.requestSubmit();
  }
});

clearBtn.addEventListener("click", () => {
  localStorage.removeItem("ai_session_id");
  sessionId = crypto.randomUUID();
  localStorage.setItem("ai_session_id", sessionId);
  messages.innerHTML = "";
  badges.innerHTML = "";
  addMessage("assistant", "Đã xóa phiên hội thoại. Tôi sẵn sàng!");
});

document.querySelectorAll("[data-prompt]").forEach(btn => {
  btn.addEventListener("click", () => sendMessage(btn.dataset.prompt));
});
