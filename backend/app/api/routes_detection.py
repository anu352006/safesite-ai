import os
import uuid
import json
from pathlib import Path
import cv2
import numpy as np
from datetime import datetime
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import SNAPSHOTS_DIR, UPLOADS_DIR, DEFAULT_CONFIDENCE_THRESHOLD
from app.models import RestrictedZone, DetectionEvent, SafetyAlert
from app.schemas import ImageDetectionResponse, BoundingBox
from app.ai.detector import YOLOv11Detector
from app.ai.safety_monitor import SafetyMonitor

router = APIRouter(prefix="/api/detection", tags=["AI Detection"])

# Shared detector instance initialized on startup
detector_instance: YOLOv11Detector = None

def get_detector() -> YOLOv11Detector:
    global detector_instance
    if detector_instance is None:
        detector_instance = YOLOv11Detector()
    return detector_instance

@router.post("/image", response_model=ImageDetectionResponse)
async def detect_image_file(
    file: UploadFile = File(...),
    confidence: float = Form(DEFAULT_CONFIDENCE_THRESHOLD),
    db: Session = Depends(get_db)
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image.")

    file_bytes = await file.read()
    nparr = np.frombuffer(file_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Invalid image content.")

    # Fetch active restricted zones
    zones = db.query(RestrictedZone).filter(RestrictedZone.is_active == True).all()
    zones_data = []
    for z in zones:
        zones_data.append({
            "name": z.name,
            "coordinates": json.loads(z.coordinates),
            "color": z.color,
            "zone_type": z.zone_type
        })
    safety_monitor = SafetyMonitor(zones=zones_data)

    detector = get_detector()
    annotated_img, det_data = detector.detect_image(
        image=img,
        safety_monitor=safety_monitor,
        conf_threshold=confidence
    )

    # Save annotated image safely
    img_id = str(uuid.uuid4())[:8]
    safe_name = Path(file.filename).name
    annotated_filename = f"annotated_{img_id}_{safe_name}"
    save_path = SNAPSHOTS_DIR / annotated_filename
    cv2.imwrite(str(save_path), annotated_img)

    # Record detection event in DB
    event = DetectionEvent(
        source_type="image",
        source_id=img_id,
        timestamp=datetime.utcnow(),
        frame_number=1,
        person_count=det_data["person_count"],
        active_track_ids="[]",
        violation_count=det_data["violations"]
    )
    db.add(event)

    # Record any alerts
    for alert in det_data["zone_alerts"]:
        alert_record = SafetyAlert(
            source_id=img_id,
            source_type="image",
            timestamp=datetime.utcnow(),
            alert_type="RESTRICTED_ZONE_INTRUSION",
            zone_name=alert.get("zone_name", "Restricted Area"),
            track_id=None,
            confidence=alert.get("confidence", 0.0),
            severity="CRITICAL",
            snapshot_path=f"/snapshots/{annotated_filename}",
            description=f"Person detected in restricted zone '{alert.get('zone_name')}' in uploaded image {file.filename}"
        )
        db.add(alert_record)

    db.commit()

    box_results = [BoundingBox(**d) for d in det_data["detections"]]

    return ImageDetectionResponse(
        person_count=det_data["person_count"],
        violations=det_data["violations"],
        detections=box_results,
        annotated_image_url=f"/snapshots/{annotated_filename}",
        created_at=datetime.utcnow()
    )

@router.post("/frame")
async def detect_stream_frame(
    file: UploadFile = File(...),
    confidence: float = Form(DEFAULT_CONFIDENCE_THRESHOLD),
    db: Session = Depends(get_db)
):
    """
    Receives frame from client webcam in real time, runs detection + tracking + zone check.
    """
    file_bytes = await file.read()
    nparr = np.frombuffer(file_bytes, np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="Invalid frame")

    zones = db.query(RestrictedZone).filter(RestrictedZone.is_active == True).all()
    zones_data = [{
        "name": z.name,
        "coordinates": json.loads(z.coordinates),
        "color": z.color,
        "zone_type": z.zone_type
    } for z in zones]
    safety_monitor = SafetyMonitor(zones=zones_data)

    detector = get_detector()
    annotated_frame, frame_data = detector.track_frame(
        frame=frame,
        safety_monitor=safety_monitor,
        conf_threshold=confidence,
        persist=True
    )

    # Encode back to JPEG
    _, buffer = cv2.imencode('.jpg', annotated_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
    import base64
    b64_str = base64.b64encode(buffer).decode('utf-8')

    # Log detection event for active stream
    current_tracks = [d["track_id"] for d in frame_data["detections"] if d.get("track_id") is not None]
    det_event = DetectionEvent(
        source_type="webcam",
        source_id="webcam_live",
        timestamp=datetime.utcnow(),
        frame_number=1,
        person_count=frame_data["person_count"],
        active_track_ids=json.dumps(current_tracks),
        violation_count=frame_data["violations"]
    )
    db.add(det_event)

    # If violation, log alert occasionally
    if frame_data["violations"] > 0 and len(frame_data["zone_alerts"]) > 0:
        alert = frame_data["zone_alerts"][0]
        # Snapshot
        snap_name = f"webcam_alert_{int(datetime.utcnow().timestamp())}.jpg"
        cv2.imwrite(str(SNAPSHOTS_DIR / snap_name), annotated_frame)
        alert_record = SafetyAlert(
            source_id="webcam_live",
            source_type="webcam",
            timestamp=datetime.utcnow(),
            alert_type="RESTRICTED_ZONE_INTRUSION",
            zone_name=alert.get("zone_name", "Restricted Area"),
            track_id=alert.get("track_id"),
            confidence=alert.get("confidence", 0.0),
            severity="CRITICAL",
            snapshot_path=f"/snapshots/{snap_name}",
            description=f"Live alert: Human #{alert.get('track_id') or 'Unknown'} inside restricted zone '{alert.get('zone_name')}'"
        )
        db.add(alert_record)

    db.commit()

    return {
        "person_count": frame_data["person_count"],
        "violations": frame_data["violations"],
        "detections": frame_data["detections"],
        "zone_alerts": frame_data["zone_alerts"],
        "annotated_frame_base64": f"data:image/jpeg;base64,{b64_str}",
        "timestamp": datetime.utcnow().isoformat()
    }
