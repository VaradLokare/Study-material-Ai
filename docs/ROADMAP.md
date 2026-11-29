# Samruddhi AI roadmap

## Current product

- Personal, no-login study discovery across configured Tavily web search, YouTube Data API and OpenAlex scholarly metadata.
- Ephemeral search workspace, source links, official YouTube embeds, a generated SVG study path, AI notes/quiz endpoint, and a session-only Study Buddy.
- Backend requests are stateless. No database, account system, browser storage, analytics, or advertising trackers.
- Existing dashboard, focus timer and playful study encouragement remain available.

## Next improvements

- Validate provider adapters using configured credentials and add end-to-end browser coverage.
- Add fill-in-the-blank and matching activities to the session-only quiz flow.
- Improve topic-specific concept diagrams and provide clear PDF/open-in-original behavior.
- Add topic analysis and clarification with explicit AI-provider consent.
- Complete accessible dark theme and responsive design review.
- Configure production CSP, YouTube privacy and legal notices, contact details, deployment and security review.

## Product constraints

- Keep the app usable without registration.
- Do not persist searches, chat, notes, flashcards, personal progress or other study activity.
- Do not add a database, localStorage, IndexedDB, analytics or advertising trackers.
- Do not scrape, download, bypass embedding restrictions or invent source ratings, verification labels, prices or resource records.
