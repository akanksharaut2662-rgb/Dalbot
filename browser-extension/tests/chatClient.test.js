import test from "node:test";
import assert from "node:assert/strict";

import {
  buildChatPayload,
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

test("normalizeSources always returns an array", () => {
  assert.deepEqual(normalizeSources(undefined), []);
  assert.deepEqual(normalizeSources(null), []);
  assert.deepEqual(normalizeSources([{ title: "Programs", url: "https://example.com" }]), [
    { title: "Programs", url: "https://example.com" },
  ]);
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
});
