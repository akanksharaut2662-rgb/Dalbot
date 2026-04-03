const FASTAPI_URL = process.env.NEXT_PUBLIC_API_URL || "http://backend:8000";
console.log("FASTAPI_URL =", FASTAPI_URL);

export async function POST(request) {
  try {
    const { user_query, bot_response } = await request.json();

    const res = await fetch(`${FASTAPI_URL}/suggestions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_query, bot_response }),
    });

    let data;
    try {
      data = await res.json();
    } catch (err) {
      const text = await res.text();
      console.error("FastAPI returned non-JSON:", text);
      data = { suggestions: [] };
    }

    return new Response(
      JSON.stringify({ suggestions: data.suggestions || [] }),
      { status: 200 }
    );
  } catch (err) {
    console.error("Suggestions API error:", err);
    return new Response(JSON.stringify({ suggestions: [] }), { status: 200 });
  }
}