/**
 * RED phase: test before implementation
 */

// Simple test runner (no extra packages needed)
let passed = 0;
let failed = 0;

function assert(condition, message) {
  if (condition) {
    console.log(`  ✓ ${message}`);
    passed++;
  } else {
    console.error(`  ✗ ${message}`);
    failed++;
  }
}

// Mock fetch
global.fetch = async (url, options) => {
  const body = JSON.parse(options.body);
  // Simulate backend returning 3 suggestions
  if (url === "/api/suggestions" && body.user_query && body.bot_response) {
    return {
      ok: true,
      json: async () => ({
        suggestions: [
          "What are the fees for MACS?",
          "When is the application deadline?",
          "Is MACS available online?"
        ]
      })
    };
  }
  return { ok: false, json: async () => ({}) };
};

// The function we're testing (copy from ChatLayout once implemented)
async function getSuggestions(userQuery, botResponse) {
  try {
    const res = await fetch("/api/suggestions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_query: userQuery, bot_response: botResponse }),
    });
    if (!res.ok) return [];
    const data = await res.json();
    return data.suggestions || [];
  } catch {
    return [];
  }
}

// Run tests
async function runTests() {
  console.log("\nRunning getSuggestions tests...\n");

  const result = await getSuggestions(
    "Tell me about MACS program",
    "MACS is a Master of Applied Computer Science at Dalhousie."
  );

  assert(Array.isArray(result), "returns an array");
  assert(result.length === 3, "returns 3 suggestions");
  assert(result.every(q => q.includes("?")), "all suggestions are questions");
  assert(result[0].includes("fees"), "first suggestion is relevant");

  // Test fallback on empty query
  const empty = await getSuggestions("", "");
  assert(Array.isArray(empty), "returns array on empty input");

  console.log(`\n${passed} passed, ${failed} failed\n`);
  if (failed > 0) process.exit(1);
}

runTests();