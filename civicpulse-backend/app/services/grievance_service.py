import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.db.models import (
    AiAnalysisResult,
    Assignment,
    Grievance,
    Officer,
    ResolutionNote,
    StatusHistory,
    User,
    Ward,
)
from app.schemas.grievance import (
    GrievanceCreate,
    GrievanceOut,
    GrievanceStatusUpdate,
)
from app.services.ai_engine import (
    ExistingGrievanceSnippet,
    analyze_grievance_text,
)


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def _existing_snippets(db: Session, exclude_id: str | None = None) -> list[ExistingGrievanceSnippet]:
    rows = db.query(Grievance).options(joinedload(Grievance.ward)).all()
    snippets: list[ExistingGrievanceSnippet] = []
    for row in rows:
        if exclude_id and row.id == exclude_id:
            continue
        snippets.append(
            ExistingGrievanceSnippet(
                id=row.id,
                title=row.title,
                description=row.description,
                ward_name=row.ward.name if row.ward else "",
                category_name=row.category_name,
                location=row.location,
                status=row.status,
            )
        )
    return snippets


def serialize_grievance(
    g: Grievance,
    include_duplicates: bool = False,
    snippets: list[ExistingGrievanceSnippet] | None = None,
) -> GrievanceOut:
    ai = g.ai_analysis
    ward_name = g.ward.name if g.ward else "Unknown Ward"
    potential_duplicates = []
    if include_duplicates and snippets is not None:
        analysis = analyze_grievance_text(
            g.title,
            g.description,
            ward_name=ward_name,
            explicit_category=g.category_name,
            existing_items=[s for s in snippets if s.id != g.id],
        )
        potential_duplicates = analysis["potential_duplicates"]

    return GrievanceOut(
        id=g.id,
        title=g.title,
        description=g.description,
        category=g.category_name,
        ward=ward_name,
        location=g.location,
        citizen_alias="Anonymous Citizen" if g.anonymous else g.citizen_alias,
        anonymous=g.anonymous,
        submitted_by_user_id=g.submitted_by_user_id,
        status=g.status,
        is_escalated=g.is_escalated,
        urgency=ai.urgency if ai else "Medium",
        priority_score=ai.priority_score if ai else 50,
        sentiment=ai.sentiment if ai else "Neutral",
        sentiment_score=ai.sentiment_score if ai else 0.0,
        emotion_tone=ai.emotion_tone if ai else "Informational",
        ai_confidence=ai.category_confidence if ai else 80,
        keywords=ai.keywords if ai else [],
        explainability_signals=ai.explainability_signals if ai else [],
        action_recommendations=ai.action_recommendations if ai else [],
        ai_reasoning=ai.reasoning if ai else "",
        model_version=ai.model_version if ai else "CivicPulse-NLP-Baseline-v1",
        department=g.department,
        assigned_officer_id=g.assigned_officer_id,
        assigned_officer_name=g.assigned_officer.name if g.assigned_officer else None,
        sla_hours=g.sla_hours,
        upvotes=g.upvotes,
        attachment_name=g.attachment_name,
        attachment_url=g.attachment_url,
        is_demo_data=g.is_demo_data,
        created_at=_iso(g.created_at) or "",
        updated_at=_iso(g.updated_at) or "",
        resolved_at=_iso(g.resolved_at),
        potential_duplicates=potential_duplicates,
        status_history=[
            {
                "id": h.id,
                "from_status": h.from_status,
                "to_status": h.to_status,
                "changed_by": h.changed_by,
                "note": h.note,
                "changed_at": _iso(h.changed_at) or "",
            }
            for h in g.status_history
        ],
        resolution_notes=[
            {
                "id": n.id,
                "author_name": n.author_name,
                "author_role": n.author_role,
                "note": n.note,
                "created_at": _iso(n.created_at) or "",
            }
            for n in g.resolution_notes
        ],
    )


def _next_grievance_id(db: Session) -> str:
    existing = db.query(Grievance.id).all()
    max_num = 1000
    for (gid,) in existing:
        if gid.startswith("CP-2026-"):
            try:
                num = int(gid.split("-")[-1])
                if num > max_num:
                    max_num = num
            except ValueError:
                pass
    return f"CP-2026-{max_num + 1}"


