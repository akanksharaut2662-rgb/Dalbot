export function normalizeQuestionOptions(options) {
  const fallback = ["Could you clarify what you want to focus on?"];
  if (!Array.isArray(options)) return fallback;

  const cleaned = options
    .map((o) => (typeof o === "string" ? o.trim() : ""))
    .filter((o) => o.length > 0 && o.endsWith("?"));

  if (cleaned.length === 0) return fallback;

  return [...new Set(cleaned)].slice(0, 6);
}
