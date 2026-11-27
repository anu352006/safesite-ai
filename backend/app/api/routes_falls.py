from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.database import get_db
from app.models import FallIncident, SafetyAlert
from app.schemas import FallIncidentResponse, AlertResolutionRequest

router = APIRouter(prefix="/api/falls", tags=["Fall Detection"])


@router.get("/incidents", response_model=List[FallIncidentResponse])
def get_fall_incidents(
    status: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    limit: int = Query(50),
    db: Session = Depends(get_db)
):
    """Retrieves chronological worker fall and ground inactivity incidents."""
    query = db.query(FallIncident)

    if status:
        query = query.filter(FallIncident.resolution_status == status.upper())
    if category:
        query = query.filter(FallIncident.incident_category == category)

    records = query.order_by(desc(FallIncident.timestamp)).limit(limit).all()
    return [FallIncidentResponse.from_orm(r) for r in records]


@router.post("/{incident_id}/resolve", response_model=FallIncidentResponse)
def resolve_fall_incident(
    incident_id: int,
    req: AlertResolutionRequest,
    db: Session = Depends(get_db)
):
    """Resolves a fall incident requiring supervisor verification."""
    incident = db.query(FallIncident).filter(FallIncident.id == incident_id).first()
    if not incident:
        raise HTTPException(status_code=404, detail="Fall incident record not found")

    incident.resolution_status = "RESOLVED"
    incident.resolved_at = datetime.utcnow()
    incident.resolved_by = req.resolved_by
    if req.notes:
        incident.notes = f"{incident.notes or ''} | Resolution note: {req.notes}".strip(" |")

    # Also resolve any matching open SafetyAlert
    if incident.track_id is not None:
        alert = db.query(SafetyAlert).filter(
            SafetyAlert.track_id == incident.track_id,
            SafetyAlert.alert_type == "FALL_INCIDENT",
            SafetyAlert.resolution_status != "RESOLVED"
        ).first()
        if alert:
            alert.is_acknowledged = True
            alert.resolution_status = "RESOLVED"
            alert.resolved_at = datetime.utcnow()
            alert.resolved_by = req.resolved_by

    db.commit()
    db.refresh(incident)
    return FallIncidentResponse.from_orm(incident)


@router.get("/stats")
def get_fall_stats(db: Session = Depends(get_db)):
    """Returns aggregated fall incident metrics."""
    total = db.query(func.count(FallIncident.id)).scalar() or 0
    open_falls = db.query(func.count(FallIncident.id)).filter(FallIncident.resolution_status == "OPEN").scalar() or 0
    resolved_falls = db.query(func.count(FallIncident.id)).filter(FallIncident.resolution_status == "RESOLVED").scalar() or 0

    confirmed = db.query(func.count(FallIncident.id)).filter(
        FallIncident.incident_category == "CONFIRMED_FALL_CANDIDATE"
    ).scalar() or 0

    ground_inactivity = db.query(func.count(FallIncident.id)).filter(
        FallIncident.incident_category == "GROUND_LEVEL_INACTIVITY"
    ).scalar() or 0

    potential = db.query(func.count(FallIncident.id)).filter(
        FallIncident.incident_category == "POTENTIAL_FALL"
    ).scalar() or 0

    return {
        "total_fall_incidents": total,
        "open_incidents": open_falls,
        "resolved_incidents": resolved_falls,
        "breakdown": {
            "CONFIRMED_FALL_CANDIDATE": confirmed,
            "GROUND_LEVEL_INACTIVITY": ground_inactivity,
            "POTENTIAL_FALL": potential
        }
    }
