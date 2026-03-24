const FASTAPI_URL = process.env.NEXT_PUBLIC_API_URL;
console.log("Calling suggestions API...");
console.log("Suggestions response:", data);

export async function POST(request) {
  try {
    const body = await request.json();
    const res = await fetch(`${FASTAPI_URL}/suggestions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) return Response.json({ suggestions: [] });
    const data = await res.json();
    return Response.json(data);
  } catch {
    return Response.json({ suggestions: [] });
  }
}