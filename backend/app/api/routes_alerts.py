from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
import json

from app.database import get_db
from app.models import SafetyAlert
from app.schemas import SafetyAlertResponse, AlertResolutionRequest

router = APIRouter(prefix="/api/alerts", tags=["Safety Alerts"])


@router.get("", response_model=List[SafetyAlertResponse])
def get_alerts(
    severity: Optional[str] = Query(None),
    alert_type: Optional[str] = Query(None),
    resolution_status: Optional[str] = Query(None),
    is_acknowledged: Optional[bool] = Query(None),
    limit: int = Query(50),
    db: Session = Depends(get_db)
):
    """Retrieves alerts with multi-dimensional filtering."""
    query = db.query(SafetyAlert)

    if severity:
        query = query.filter(SafetyAlert.severity == severity.upper())
    if alert_type:
        query = query.filter(SafetyAlert.alert_type == alert_type)
    if resolution_status:
        query = query.filter(SafetyAlert.resolution_status == resolution_status.upper())
    if is_acknowledged is not None:
        query = query.filter(SafetyAlert.is_acknowledged == is_acknowledged)

    alerts = query.order_by(desc(SafetyAlert.timestamp)).limit(limit).all()
    return [SafetyAlertResponse.from_orm(a) for a in alerts]


@router.get("/summary")
def get_alerts_summary(db: Session = Depends(get_db)):
    """Returns aggregated alert metrics for the Unified Alert Center."""
    total = db.query(func.count(SafetyAlert.id)).scalar() or 0
    open_count = db.query(func.count(SafetyAlert.id)).filter(SafetyAlert.resolution_status == "OPEN").scalar() or 0
    acked_count = db.query(func.count(SafetyAlert.id)).filter(SafetyAlert.resolution_status == "ACKNOWLEDGED").scalar() or 0
    resolved_count = db.query(func.count(SafetyAlert.id)).filter(SafetyAlert.resolution_status == "RESOLVED").scalar() or 0

    critical_count = db.query(func.count(SafetyAlert.id)).filter(SafetyAlert.severity == "CRITICAL").scalar() or 0
    danger_count = db.query(func.count(SafetyAlert.id)).filter(SafetyAlert.severity == "DANGER").scalar() or 0
    warning_count = db.query(func.count(SafetyAlert.id)).filter(SafetyAlert.severity == "WARNING").scalar() or 0

    ppe_count = db.query(func.count(SafetyAlert.id)).filter(SafetyAlert.alert_type == "PPE_VIOLATION").scalar() or 0
    zone_count = db.query(func.count(SafetyAlert.id)).filter(SafetyAlert.alert_type == "RESTRICTED_ZONE_INTRUSION").scalar() or 0
    fall_count = db.query(func.count(SafetyAlert.id)).filter(SafetyAlert.alert_type == "FALL_INCIDENT").scalar() or 0

    return {
        "total_alerts": total,
        "open_alerts": open_count,
        "acknowledged_alerts": acked_count,
        "resolved_alerts": resolved_count,
        "by_severity": {
            "CRITICAL": critical_count,
            "DANGER": danger_count,
            "WARNING": warning_count
        },
        "by_type": {
            "PPE_VIOLATION": ppe_count,
            "ZONE_INTRUSION": zone_count,
            "FALL_INCIDENT": fall_count
        }
    }


@router.post("/{alert_id}/acknowledge", response_model=SafetyAlertResponse)
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    """Acknowledges an active safety alert."""
    alert = db.query(SafetyAlert).filter(SafetyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.is_acknowledged = True
    alert.resolution_status = "ACKNOWLEDGED"
    db.commit()
    db.refresh(alert)
    return SafetyAlertResponse.from_orm(alert)


@router.post("/{alert_id}/resolve", response_model=SafetyAlertResponse)
def resolve_alert(
    alert_id: int,
    req: AlertResolutionRequest,
    db: Session = Depends(get_db)
):
    """Resolves an alert with supervisor identification and resolution notes."""
    alert = db.query(SafetyAlert).filter(SafetyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.is_acknowledged = True
    alert.resolution_status = "RESOLVED"
    alert.resolved_at = datetime.utcnow()
    alert.resolved_by = req.resolved_by

    if req.notes:
        meta = json.loads(alert.metadata_json) if alert.metadata_json else {}
        meta["resolution_notes"] = req.notes
        alert.metadata_json = json.dumps(meta)

    db.commit()
    db.refresh(alert)
    return SafetyAlertResponse.from_orm(alert)


@router.delete("/{alert_id}")
def delete_alert(alert_id: int, db: Session = Depends(get_db)):
    """Deletes an alert record."""
    alert = db.query(SafetyAlert).filter(SafetyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    db.delete(alert)
    db.commit()
    return {"message": f"Alert {alert_id} deleted successfully"}
