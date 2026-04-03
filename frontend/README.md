# DalBot Frontend

**Purpose**: Next.js 15 chat interface for the Dalhousie AI Chatbot (DalBot).

## Features

- AI-powered chat UI with streaming-style message display
- MUI (Material UI) component library for consistent design
- Light/dark theme toggle (persisted via ThemeRegistry)
- Message pinning and pinned-messages panel
- Conversation search and filtering
- Chat history download (text export)
- Follow-up question suggestions
- Admin dashboard for crawler management and database stats
- Next.js API routes that proxy requests to the FastAPI backend

## Tech Stack

| Technology | Version | Purpose |
|------------|---------|---------|
| Next.js | 15.2.3 | React framework (SSR, routing, API routes) |
| React | ^19.0.0 | UI component library |
| MUI | ^6.2.0 | Material UI components and icons |
| Tailwind CSS | ^4.0.0 | Utility-first CSS framework |
| Jest | ^29.7.0 | Test runner |
| Testing Library | ^16.2.0 | React component testing utilities |

## Getting Started

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) to view the chat UI.

## Project Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── layout.js              # Root layout with ThemeRegistry
│   │   ├── page.js                # Home page (renders ChatLayout)
│   │   └── api/
│   │       ├── chat/route.js      # Proxies to FastAPI POST /chat
│   │       └── dal-info/route.js  # Proxies to FastAPI /crawler/*
│   ├── components/
│   │   ├── ChatLayout.js          # Main chat interface
│   │   ├── ThemeRegistry.js       # MUI theme provider
│   │   └── PinnedMessagesPanel.js # Pinned messages sidebar
│   └── lib/
│       ├── chatHistory.mjs        # Chat history save/load/clear
│       ├── chatPersistence.mjs    # Session persistence
│       ├── conversationSearch.mjs # Conversation search filtering
│       ├── followUp.mjs           # Follow-up question formatting
│       └── messagePinning.mjs     # Pin/unpin message logic
├── __tests__/                     # Jest component and integration tests
└── package.json
```

## Running Tests

```bash
npm test                    # Run all tests
npm run test:watch          # Watch mode
npx jest --coverage         # With coverage report
```
