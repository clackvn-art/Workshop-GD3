(function () {
  const API_BASE = "http://localhost:8000";

  const hostDiv = document.createElement("div");
  hostDiv.id = "ai-assistant-widget-root";
  document.body.appendChild(hostDiv);

  const shadow = hostDiv.attachShadow({ mode: "open" });

  const style = document.createElement("style");
  style.textContent = `
    .chat-bubble {
      position: fixed; bottom: 24px; right: 24px;
      width: 60px; height: 60px; border-radius: 50%;
      background: linear-gradient(135deg, #6366f1, #4f46e5);
      color: white; display: flex; justify-content: center;
      align-items: center; font-size: 28px; cursor: pointer;
      box-shadow: 0 10px 25px rgba(99, 102, 241, .5);
      z-index: 999999;
    }
    .chat-window {
      position: fixed; bottom: 96px; right: 24px;
      width: 380px; height: 520px; background: #0f172a;
      color: #f8fafc; border-radius: 16px;
      box-shadow: 0 20px 40px rgba(0,0,0,.4);
      border: 1px solid rgba(255,255,255,.1);
      display: none; flex-direction: column;
      overflow: hidden; z-index: 999999;
      font-family: 'Segoe UI', sans-serif;
    }
    .chat-window.open { display: flex; }
    .header {
      background: #1e293b; padding: 14px 18px;
      font-weight: bold; display: flex;
      justify-content: space-between;
    }
    .body {
      flex: 1; padding: 16px; overflow-y: auto;
      display: flex; flex-direction: column; gap: 12px;
    }
    .msg {
      padding: 10px 14px; border-radius: 12px;
      font-size: 14px; max-width: 80%;
      white-space: pre-wrap;
    }
    .msg.user { background: #4f46e5; align-self: flex-end; }
    .msg.assistant { background: #334155; align-self: flex-start; }
    .footer {
      padding: 12px; background: #1e293b; display: flex; gap: 8px;
    }
    .footer input {
      flex: 1; background: #0f172a; border: 1px solid #475569;
      border-radius: 8px; padding: 8px 12px; color: white;
    }
    .footer button {
      background: #6366f1; color: white; border: none;
      border-radius: 8px; padding: 8px 14px; cursor: pointer;
    }
  `;
  shadow.appendChild(style);

  const container = document.createElement("div");
  container.innerHTML = `
    <div class="chat-bubble" id="toggleBtn">🤖</div>
    <div class="chat-window" id="chatWin">
      <div class="header">
        <span>✨ Trợ lý AI Hỗ trợ</span>
        <span id="closeBtn" style="cursor:pointer">✖</span>
      </div>
      <div class="body" id="msgContainer">
        <div class="msg assistant">
          Xin chào! Tôi có thể giúp gì cho bạn trên trang web này?
        </div>
      </div>
      <div class="footer">
        <input id="widgetInput" type="text" placeholder="Hỏi AI...">
        <button id="widgetSendBtn">Gửi</button>
      </div>
    </div>
  `;
  shadow.appendChild(container);

  const toggleBtn = shadow.getElementById("toggleBtn");
  const closeBtn = shadow.getElementById("closeBtn");
  const chatWin = shadow.getElementById("chatWin");
  const inputEl = shadow.getElementById("widgetInput");
  const sendBtn = shadow.getElementById("widgetSendBtn");
  const msgContainer = shadow.getElementById("msgContainer");

  toggleBtn.onclick = () => chatWin.classList.toggle("open");
  closeBtn.onclick = () => chatWin.classList.remove("open");

  function appendWidgetMsg(role, text) {
    const msgDiv = document.createElement("div");
    msgDiv.className = `msg ${role}`;
    msgDiv.innerText = text;
    msgContainer.appendChild(msgDiv);
    msgContainer.scrollTop = msgContainer.scrollHeight;
    return msgDiv;
  }

  async function handleSend() {
    const text = inputEl.value.trim();
    if (!text) return;

    appendWidgetMsg("user", text);
    inputEl.value = "";

    const aiMsgEl = appendWidgetMsg("assistant", "🤖 Đang suy nghĩ...");
    const pageContext = {
      url: window.location.href,
      title: document.title
    };

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
          message: text,
          page_context: pageContext
        })
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let fullText = "";

      aiMsgEl.innerText = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, {stream: true});
        const events = buffer.split("\\n\\n");
        buffer = events.pop();

        for (const event of events) {
          const line = event.split("\\n").find(x => x.startsWith("data: "));
          if (!line) continue;

          const raw = line.slice(6).trim();
          if (raw === "[DONE]") continue;

          const data = JSON.parse(raw);

          if (data.type === "text_delta") {
            fullText += data.content;
            aiMsgEl.innerText = fullText;
            msgContainer.scrollTop = msgContainer.scrollHeight;
          }
        }
      }
    } catch (err) {
      aiMsgEl.innerText = "❌ Lỗi kết nối AI Server!";
    }
  }

  sendBtn.onclick = handleSend;
  inputEl.onkeypress = (e) => {
    if (e.key === "Enter") handleSend();
  };
})();
