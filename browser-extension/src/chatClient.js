export function buildChatPayload(message, history = []) {
  return {
    message,
    history: history.map((item) => ({ role: item.role, text: item.text })),
  };
}

export function normalizeSources(sources) {
  return Array.isArray(sources) ? sources : [];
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
  fetchImpl = fetch,
}) {
  const url = joinApiChatUrl(apiBaseUrl);

  const response = await fetchImpl(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(buildChatPayload(message, history)),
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
  };
}
