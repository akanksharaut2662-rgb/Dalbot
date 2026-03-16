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
  const header = `Chat History: ${title}`;
  const separator = "=".repeat(header.length);
  const lines = messages.map((m) => {
    const label = m.role === "user" ? "User" : "Assistant";
    return `${label}: ${m.text}`;
  });
  return [header, separator, "", ...lines, ""].join("\n");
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
