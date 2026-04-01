"""Prompt builder for LLM answers."""


def build_prompt(query: str, context_chunks: list[str]) -> str:
    context_text = "\n\n".join(context_chunks)

    prompt = f"""
You are a helpful university assistant.

Use the context below to answer the student's question.
If the context contains navigation steps, explain them in a friendly, step-by-step way.

Context:
{context_text}

Question:
{query}

Answer clearly and concisely. If the context contains navigation steps, explain them in a friendly, step-by-step way.
"""

    return prompt
