# Database Setup

This folder contains the database schema and setup files for the chatbot system.

## Tables
The database includes the following tables:
- USER: Stores chatbot user sessions.
- CONVERSATION: Represents complete chat sessions.
- USER_QUERY: Stores individual user messages.
- CHAT_RESPONSE: Stores chatbot responses.
- WEBSITE_PAGE: Stores metadata of scraped pages.
- SCRAPED_CONTENT: Stores extracted content.
- KNOWLEDGE_BASE: Stores structured knowledge.
- ANALYTICS_LOG: Tracks performance and feedback.

## Setup
To create the tables in MySQL:
1. Connect to the database: `mysql -u CSCI5308_4_DEVINT_USER -p CSCI5308_4_DEVINT`
2. Use the database: `USE CSCI5308_4_DEVINT;`
3. Run the SQL file: `SOURCE database/create_tables.sql;`

## Credentials
- DEVINT: CSCI5308_4_DEVINT (user: CSCI5308_4_DEVINT_USER, pass: HeeNgahX5o)
- TEST: CSCI5308_4_TEST (user: CSCI5308_4_TEST_USER, pass: HeeNgahX5o)
- PRODUCTION: CSCI5308_4_PRODUCTION (user: CSCI5308_4_PRODUCTION_USER, pass: HeeNgahX5o)

VM Access: ssh student@csci5308-vm4.research.cs.dal.ca (pass: HeeNgahX5o)