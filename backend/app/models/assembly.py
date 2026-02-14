from pydantic import BaseModel
from typing import Literal


class AssemblyStep(BaseModel):
    order: int
    title: str
    description: str
    parts_needed: list[str] = []
    tip: str = ""


class AssemblyGuide(BaseModel):
    steps: list[AssemblyStep] = []
    tools_needed: list[str] = []
    estimated_time_minutes: int = 30
    difficulty: Literal["beginner", "intermediate", "advanced"] = "beginner"
