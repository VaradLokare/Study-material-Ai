from fastapi import APIRouter
from ..schemas import DashboardResponse

router = APIRouter(tags=["dashboard"])

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard() -> DashboardResponse:
    """Return clearly identified preview data until user accounts are configured."""
    return DashboardResponse(today_minutes=75, weekly_minutes=420, sample_data=True, tasks=[
        {"title": "Review bacterial growth curve", "detail": "Microbiology · 20 min", "done": False},
        {"title": "Revise cell biology notes", "detail": "Microbiology · 25 min", "done": False},
        {"title": "Read current affairs digest", "detail": "Government exams · 15 min", "done": True},
    ])
