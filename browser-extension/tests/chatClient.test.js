import test from "node:test";
import assert from "node:assert/strict";

import {
  buildChatPayload,
  normalizeFollowUpOptions,
  normalizeSources,
  requestChatReply,
} from "../src/chatClient.js";

test("buildChatPayload formats message and history for API", () => {
  const payload = buildChatPayload("Hello", [
    { role: "user", text: "Hi" },
    { role: "assistant", text: "Welcome" },
  ]);

  assert.deepEqual(payload, {
    message: "Hello",
    history: [
      { role: "user", text: "Hi" },
      { role: "assistant", text: "Welcome" },
    ],
  });
});

test("buildChatPayload includes follow-up fields when provided", () => {
  const payload = buildChatPayload(
    "Need more detail",
    [{ role: "user", text: "Start" }],
    ["Admission requirements"],
    "Tell me for international students"
  );

  assert.deepEqual(payload, {
    message: "Need more detail",
    history: [{ role: "user", text: "Start" }],
    follow_up_selections: ["Admission requirements"],
    follow_up_other: "Tell me for international students",
  });
});

test("normalizeSources always returns an array", () => {
  assert.deepEqual(normalizeSources(undefined), []);
  assert.deepEqual(normalizeSources(null), []);
  assert.deepEqual(normalizeSources([{ title: "Programs", url: "https://example.com" }]), [
    { title: "Programs", url: "https://example.com" },
  ]);
});

test("normalizeFollowUpOptions returns valid string options", () => {
  assert.deepEqual(normalizeFollowUpOptions(undefined), []);
  assert.deepEqual(normalizeFollowUpOptions(["A", "", 1, "B"]), ["A", "B"]);
});

test("requestChatReply posts to /api/chat and returns normalized response", async () => {
  const calls = [];
  const fakeFetch = async (url, options) => {
    calls.push({ url, options });
    return {
      ok: true,
      json: async () => ({
        text: "Sample answer",
        sources: [{ title: "Dal", url: "https://dal.ca" }],
        needs_clarification: true,
        follow_up_options: ["Programs", "Admissions"],
      }),
    };
  };

  const result = await requestChatReply({
    apiBaseUrl: "https://dalbot.example.com",
    message: "What is MACS?",
    history: [{ role: "user", text: "Hello" }],
    fetchImpl: fakeFetch,
  });

  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, "https://dalbot.example.com/api/chat");
  assert.equal(calls[0].options.method, "POST");

  const parsedBody = JSON.parse(calls[0].options.body);
  assert.equal(parsedBody.message, "What is MACS?");
  assert.equal(result.text, "Sample answer");
  assert.equal(result.sources.length, 1);
  assert.equal(result.needsClarification, true);
  assert.deepEqual(result.followUpOptions, ["Programs", "Admissions"]);
});
