from __future__ import annotations
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
import httpx
from urllib.parse import urlsplit
from ..settings import settings
from .ranking import rank_resource
from .schemas import ProviderStatus, Resource, ResourceType, SearchRequest

@dataclass
class ProviderResult:
    provider: str
    status: ProviderStatus
    resources: list[Resource]

def _kind_from_url(url: str, title: str = "", description: str = "") -> ResourceType:
    path = url.lower().split("?", 1)[0]
    if path.endswith(".pdf"): return "pdf"
    text = f"{path} {title} {description}".lower()
    if any(word in text for word in ("question bank", "practice questions", "quiz", "mcq")): return "question"
    if any(word in text for word in ("study notes", "lecture notes", "handout", "study guide")): return "notes"
    return "article"

def build_queries(request: SearchRequest) -> list[str]:
    query = request.query
    if request.subject == "microbiology":
        if re.search(r"\b(growth\s+curve|bacterial\s+growth)\b", query, re.IGNORECASE):
            query = f"{query} phases lag log exponential stationary decline microbiology"
        else:
            query = f"{query} microbiology lecture notes educational"
    elif request.subject == "government_exam" and request.exam:
        query = f"{request.exam.strip()} {query} official syllabus study material"
    if "pdf" in request.resource_types or "notes" in request.resource_types:
        query = f"{query} notes PDF"
    return [query]

class TavilyWebAdapter:
    name = "tavily"
    async def search(self, client: httpx.AsyncClient, request: SearchRequest, query: str) -> ProviderResult:
        if not settings.tavily_api_key:
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="not_configured", message="Add TAVILY_API_KEY to enable live general web and document search."), [])
        if not request.tavily_consent:
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="disabled", message="Tavily search is paused until you confirm you are 18+ and accept the privacy notice."), [])
        try:
            official_domains = {"upsc": ["upsc.gov.in"], "mpsc": ["mpsc.gov.in"], "ssc": ["ssc.gov.in"], "banking": ["ibps.in", "rbi.org.in"], "railway": ["indianrailways.gov.in"]}
            domains = official_domains.get((request.exam or "").lower(), []) if request.subject == "government_exam" else []
            response = await client.post("https://api.tavily.com/search", json={"query": query, "search_depth": "basic", "topic": "general", "max_results": min(request.limit, 15), "language": request.language, "filter_by_language": True, "include_published_date": True, "include_answer": False, "include_raw_content": False, "include_domains": domains, "safe_search": True}, headers={"Authorization": f"Bearer {settings.tavily_api_key}", "Content-Type": "application/json"})
            response.raise_for_status(); payload = response.json()
            items: list[Resource] = []
            for raw in payload.get("results", []):
                url = raw.get("url", "")
                kind = _kind_from_url(url, raw.get("title", ""), raw.get("content", ""))
                publisher = urlsplit(url).hostname if url else None
                item = rank_resource(title=raw.get("title") or "Untitled result", url=url, description=raw.get("content") or "", source=self.name, resource_type=kind, topic=request.query, publisher=publisher, published_at=raw.get("published_date"), retrieved_at=datetime.now(timezone.utc), provider_relevance=raw.get("score"))
                if item: items.append(item)
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="available", message="Live web results from Tavily Search API.", result_count=len(items)), items)
        except (httpx.HTTPError, ValueError, KeyError):
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="error", message="Tavily Search is temporarily unavailable. Check its usage limit or try again shortly."), [])

