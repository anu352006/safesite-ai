from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models import SafetyAlert
from app.schemas import SafetyAlertResponse

router = APIRouter(prefix="/api/alerts", tags=["Safety Alerts"])

@router.get("", response_model=List[SafetyAlertResponse])
def get_alerts(
    severity: Optional[str] = Query(None),
    is_acknowledged: Optional[bool] = Query(None),
    limit: int = Query(50),
    db: Session = Depends(get_db)
):
    query = db.query(SafetyAlert)
    if severity:
        query = query.filter(SafetyAlert.severity == severity.upper())
    if is_acknowledged is not None:
        query = query.filter(SafetyAlert.is_acknowledged == is_acknowledged)

    alerts = query.order_by(desc(SafetyAlert.timestamp)).limit(limit).all()
    return [SafetyAlertResponse.from_orm(a) for a in alerts]

@router.post("/{alert_id}/acknowledge", response_model=SafetyAlertResponse)
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(SafetyAlert).filter(SafetyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.is_acknowledged = True
    db.commit()
    db.refresh(alert)
    return SafetyAlertResponse.from_orm(alert)

@router.delete("/{alert_id}")
def delete_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.query(SafetyAlert).filter(SafetyAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    db.delete(alert)
    db.commit()
    return {"message": f"Alert {alert_id} deleted successfully"}
