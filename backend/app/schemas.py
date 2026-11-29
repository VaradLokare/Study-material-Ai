from pydantic import BaseModel, Field

class TaskPreview(BaseModel):
    title: str
    detail: str
    done: bool = False

class DashboardResponse(BaseModel):
    today_minutes: int = Field(ge=0)
    weekly_minutes: int = Field(ge=0)
    tasks: list[TaskPreview]
    sample_data: bool = True