class YouTubeAdapter:
    name = "youtube"
    async def search(self, client: httpx.AsyncClient, request: SearchRequest, query: str) -> ProviderResult:
        if not settings.youtube_api_key:
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="not_configured", message="Add YOUTUBE_API_KEY to enable live YouTube lecture search."), [])
        if not request.youtube_consent:
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="disabled", message="YouTube search is paused until you accept the privacy notice and YouTube terms."), [])
        try:
            response = await client.get("https://www.googleapis.com/youtube/v3/search", params={"part": "snippet", "type": "video", "maxResults": min(request.limit, 10), "q": query, "videoEmbeddable": "any", "relevanceLanguage": request.language, "key": settings.youtube_api_key})
            response.raise_for_status(); payload = response.json()
            entries = [e for e in payload.get("items", []) if (e.get("id") or {}).get("videoId")]
            ids = [e["id"]["videoId"] for e in entries]
            details: dict[str, dict[str, Any]] = {}
            if ids:
                detail_response = await client.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "contentDetails,status", "id": ",".join(ids), "key": settings.youtube_api_key})
                detail_response.raise_for_status()
                details = {v["id"]: v for v in detail_response.json().get("items", [])}
            items: list[Resource] = []
            for raw in entries:
                vid = raw["id"]["videoId"]; snippet = raw["snippet"]; detail = details.get(vid, {})
                embeddable = (detail.get("status") or {}).get("embeddable") is True
                duration = (detail.get("contentDetails") or {}).get("duration")
                duration = _iso_duration(duration) if duration else None
                thumb = (snippet.get("thumbnails") or {}).get("medium", {}).get("url")
                item = rank_resource(title=snippet.get("title") or "Untitled lecture", url=f"https://www.youtube.com/watch?v={vid}", description=snippet.get("description") or "", source=self.name, resource_type="lecture", topic=request.query, publisher=snippet.get("channelTitle"), published_at=snippet.get("publishedAt"), duration=duration, thumbnail_url=thumb, embeddable=embeddable, retrieved_at=datetime.now(timezone.utc))
                if item: items.append(item)
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="available", message="Live lecture results from YouTube Data API.", result_count=len(items)), items)
        except (httpx.HTTPError, ValueError, KeyError):
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="error", message="YouTube search is temporarily unavailable. Try again shortly."), [])

def _iso_duration(value: str) -> str | None:
    match = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", value or "")
    if not match: return None
    hours, minutes, seconds = (int(v or 0) for v in match.groups())
    total = hours * 60 + minutes
    return f"{total}:{seconds:02d}" if total else f"{minutes}:{seconds:02d}"

class OpenAlexAdapter:
    name = "openalex"
    async def search(self, client: httpx.AsyncClient, request: SearchRequest, query: str) -> ProviderResult:
        try:
            params: dict[str, Any] = {"search": query, "per-page": min(request.limit, 10), "select": "id,doi,title,publication_year,authorships,primary_location,open_access,best_oa_location,type,abstract_inverted_index,language"}
            if settings.openalex_api_key: params["api_key"] = settings.openalex_api_key
            response = await client.get("https://api.openalex.org/works", params=params, headers={"User-Agent": "SamruddhiAI/0.1 educational resource discovery"})
            response.raise_for_status(); payload = response.json(); items: list[Resource] = []
            for raw in payload.get("results", []):
                if raw.get("language") and raw["language"] != request.language:
                    continue
                location = raw.get("best_oa_location") or raw.get("primary_location") or {}
                landing = location.get("landing_page_url") or raw.get("doi") or (raw.get("id", "").replace("https://openalex.org/", "https://openalex.org/"))
                authorships = raw.get("authorships") or []
                author = (authorships[0].get("author") or {}).get("display_name") if authorships else None
                source_info = location.get("source") or {}
                abstract_index = raw.get("abstract_inverted_index") or {}
                words: dict[int, str] = {}
                for word, positions in abstract_index.items():
                    for position in positions:
                        if isinstance(position, int) and 0 <= position < 10000: words[position] = word
                abstract = " ".join(words[position] for position in sorted(words))[:1600]
                item = rank_resource(title=raw.get("title") or "Untitled scholarly work", url=landing, description=abstract or "OpenAlex indexed scholarly record. Open the original publisher or open-access landing page for the abstract and full record.", source=self.name, resource_type="academic", topic=request.query, publisher=source_info.get("display_name"), author=author, published_at=f"{raw['publication_year']}-01-01T00:00:00Z" if raw.get("publication_year") else None, retrieved_at=datetime.now(timezone.utc), data_license="CC0 (OpenAlex metadata)")
                if item: items.append(item)
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="available", message="Live scholarly metadata from OpenAlex.", result_count=len(items)), items)
        except (httpx.HTTPError, ValueError, KeyError):
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="error", message="OpenAlex is temporarily unavailable. Try again shortly."), [])

