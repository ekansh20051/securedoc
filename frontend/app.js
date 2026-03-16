const API_BASE = "";

let currentDocumentId = null;
let currentDocumentName = null;

function setStatus(message, type = "") {
  const el = document.getElementById("upload-status");
  el.textContent = message;
  el.className = "status";
  if (type) {
    el.classList.add(type);
  }
}

function addChatMessage(role, text, sources = []) {
  const chatWindow = document.getElementById("chat-window");
  const wrapper = document.createElement("div");
  wrapper.className = `chat-message ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  wrapper.appendChild(bubble);

  if (role === "assistant" && sources && sources.length > 0) {
    const srcDiv = document.createElement("div");
    srcDiv.className = "sources";
    const formatted = sources
      .map((s) => `p.${s.page_number} (${s.chunk_id || "chunk"})`)
      .join(" · ");
    srcDiv.textContent = `Sources: ${formatted}`;
    wrapper.appendChild(srcDiv);
  }

  chatWindow.appendChild(wrapper);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

async function fetchDocuments() {
  try {
    const res = await fetch(`${API_BASE}/api/documents`);
    const docs = await res.json();
    const list = document.getElementById("document-list");
    list.innerHTML = "";

    docs.forEach((doc) => {
      const li = document.createElement("li");
      li.className = "document-item";
      li.dataset.id = doc.document_id;
      li.dataset.name = doc.document_name;

      const nameSpan = document.createElement("span");
      nameSpan.className = "document-name";
      nameSpan.textContent = doc.document_name;

      const metaSpan = document.createElement("span");
      metaSpan.className = "document-meta";
      metaSpan.textContent = doc.document_id.slice(0, 8);

      li.appendChild(nameSpan);
      li.appendChild(metaSpan);
      li.addEventListener("click", () => selectDocument(doc.document_id, doc.document_name));

      list.appendChild(li);
    });
  } catch (err) {
    console.error("Failed to fetch documents", err);
  }
}

function selectDocument(id, name) {
  currentDocumentId = id;
  currentDocumentName = name;

  const currentDocEl = document.getElementById("current-doc");
  currentDocEl.textContent = `Selected: ${name} (${id.slice(0, 8)})`;

  document.querySelectorAll(".document-item").forEach((el) => {
    el.classList.toggle("active", el.dataset.id === id);
  });
}

async function handleUpload(event) {
  event.preventDefault();
  const fileInput = document.getElementById("pdf-file");
  const file = fileInput.files[0];
  if (!file) {
    setStatus("Please select a PDF first.", "error");
    return;
  }

  setStatus("Uploading and ingesting… this may take a moment.");

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch(`${API_BASE}/api/upload`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || "Upload failed.");
    }

    const data = await res.json();
    setStatus(
      `Ingested "${data.document_name}" into ${data.chunks} chunks.`,
      "success"
    );

    currentDocumentId = data.document_id;
    currentDocumentName = data.document_name;
    const currentDocEl = document.getElementById("current-doc");
    currentDocEl.textContent = `Selected: ${data.document_name} (${data.document_id.slice(
      0,
      8
    )})`;

    await fetchDocuments();
  } catch (err) {
    console.error(err);
    setStatus(err.message || "Upload failed.", "error");
  }
}

async function handleChat(event) {
  event.preventDefault();
  const input = document.getElementById("chat-input");
  const question = input.value.trim();

  if (!question) return;
  if (!currentDocumentId) {
    addChatMessage("assistant", "Please upload or select a PDF first.");
    return;
  }

  addChatMessage("user", question);
  input.value = "";

  addChatMessage("assistant", "Thinking…");

  try {
    const res = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        document_id: currentDocumentId,
        question,
      }),
    });

    const chatWindow = document.getElementById("chat-window");
    const last = chatWindow.lastElementChild;
    if (last && last.classList.contains("assistant")) {
      chatWindow.removeChild(last);
    }

    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      const msg = data.detail || "Error from server.";
      addChatMessage("assistant", msg);
      return;
    }

    const data = await res.json();
    addChatMessage("assistant", data.answer, data.sources || []);
  } catch (err) {
    console.error(err);
    addChatMessage(
      "assistant",
      "Something went wrong while contacting the backend."
    );
  }
}

window.addEventListener("DOMContentLoaded", () => {
  document
    .getElementById("upload-form")
    .addEventListener("submit", handleUpload);
  document.getElementById("chat-form").addEventListener("submit", handleChat);
  fetchDocuments();
});

