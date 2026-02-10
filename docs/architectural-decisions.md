Purpose
This document explains the key technical and architectural decisions made for the Dalhousie website's Chatbot project, and the reasoning behind each choice.

1. Scraping Approach

Decision - 
We implemented a controlled, multi-stage web scraping approach using structured crawlers that output intermediate JSON files.
Why this approach?
•	The Dalhousie website is content-rich and hierarchical, not a flat API.
•	Graduate program information is distributed across:
    	program landing pages
    	internal navigation pages
    	detail subpages

•	A single-pass scraper would either miss content or over-fetch irrelevant pages.
How it works
•	Stage 1: Extract seed graduate program URLs from the sitemap
•	Stage 2: Scrape structured content (title, headings, main content, links)
•	Stage 3: Follow internal links to scrape extended content
•	Each stage outputs JSON for traceability and debugging
Benefits
•	Improves scraping reliability
•	Allows partial re-runs without re-scraping everything
•	Makes debugging and validation easier
•	Enables dry-run demos without touching the database

2. Data Storage Strategy (MySQL)

Decision
MySQL (relational database) was provided for the scope of this project, we chose to stick with it because of a normalized schema instead of flat files or NoSQL.
Why MySQL?
•	Provided and supported by the course infrastructure
•	Strong fit for structured, relational data
•	Enforces data integrity via:
    	primary keys
    	foreign keys
    	unique constraints (URL-based deduplication)

Schema Design Rationale
•	website_page: canonical source for each URL
•	scrapped_content: separates cleaned content from metadata
•	page_link: captures internal navigation relationships
•	page_contact: allows extensible contact extraction

This design avoids duplication and supports future querying and chatbot matching.

3. Architecture Style

Decision
Adopt a modular, pipeline-based architecture.
Structure
•	Scraping layer → JSON outputs
•	Ingestion layer → database persistence
•	Query layer (future) → chatbot consumption

Each stage is decoupled.
Why this architecture?
•	Supports Agile development and parallel teamwork
•	Makes the system:
    	testable
    	debuggable
    	extensible
•	Prevents tight coupling between scraping and storage

Design Principles Applied
    	Separation of concerns
    	Idempotent database writes
    	Single source of truth (URL-based pages)

4. Duplicate Handling Strategy

Decision
Handle duplicates at the database layer, not the scraper.
Why?
•	Overlapping URLs are expected when crawling internal links
•	The database enforces uniqueness using:
    	UNIQUE(url)
    	get_or_create_page logic

This allows safe re-runs, dry runs, and demos without corrupting data.

5. API Service 

Decision 
The crawler script was exposed as an API service to:
•	Allow repeatable and controlled execution of scraping tasks
•	Enable future automation (scheduled crawls, incremental updates)
•	Provide a clear system boundary between ingestion and usage
•	Support dry runs and safe demos without duplicating data
•	Improve project clarity during evaluation and demonstration

An API-based design allows the crawler to function as a tool rather than an internal script, aligning with software engineering best practice. 

Benefits 
•	Re-running the crawler without code changes
•	Supporting different crawl modes (full, incremental, dry-run)
•	Reusing the ingestion service for future datasets or websites


Conclusion
The chosen architecture balances reliability, clarity, and extensibility, while remaining realistic for a student team working under Agile constraints.