class GeminiSearchAdapter:
    """Google Search grounding through Gemini, behind a user opt-in."""
    name = "gemini"
    async def search(self, client: httpx.AsyncClient, request: SearchRequest, query: str) -> ProviderResult:
        if not settings.gemini_api_key:
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="not_configured", message="Add GEMINI_API_KEY on the backend to enable Gemini study tools and grounded search."), [])
        if not request.gemini_search_consent:
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="disabled", message="Gemini Google Search is paused until you opt in."), [])
        try:
            response = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent",
                headers={"x-goog-api-key": settings.gemini_api_key, "Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": f"Find reliable learning resources for this study query. Give a concise educational overview, then cite the most useful source pages. Query: {query}"}]}], "tools": [{"googleSearch": {}}], "generationConfig": {"maxOutputTokens": 1200}},
            )
            response.raise_for_status()
            payload = response.json()
            candidates = payload.get("candidates") or []
            parts = (candidates[0].get("content") or {}).get("parts") or [] if candidates else []
            overview = " ".join(part.get("text", "") for part in parts if isinstance(part.get("text"), str)).strip()
            metadata = candidates[0].get("groundingMetadata", {}) if candidates else {}
            chunks = metadata.get("groundingChunks") or []
            items: list[Resource] = []
            now = datetime.now(timezone.utc)
            seen: set[str] = set()
            for chunk in chunks:
                web = chunk.get("web") or {}
                url = web.get("uri", "")
                title = web.get("title") or urlsplit(url).hostname or "Google Search source"
                if not url or url in seen:
                    continue
                seen.add(url)
                description = f"Gemini-generated study overview: {overview[:900]}" if overview else "Found through Gemini Google Search grounding. Open the source for its original content."
                item = rank_resource(title=title, url=url, description=description, source=self.name, resource_type="article", topic=request.query, publisher=urlsplit(url).hostname, retrieved_at=now)
                if item:
                    items.append(item)
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="available", message="Grounded study search with Google Search sources via Gemini.", result_count=len(items)), items)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 429:
                message = "Gemini API quota is exhausted (HTTP 429). Check Google AI Studio limits or billing; available OpenAlex sources are still shown."
            elif exc.response.status_code in {401, 403}:
                message = "Gemini rejected this API key or the API is not enabled for its Google project. Check Google AI Studio settings."
            else:
                message = f"Gemini grounded search returned HTTP {exc.response.status_code}. Check the model and Google AI Studio status."
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="error", message=message), [])
        except (httpx.HTTPError, ValueError, KeyError, IndexError):
            return ProviderResult(self.name, ProviderStatus(provider=self.name, status="error", message="Gemini grounded search is temporarily unavailable. Check the key, model, or usage limit."), [])

class OpenStaxAdapter:
    """A clearly labelled, curated textbook fallback for bacterial growth curves."""
    name = "openstax"
    async def search(self, request: SearchRequest) -> ProviderResult | None:
        if request.subject != "microbiology" or not re.search(r"\b(bacterial|microbial)?\s*growth\s+curve\b", request.query, re.IGNORECASE):
            return None
        now = datetime.now(timezone.utc)
        item = rank_resource(
            title="9.1 How Microbes Grow - Microbiology | OpenStax",
            url="https://openstax.org/books/microbiology/pages/9-1-how-microbes-grow",
            description="Open textbook lesson explaining the bacterial growth curve in a closed culture, the lag, log, stationary and death phases, and how cell counts change over time.",
            source=self.name,
            resource_type="article",
            topic=request.query,
            publisher="OpenStax",
            retrieved_at=now,
            provider_relevance=1.0,
        )
        resources = [item] if item else []
        return ProviderResult(self.name, ProviderStatus(provider=self.name, status="available", message="Curated open-textbook match for this topic; this is an official learning reference, not a live web-search result.", result_count=len(resources)), resources)
