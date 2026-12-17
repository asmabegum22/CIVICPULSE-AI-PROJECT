from datetime import datetime, timezone
from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="Citizen")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    officer_profile: Mapped["Officer | None"] = relationship(back_populates="user", uselist=False)


class Ward(Base):
    __tablename__ = "wards"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    zone: Mapped[str] = mapped_column(String(64), nullable=False)
    population_estimate: Mapped[int] = mapped_column(Integer, nullable=False, default=35000)

    grievances: Mapped[list["Grievance"]] = relationship(back_populates="ward")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    default_sla_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    description: Mapped[str] = mapped_column(String(255), nullable=False, default="")


class Officer(Base):
    __tablename__ = "officers"
    __table_args__ = (
        CheckConstraint("max_capacity > 0", name="ck_officers_max_capacity_pos"),
        CheckConstraint("sla_compliance_pct >= 0 AND sla_compliance_pct <= 100", name="ck_officers_sla_pct_range"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    designation: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    ward_coverage: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="Active")
    max_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=8)
    resolved_this_month: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    avg_resolution_hours: Mapped[float] = mapped_column(Float, nullable=False, default=16.0)
    sla_compliance_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=92)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user: Mapped["User | None"] = relationship(back_populates="officer_profile")
    assigned_grievances: Mapped[list["Grievance"]] = relationship(back_populates="assigned_officer")


class Grievance(Base):
    __tablename__ = "grievances"
    __table_args__ = (
        CheckConstraint("sla_hours > 0", name="ck_grievances_sla_pos"),
        CheckConstraint("upvotes >= 0", name="ck_grievances_upvotes_nonneg"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category_name: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    ward_id: Mapped[str] = mapped_column(ForeignKey("wards.id"), index=True, nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    submitted_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    citizen_alias: Mapped[str] = mapped_column(String(120), nullable=False, default="Demo Citizen")
    anonymous: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="Submitted")
    is_escalated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    assigned_officer_id: Mapped[str | None] = mapped_column(ForeignKey("officers.id"), nullable=True)
    sla_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    upvotes: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    attachment_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    attachment_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    ward: Mapped["Ward"] = relationship(back_populates="grievances")
    assigned_officer: Mapped["Officer | None"] = relationship(back_populates="assigned_grievances")
    ai_analysis: Mapped["AiAnalysisResult | None"] = relationship(
        back_populates="grievance", cascade="all, delete-orphan", uselist=False
    )
    status_history: Mapped[list["StatusHistory"]] = relationship(
        back_populates="grievance", cascade="all, delete-orphan", order_by="StatusHistory.changed_at.desc()"
    )
    assignments: Mapped[list["Assignment"]] = relationship(
        back_populates="grievance", cascade="all, delete-orphan", order_by="Assignment.assigned_at.desc()"
    )
    resolution_notes: Mapped[list["ResolutionNote"]] = relationship(
        back_populates="grievance", cascade="all, delete-orphan", order_by="ResolutionNote.created_at.desc()"
    )


class AiAnalysisResult(Base):
    __tablename__ = "ai_analysis_results"
    __table_args__ = (
        CheckConstraint("priority_score >= 0 AND priority_score <= 100", name="ck_ai_priority_range"),
        CheckConstraint("category_confidence >= 0 AND category_confidence <= 100", name="ck_ai_confidence_range"),
        CheckConstraint("sentiment_score >= -1.0 AND sentiment_score <= 1.0", name="ck_ai_sentiment_range"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    grievance_id: Mapped[str] = mapped_column(ForeignKey("grievances.id", ondelete="CASCADE"), unique=True, nullable=False)
    predicted_category: Mapped[str] = mapped_column(String(80), nullable=False)
    category_confidence: Mapped[int] = mapped_column(Integer, nullable=False)
    sentiment: Mapped[str] = mapped_column(String(24), nullable=False)  # Positive, Neutral, Negative, Distressed
    sentiment_score: Mapped[float] = mapped_column(Float, nullable=False)
    emotion_tone: Mapped[str] = mapped_column(String(80), nullable=False)
    urgency: Mapped[str] = mapped_column(String(24), index=True, nullable=False)  # Critical, High, Medium, Low
    priority_score: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    keywords: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    explainability_signals: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    action_recommendations: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    model_version: Mapped[str] = mapped_column(String(80), nullable=False, default="CivicPulse-NLP-Baseline-v1")
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    grievance: Mapped["Grievance"] = relationship(back_populates="ai_analysis")


class StatusHistory(Base):
    __tablename__ = "status_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    grievance_id: Mapped[str] = mapped_column(ForeignKey("grievances.id", ondelete="CASCADE"), index=True, nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    grievance: Mapped["Grievance"] = relationship(back_populates="status_history")


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    grievance_id: Mapped[str] = mapped_column(ForeignKey("grievances.id", ondelete="CASCADE"), index=True, nullable=False)
    officer_id: Mapped[str] = mapped_column(ForeignKey("officers.id"), nullable=False)
    assigned_by: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    grievance: Mapped["Grievance"] = relationship(back_populates="assignments")


class ResolutionNote(Base):
    __tablename__ = "resolution_notes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    grievance_id: Mapped[str] = mapped_column(ForeignKey("grievances.id", ondelete="CASCADE"), index=True, nullable=False)
    author_name: Mapped[str] = mapped_column(String(120), nullable=False)
    author_role: Mapped[str] = mapped_column(String(32), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    grievance: Mapped["Grievance"] = relationship(back_populates="resolution_notes")
