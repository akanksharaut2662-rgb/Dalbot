# Groq Setup for RAG Chat

The chatbot uses Groq to generate answers from retrieved content. Groq offers a free tier; no credit card required.

---

## Steps to get your free Groq API key

1. Open **https://console.groq.com** in your browser.
2. Sign up with your **email**, or use **Google** / **GitHub**.
3. After logging in, go to **API Keys**: https://console.groq.com/keys (or click "API Keys" in the sidebar).
4. Click **"Create API Key"**.
5. Give it a name (e.g. "Dal Chatbot"), set expiration to **"No expiration"** if you want, then submit.
6. **Copy the key** (it starts with `gsk_`). Groq shows it only once; store it somewhere safe.
7. Add it to your project `.env` file:
   ```
   GROQ_API_KEY=gsk_your_key_here
   ```

---

## Optional

- **Model:** Default is `llama-3.1-8b-instant`. Set `GROQ_MODEL=llama-3.3-70b-versatile` in `.env` for a larger model (still free tier).

---

## Free tier limits (as of 2025)

- About 14,400 requests per day
- About 30 requests per minute

---

## Dependencies

- Groq is called via the `openai` Python package (Groq's endpoint is compatible). Run `pip install openai` (already in `requirements.txt`).

After setting `GROQ_API_KEY` and installing dependencies, restart the backend; the chat will use Groq to generate answers from the retrieved chunks. If the key is not set, the chat falls back to returning the top retrieved chunk.
