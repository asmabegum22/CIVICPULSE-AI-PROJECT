from pydantic import BaseModel, Field


class AiAnalyzeRequest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=5, max_length=4000)
    ward: str = Field(default="Ward 12 — Katpadi Junction")
    category: str = Field(default="Auto-Detect")


class ExplainabilitySignalOut(BaseModel):
    factor: str
    contribution: str
    evidence: str
    weight: int


class DuplicateCandidateOut(BaseModel):
    grievance_id: str
    title: str
    ward: str
    category: str
    status: str
    similarity_pct: float


class AiAnalyzeResponse(BaseModel):
    predicted_category: str
    category_confidence: int
    sentiment: str
    sentiment_score: float
    emotion_tone: str
    urgency: str
    priority_score: int
    keywords: list[str]
    explainability_signals: list[ExplainabilitySignalOut]
    action_recommendations: list[str]
    recommended_department: str
    estimated_sla_hours: int
    reasoning: str
    potential_duplicates: list[DuplicateCandidateOut]
    model_version: str
