/**
 * TDD - Scroll to bottom button
 * RED phase: test before implementation
 */

let passed = 0;
let failed = 0;

function assert(condition, message) {
  if (condition) {
    console.log(`  ${message}`);
    passed++;
  } else {
    console.error(` ${message}`);
    failed++;
  }
}

// Logic to implement
function shouldShowScrollButton(scrollTop, scrollHeight, clientHeight, threshold = 100) {
  return scrollHeight - scrollTop - clientHeight > threshold;
}

console.log("\nRunning scroll button tests...\n");

assert(shouldShowScrollButton(0, 1000, 400) === true, "shows button when far from bottom");
assert(shouldShowScrollButton(900, 1000, 400) === false, "hides button when near bottom");
assert(shouldShowScrollButton(600, 1000, 400) === false, "hides button when at bottom");
assert(shouldShowScrollButton(0, 500, 400) === true, "shows button on long chat");
assert(shouldShowScrollButton(100, 201, 100) === false, "hides when just at threshold");

console.log(`\n${passed} passed, ${failed} failed\n`);
if (failed > 0) process.exit(1);