# Project Scope Document

Project Title: Context-Aware Website Navigation Chatbot for Dalhousie University

## 1. Project Objectives and Goals
The objective of this project is to design and develop a context-aware chatbot web application that assists users in navigating Dalhousie University’s website more efficiently.
The chatbot aims to:
•	Help users locate relevant Dalhousie webpages using natural language queries.
•	Reduce confusion caused by complex website navigation.
•	Provide direct links to publicly accessible pages.
•	Provide clear navigation paths for pages that require Dalhousie login credentials.
•	Support short conversational interactions to allow users to clarify their requests.
The system focuses on guidance and navigation, not on answering academic or advisory questions.

2. Project Deliverables
The project will deliver the following:
•	A functional web-based chatbot application.
•	A backend API that processes user queries and manages conversation context.
•	A structured database containing:
o	Public Dalhousie website pages
o	Navigation paths for login-restricted pages
o	Support contact information
•	A lightweight LLM-based intent interpretation module.
•	Short conversational memory support within a session.
•	Project documentation including:
o	System architecture
o	Data collection approach
o	Limitations and assumptions
•	Demonstration of the system through sample use cases.
## 3. Scope Inclusions and Exclusions

### Scope Inclusions
•	Natural language input from users.
•	Short-term conversational context within a single session.
•	Scraping and storing publicly accessible Dalhousie website pages.
•	Navigation guidance for login-restricted pages without accessing them.
•	Use of a pre-trained language model for intent extraction.
•	Returning one of the following responses:
o	Direct webpage link
o	Navigation path
o	Support contact information
Scope Exclusions
•	Deploying the chatbot on Dalhousie’s official website.
•	Scraping or accessing pages behind Dalhousie authentication.
•	Academic advising, decision-making, or personalized recommendations.
•	Open-ended conversations or chat-based assistance.
•	Document question-answering or Retrieval-Augmented Generation (RAG).
•	Real-time browsing or search across the live internet.

## 4. Project Requirements

### Functional Requirements
•	The system shall accept natural language queries from users.
•	The system shall maintain short conversational context per session.
•	The system shall interpret user intent using a language model.
•	The system shall map interpreted intent to stored website data.
•	The system shall return links, navigation paths, or support contacts.
•	The system shall handle ambiguous queries by requesting clarification.
Non-Functional Requirements
•	The system shall be lightweight and responsive.
•	The system shall not store long-term user data.
•	The system shall be explainable and deterministic in behaviour.
•	The system shall operate using free or low-cost resources.

## 5. Target Audience

The primary target audience includes:
•	New and prospective Dalhousie students.
•	Graduate students navigating academic resources.
•	Users unfamiliar with Dalhousie’s website structure.

### Secondary audiences include:
•	Course instructors and teaching assistants evaluating system design.
•	Developers interested in task-oriented chatbot architectures.

6. Constraints
•	Project duration limited to 10–11 weeks.
•	Use of free or low-cost APIs and tools.
•	No access to Dalhousie’s internal or authenticated systems.
•	Limited computational resources.
•	Development performed by a team of 3 students.
•	The solution must comply with ethical web scraping practices.

## 7. Assumptions
•	Dalhousie’s public website structure remains relatively stable during the project.
•	The sitemap provides sufficient coverage of relevant pages.
•	Users ask questions related to navigation and information discovery.
•	Short conversational context is sufficient for clarification.
•	Pre-trained language models provide adequate intent understanding without fine-tuning.

8. Budget Overview
This project is designed to operate with minimal financial cost.
•	Frontend and backend frameworks: Free and open source.
•	Database: free
•	Language model usage: Free-tier or open-source models.
•	Hosting (if required): Local or free-tier cloud services.

Estimated Budget:
$0 – $50 CAD (primarily for optional hosting or API usage).

## 9. Risks and Mitigation
Risk: Website structure changes
Mitigation: Sitemap-guided scraping and manual validation.
Risk: Ambiguous user queries
Mitigation: Clarification prompts using conversational context.
Risk: Over-reliance on LLM responses
Mitigation: Strictly structured outputs and controlled usage.

