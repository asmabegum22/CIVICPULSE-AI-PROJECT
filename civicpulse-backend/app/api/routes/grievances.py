import base64
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_optional_user, require_roles
from app.db.models import User
from app.db.session import get_db
from app.schemas.grievance import (
    GrievanceAssignRequest,
    GrievanceCreate,
    GrievanceOut,
    GrievanceStatusUpdate,
)
from app.services.grievance_service import (
    _existing_snippets,
    assign_officer_to_grievance,
    create_grievance,
    get_grievance_model,
    list_grievances,
    serialize_grievance,
    update_grievance_status,
)

router = APIRouter(prefix="/grievances", tags=["Grievances"])

ALLOWED_IMG_RE = re.compile(r"^data:image/(png|jpeg|jpg|webp);base64,([A-Za-z0-9+/=]+)$")


class AttachmentUploadJson(BaseModel):
    filename: str = Field(min_length=1, max_length=180)
    data_url: str = Field(min_length=16, max_length=3_000_000)


@router.get("", response_model=list[GrievanceOut])
def get_grievances(
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    urgency: str | None = Query(default=None),
    sentiment: str | None = Query(default=None),
    ward: str | None = Query(default=None),
    mine: bool = Query(default=False),
    assigned_to_me: bool = Query(default=False),
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[GrievanceOut]:
    submitted_by = current_user.id if (mine and current_user) else None
    officer_id = (
        current_user.officer_profile.id
        if (assigned_to_me and current_user and current_user.officer_profile)
        else None
    )
    return list_grievances(
        db=db,
        search=search,
        category=category,
        status_filter=status_filter,
        urgency=urgency,
        sentiment=sentiment,
        ward=ward,
        assigned_officer_id=officer_id,
        submitted_by_user_id=submitted_by,
    )


@router.post("", response_model=GrievanceOut, status_code=status.HTTP_201_CREATED)
def submit_grievance(
    payload: GrievanceCreate,
    current_user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> GrievanceOut:
    return create_grievance(db=db, payload=payload, current_user=current_user)


@router.get("/{grievance_id}", response_model=GrievanceOut)
def get_grievance_detail(
    grievance_id: str, db: Session = Depends(get_db)
) -> GrievanceOut:
    g = get_grievance_model(db, grievance_id)
    snippets = _existing_snippets(db, exclude_id=grievance_id)
    return serialize_grievance(g, include_duplicates=True, snippets=snippets)


@router.patch("/{grievance_id}/status", response_model=GrievanceOut)
def patch_grievance_status(
    grievance_id: str,
    payload: GrievanceStatusUpdate,
    actor: User = Depends(require_roles("Administrator", "Municipal Officer")),
    db: Session = Depends(get_db),
) -> GrievanceOut:
    return update_grievance_status(db=db, grievance_id=grievance_id, payload=payload, actor=actor)


@router.post("/{grievance_id}/assign", response_model=GrievanceOut)
def assign_grievance_officer(
    grievance_id: str,
    payload: GrievanceAssignRequest,
    actor: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> GrievanceOut:
    return assign_officer_to_grievance(
        db=db,
        grievance_id=grievance_id,
        officer_id=payload.officer_id,
        note=payload.note,
        actor=actor,
    )


@router.post("/{grievance_id}/upvote", response_model=GrievanceOut)
def endorse_grievance(grievance_id: str, db: Session = Depends(get_db)) -> GrievanceOut:
    g = get_grievance_model(db, grievance_id)
    g.upvotes += 1
    db.commit()
    snippets = _existing_snippets(db, exclude_id=grievance_id)
    return serialize_grievance(get_grievance_model(db, grievance_id), include_duplicates=True, snippets=snippets)


@router.post("/{grievance_id}/attachment", response_model=GrievanceOut)
def upload_attachment(
    grievance_id: str,
    payload: AttachmentUploadJson,
    db: Session = Depends(get_db),
) -> GrievanceOut:
    g = get_grievance_model(db, grievance_id)
    match = ALLOWED_IMG_RE.match(payload.data_url)
    if not match:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PNG, JPG, or WEBP image attachments are supported.",
        )
    ext = match.group(1).replace("jpeg", "jpg")
    raw_bytes = base64.b64decode(match.group(2))
    if len(raw_bytes) > 2 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must be 2 MB or less.",
        )

    settings = get_settings()
    safe_stem = Path(payload.filename).name[:60]
    stored_name = f"{g.id}_{uuid.uuid4().hex[:8]}.{ext}"
    target = settings.upload_dir / stored_name
    target.write_bytes(raw_bytes)

    g.attachment_name = safe_stem
    g.attachment_url = f"/uploads/{stored_name}"
    db.commit()
    return serialize_grievance(get_grievance_model(db, grievance_id))
