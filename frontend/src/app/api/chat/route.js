const FASTAPI_URL = process.env.NEXT_PUBLIC_API_URL || "http://backend:8000";
console.log("FASTAPI_URL =", FASTAPI_URL);

export async function POST(request) {
  try {
    const body = await request.json();
    const res = await fetch(`${FASTAPI_URL}/chat`, {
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
    console.error("CHAT ERROR:", error);

    if (error.name === "AbortError") {
      return Response.json(
        { error: "Chat request timed out. Please try again." },
        { status: 504 }
      );
    }
    return Response.json(
      { error: error.message || "Could not connect to chat API. Is the backend running?" },
      { status: 500 }
    );
  }
}