def create_grievance(
    db: Session,
    payload: GrievanceCreate,
    current_user: User | None = None,
) -> GrievanceOut:
    ward = (
        db.query(Ward)
        .filter((Ward.name == payload.ward) | (Ward.code == payload.ward) | (Ward.id == payload.ward))
        .first()
    )
    if ward is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown municipal ward '{payload.ward}'.",
        )

    snippets = _existing_snippets(db)
    ai_res = analyze_grievance_text(
        title=payload.title,
        description=payload.description,
        ward_name=ward.name,
        explicit_category=payload.category,
        existing_items=snippets,
    )

    grievance_id = _next_grievance_id(db)
    now = datetime.now(timezone.utc)
    is_critical = ai_res["urgency"] == "Critical"

    alias = payload.citizen_alias.strip() or "Demo Citizen"
    if current_user and not payload.anonymous:
        alias = current_user.full_name

    grievance = Grievance(
        id=grievance_id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        category_name=ai_res["predicted_category"],
        ward_id=ward.id,
        location=payload.location.strip(),
        submitted_by_user_id=current_user.id if current_user else None,
        citizen_alias="Anonymous Citizen" if payload.anonymous else alias,
        anonymous=payload.anonymous,
        status="Under Review" if is_critical else "Submitted",
        is_escalated=is_critical,
        department=ai_res["recommended_department"],
        assigned_officer_id=None,
        sla_hours=ai_res["estimated_sla_hours"],
        upvotes=1,
        attachment_name=payload.attachment_name,
        is_demo_data=True,
        created_at=now,
        updated_at=now,
    )
    db.add(grievance)
    db.flush()

    ai_record = AiAnalysisResult(
        id=str(uuid.uuid4()),
        grievance_id=grievance.id,
        predicted_category=ai_res["predicted_category"],
        category_confidence=ai_res["category_confidence"],
        sentiment=ai_res["sentiment"],
        sentiment_score=ai_res["sentiment_score"],
        emotion_tone=ai_res["emotion_tone"],
        urgency=ai_res["urgency"],
        priority_score=ai_res["priority_score"],
        keywords=ai_res["keywords"],
        explainability_signals=ai_res["explainability_signals"],
        action_recommendations=ai_res["action_recommendations"],
        reasoning=ai_res["reasoning"],
        model_version=ai_res["model_version"],
        analyzed_at=now,
    )
    db.add(ai_record)

    history = StatusHistory(
        id=str(uuid.uuid4()),
        grievance_id=grievance.id,
        from_status=None,
        to_status=grievance.status,
        changed_by=alias if not payload.anonymous else "CivicPulse Citizen Portal",
        note=f"Registered and analyzed by {ai_res['model_version']} (Priority {ai_res['priority_score']}/100).",
        changed_at=now,
    )
    db.add(history)
    db.commit()

    fresh = get_grievance_model(db, grievance.id)
    return serialize_grievance(fresh, include_duplicates=True, snippets=snippets)


def get_grievance_model(db: Session, grievance_id: str) -> Grievance:
    item = (
        db.query(Grievance)
        .options(
            joinedload(Grievance.ward),
            joinedload(Grievance.assigned_officer),
            joinedload(Grievance.ai_analysis),
            joinedload(Grievance.status_history),
            joinedload(Grievance.resolution_notes),
        )
        .filter(Grievance.id == grievance_id)
        .first()
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Grievance '{grievance_id}' not found.",
        )
    return item


