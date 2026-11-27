import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import RestrictedZone
from app.ai.webcam_stream import WebcamStreamManager
from app.api.routes_detection import get_detector

router = APIRouter(prefix="/api/webcam", tags=["Live Webcam Monitoring"])

webcam_manager: WebcamStreamManager = None

def get_webcam_manager() -> WebcamStreamManager:
    global webcam_manager
    if webcam_manager is None:
        webcam_manager = WebcamStreamManager(detector=get_detector())
    return webcam_manager

@router.post("/start")
def start_webcam(camera_index: int = Query(0), db: Session = Depends(get_db)):
    mgr = get_webcam_manager()
    zones = db.query(RestrictedZone).filter(RestrictedZone.is_active == True).all()
    zones_data = [{
        "name": z.name,
        "coordinates": json.loads(z.coordinates),
        "color": z.color,
        "zone_type": z.zone_type
    } for z in zones]
    mgr.update_zones(zones_data)

    success = mgr.start(camera_index=camera_index)
    if not success:
        raise HTTPException(
            status_code=400,
            detail=f"Camera index {camera_index} is unavailable or not connected. Please attach a physical camera or switch to Browser Camera mode."
        )
    return {"message": "Webcam started", "camera_index": camera_index, "status": "active"}

@router.post("/stop")
def stop_webcam():
    mgr = get_webcam_manager()
    mgr.stop()
    return {"message": "Webcam stopped", "status": "inactive"}

@router.get("/status")
def get_webcam_status():
    mgr = get_webcam_manager()
    return mgr.current_stats

@router.get("/stream")
def stream_webcam():
    mgr = get_webcam_manager()
    if not mgr.is_running:
        raise HTTPException(status_code=400, detail="Webcam stream is not currently running. Call /api/webcam/start first.")

    return StreamingResponse(
        mgr.generate_mjpeg_frames(),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )
