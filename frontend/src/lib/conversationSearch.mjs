/**
 * In-conversation search helpers (active thread only; caller passes current messages).
 */

/**
 * @param {unknown} q
 * @returns {string}
 */
export function normalizeSearchQuery(q) {
  if (q == null) return "";
  return String(q).trim();
}

/**
 * @param {string} s
 * @returns {string}
 */
export function escapeRegExp(s) {
  return String(s).replace(/[\\^$*+?.()|[\]{}]/g, "\\$&");
}

/**
 * Indices of messages whose `text` contains the query (case-insensitive).
 * @param {Array<{ text?: string }>} messages
 * @param {string} query
 * @returns {number[] | null} null when search is inactive (empty query)
 */
export function getMatchingMessageIndices(messages, query) {
  const q = normalizeSearchQuery(query);
  if (!q) return null;
  const needle = q.toLowerCase();
  const indices = [];
  messages.forEach((m, i) => {
    const text = typeof m?.text === "string" ? m.text : "";
    if (text.toLowerCase().includes(needle)) indices.push(i);
  });
  return indices;
}

/**
 * Split message text into segments for highlighting matches (case-insensitive).
 * @param {string} text
 * @param {string} query
 * @returns {{ text: string, highlight: boolean }[]}
 */
export function splitTextForHighlight(text, query) {
  const raw = text == null ? "" : String(text);
  const q = normalizeSearchQuery(query);
  if (!q) return [{ text: raw, highlight: false }];

  const re = new RegExp(escapeRegExp(q), "gi");
  const out = [];
  let last = 0;
  let m;

  while ((m = re.exec(raw)) !== null) {
    if (m.index > last) {
      out.push({ text: raw.slice(last, m.index), highlight: false });
    }
    out.push({ text: m[0], highlight: true });
    last = m.index + m[0].length;
    if (m[0].length === 0) {
      re.lastIndex += 1;
    }
  }

  if (last < raw.length) {
    out.push({ text: raw.slice(last), highlight: false });
  }

  if (out.length === 0) return [{ text: raw, highlight: false }];
  return out;
}
