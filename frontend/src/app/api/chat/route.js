const FASTAPI_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const CHAT_API_TIMEOUT_MS = Number(process.env.CHAT_API_TIMEOUT_MS || 120000);

function getBackendCandidates() {
  const candidates = [];
  if (FASTAPI_URL) candidates.push(FASTAPI_URL);
  if (!candidates.includes("http://localhost:8000")) {
    candidates.push("http://localhost:8000");
  }
  if (!candidates.includes("http://127.0.0.1:8000")) {
    candidates.push("http://127.0.0.1:8000");
  }
  return candidates;
}

async function safeJson(res) {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

async function fetchWithTimeout(url, options = {}, timeoutMs = CHAT_API_TIMEOUT_MS) {
  const controller = new AbortController();
  const id = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(id);
  }
}

export async function POST(request) {
  try {
    const body = await request.json();

    let lastError = null;
    for (const baseUrl of getBackendCandidates()) {
      try {
        const res = await fetchWithTimeout(`${baseUrl}/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });

        if (!res.ok) {
          const payload = await safeJson(res);
          return Response.json(
            { error: payload?.detail || payload?.error || "Chat request failed" },
            { status: res.status }
          );
        }

        const data = await res.json();
        return Response.json(data);
      } catch (error) {
        lastError = error;
      }
    }

    throw lastError || new Error("No backend candidates available");
  } catch (error) {
    if (error.name === "AbortError") {
      return Response.json(
        { error: "Chat request timed out. Please try again." },
        { status: 504 }
      );
    }
    return Response.json(
      { error: "Could not connect to chat API. Is the backend running?" },
      { status: 500 }
    );
  }
}
