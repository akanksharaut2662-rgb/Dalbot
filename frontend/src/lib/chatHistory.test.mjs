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

  assert.match(transcript, /Chat History: Admissions Questions/);
  assert.match(transcript, /User: How do I apply\?/);
  assert.match(transcript, /Assistant: Use the admissions portal\./);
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
