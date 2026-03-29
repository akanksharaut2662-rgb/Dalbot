import {
  buildInitialState,
  appendMessage,
  canSubmitMessage,
  createTypingIndicator,
} from "./src/popupController.js";
import { requestChatReply } from "./src/chatClient.js";

const DEFAULT_API_BASE_URL = "http://localhost:3000";
const SHOW_SETTINGS = false;

const els = {
  chatForm: document.getElementById("chatForm"),
  chatInput: document.getElementById("chatInput"),
  chatMessages: document.getElementById("chatMessages"),
  followUpOptions: document.getElementById("followUpOptions"),
  sendButton: document.getElementById("sendButton"),
  statusText: document.getElementById("statusText"),
  settingsToggle: document.getElementById("settingsToggle"),
  settingsPanel: document.getElementById("settingsPanel"),
  apiBaseUrl: document.getElementById("apiBaseUrl"),
  saveSettings: document.getElementById("saveSettings"),
};

let state = buildInitialState();
let pendingFollowUpOptions = [];
let awaitingClarification = false;

function setStatus(text) {
  const normalized = String(text || "").trim();
  els.statusText.textContent = normalized;
  els.statusText.classList.toggle("status--visible", Boolean(normalized));
}

function renderMessages() {
  els.chatMessages.textContent = "";
  state.messages.forEach((message) => {
    const div = document.createElement("div");
    div.className = `message message--${message.role}`;
    div.textContent = message.text;

    if (message.role === "assistant" && Array.isArray(message.sources) && message.sources.length > 0) {
      const heading = document.createElement("p");
      heading.className = "message__sources-title";
      heading.textContent = "Sources";
      div.appendChild(heading);

      const list = document.createElement("ul");
      list.className = "message__sources";

      message.sources.forEach((source) => {
        if (!source?.url) return;
        const item = document.createElement("li");
        const link = document.createElement("a");
        link.href = source.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = source.title || source.url;
        item.appendChild(link);
        list.appendChild(item);
      });

      if (list.children.length > 0) {
        div.appendChild(list);
      }
    }

    els.chatMessages.appendChild(div);
  });
  els.chatMessages.scrollTop = els.chatMessages.scrollHeight;
}

function renderFollowUpOptions() {
  if (!els.followUpOptions) return;

  els.followUpOptions.textContent = "";
  if (!awaitingClarification || pendingFollowUpOptions.length === 0) {
    els.followUpOptions.hidden = true;
    return;
  }

  pendingFollowUpOptions.forEach((option) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = option;
    button.addEventListener("click", () => {
      void submitUserMessage(option, {
        followUpSelections: [option],
        followUpOther: "",
      });
    });
    els.followUpOptions.appendChild(button);
  });

  els.followUpOptions.hidden = false;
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

async function submitUserMessage(trimmed, { followUpSelections = [], followUpOther = "" } = {}) {
  if (!canSubmitMessage(trimmed, state.isLoading)) return;

  state = appendMessage(state, { role: "user", text: trimmed });
  els.chatInput.value = "";

  pendingFollowUpOptions = [];
  awaitingClarification = false;
  renderMessages();
  renderFollowUpOptions();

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
      followUpSelections,
      followUpOther,
    });

    state = {
      ...state,
      messages: state.messages
        .filter((m) => !m.typing)
        .concat({ role: "assistant", text: result.text, sources: result.sources || [] }),
    };

    pendingFollowUpOptions = result.followUpOptions || [];
    awaitingClarification = Boolean(result.needsClarification && pendingFollowUpOptions.length > 0);
    renderFollowUpOptions();

    if (awaitingClarification) {
      setStatus("Choose a follow-up option or type extra details.");
    } else {
      setStatus("Connected");
    }
  } catch (error) {
    pendingFollowUpOptions = [];
    awaitingClarification = false;
    renderFollowUpOptions();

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

async function handleSubmit(event) {
  event.preventDefault();
  const userText = els.chatInput.value;
  if (!canSubmitMessage(userText, state.isLoading)) return;

  const trimmed = userText.trim();
  if (awaitingClarification) {
    await submitUserMessage(trimmed, {
      followUpSelections: [],
      followUpOther: trimmed,
    });
    return;
  }

  await submitUserMessage(trimmed);
}

async function init() {
  const storedApiUrl = await getStoredApiBaseUrl();
  els.apiBaseUrl.value = storedApiUrl;

  if (SHOW_SETTINGS) {
    if (els.settingsToggle) {
      els.settingsToggle.hidden = false;
    }
    if (els.settingsPanel) {
      els.settingsPanel.hidden = true;
    }
    els.settingsToggle.addEventListener("click", () => {
      const expanded = els.settingsToggle.getAttribute("aria-expanded") === "true";
      els.settingsToggle.setAttribute("aria-expanded", String(!expanded));
      els.settingsPanel.hidden = expanded;
    });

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
  } else {
    if (els.settingsToggle) {
      els.settingsToggle.hidden = true;
    }
    if (els.settingsPanel) {
      els.settingsPanel.hidden = true;
    }
  }

  els.chatForm.addEventListener("submit", handleSubmit);

  renderMessages();
  setStatus("");
}

init();
