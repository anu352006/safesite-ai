import os
import uuid
import json
import shutil
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import UPLOADS_DIR, PROCESSED_DIR, DEFAULT_CONFIDENCE_THRESHOLD
from app.models import VideoRecord, RestrictedZone
from app.schemas import VideoRecordResponse
from app.ai.video_processor import VideoProcessor
from app.api.routes_detection import get_detector
from app.api.routes_ppe import get_ppe_detector
from app.ai.fall_detector import FallDetector

router = APIRouter(prefix="/api/videos", tags=["Video Processing"])

video_processor_instance: Optional[VideoProcessor] = None
shared_fall_detector_instance: Optional[FallDetector] = None

def get_fall_detector() -> FallDetector:
    global shared_fall_detector_instance
    if shared_fall_detector_instance is None:
        shared_fall_detector_instance = FallDetector()
    return shared_fall_detector_instance

def get_video_processor() -> VideoProcessor:
    global video_processor_instance
    if video_processor_instance is None:
        video_processor_instance = VideoProcessor(
            detector=get_detector(),
            ppe_detector=get_ppe_detector(),
            fall_detector=get_fall_detector()
        )
    return video_processor_instance

@router.post("/upload", response_model=VideoRecordResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    confidence: float = Form(DEFAULT_CONFIDENCE_THRESHOLD),
    db: Session = Depends(get_db)
):
    valid_exts = [".mp4", ".avi", ".mov", ".mkv", ".webm"]
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in valid_exts:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported video format '{file_ext}'. Allowed formats: {', '.join(valid_exts)}"
        )

    video_id = str(uuid.uuid4())
    safe_basename = Path(file.filename).name
    stored_filename = f"{video_id}_{safe_basename}"
    file_path = UPLOADS_DIR / stored_filename

    # Max upload limit (default 500 MB)
    max_size_bytes = int(os.getenv("MAX_UPLOAD_SIZE_MB", "500")) * 1024 * 1024

    # Save uploaded file in chunks with size limit enforcement
    file_size = 0
    with open(file_path, "wb") as buffer:
        while content := await file.read(1024 * 1024):  # 1MB chunks
            file_size += len(content)
            if file_size > max_size_bytes:
                buffer.close()
                if file_path.exists():
                    try:
                        os.remove(file_path)
                    except Exception:
                        pass
                raise HTTPException(
                    status_code=413,
                    detail=f"Uploaded file exceeds maximum allowed size ({max_size_bytes // (1024 * 1024)} MB)."
                )
            buffer.write(content)

    # Fetch active restricted zones
    zones = db.query(RestrictedZone).filter(RestrictedZone.is_active == True).all()
    zones_data = [{
        "name": z.name,
        "coordinates": json.loads(z.coordinates),
        "color": z.color,
        "zone_type": z.zone_type
    } for z in zones]

    new_record = VideoRecord(
        id=video_id,
        filename=file.filename,
        filepath=str(file_path),
        file_type="video",
        file_size=file_size,
        status="uploaded",
        progress=0
    )
    db.add(new_record)
    db.commit()
    db.refresh(new_record)

    # Schedule background processing task
    processor = get_video_processor()
    background_tasks.add_task(
        processor.process_video_file,
        video_id=video_id,
        input_path=str(file_path),
        zones_data=zones_data,
        conf_threshold=confidence
    )

    return new_record

@router.get("", response_model=List[VideoRecordResponse])
def list_videos(db: Session = Depends(get_db)):
    videos = db.query(VideoRecord).order_by(VideoRecord.created_at.desc()).all()
    return videos

@router.get("/{video_id}", response_model=VideoRecordResponse)
def get_video_record(video_id: str, db: Session = Depends(get_db)):
    video = db.query(VideoRecord).filter(VideoRecord.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video record not found")
    return video

@router.get("/{video_id}/download")
def download_processed_video(video_id: str, db: Session = Depends(get_db)):
    video = db.query(VideoRecord).filter(VideoRecord.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video record not found")

    if video.status != "completed" or not video.processed_filepath:
        raise HTTPException(status_code=400, detail="Video processing has not completed yet.")

    # Convert relative URL like /processed/processed_... to local file path
    filename = Path(video.processed_filepath).name
    local_path = PROCESSED_DIR / filename

    if not local_path.exists():
        raise HTTPException(status_code=404, detail="Processed video file not found on server.")

    return FileResponse(
        path=str(local_path),
        media_type="video/mp4",
        filename=f"monitored_{video.filename}"
    )

@router.delete("/{video_id}")
def delete_video_record(video_id: str, db: Session = Depends(get_db)):
    video = db.query(VideoRecord).filter(VideoRecord.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video record not found")

    # Delete physical files
    if video.filepath and os.path.exists(video.filepath):
        try:
            os.remove(video.filepath)
        except Exception:
            pass

    if video.processed_filepath:
        proc_path = PROCESSED_DIR / Path(video.processed_filepath).name
        if proc_path.exists():
            try:
                os.remove(proc_path)
            except Exception:
                pass

    db.delete(video)
    db.commit()
    return {"message": "Video record deleted successfully"}
