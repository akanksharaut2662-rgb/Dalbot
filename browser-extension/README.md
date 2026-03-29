# Dalbot Browser Extension

A lightweight Chrome/Edge extension that opens Dalbot chat from the browser toolbar.

## Features

- Installable as a Manifest V3 browser extension
- Popup chat interface
- Send user queries and receive Dalbot responses
- Configurable API base URL for deployed environments

## Local Development

1. Open `browser-extension` folder.
2. Run tests:
   - `npm test`
3. Load extension in browser:
   - Chrome: `chrome://extensions` -> Enable Developer mode -> Load unpacked -> select `browser-extension`
   - Edge: `edge://extensions` -> Enable Developer mode -> Load unpacked

## Deployment Notes

- Set **API Base URL** in extension settings to your deployed frontend domain (e.g. `https://your-domain.com`).
- Extension calls `POST <API_BASE_URL>/api/chat`.
- Ensure deployed domain supports HTTPS and backend connectivity.

## TDD Workflow Used

1. Tests added first (failing state)
2. Extension implementation added to satisfy tests
3. Tests rerun to verify pass state
