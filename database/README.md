Database Setup

This folder contains the database schema and setup files for the AI chatbot system.

The database is designed for:
- Web crawling
- PDF/DOC processing
- AI content chunking
- Search indexing (without vector DB)
- Chat session storage

Tables:

•	urls: Stores all discovered URLs (registry for crawling).
•	pages: Stores crawled HTML pages and extracted content.
•	files: Stores processed files (PDF, DOC, etc.) and extracted text.
•	content_chunks: Stores AI-readable content chunks.
•	search_index: Keyword-based search index (no vector database).
•	chat_sessions: Stores chatbot sessions.
•	chat_messages: Stores both user messages and AI responses.

Setup:

1. Connect to the database:
mysql -u CSCI5308_4_DEVINT_USER -p CSCI5308_4_DEVINT

2. Use the database:
USE CSCI5308_4_DEVINT;

3. Run the SQL file:
SOURCE database/create_tables.sql;


