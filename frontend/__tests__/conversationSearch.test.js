/**
 * TDD: In-conversation search (current thread only).
 *
 * Acceptance criteria:
 * - Search input in chat UI (covered by ChatLayout integration / manual QA; logic here)
 * - User can enter keywords to search messages
 * - Matching messages are highlighted or filtered (logic: indices + highlight segments)
 * - Search applies only to the messages array for the active conversation (call site passes currentMessages)
 */

import {
  normalizeSearchQuery,
  getMatchingMessageIndices,
  splitTextForHighlight,
  escapeRegExp,
} from "../src/lib/conversationSearch.mjs";

describe("normalizeSearchQuery", () => {
  test("trims whitespace", () => {
    expect(normalizeSearchQuery("  hello  ")).toBe("hello");
  });

  test("returns empty string for null or undefined", () => {
    expect(normalizeSearchQuery(null)).toBe("");
    expect(normalizeSearchQuery(undefined)).toBe("");
  });

  test("returns empty string when only whitespace", () => {
    expect(normalizeSearchQuery("   \t\n  ")).toBe("");
  });
});

describe("escapeRegExp", () => {
  test("escapes special regex characters", () => {
    expect(escapeRegExp("a+b")).toBe("a\\+b");
    expect(escapeRegExp("(foo)")).toBe("\\(foo\\)");
    expect(escapeRegExp("file.txt")).toBe("file\\.txt");
  });
});

describe("getMatchingMessageIndices (current conversation messages only)", () => {
  const messages = [
    { role: "assistant", text: "Welcome to Dalhousie." },
    { role: "user", text: "What are tuition fees?" },
    { role: "assistant", text: "Tuition varies by program. See the finance page." },
  ];

  test("returns null when query is empty (search inactive)", () => {
    expect(getMatchingMessageIndices(messages, "")).toBeNull();
    expect(getMatchingMessageIndices(messages, "   ")).toBeNull();
  });

  test("matches case-insensitively on message text", () => {
    expect(getMatchingMessageIndices(messages, "TUITION")).toEqual([1, 2]);
  });

  test("returns empty array when no message matches", () => {
    expect(getMatchingMessageIndices(messages, "scholarship")).toEqual([]);
  });

  test("treats missing text as non-matching", () => {
    const mixed = [{ role: "user" }, { role: "user", text: "hello" }];
    expect(getMatchingMessageIndices(mixed, "hello")).toEqual([1]);
  });
});

describe("splitTextForHighlight", () => {
  test("returns single non-highlight segment when query inactive", () => {
    expect(splitTextForHighlight("Hello world", "")).toEqual([{ text: "Hello world", highlight: false }]);
  });

  test("highlights case-insensitive matches", () => {
    expect(splitTextForHighlight("Hello World", "world")).toEqual([
      { text: "Hello ", highlight: false },
      { text: "World", highlight: true },
    ]);
  });

  test("handles multiple occurrences", () => {
    expect(splitTextForHighlight("foo bar foo", "foo")).toEqual([
      { text: "foo", highlight: true },
      { text: " bar ", highlight: false },
      { text: "foo", highlight: true },
    ]);
  });

  test("returns whole text as non-highlight when no match", () => {
    expect(splitTextForHighlight("abc", "zzz")).toEqual([{ text: "abc", highlight: false }]);
  });
});
