from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models import (
    WorkerSafetyProfile,
    PPEViolation,
    FallIncident,
    ZoneEvent,
    SafetyAlert
)
from app.schemas import WorkerSafetyProfileResponse

router = APIRouter(prefix="/api/workers", tags=["Worker Safety Profiles"])


@router.get("/profiles", response_model=List[WorkerSafetyProfileResponse])
def get_worker_profiles(
    risk_level: Optional[str] = Query(None),
    limit: int = Query(50),
    db: Session = Depends(get_db)
):
    """Retrieves all tracked worker safety profiles with compliance scores and risk grades."""
    query = db.query(WorkerSafetyProfile)

    if risk_level:
        query = query.filter(WorkerSafetyProfile.risk_level == risk_level.upper())

    profiles = query.order_by(desc(WorkerSafetyProfile.last_seen)).limit(limit).all()
    return [WorkerSafetyProfileResponse.from_orm(p) for p in profiles]


@router.get("/{track_id}/history")
def get_worker_history(track_id: int, db: Session = Depends(get_db)):
    """Retrieves chronological safety history and violations for an individual worker ID."""
    profile = db.query(WorkerSafetyProfile).filter(WorkerSafetyProfile.track_id == track_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail=f"No profile found for Worker ID #{track_id}")

    ppe_viols = db.query(PPEViolation).filter(PPEViolation.track_id == track_id).order_by(desc(PPEViolation.timestamp)).limit(20).all()
    falls = db.query(FallIncident).filter(FallIncident.track_id == track_id).order_by(desc(FallIncident.timestamp)).limit(10).all()
    zones = db.query(ZoneEvent).filter(ZoneEvent.track_id == track_id).order_by(desc(ZoneEvent.timestamp)).limit(20).all()
    alerts = db.query(SafetyAlert).filter(SafetyAlert.track_id == track_id).order_by(desc(SafetyAlert.timestamp)).limit(20).all()

    return {
        "profile": WorkerSafetyProfileResponse.from_orm(profile),
        "ppe_violations": [
            {
                "id": v.id,
                "type": v.violation_type,
                "severity": v.severity,
                "status": v.resolution_status,
                "timestamp": v.timestamp.isoformat()
            }
            for v in ppe_viols
        ],
        "fall_incidents": [
            {
                "id": f.id,
                "category": f.incident_category,
                "torso_angle": f.torso_angle,
                "status": f.resolution_status,
                "timestamp": f.timestamp.isoformat()
            }
            for f in falls
        ],
        "zone_events": [
            {
                "id": z.id,
                "zone_name": z.zone_name,
                "event_type": z.event_type,
                "duration_seconds": z.duration_seconds,
                "timestamp": z.timestamp.isoformat()
            }
            for z in zones
        ],
        "alerts": [
            {
                "id": a.id,
                "alert_type": a.alert_type,
                "severity": a.severity,
                "description": a.description,
                "timestamp": a.timestamp.isoformat()
            }
            for a in alerts
        ]
    }
