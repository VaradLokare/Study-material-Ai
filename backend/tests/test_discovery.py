import asyncio
import httpx
import pytest
from fastapi import HTTPException
from backend.app.discovery.providers import OpenStaxAdapter, TavilyWebAdapter, _iso_duration, build_queries
from backend.app.discovery.ranking import deduplicate, rank_resource
from backend.app.discovery.schemas import GenerationRequest, SearchRequest
from backend.app.discovery.security import safe_external_url, youtube_video_id
from backend.app.discovery.service import discover
from backend.app.discovery import service as discovery_service
from backend.app.settings import settings

def test_ranker_prefers_relevant_official_results():
    official = rank_resource(title="Bacterial transformation mechanism", url="https://www.ncbi.nlm.nih.gov/articles/example", description="A university laboratory explanation of bacterial DNA transformation in detail." * 2, source="tavily", resource_type="article", topic="bacterial transformation", published_at="2026-01-01T00:00:00Z")
    unrelated = rank_resource(title="How to bake bread", url="https://example.com/bread", description="A recipe for home baking." * 2, source="tavily", resource_type="article", topic="bacterial transformation")
    assert official is not None and unrelated is not None
    assert official.score > unrelated.score
    assert not {"score", "credibility", "relevance"}.intersection(official.model_dump())
    assert "Recommended because" in official.recommendation_reason

def test_resource_deduplication_uses_canonical_url():
    first = rank_resource(title="A", url="https://example.org/lesson?utm_source=one", description="topic lesson", source="tavily", resource_type="article", topic="topic")
    second = rank_resource(title="A revised", url="https://example.org/lesson?utm_source=two", description="topic lesson with detail", source="tavily", resource_type="article", topic="topic")
    assert first is not None and second is not None
    assert len(deduplicate([first, second])) == 1

@pytest.mark.parametrize("url", ["javascript:alert(1)", "file:///etc/passwd", "http://localhost/admin", "http://127.0.0.1/", "https://user:secret@example.org"])
def test_rejects_unsafe_external_urls(url: str):
    assert safe_external_url(url) is None

def test_youtube_id_only_from_expected_hosts_and_shape():
    assert youtube_video_id("https://www.youtube.com/watch?v=AbCdEfGh123") == "AbCdEfGh123"
    assert youtube_video_id("https://evil.example/watch?v=AbCdEfGh123") is None

def test_exam_query_keeps_selected_exam_context():
    request = SearchRequest(query="Indian polity", subject="government_exam", exam="MPSC")
    query = build_queries(request)[0]
    assert "MPSC" in query
    assert "Indian polity" in query

def test_bacterial_growth_curve_search_adds_phase_terms_and_curated_textbook():
    request = SearchRequest(query="Bacterial Growth Curve", subject="microbiology")
    query = build_queries(request)[0].lower()
    assert all(term in query for term in ("lag", "log", "stationary", "decline"))
    result = asyncio.run(OpenStaxAdapter().search(request))
    assert result is not None and result.resources[0].source == "openstax"
    assert "openstax.org/books/microbiology/pages/9-1-how-microbes-grow" in str(result.resources[0].url)

def test_durations_are_parsed_without_guessing():
    assert _iso_duration("PT1H2M3S") == "62:03"
    assert _iso_duration("not-a-duration") is None

def test_tavily_without_key_is_explicitly_not_configured(monkeypatch):
    monkeypatch.setattr(settings, "tavily_api_key", None)
    request = SearchRequest(query="Bacterial transformation", tavily_consent=True)
    async def run():
        async with httpx.AsyncClient() as client:
            return await TavilyWebAdapter().search(client, request, request.query)
    result = asyncio.run(run())
    assert result.status.status == "not_configured"
    assert result.resources == []

def test_government_exam_search_requires_selected_exam():
    request = SearchRequest(query="Indian polity", subject="government_exam")
    async def run():
        return await discover(request)
    with pytest.raises(HTTPException) as error:
        asyncio.run(run())
    assert error.value.status_code == 422

def test_quiz_generation_returns_interactive_questions(monkeypatch):
    source = rank_resource(title="DNA replication learning guide", url="https://example.edu/dna", description="A detailed learning guide describing the steps and enzymes of DNA replication." * 2, source="openalex", resource_type="academic", topic="DNA replication")
    assert source is not None
    payload = {"questions": [{"prompt": f"Question {i + 1}?", "choices": ["A", "B", "C", "D"], "answer": i % 4, "explanation": "Explanation from source.", "citations": [1]} for i in range(5)]}
    async def fake_response(prompt: str, *, max_tokens: int = 1800, json_mode: bool = False) -> str:
        return __import__("json").dumps(payload)
    monkeypatch.setattr(discovery_service, "_gemini_generate", fake_response)
    request = GenerationRequest(topic="DNA replication", sources=[source])
    result = asyncio.run(discovery_service.generate_material(request, "quiz"))
    assert len(result.questions) == 5
    assert result.questions[0].answer == 0
