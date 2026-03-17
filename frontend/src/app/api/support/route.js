const FASTAPI_URL = process.env.NEXT_PUBLIC_API_URL || "http://backend:8000";

export async function GET() {
  try {
    const res = await fetch(`${FASTAPI_URL}/support`);
    const data = await res.json();
    return Response.json(data);
  } catch (error) {
    return Response.json(
      { error: "Could not connect to support API. Is FastAPI running?" },
      { status: 500 }
    );
  }
}
