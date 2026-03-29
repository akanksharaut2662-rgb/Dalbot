/**
 * TDD - Theme Toggle
 * RED phase: test before implementation
 */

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

// Simulate the theme mode logic we're about to build
function getThemeMode(stored) {
  if (stored === "dark") return "dark";
  if (stored === "light") return "light";
  return "light"; // default
}

function toggleMode(current) {
  return current === "light" ? "dark" : "light";
}

console.log("\nRunning theme toggle tests...\n");

assert(getThemeMode("dark") === "dark", "returns dark when stored is dark");
assert(getThemeMode("light") === "light", "returns light when stored is light");
assert(getThemeMode(null) === "light", "defaults to light when nothing stored");
assert(toggleMode("light") === "dark", "toggles light to dark");
assert(toggleMode("dark") === "light", "toggles dark to light");

console.log(`\n${passed} passed, ${failed} failed\n`);
if (failed > 0) process.exit(1);