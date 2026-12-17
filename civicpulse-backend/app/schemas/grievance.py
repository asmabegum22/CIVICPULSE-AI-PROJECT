from typing import Literal
from pydantic import BaseModel, Field

from app.schemas.ai import DuplicateCandidateOut, ExplainabilitySignalOut

GrievanceStatusLiteral = Literal[
    "Submitted",
    "Under Review",
    "Assigned",
    "In Progress",
    "Resolved",
    "Rejected",
]

UrgencyLiteral = Literal["Critical", "High", "Medium", "Low"]


class GrievanceCreate(BaseModel):
    title: str = Field(min_length=6, max_length=200)
    description: str = Field(min_length=15, max_length=4000)
    category: str = Field(default="Auto-Detect")
    ward: str = Field(min_length=2, max_length=120)
    location: str = Field(min_length=3, max_length=200)
    citizen_alias: str = Field(default="Demo Citizen", max_length=120)
    anonymous: bool = False
    attachment_name: str | None = Field(default=None, max_length=255)


class GrievanceStatusUpdate(BaseModel):
    status: GrievanceStatusLiteral
    resolution_note: str | None = Field(default=None, max_length=1500)
    escalate: bool | None = None


class GrievanceAssignRequest(BaseModel):
    officer_id: str | None = None
    note: str = Field(default="", max_length=500)


class StatusHistoryOut(BaseModel):
    id: str
    from_status: str | None
    to_status: str
    changed_by: str
    note: str
    changed_at: str


class ResolutionNoteOut(BaseModel):
    id: str
    author_name: str
    author_role: str
    note: str
    created_at: str


class GrievanceOut(BaseModel):
    id: str
    title: str
    description: str
    category: str
    ward: str
    location: str
    citizen_alias: str
    anonymous: bool
    submitted_by_user_id: str | None
    status: str
    is_escalated: bool
    urgency: str
    priority_score: int
    sentiment: str
    sentiment_score: float
    emotion_tone: str
    ai_confidence: int
    keywords: list[str]
    explainability_signals: list[ExplainabilitySignalOut]
    action_recommendations: list[str]
    ai_reasoning: str
    model_version: str
    department: str
    assigned_officer_id: str | None
    assigned_officer_name: str | None
    sla_hours: int
    upvotes: int
    attachment_name: str | None
    attachment_url: str | None
    is_demo_data: bool
    created_at: str
    updated_at: str
    resolved_at: str | None
    potential_duplicates: list[DuplicateCandidateOut] = []
    status_history: list[StatusHistoryOut] = []
    resolution_notes: list[ResolutionNoteOut] = []
