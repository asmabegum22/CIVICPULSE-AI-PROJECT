from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.db.models import Grievance
from app.db.session import get_db
from app.schemas.ai import AiAnalyzeRequest, AiAnalyzeResponse
from app.services.ai_engine import ExistingGrievanceSnippet, analyze_grievance_text

router = APIRouter(prefix="/ai", tags=["AI Intelligence"])


@router.post("/analyze", response_model=AiAnalyzeResponse)
def analyze_complaint(
    payload: AiAnalyzeRequest, db: Session = Depends(get_db)
) -> AiAnalyzeResponse:
    rows = db.query(Grievance).options(joinedload(Grievance.ward)).all()
    snippets = [
        ExistingGrievanceSnippet(
            id=r.id,
            title=r.title,
            description=r.description,
            ward_name=r.ward.name if r.ward else "",
            category_name=r.category_name,
            location=r.location,
            status=r.status,
        )
        for r in rows
    ]
    result = analyze_grievance_text(
        title=payload.title,
        description=payload.description,
        ward_name=payload.ward,
        explicit_category=payload.category,
        existing_items=snippets,
    )
    return AiAnalyzeResponse(**result)
