export function buildChatPayload(message, history = [], followUpSelections = [], followUpOther = "") {
  const payload = {
    message,
    history: history.map((item) => ({ role: item.role, text: item.text })),
  };

  if (Array.isArray(followUpSelections) && followUpSelections.length > 0) {
    payload.follow_up_selections = followUpSelections;
  }

  if (typeof followUpOther === "string" && followUpOther.trim()) {
    payload.follow_up_other = followUpOther.trim();
  }

  return payload;
}

export function normalizeSources(sources) {
  return Array.isArray(sources) ? sources : [];
}

export function normalizeFollowUpOptions(options) {
  return Array.isArray(options) ? options.filter((opt) => typeof opt === "string" && opt.trim()) : [];
}

function joinApiChatUrl(baseUrl) {
  const trimmed = String(baseUrl || "").trim();
  if (!trimmed) {
    throw new Error("API base URL is required.");
  }
  return `${trimmed.replace(/\/$/, "")}/api/chat`;
}

export async function requestChatReply({
  apiBaseUrl,
  message,
  history = [],
  followUpSelections = [],
  followUpOther = "",
  fetchImpl = fetch,
}) {
  const url = joinApiChatUrl(apiBaseUrl);

  const response = await fetchImpl(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(buildChatPayload(message, history, followUpSelections, followUpOther)),
  });

  let data = {};
  try {
    data = await response.json();
  } catch {
    data = {};
  }

  if (!response.ok) {
    throw new Error(data?.error || "Unable to get response from Dalbot.");
  }

  return {
    text: data?.text || "Sorry, I could not find an answer.",
    sources: normalizeSources(data?.sources),
    needsClarification: Boolean(data?.needs_clarification),
    followUpOptions: normalizeFollowUpOptions(data?.follow_up_options),
  };
}
