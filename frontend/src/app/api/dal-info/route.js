
const FASTAPI_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const REQUEST_TIMEOUT_MS = 15000;

async function safeJson(res) {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

async function fetchWithTimeout(url, options = {}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    clearTimeout(timeoutId);
  }
}

// POST - Trigger the scrape
export async function POST(request) {
  try {
    const body = await request.json();

    const res = await fetchWithTimeout(`${FASTAPI_URL}/crawler/scrape`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (!res.ok) {
      const payload = await safeJson(res);
      return Response.json(
        {
          error: payload?.detail || payload?.error || "Failed to start scraping",
        },
        { status: res.status }
      );
    }

    const data = await res.json();
    return Response.json(data);

  } catch (error) {
    if (error.name === "AbortError") {
      return Response.json(
        { error: "Scrape request timed out. Please try again." },
        { status: 504 }
      );
    }
    return Response.json(
      { error: "Could not connect to scraper API. Is FastAPI running?" },
      { status: 500 }
    );
  }
}

// GET - Check job status
export async function GET(request) {
  try {
    const { searchParams } = new URL(request.url);
    const jobId = searchParams.get("jobId");

    // If jobId provided, check specific job status
    if (jobId) {
      const res = await fetchWithTimeout(`${FASTAPI_URL}/crawler/jobs/${jobId}`);
      if (!res.ok) {
        const payload = await safeJson(res);
        return Response.json(
          { error: payload?.detail || payload?.error || "Failed to get job status" },
          { status: res.status }
        );
      }
      const data = await res.json();
      return Response.json(data);
    }

    // Otherwise return stats
    const res = await fetchWithTimeout(`${FASTAPI_URL}/crawler/stats`);
    if (!res.ok) {
      const payload = await safeJson(res);
      return Response.json(
        { error: payload?.detail || payload?.error || "Failed to get scrape stats" },
        { status: res.status }
      );
    }
    const data = await res.json();
    return Response.json(data);

  } catch (error) {
    if (error.name === "AbortError") {
      return Response.json(
        { error: "Status request timed out. Please try again." },
        { status: 504 }
      );
    }
    return Response.json(
      { error: "Could not connect to scraper API. Is FastAPI running?" },
      { status: 500 }
    );
  }
}