def list_grievances(
    db: Session,
    search: str | None = None,
    category: str | None = None,
    status_filter: str | None = None,
    urgency: str | None = None,
    sentiment: str | None = None,
    ward: str | None = None,
    assigned_officer_id: str | None = None,
    submitted_by_user_id: str | None = None,
) -> list[GrievanceOut]:
    rows = (
        db.query(Grievance)
        .options(
            joinedload(Grievance.ward),
            joinedload(Grievance.assigned_officer),
            joinedload(Grievance.ai_analysis),
            joinedload(Grievance.status_history),
            joinedload(Grievance.resolution_notes),
        )
        .all()
    )

    results: list[Grievance] = []
    q = search.strip().lower() if search else ""
    for g in rows:
        if category and category != "All" and g.category_name != category:
            continue
        if status_filter and status_filter != "All" and g.status != status_filter:
            continue
        if urgency and urgency != "All" and (not g.ai_analysis or g.ai_analysis.urgency != urgency):
            continue
        if sentiment and sentiment != "All" and (not g.ai_analysis or g.ai_analysis.sentiment != sentiment):
            continue
        if ward and ward != "All" and (not g.ward or g.ward.name != ward):
            continue
        if assigned_officer_id and g.assigned_officer_id != assigned_officer_id:
            continue
        if submitted_by_user_id and g.submitted_by_user_id != submitted_by_user_id:
            continue
        if q:
            haystack = " ".join(
                [
                    g.id,
                    g.title,
                    g.description,
                    g.category_name,
                    g.location,
                    g.ward.name if g.ward else "",
                    " ".join(g.ai_analysis.keywords if g.ai_analysis else []),
                ]
            ).lower()
            if q not in haystack:
                continue
        results.append(g)

    results.sort(
        key=lambda x: (x.ai_analysis.priority_score if x.ai_analysis else 0, x.created_at),
        reverse=True,
    )
    return [serialize_grievance(g) for g in results]


def update_grievance_status(
    db: Session,
    grievance_id: str,
    payload: GrievanceStatusUpdate,
    actor: User,
) -> GrievanceOut:
    g = get_grievance_model(db, grievance_id)
    now = datetime.now(timezone.utc)
    prev_status = g.status
    g.status = payload.status
    g.updated_at = now

    if payload.escalate is not None:
        g.is_escalated = payload.escalate
    if payload.status == "Resolved" and g.resolved_at is None:
        g.resolved_at = now
        g.is_escalated = False

    note_text = (payload.resolution_note or "").strip()
    db.add(
        StatusHistory(
            id=str(uuid.uuid4()),
            grievance_id=g.id,
            from_status=prev_status,
            to_status=payload.status,
            changed_by=f"{actor.full_name} ({actor.role})",
            note=note_text or f"Status updated from {prev_status} to {payload.status}.",
            changed_at=now,
        )
    )

    if note_text:
        db.add(
            ResolutionNote(
                id=str(uuid.uuid4()),
                grievance_id=g.id,
                author_name=actor.full_name,
                author_role=actor.role,
                note=note_text,
                created_at=now,
            )
        )

    db.commit()
    snippets = _existing_snippets(db)
    return serialize_grievance(get_grievance_model(db, g.id), include_duplicates=True, snippets=snippets)


def assign_officer_to_grievance(
    db: Session,
    grievance_id: str,
    officer_id: str | None,
    note: str,
    actor: User,
) -> GrievanceOut:
    g = get_grievance_model(db, grievance_id)
    now = datetime.now(timezone.utc)

    if officer_id:
        officer = db.query(Officer).filter(Officer.id == officer_id).first()
        if officer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Officer '{officer_id}' not found.",
            )
        prev_status = g.status
        g.assigned_officer_id = officer.id
        if g.status in ("Submitted", "Under Review"):
            g.status = "Assigned"
        g.updated_at = now

        db.add(
            Assignment(
                id=str(uuid.uuid4()),
                grievance_id=g.id,
                officer_id=officer.id,
                assigned_by=actor.full_name,
                note=note or f"Assigned to {officer.name} ({officer.department}).",
                assigned_at=now,
            )
        )
        db.add(
            StatusHistory(
                id=str(uuid.uuid4()),
                grievance_id=g.id,
                from_status=prev_status,
                to_status=g.status,
                changed_by=f"{actor.full_name} ({actor.role})",
                note=note or f"Dispatched to {officer.name}.",
                changed_at=now,
            )
        )
    else:
        g.assigned_officer_id = None
        g.updated_at = now

    db.commit()
    snippets = _existing_snippets(db)
    return serialize_grievance(get_grievance_model(db, g.id), include_duplicates=True, snippets=snippets)
