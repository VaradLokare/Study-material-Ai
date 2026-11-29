# Intelligent Learning Discovery

## Design

The app uses provider adapters so a provider can be replaced without changing the search API. Each search calls Tavily, YouTube (when configured and explicitly opted into), and OpenAlex concurrently. The backend normalizes provider responses, validates public `http(s)` links, ranks and deduplicates results, then returns one topic workspace. The backend never fetches arbitrary result URLs, downloads PDFs, or proxies websites.

Ranking weights are explicit in `backend/app/discovery/ranking.py`:

| Factor | Weight | Current signal |
| --- | ---: | --- |
| Topic match | 30% | Provider relevance where available, combined with title/description token overlap |
| Publisher metadata | 25% | Heuristic domain match used only to sort results; not a source-quality rating |
| Educational usefulness | 20% | Resource type and description detail |
| Completeness | 10% | Title, description, publisher, and date metadata presence |
| Freshness | 10% | Published date when provided; unknown dates receive a neutral-low score |
| Accessibility | 5% | HTTPS link and PDF link metadata |

These internal ordering signals are never returned as numeric source-quality ratings. They do not verify scientific accuracy, source quality, or a resource's full contents. Provider snippets and abstracts are metadata, not a full-text review.

## Provider research checked November 29, 2026

| Provider | Role and authentication | Quota/cost notes | Terms and use in this app |
| --- | --- | --- | --- |
| [Tavily Search API](https://docs.tavily.com/documentation/api-reference/endpoint/search) | General web and document search; backend Bearer API key; `include_answer=false` and `include_raw_content=false` | Basic search is 1 credit; the Researcher plan lists 1,000 free credits/month and 100 requests/minute. PAYGO lists $0.008/credit. | Tavily's current docs permit customer-facing apps, ranking/summaries and result storage. Its terms require users to be 18+; the search UI requires this opt-in before sending a query. Its key remains server-only. Review original publishers' terms for all linked material. [Permissions](https://help.tavily.com/articles/5880393096-permitted-use-customer-applications), [retention](https://help.tavily.com/articles/1612400809-storing-caching-retaining-output), [credits](https://docs.tavily.com/documentation/api-credits), [rate limits](https://docs.tavily.com/documentation/rate-limits). |
| [YouTube Data API](https://developers.google.com/youtube/v3/docs/search/list) | Official video search; Google API key remains on backend. The app separately asks before sending the search topic. | Default quota: 100 `search.list` calls/day; each call costs 1 unit in that bucket. `videos.list` checks duration/embeddability and uses the separate general quota. | Player embeds use the official `youtube-nocookie.com` host, a validated 11-character video ID, provider-reported embeddability, and a constrained sandbox. In-memory YouTube results are removed within 29 days. A complete privacy policy and YouTube terms acceptance are required before production use. [Quota](https://developers.google.com/youtube/data/determine_quota_cost), [player](https://developers.google.com/youtube/player_parameters), [developer policies](https://developers.google.com/youtube/terms/developer-policies). |
| [OpenAlex API](https://help.openalex.org/api/) | Academic works and abstracts. Basic queries are available without a key; `OPENALEX_API_KEY` is optional and raises account limits. | Current free personal key budget is $1/day; keyless requests have lower limits. [Authentication and limits](https://help.openalex.org/api/authentication), [pricing](https://help.openalex.org/access/pricing/). | OpenAlex states its metadata is CC0. Abstract text is reconstructed from its inverted index and displayed as a short metadata excerpt. Full work content is not copied or downloaded. [Data license](https://help.openalex.org/data/how-its-built/). |

Google Custom Search JSON API was not selected: Google's official documentation says it is closed to new customers and existing access must transition by January 1, 2027. [Status](https://developers.google.com/custom-search/v1/overview).

Brave Search API was considered but not selected for the analysis path: its current API terms prohibit using search results to create derivative works or train/improve AI models/services. [Brave terms](https://api-dashboard.search.brave.com/documentation/resources/terms-of-service).

## API

- `GET /api/discovery/capabilities`
- `POST /api/discovery/search`
- `POST /api/discovery/generate-notes`
- `POST /api/discovery/generate-quiz`
- `POST /api/discovery/chat` (stateless request/response; caller supplies current turns)

Search schema fields: `query`, `subject`, selected `exam` for government-exam searches, `language`, `difficulty`, `resource_types`, and explicit provider-consent booleans. Without Tavily/YouTube consent or keys, those providers return honest disabled/not-configured statuses; the backend does not fill in sample resources. OpenAlex is still attempted as a live provider.

Search requests and AI/chat requests are processed statelessly. Search results, active chat turns, generated material and completion markers live only in frontend memory and clear when the page reloads or closes. The app does not use localStorage, IndexedDB, a database, accounts, analytics or advertising trackers. Search providers run concurrently with an 8-second timeout. Gemini chat requests carry recent active-session turns from the browser so the provider can respond; the app does not keep a server-side conversation history.

## AI-generated study material

Gemini is the only AI generation and chat provider. Notes, quizzes and Study Buddy require `GEMINI_API_KEY`; the selected Gemini model is configurable with `GEMINI_MODEL`. The user must opt in before the app sends topic, source descriptions and links. Study Buddy also sends the active conversation turns. Prompts include source records, require numbered references, treat descriptions as untrusted input, and prohibit invented sources. Output is clearly labeled as AI-generated and needs human/source review. Google AI Studio quota errors are shown to the user; no other AI provider is used as a fallback.

## Security and current gaps

- No external result page is fetched server-side, which avoids an arbitrary-URL SSRF path. URLs are restricted to public `http(s)` domains for display; YouTube video IDs are validated before embedding.
- React renders source descriptions as text. The app defines a restrictive CSP meta policy and the API returns security headers; set matching HTTP response headers at the production static host, including its configured API origin.
- Provider keys are backend-only. Do not enable CORS for arbitrary origins.
- No database, account, or persistent personal-learning data is part of this product.
- PDFs and blocked pages open at their original URL. The app does not bypass embedding restrictions or access controls.
- Source trust and relevance are heuristic ordering signals, not ratings or a fact checker. The UI does not invent source-quality percentages, sponsored status or price labels.
- Before public release, replace the development privacy notice's contact placeholder, review provider privacy disclosures, complete YouTube's required user notices/terms, and set the production API origin in the frontend CSP.
