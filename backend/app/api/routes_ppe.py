import os
import cv2
import uuid
from pathlib import Path
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from app.database import get_db
from app.config import SNAPSHOTS_DIR
from app.models import PPEDetection, PPEViolation, SafetyAlert
from app.schemas import PPEViolationResponse, ImageDetectionResponse
from app.ai.detector import YOLOv11Detector
from app.ai.ppe_detector import PPEDetector

router = APIRouter(prefix="/api/ppe", tags=["PPE Monitoring"])

# Lazy singleton
_ppe_detector: Optional[PPEDetector] = None
_human_detector: Optional[YOLOv11Detector] = None

def get_ppe_detector() -> PPEDetector:
    global _ppe_detector
    if _ppe_detector is None:
        _ppe_detector = PPEDetector()
    return _ppe_detector

def get_human_detector() -> YOLOv11Detector:
    global _human_detector
    if _human_detector is None:
        _human_detector = YOLOv11Detector()
    return _human_detector


@router.get("/violations", response_model=List[PPEViolationResponse])
def get_ppe_violations(
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    limit: int = Query(50),
    db: Session = Depends(get_db)
):
    """Retrieves chronological PPE violations."""
    query = db.query(PPEViolation)
    if status:
        query = query.filter(PPEViolation.resolution_status == status.upper())
    if severity:
        query = query.filter(PPEViolation.severity == severity.upper())

    records = query.order_by(desc(PPEViolation.timestamp)).limit(limit).all()
    return [PPEViolationResponse.from_orm(r) for r in records]


@router.get("/compliance-stats")
def get_ppe_compliance_stats(db: Session = Depends(get_db)):
    """Computes real-time PPE compliance rates and violation breakdowns from database."""
    total_detections = db.query(func.count(PPEDetection.id)).scalar() or 0
    compliant_detections = db.query(func.count(PPEDetection.id)).filter(
        PPEDetection.overall_status == "PPE_COMPLIANT"
    ).scalar() or 0

    total_violations = db.query(func.count(PPEViolation.id)).scalar() or 0
    open_violations = db.query(func.count(PPEViolation.id)).filter(
        PPEViolation.resolution_status == "OPEN"
    ).scalar() or 0

    missing_helmet_count = db.query(func.count(PPEViolation.id)).filter(
        PPEViolation.violation_type.like("%Helmet%")
    ).scalar() or 0

    missing_vest_count = db.query(func.count(PPEViolation.id)).filter(
        PPEViolation.violation_type.like("%Vest%")
    ).scalar() or 0

    compliance_rate = round((compliant_detections / total_detections) * 100.0, 1) if total_detections > 0 else 100.0

    return {
        "total_ppe_checks": total_detections,
        "compliant_count": compliant_detections,
        "compliance_rate": compliance_rate,
        "total_violations": total_violations,
        "open_violations": open_violations,
        "missing_helmets": missing_helmet_count,
        "missing_vests": missing_vest_count
    }


@router.post("/detect-image")
async def detect_ppe_in_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Uploads a still photo and runs human + PPE detection pipeline."""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    contents = await file.read()
    safe_name = Path(file.filename).name
    filename = f"ppe_inspect_{uuid.uuid4().hex[:8]}_{safe_name}"
    temp_path = SNAPSHOTS_DIR / filename

    with open(temp_path, "wb") as f:
        f.write(contents)

    image = cv2.imread(str(temp_path))
    if image is None:
        raise HTTPException(status_code=400, detail="Could not decode image")

    human_det = get_human_detector()
    ppe_det = get_ppe_detector()

    # Step 1: Detect humans
    _, human_data = human_det.detect_image(image)
    tracked_workers = human_data["detections"]

    # Step 2: Detect PPE and associate
    annotated_frame, ppe_summary = ppe_det.process_frame(image, tracked_workers)

    # Save annotated result
    annotated_filename = f"annotated_{filename}"
    annotated_path = SNAPSHOTS_DIR / annotated_filename
    cv2.imwrite(str(annotated_path), annotated_frame)

    return {
        "person_count": len(tracked_workers),
        "compliant_count": ppe_summary["compliant_count"],
        "violation_count": ppe_summary["violation_count"],
        "uncertain_count": ppe_summary["uncertain_count"],
        "workers": ppe_summary["workers"],
        "annotated_image_url": f"/snapshots/{annotated_filename}",
        "created_at": datetime.utcnow().isoformat()
    }
