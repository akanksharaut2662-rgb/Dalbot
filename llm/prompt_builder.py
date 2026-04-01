"""Prompt builder for LLM answers."""


def build_prompt(query: str, context_chunks: list[str]) -> str:
    context_text = "\n\n".join(context_chunks)

    return "\n\n".join([
        "You are a Dalhousie University assistant.",
        "Rules:",
        "- Use ONLY the given context",
        "- If not found, say: I couldn't find this information",
        "- Keep answer under 10 lines",
        "- Prefer bullet points or steps",
        "",
        f"Context:\n{context_text}",
        f"Question:\n{query}",
        "Answer:"
    ])