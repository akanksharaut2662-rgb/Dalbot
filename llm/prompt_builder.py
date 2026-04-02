"""Prompt builder for LLM answers."""


def build_prompt(query: str, context_chunks: list[str]) -> str:
    context_text = "\n\n".join(context_chunks)

    intro = "You are a Dalhousie University assistant."

    rules = [
        "- Use ONLY the provided context to answer the student's question.",
        (
            "- If the context contains specific navigation steps, you MUST follow "
            "them EXACTLY. Do not add generic steps or extra information."
        ),
        (
            "- Do not use external knowledge or suggest generic steps for "
            "DalOnline if manual paths are provided."
        ),
        "- If information is not found in the context, say: 'I couldn't find this information'.",
        (
            "- For general inquiries, provide a clear and descriptive summary of "
            "the context so the student gets a helpful answer directly. Use "
            "bullet points for structural clarity, but ensure the content is "
            "sufficiently detailed."
        )
    ]

    rules_section = "Rules:\n" + "\n".join(rules)
    context_section = f"Context:\n{context_text}"
    question_section = f"Question:\n{query}"

    prompt = "\n\n".join([
        intro,
        rules_section,
        context_section,
        question_section,
        "Answer:"
    ])

    return prompt
