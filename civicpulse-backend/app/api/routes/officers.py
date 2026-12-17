import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.db.models import Category, Grievance, Officer, User
from app.db.seed import seed_demo_data
from app.db.session import get_db
from app.schemas.officer import (
    CategoryCreate,
    CategoryOut,
    OfficerCreate,
    OfficerOut,
    OfficerUpdate,
)

router = APIRouter(tags=["Officers & Administration"])


def _serialize_officer(db: Session, officer: Officer) -> OfficerOut:
    active_cases = (
        db.query(Grievance)
        .filter(
            Grievance.assigned_officer_id == officer.id,
            Grievance.status.notin_(["Resolved", "Rejected"]),
        )
        .count()
    )
    return OfficerOut(
        id=officer.id,
        name=officer.name,
        designation=officer.designation,
        department=officer.department,
        ward_coverage=officer.ward_coverage,
        email=officer.email,
        phone=officer.phone,
        status=officer.status,
        active_cases=active_cases,
        max_capacity=officer.max_capacity,
        resolved_this_month=officer.resolved_this_month,
        avg_resolution_hours=officer.avg_resolution_hours,
        sla_compliance_pct=officer.sla_compliance_pct,
    )


@router.get("/officers", response_model=list[OfficerOut])
def list_officers(db: Session = Depends(get_db)) -> list[OfficerOut]:
    rows = db.query(Officer).order_by(Officer.id.asc()).all()
    return [_serialize_officer(db, o) for o in rows]


@router.post("/officers", response_model=OfficerOut, status_code=status.HTTP_201_CREATED)
def create_officer(
    payload: OfficerCreate,
    _: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> OfficerOut:
    if db.query(Officer).filter(Officer.email == payload.email.lower()).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An officer with this email already exists.",
        )
    officer = Officer(
        id=f"OFF-{uuid.uuid4().hex[:6].upper()}",
        name=payload.name.strip(),
        designation=payload.designation.strip(),
        department=payload.department.strip(),
        ward_coverage=payload.ward_coverage,
        email=payload.email.lower(),
        phone=payload.phone.strip(),
        status="Active",
        max_capacity=payload.max_capacity,
    )
    db.add(officer)
    db.commit()
    db.refresh(officer)
    return _serialize_officer(db, officer)


@router.patch("/officers/{officer_id}", response_model=OfficerOut)
def update_officer(
    officer_id: str,
    payload: OfficerUpdate,
    _: User = Depends(require_roles("Administrator", "Municipal Officer")),
    db: Session = Depends(get_db),
) -> OfficerOut:
    officer = db.query(Officer).filter(Officer.id == officer_id).first()
    if officer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Officer '{officer_id}' not found.",
        )
    if payload.status is not None:
        officer.status = payload.status
    if payload.max_capacity is not None:
        officer.max_capacity = payload.max_capacity
    db.commit()
    db.refresh(officer)
    return _serialize_officer(db, officer)


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)) -> list[CategoryOut]:
    rows = db.query(Category).order_by(Category.name.asc()).all()
    return [
        CategoryOut(
            id=c.id,
            name=c.name,
            department=c.department,
            default_sla_hours=c.default_sla_hours,
            description=c.description,
        )
        for c in rows
    ]


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    _: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> CategoryOut:
    if db.query(Category).filter(Category.name == payload.name.strip()).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category already exists.",
        )
    cat = Category(
        id=f"CAT-{uuid.uuid4().hex[:6].upper()}",
        name=payload.name.strip(),
        department=payload.department.strip(),
        default_sla_hours=payload.default_sla_hours,
        description=payload.description.strip(),
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return CategoryOut(
        id=cat.id,
        name=cat.name,
        department=cat.department,
        default_sla_hours=cat.default_sla_hours,
        description=cat.description,
    )


@router.delete("/categories/{category_id}")
def delete_category(
    category_id: str,
    _: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict:
    cat = db.query(Category).filter(Category.id == category_id).first()
    if cat is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category '{category_id}' not found.",
        )
    in_use = db.query(Grievance).filter(Grievance.category_name == cat.name).count()
    if in_use > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot delete category '{cat.name}' because {in_use} grievance(s) reference it.",
        )
    db.delete(cat)
    db.commit()
    return {"message": f"Category '{cat.name}' deleted."}


@router.post("/admin/reset-demo")
def reset_demo_dataset(
    _: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict:
    counts = seed_demo_data(db, reset=True)
    return {"message": "Demo dataset reset cleanly.", "counts": counts}
