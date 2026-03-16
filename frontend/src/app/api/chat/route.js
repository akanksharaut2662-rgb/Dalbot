const FASTAPI_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function POST(request) {
  try {
    const body = await request.json();
    const res = await fetchWithTimeout(`${FASTAPI_URL}/chat`, {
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
