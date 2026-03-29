import test from "node:test";
import assert from "node:assert/strict";

import {
  buildInitialState,
  appendMessage,
  canSubmitMessage,
  createTypingIndicator,
} from "../src/popupController.js";

test("buildInitialState returns baseline extension UI state", () => {
  const state = buildInitialState();

  assert.equal(state.isLoading, false);
  assert.equal(state.messages.length, 1);
  assert.equal(state.messages[0].role, "assistant");
});

test("appendMessage returns a new immutable messages array", () => {
  const state = buildInitialState();
  const updated = appendMessage(state, { role: "user", text: "hello" });

  assert.equal(state.messages.length + 1, updated.messages.length);
  assert.equal(updated.messages.at(-1).text, "hello");
  assert.notEqual(updated.messages, state.messages);
});

test("canSubmitMessage rejects blank input and loading state", () => {
  assert.equal(canSubmitMessage("", false), false);
  assert.equal(canSubmitMessage("   ", false), false);
  assert.equal(canSubmitMessage("hello", true), false);
  assert.equal(canSubmitMessage("hello", false), true);
});

test("createTypingIndicator returns extension-safe metadata", () => {
  const indicator = createTypingIndicator();
  assert.equal(indicator.role, "assistant");
  assert.equal(indicator.typing, true);
});
