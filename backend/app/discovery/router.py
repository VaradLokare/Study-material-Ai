from fastapi import APIRouter
from .schemas import GeneratedMaterial, GenerationRequest, Resource, SearchRequest, SearchResponse, StudyChatRequest, StudyChatResponse
from . import service

router = APIRouter(prefix="/discovery", tags=["discovery"])

@router.get("/capabilities")
async def capabilities() -> dict[str, bool]:
    from ..settings import settings
    ai_ready = bool(settings.gemini_api_key)
    return {"web_search": bool(settings.tavily_api_key or settings.gemini_api_key), "web_consent_required": bool(settings.tavily_api_key or settings.gemini_api_key), "youtube_search": bool(settings.youtube_api_key), "youtube_consent_required": bool(settings.youtube_api_key), "academic_search": True, "ai_generation": ai_ready, "persistent_library": False, "study_chat": ai_ready, "gemini_search": bool(settings.gemini_api_key)}

@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest) -> SearchResponse:
    return await service.discover(request)

@router.post("/generate-notes", response_model=GeneratedMaterial)
async def generate_notes(request: GenerationRequest) -> GeneratedMaterial:
    return await service.generate_material(request, "notes")

@router.post("/generate-quiz", response_model=GeneratedMaterial)
async def generate_quiz(request: GenerationRequest) -> GeneratedMaterial:
    return await service.generate_material(request, "quiz")

@router.post("/chat", response_model=StudyChatResponse)
async def study_chat(request: StudyChatRequest) -> StudyChatResponse:
    return await service.study_chat(request)
