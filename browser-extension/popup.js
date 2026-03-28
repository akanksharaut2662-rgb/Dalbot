import {
  buildInitialState,
  appendMessage,
  canSubmitMessage,
  createTypingIndicator,
} from "./src/popupController.js";
import { requestChatReply } from "./src/chatClient.js";

const DEFAULT_API_BASE_URL = "http://localhost:3000";

const els = {
  chatForm: document.getElementById("chatForm"),
  chatInput: document.getElementById("chatInput"),
  chatMessages: document.getElementById("chatMessages"),
  sendButton: document.getElementById("sendButton"),
  statusText: document.getElementById("statusText"),
  settingsToggle: document.getElementById("settingsToggle"),
  settingsPanel: document.getElementById("settingsPanel"),
  apiBaseUrl: document.getElementById("apiBaseUrl"),
  saveSettings: document.getElementById("saveSettings"),
};

let state = buildInitialState();

function setStatus(text) {
  els.statusText.textContent = text || "";
}

function renderMessages() {
  els.chatMessages.textContent = "";
  state.messages.forEach((message) => {
    const div = document.createElement("div");
    div.className = `message message--${message.role}`;
    div.textContent = message.text;
    els.chatMessages.appendChild(div);
  });
  els.chatMessages.scrollTop = els.chatMessages.scrollHeight;
}

function setLoading(value) {
  state = { ...state, isLoading: value };
  els.sendButton.disabled = value;
  els.chatInput.disabled = value;
}

async function getStoredApiBaseUrl() {
  return new Promise((resolve) => {
    if (!chrome?.storage?.sync) {
      resolve(DEFAULT_API_BASE_URL);
      return;
    }
    chrome.storage.sync.get(["dalbotApiBaseUrl"], (result) => {
      resolve(result.dalbotApiBaseUrl || DEFAULT_API_BASE_URL);
    });
  });
}

async function saveApiBaseUrl(url) {
  return new Promise((resolve) => {
    if (!chrome?.storage?.sync) {
      resolve();
      return;
    }
    chrome.storage.sync.set({ dalbotApiBaseUrl: url }, () => resolve());
  });
}

async function handleSubmit(event) {
  event.preventDefault();
  const userText = els.chatInput.value;
  if (!canSubmitMessage(userText, state.isLoading)) return;

  const trimmed = userText.trim();
  state = appendMessage(state, { role: "user", text: trimmed });
  els.chatInput.value = "";
  renderMessages();

  setLoading(true);
  setStatus("Connecting to Dal Chat...");

  const typingMarker = createTypingIndicator();
  state = appendMessage(state, typingMarker);
  renderMessages();

  try {
    const apiBaseUrl = (els.apiBaseUrl.value || DEFAULT_API_BASE_URL).trim();
    const history = state.messages.filter((m) => !m.typing).map((m) => ({ role: m.role, text: m.text }));
    const result = await requestChatReply({
      apiBaseUrl,
      message: trimmed,
      history,
    });

    state = {
      ...state,
      messages: state.messages
        .filter((m) => !m.typing)
        .concat({ role: "assistant", text: result.text }),
    };
    setStatus("Connected");
  } catch (error) {
    state = {
      ...state,
      messages: state.messages
        .filter((m) => !m.typing)
        .concat({ role: "assistant", text: "Sorry, I could not connect to Dal Chat right now." }),
    };
    setStatus(error.message || "Failed to connect.");
  } finally {
    setLoading(false);
    renderMessages();
  }
}

async function init() {
  const storedApiUrl = await getStoredApiBaseUrl();
  els.apiBaseUrl.value = storedApiUrl;

  els.settingsToggle.addEventListener("click", () => {
    const expanded = els.settingsToggle.getAttribute("aria-expanded") === "true";
    els.settingsToggle.setAttribute("aria-expanded", String(!expanded));
    els.settingsPanel.hidden = expanded;
  });

  els.chatForm.addEventListener("submit", handleSubmit);
  els.saveSettings.addEventListener("click", async () => {
    const url = (els.apiBaseUrl.value || "").trim();
    if (!url) {
      setStatus("Please enter a valid API base URL.");
      return;
    }
    await saveApiBaseUrl(url);
    els.settingsPanel.hidden = true;
    els.settingsToggle.setAttribute("aria-expanded", "false");
    setStatus("API URL saved.");
  });

  renderMessages();
  setStatus("Ready");
}

init();
