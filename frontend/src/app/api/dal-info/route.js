
<<<<<<< HEAD
const FASTAPI_URL = "http://backend:8000";
=======
const FASTAPI_URL = process.env.NEXT_PUBLIC_API_URL || "http://backend:8000";
>>>>>>> 8-navigation-for-pages-dal-online

// POST - Trigger the scrape
export async function POST(request) {
  try {
    const body = await request.json();

    const res = await fetch(`${FASTAPI_URL}/crawler/scrape`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (!res.ok) {
      return Response.json(
        { error: "Failed to start scraping" },
        { status: res.status }
      );
    }

    const data = await res.json();
    return Response.json(data);

  } catch (error) {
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
      const res = await fetch(`${FASTAPI_URL}/crawler/jobs/${jobId}`);
      const data = await res.json();
      return Response.json(data);
    }

    // Otherwise return stats
    const res = await fetch(`${FASTAPI_URL}/crawler/stats`);
    const data = await res.json();
    return Response.json(data);

  } catch (error) {
    return Response.json(
      { error: "Could not connect to scraper API. Is FastAPI running?" },
      { status: 500 }
    );
  }
}