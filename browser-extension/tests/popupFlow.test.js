import test from "node:test";
import assert from "node:assert/strict";

import {
  buildChatHistory,
  buildAssistantMessage,
  deriveClarificationState,
  statusFromAssistantResult,
} from "../src/popupFlow.js";

test("buildChatHistory excludes typing markers", () => {
  const history = buildChatHistory([
    { role: "assistant", text: "Hi" },
    { role: "assistant", text: "typing", typing: true },
    { role: "user", text: "Tell me about MACS" },
  ]);

  assert.deepEqual(history, [
    { role: "assistant", text: "Hi" },
    { role: "user", text: "Tell me about MACS" },
  ]);
});

test("buildAssistantMessage preserves sources", () => {
  const msg = buildAssistantMessage({
    text: "Answer",
    sources: [{ title: "Dal", url: "https://dal.ca" }],
  });

  assert.equal(msg.role, "assistant");
  assert.equal(msg.text, "Answer");
  assert.equal(msg.sources.length, 1);
});

test("deriveClarificationState enables follow-up options when needed", () => {
  const state = deriveClarificationState({
    needsClarification: true,
    followUpOptions: ["Programs", "Admissions"],
  });

  assert.equal(state.awaitingClarification, true);
  assert.deepEqual(state.pendingFollowUpOptions, ["Programs", "Admissions"]);
});

test("statusFromAssistantResult prefers clarification prompt when active", () => {
  const status = statusFromAssistantResult({ awaitingClarification: true });
  assert.equal(status, "Choose a follow-up option or type extra details.");

  const status2 = statusFromAssistantResult({ awaitingClarification: false });
  assert.equal(status2, "Connected");
});
