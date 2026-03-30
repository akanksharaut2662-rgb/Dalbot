# Project Scope Document

Project Title: Context-Aware Website Navigation Chatbot for Dalhousie University (DalBot)

## 1. Project Objectives and Goals

The objective of this project is to design and develop a context-aware chatbot web application that assists users in navigating Dalhousie University's website and retrieving relevant information more efficiently.

The chatbot aims to:
- Help users locate relevant Dalhousie webpages using natural language queries.
- Reduce confusion caused by complex website navigation.
- Provide direct links to publicly accessible pages along with AI-generated summarized answers.
- Provide clear navigation paths for pages that require Dalhousie login credentials (e.g., Dal Online).
- Support multi-turn conversational interactions with follow-up questions and clarification prompts.
- Offer a support contact directory for university departments.

## 2. Project Deliverables

The project delivers the following:
- A functional web-based chatbot application (Next.js frontend).
- A Chrome/Edge browser extension providing popup chat access from any browser tab.
- A backend REST API (FastAPI) that processes user queries and manages conversation context.
- A RAG (Retrieval-Augmented Generation) pipeline that retrieves relevant content from the database and generates answers using a local LLM.
- A structured MySQL database containing:
  - Public Dalhousie website pages (scraped and chunked)
  - Downloadable documents (PDFs, DOCX) with extracted text
  - Navigation paths for login-restricted pages (Dal Online)
  - Support contact information
- An admin dashboard with scrape controls, data freshness stats, and job monitoring.
- Automated weekly data refresh via background scheduler.
- User experience features: message pinning, chat history download, conversation search, theme toggle (light/dark mode), follow-up suggestions.
- Project documentation including system architecture, data collection approach, dependencies, design principles, TDD evidence, and usage scenarios.

## 3. Scope Inclusions and Exclusions

### Scope Inclusions
- Natural language input from users.
- Multi-turn conversational context within a single session (follow-up questions, clarification).
- Scraping and storing publicly accessible Dalhousie website pages and documents.
- Navigation guidance for login-restricted pages without accessing them.
- Retrieval-Augmented Generation (RAG) using a local LLM (Ollama) to generate context-aware answers from scraped content.
- Returning responses that include:
  - AI-generated summarized answers with source links
  - Direct webpage links
  - Step-by-step navigation paths (for Dal Online)
  - Support contact information
  - Follow-up question suggestions
- Admin-triggered and scheduled automated web scraping.
- Browser extension for quick access to the chatbot.
- Message pinning, chat history export, and conversation search.

### Scope Exclusions
- Deploying the chatbot on Dalhousie's official website.
- Scraping or accessing pages behind Dalhousie authentication.
- Academic advising, decision-making, or personalized recommendations.
- Real-time browsing or search across the live internet.
- Fine-tuning or training custom language models.

## 4. Project Requirements

### Functional Requirements
- The system shall accept natural language queries from users.
- The system shall maintain conversational context per session for follow-up questions.
- The system shall retrieve relevant content chunks from the database using semantic search (vector similarity or keyword scoring).
- The system shall generate answers using a local LLM with retrieved content as context (RAG).
- The system shall fall back to returning the top search result directly if the LLM is unavailable.
- The system shall return source links alongside generated answers.
- The system shall provide follow-up question suggestions based on the conversation.
- The system shall handle ambiguous or broad queries by requesting clarification with selectable options.
- The system shall provide navigation paths for Dal Online pages.
- The system shall allow admin-triggered scraping via an authenticated API endpoint.
- The system shall automatically refresh scraped data on a weekly schedule.
- The system shall support message pinning, chat history download, and conversation search.

### Non-Functional Requirements
- The system shall be lightweight and responsive.
- The system shall not store long-term user data.
- The system shall operate using free and open-source resources (no paid API keys).
- The system shall run locally or via Docker without external cloud dependencies.
- The system shall be deployable on the Dalhousie VM infrastructure.

## 5. Target Audience

The primary target audience includes:
- New and prospective Dalhousie students.
- Graduate students navigating academic resources.
- Users unfamiliar with Dalhousie's website structure.

### Secondary audiences include:
- Course instructors and teaching assistants evaluating system design.
- Developers interested in RAG-based chatbot architectures.

## 6. Constraints
- Project duration limited to 10-11 weeks.
- Use of free or low-cost APIs and tools.
- No access to Dalhousie's internal or authenticated systems.
- Limited computational resources (local LLM must run on modest hardware).
- Development performed by a team of 3 students.
- The solution must comply with ethical web scraping practices.

## 7. Assumptions
- Dalhousie's public website structure remains relatively stable during the project.
- The sitemap provides sufficient coverage of relevant pages.
- Users ask questions related to navigation and information discovery.
- Conversational context within a session is sufficient for clarification.
- Lightweight pre-trained language models (phi3, tinyllama) provide adequate answer quality without fine-tuning.
- Ollama can run locally on development machines and the Dalhousie VM.

## 8. Budget Overview

This project is designed to operate with zero financial cost.
- Frontend and backend frameworks: Free and open source (Next.js, FastAPI).
- Database: MySQL (provided by course infrastructure).
- Language model: Ollama (free, runs locally).
- Embedding model: sentence-transformers (free, open source).
- Hosting: Dalhousie VM (provided) or local Docker.

Estimated Budget: $0 CAD.

## 9. Risks and Mitigation

| Risk | Mitigation |
|------|------------|
| Website structure changes | Sitemap-guided scraping with automated weekly refresh |
| Ambiguous user queries | Clarification prompts with selectable follow-up options |
| Over-reliance on LLM responses | Fallback to top search result if LLM is unavailable; source links always provided |
| LLM quality on low-resource hardware | Use lightweight models (phi3, tinyllama) optimized for constrained environments |
| Data staleness | Automated weekly scrape scheduler (`app_api/jobs/scheduler.py`) |
