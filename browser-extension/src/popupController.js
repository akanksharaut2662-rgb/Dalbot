const GREETING_TEXT = "Hi! I am Dal Chat. Ask me anything about programs, admissions, fees, housing, or campus life.";

export function buildInitialState() {
  return {
    isLoading: false,
    messages: [{ role: "assistant", text: GREETING_TEXT }],
  };
}

export function appendMessage(state, message) {
  return {
    ...state,
    messages: [...state.messages, message],
  };
}

export function canSubmitMessage(text, isLoading) {
  if (isLoading) return false;
  return Boolean(text && text.trim());
}

export function createTypingIndicator() {
  return {
    role: "assistant",
    text: "Dal Chat is typing...",
    typing: true,
  };
}
