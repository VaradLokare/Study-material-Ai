from datetime import datetime
import re
from typing import Literal
from pydantic import BaseModel, Field, HttpUrl, field_validator

SubjectArea = Literal["microbiology", "government_exam", "general"]
ResourceType = Literal["lecture", "notes", "pdf", "article", "academic", "question"]
Difficulty = Literal["beginner", "intermediate", "advanced", "any"]

class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    subject: SubjectArea = "general"
    exam: str | None = Field(default=None, max_length=80)
    language: str = Field(default="en", min_length=2, max_length=12, pattern=r"^[a-zA-Z-]+$")
    difficulty: Difficulty = "any"
    resource_types: list[ResourceType] = Field(default_factory=list, max_length=6)
    youtube_consent: bool = False
    tavily_consent: bool = False
    gemini_search_consent: bool = False
    limit: int = Field(default=8, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def strip_query(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if len(cleaned) < 2:
            raise ValueError("Enter a topic with at least two characters.")
        if re.search(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b", cleaned) or re.search(r"(?<!\d)(?:\+?\d[ .()-]*){9,}(?!\d)", cleaned):
            raise ValueError("Search for a study topic only. Remove email addresses, phone numbers, and other personal details.")
        return cleaned

    @field_validator("exam")
    @classmethod
    def clean_exam(cls, value: str | None) -> str | None:
        return " ".join(value.split()) if value else None

class Resource(BaseModel):
    id: str
    title: str
    url: HttpUrl
    description: str = ""
    publisher: str | None = None
    author: str | None = None
    published_at: str | None = None
    retrieved_at: datetime
    resource_type: ResourceType
    source: str
    # Internal sort signals only; never serialize as fabricated quality ratings.
    credibility: float = Field(default=0, ge=0, le=1, exclude=True)
    relevance: float = Field(default=0, ge=0, le=1, exclude=True)
    score: float = Field(default=0, ge=0, le=1, exclude=True)
    recommendation_reason: str
    difficulty: Difficulty = "any"
    duration: str | None = None
    video_id: str | None = None
    embeddable: bool = False
    thumbnail_url: HttpUrl | None = None
    verification_status: Literal["provider_metadata_only", "provider_marked_embeddable", "not_checked"] = "provider_metadata_only"
    data_license: str | None = None

class ProviderStatus(BaseModel):
    provider: str
    status: Literal["available", "not_configured", "error", "disabled"]
    message: str
    result_count: int = 0

class SearchResponse(BaseModel):
    search_id: str
    topic_id: str
    query: str
    subject: SubjectArea
    exam: str | None = None
    retrieved_at: datetime
    results: list[Resource]
    providers: list[ProviderStatus]
    notice: str = "Resources are ranked from provider metadata and snippets; this is not an independent academic fact check."

class GenerationRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=300)
    level: Literal["simple", "detailed", "exam"] = "simple"
    sources: list[Resource] = Field(default_factory=list, max_length=20)

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

class StudyChatRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=300)
    messages: list[ChatMessage] = Field(min_length=1, max_length=20)
    sources: list[Resource] = Field(default_factory=list, max_length=20)

class QuizQuestion(BaseModel):
    prompt: str
    choices: list[str] = Field(min_length=4, max_length=4)
    answer: int = Field(ge=0, le=3)
    explanation: str
    citations: list[int] = Field(default_factory=list)

class GeneratedMaterial(BaseModel):
    topic: str
    kind: Literal["notes", "quiz"]
    level: str
    content: str
    citations: list[Resource]
    questions: list[QuizQuestion] = Field(default_factory=list)
    notice: str = "AI-generated study material based on the cited search metadata. Check the source pages for full context."

class StudyChatResponse(BaseModel):
    reply: str
    citations: list[Resource] = Field(default_factory=list)
