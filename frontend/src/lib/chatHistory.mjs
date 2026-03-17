/**
 * chatHistory.mjs
 * Utility functions for formatting and downloading chat history.
 */

/**
 * Formats a conversation into a human-readable transcript string.
 * @param {{ title: string, messages: Array<{role: string, text: string}> }} conversation
 * @returns {string}
 */
export function formatChatHistory({ title, messages }) {
  const now = new Date();
  const exportedAt = now.toLocaleString("en-CA", {
    year: "numeric", month: "long", day: "numeric",
    hour: "2-digit", minute: "2-digit",
  });

  const divider = "-".repeat(60);
  const header = [
    "============================================================",
    "  Dalhousie University AI Chatbot — Chat History",
    "============================================================",
    `  Conversation : ${title}`,
    `  Exported     : ${exportedAt}`,
    `  Messages     : ${messages.length}`,
    "============================================================",
    "",
  ].join("\n");

  const body = messages.map((m, i) => {
    const label = m.role === "user" ? "You" : "Dalhousie Assistant";
    const index = String(i + 1).padStart(2, "0");
    const sources =
      m.role === "assistant" && m.sources && m.sources.length > 0
        ? "\n" + m.sources.map((s) => `     Source: ${s.title} — ${s.url}`).join("\n")
        : "";
    return `[${index}] ${label}\n     ${m.text}${sources}`;
  }).join("\n\n" + divider + "\n\n");

  const footer = [
    "",
    "============================================================",
    "  End of chat history",
    "  For more info visit: https://www.dal.ca",
    "============================================================",
  ].join("\n");

  return header + body + footer;
}

/**
 * Triggers a .txt file download of the conversation in the browser.
 * @param {{ title: string, messages: Array<{role: string, text: string}> }} conversation
 * @param {{ documentRef?: Document, urlRef?: typeof URL }} options - injectable for testing
 */
export function triggerChatHistoryDownload(
  conversation,
  { documentRef = document, urlRef = URL } = {}
) {
  const text = formatChatHistory(conversation);
  const blob = new Blob([text], { type: "text/plain" });
  const blobUrl = urlRef.createObjectURL(blob);

  const slug = conversation.title.toLowerCase().replace(/\s+/g, "-");
  const date = new Date().toISOString().slice(0, 10);
  const filename = `chat-history-${slug}-${date}.txt`;

  const anchor = documentRef.createElement("a");
  anchor.href = blobUrl;
  anchor.download = filename;
  documentRef.body.appendChild(anchor);
  anchor.click();
  documentRef.body.removeChild(anchor);
  urlRef.revokeObjectURL(blobUrl);
}
