from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.models import Ward
from app.db.session import get_db
from app.schemas.analytics import (
    DashboardAnalyticsOut,
    HotspotsResponseOut,
    WardIntelligenceOut,
)
from app.services.analytics_service import (
    get_dashboard_analytics,
    get_hotspots_and_clusters,
    get_ward_intelligence,
)

router = APIRouter(tags=["Analytics & Ward Intelligence"])


@router.get("/analytics/dashboard", response_model=DashboardAnalyticsOut)
def dashboard_analytics(db: Session = Depends(get_db)) -> DashboardAnalyticsOut:
    return get_dashboard_analytics(db)


@router.get("/analytics/wards", response_model=list[WardIntelligenceOut])
def ward_intelligence(db: Session = Depends(get_db)) -> list[WardIntelligenceOut]:
    return get_ward_intelligence(db)


@router.get("/analytics/hotspots", response_model=HotspotsResponseOut)
def hotspot_alerts(db: Session = Depends(get_db)) -> HotspotsResponseOut:
    return get_hotspots_and_clusters(db)


@router.get("/wards")
def list_wards(db: Session = Depends(get_db)) -> list[dict]:
    wards = db.query(Ward).order_by(Ward.code.asc()).all()
    return [
        {
            "id": w.id,
            "code": w.code,
            "name": w.name,
            "zone": w.zone,
            "population_estimate": w.population_estimate,
        }
        for w in wards
    ]
