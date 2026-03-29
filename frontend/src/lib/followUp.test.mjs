import test from "node:test";
import assert from "node:assert/strict";

import { normalizeQuestionOptions } from "./followUp.mjs";

test("normalizeQuestionOptions keeps only question-style options", () => {
  const out = normalizeQuestionOptions([
    "Admissions Deadlines",
    "Do you want tuition and funding details?",
    "Are you looking for admission requirements?",
    "  ",
  ]);

  assert.deepEqual(out, [
    "Do you want tuition and funding details?",
    "Are you looking for admission requirements?",
  ]);
});

test("normalizeQuestionOptions falls back when no valid question options", () => {
  const out = normalizeQuestionOptions(["Programs", "Fees"]);
  assert.deepEqual(out, ["Could you clarify what you want to focus on?"]);
});
