import test from "node:test";
import assert from "node:assert/strict";

import { formatChatHistory, triggerChatHistoryDownload } from "./chatHistory.mjs";

test("formatChatHistory returns readable transcript", () => {
  const transcript = formatChatHistory({
    title: "Admissions Questions",
    messages: [
      { role: "user", text: "How do I apply?" },
      { role: "assistant", text: "Use the admissions portal." },
    ],
  });

  // Header section
  assert.match(transcript, /Dalhousie University AI Chatbot/);
  assert.match(transcript, /Conversation\s*:\s*Admissions Questions/);
  assert.match(transcript, /Messages\s*:\s*2/);
  assert.match(transcript, /Exported\s*:/);

  // Message content
  assert.match(transcript, /\[01\] You/);
  assert.match(transcript, /How do I apply\?/);
  assert.match(transcript, /\[02\] Dalhousie Assistant/);
  assert.match(transcript, /Use the admissions portal\./);

  // Footer
  assert.match(transcript, /End of chat history/);
  assert.match(transcript, /https:\/\/www\.dal\.ca/);
});

test("triggerChatHistoryDownload creates and clicks a download link", () => {
  const clicks = [];
  let lastBlob = null;
  let removed = false;

  const mockAnchor = {
    href: "",
    download: "",
    click: () => clicks.push("clicked"),
  };

  const mockDocument = {
    body: {
      appendChild: () => undefined,
      removeChild: () => {
        removed = true;
      },
    },
    createElement: (tag) => {
      assert.equal(tag, "a");
      return mockAnchor;
    },
  };

  const mockUrl = {
    createObjectURL: (blob) => {
      lastBlob = blob;
      return "blob:mock";
    },
    revokeObjectURL: () => undefined,
  };

  triggerChatHistoryDownload(
    {
      title: "Session",
      messages: [{ role: "assistant", text: "Hello" }],
    },
    {
      documentRef: mockDocument,
      urlRef: mockUrl,
    }
  );

  assert.equal(clicks.length, 1);
  assert.equal(mockAnchor.href, "blob:mock");
  assert.match(mockAnchor.download, /^chat-history-session-\d{4}-\d{2}-\d{2}\.txt$/);
  assert.ok(lastBlob instanceof Blob);
  assert.equal(removed, true);
});
