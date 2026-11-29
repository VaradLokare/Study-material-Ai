import hashlib
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
from .schemas import Resource, ResourceType
from .security import safe_external_url, youtube_video_id

WEIGHTS = {"relevance": .30, "credibility": .25, "usefulness": .20, "completeness": .10, "freshness": .10, "accessibility": .05}
TRACKING = {"fbclid", "gclid", "ref", "source", "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"}

def canonical_url(url: str) -> str | None:
    safe = safe_external_url(url)
    if not safe:
        return None
    parts = urlsplit(safe)
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in TRACKING])
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, query, ""))

def _tokens(value: str) -> set[str]:
    return {x for x in re.findall(r"[a-z0-9]{2,}", value.lower()) if x not in {"the", "and", "for", "with", "from", "into", "what", "how", "learn", "study"}}

def _credibility(host: str, source: str) -> float:
    host = host.lower().removeprefix("www.")
    if source == "openalex": return .92
    if host.endswith((".gov", ".gov.in", ".edu", ".edu.in", ".ac.in", ".ac.uk")): return .92
    if host in {"who.int", "ncbi.nlm.nih.gov", "cdc.gov", "khanacademy.org", "openstax.org", "britannica.com", "nptel.ac.in"}: return .9
    if host.endswith((".org", ".int")): return .65
    return .42

def _date_score(value: str | None, now: datetime) -> float:
    if not value: return .35
    try:
        date = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if date.tzinfo is None: date = date.replace(tzinfo=timezone.utc)
        age = max(0, (now - date.astimezone(timezone.utc)).days)
        return max(.15, 1 - age / (365 * 5))
    except (TypeError, ValueError): return .35

def rank_resource(*, title: str, url: str, description: str, source: str, resource_type: ResourceType,
                  topic: str, publisher: str | None = None, author: str | None = None, published_at: str | None = None,
                  retrieved_at: datetime | None = None, duration: str | None = None, thumbnail_url: str | None = None,
                  difficulty: str = "any", embeddable: bool = False, data_license: str | None = None, provider_relevance: float | None = None) -> Resource | None:
    safe = canonical_url(url)
    if not safe:
        return None
    now = retrieved_at or datetime.now(timezone.utc)
    host = urlsplit(safe).hostname or ""
    overlap = _tokens(topic) & _tokens(f"{title} {description}")
    topic_terms = _tokens(topic)
    lexical_relevance = len(overlap) / max(1, len(topic_terms))
    relevance = max(0, min(1, provider_relevance)) if provider_relevance is not None else lexical_relevance
    if provider_relevance is not None:
        relevance = .65 * relevance + .35 * lexical_relevance
    credibility = _credibility(host, source)
    usefulness = .35 + (.25 if resource_type in {"lecture", "academic", "notes", "pdf"} else .12)
    usefulness += .15 if description and len(description) >= 100 else (.08 if description else 0)
    completeness = min(1, .25 + .22 * bool(title) + .22 * bool(description) + .15 * bool(publisher) + .16 * bool(published_at))
    freshness = _date_score(published_at, now)
    accessibility = .9 if safe.startswith("https://") else .35
    if resource_type == "pdf" and urlsplit(safe).path.lower().endswith(".pdf"): accessibility = .82
    score = sum((relevance * WEIGHTS["relevance"], credibility * WEIGHTS["credibility"], usefulness * WEIGHTS["usefulness"], completeness * WEIGHTS["completeness"], freshness * WEIGHTS["freshness"], accessibility * WEIGHTS["accessibility"]))
    reasons = []
    if relevance >= .5: reasons.append("search relevance and topic terms match the requested topic")
    elif relevance > 0: reasons.append("mentions terms from the requested topic")
    if credibility >= .9: reasons.append("its publisher domain matched an academic, government, or educational-site pattern")
    elif source == "youtube": reasons.append("is a lecture result from YouTube; channel expertise still needs review")
    if description and len(description) >= 100: reasons.append("includes descriptive provider metadata")
    reason = "Recommended because it " + ("; ".join(reasons) if reasons else "matches some of your search terms") + "."
    video_id = youtube_video_id(safe) if resource_type == "lecture" else None
    safe_thumbnail = None
    if thumbnail_url:
        candidate = safe_external_url(thumbnail_url)
        thumbnail_host = (urlsplit(candidate).hostname or "").lower() if candidate else ""
        if candidate and (thumbnail_host == "img.youtube.com" or thumbnail_host.endswith(".ytimg.com")):
            safe_thumbnail = candidate
    return Resource(id=hashlib.sha256(safe.encode()).hexdigest()[:24], title=title[:400], url=safe, description=description[:1800], publisher=publisher, author=author, published_at=published_at, retrieved_at=now, resource_type=resource_type, source=source, credibility=round(credibility, 3), relevance=round(relevance, 3), score=round(score, 3), recommendation_reason=reason, difficulty=difficulty, duration=duration, video_id=video_id, embeddable=bool(embeddable and video_id), thumbnail_url=safe_thumbnail, verification_status="provider_marked_embeddable" if embeddable and video_id else "provider_metadata_only", data_license=data_license)

def deduplicate(resources: list[Resource]) -> list[Resource]:
    best: dict[str, Resource] = {}
    for resource in resources:
        key = f"yt:{resource.video_id}" if resource.video_id else (canonical_url(str(resource.url)) or resource.id)
        if key not in best or resource.score > best[key].score:
            best[key] = resource
    return list(best.values())
