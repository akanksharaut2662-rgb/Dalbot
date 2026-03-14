Dalhousie University AI Chatbot

Project Overview:

The Dalhousie University AI Chatbot is an intelligent, web-based conversational system designed to help students, applicants, and visitors quickly access accurate information from official Dalhousie University sources.

Instead of relying on static FAQs or manual search, the chatbot uses natural language understanding and semantic search to deliver context-aware responses sourced directly from Dalhousie University’s public website content.

The system is built with scalability, maintainability, and academic integrity in mind, making it suitable for future expansion across additional university services.

Project Objectives

•	Provide accurate and up-to-date answers using official Dalhousie University web content
•	Enable natural language interaction for common academic and administrative queries
•	Reduce manual effort required to search university websites
•	Demonstrate practical application of AI, NLP, and database design concepts
•	Design a modular and extensible 

Key Features

•	Natural language query understanding
•	Sitemap-based web scraping from official Dalhousie University pages
•	Semantic search using text embeddings
•	Context-aware multi-turn conversations
•	Rule-based and retrieval-based response handling
•	Analytics for monitoring usage and improving responses
•	Secure, cloud-ready 


System Architecture (High Level)

•	Data Source Layer – Official Dalhousie University website content
•	Web Scraping Layer – Sitemap-driven crawling and content extraction
•	Data Processing & Storage – Cleaned text, structured documents, and embeddings
•	AI & NLP Engine – Intent detection, entity recognition, semantic similarity
•	Dialogue Manager – Conversation flow and response strategy selection
•	User Interface – Web-based chat interface
•	Analytics & Monitoring usage metrics and performance tracking

This separation of concerns ensures scalability, maintainability, and clarity of design.

Technologies Used

•	Programming Language: Python
•	Web Scraping: Scrapy, BeautifulSoup
•	AI / NLP: Pre-trained Large Language Models (LLMs), text embeddings
•	Database: MySQL (structured data), Vector database (semantic search)
•	Backend Framework: REST-based service architecture
•	Frontend: Web-based chat interface
•	Cloud & Security: 


Note: The project uses a pre-trained LLM for inference and response generation. The model is not trained from scratch, which aligns with industry-standard AI system design practices.

Data Ethics & Compliance

•	Only publicly available Dalhousie University data is used
•	No personal or sensitive user data is stored
•	Secure communication using HTTPS
•	Designed with privacy 


Future Enhancements

•	Voice-based interaction
•	Multilingual support
•	Personalized responses based on user role (student, applicant, staff)
•	Improved feedback-driven learning loop


Target Audience

•	Prospective students
•	Current Dalhousie University students
•	Visitors seeking academic or administrative information

Running locally (development)

The project uses a virtual environment named `.venv` (not `venv`). From the project root in PowerShell:

```
.\.venv\Scripts\Activate.ps1
```

After activation the prompt will show `(.venv)`. Then run the backend with `uvicorn api.main:app --reload --port 8000` or scripts such as `python scripts/backfill_embeddings.py`.

RAG answer generation (Groq)

The chat uses Groq to generate answers from retrieved chunks when `GROQ_API_KEY` is set. Get a free key at [console.groq.com](https://console.groq.com/keys) and add it to `.env`. Full steps are in **FREE_LLM_SETUP.md**. If the key is not set or Groq fails, the chat falls back to returning the top retrieved chunk.

Testing (TDD)

Unit and API tests for RAG, chat engine, Groq (agent/llm), and Chat API live in `test/`. From project root (with `.venv` activated):

```
python -m unittest discover -s test -p "test_rag_*.py" -v
python -m unittest discover -s test -p "test_chat_api.py" -v
python -m unittest discover -s test -p "test_llm.py" -v
```

See `test/TDD_README.md` for a short description of each test module. No database or API keys are required; external calls are mocked.

