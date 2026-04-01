"""Prompt builder for LLM answers."""


def build_prompt(query: str, context_chunks: list[str]) -> str:
    context_text = "\n\n".join(context_chunks)

    intro = "You are a helpful university assistant."

    instruction = (
        "Use the context below to answer the student's question. "
        "If the context contains navigation steps (DALONLINE_NAVIGATION_STEPS), you MUST follow them exactly. "
        "Do not use external knowledge or suggest generic steps if provided with manual navigation paths."
    )

    context_section = f"Context:\n{context_text}"
    question_section = f"Question:\n{query}"

    closing = (
        "Answer clearly and concisely. "
        "If navigation steps are present, list them clearly and do not deviate from the provided path."
    )

    prompt = "\n\n".join([
        intro,
        instruction,
        context_section,
        question_section,
        closing,
    ])

    return prompt
