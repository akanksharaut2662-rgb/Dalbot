export function buildChatHistory(messages = []) {
  return messages
    .filter((message) => !message.typing)
    .map((message) => ({ role: message.role, text: message.text }));
}

export function buildAssistantMessage(result = {}) {
  return {
    role: "assistant",
    text: result.text || "Sorry, I could not find an answer.",
    sources: Array.isArray(result.sources) ? result.sources : [],
  };
}

export function deriveClarificationState(result = {}) {
  const pendingFollowUpOptions = Array.isArray(result.followUpOptions)
    ? result.followUpOptions.filter((opt) => typeof opt === "string" && opt.trim())
    : [];

  return {
    pendingFollowUpOptions,
    awaitingClarification: Boolean(result.needsClarification && pendingFollowUpOptions.length > 0),
  };
}

export function statusFromAssistantResult({ awaitingClarification }) {
  return awaitingClarification
    ? "Choose a follow-up option or type extra details."
    : "Connected";
}
