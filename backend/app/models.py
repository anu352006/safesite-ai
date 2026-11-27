from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from app.database import Base

class VideoRecord(Base):
    __tablename__ = "video_records"

    id = Column(String(50), primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=False)
    processed_filepath = Column(String(500), nullable=True)
    file_type = Column(String(20), default="video")  # "video" or "image"
    file_size = Column(Integer, default=0)
    status = Column(String(30), default="uploaded")  # "uploaded", "processing", "completed", "failed"
    progress = Column(Integer, default=0)
    total_frames = Column(Integer, default=0)
    processed_frames = Column(Integer, default=0)
    duration = Column(Float, default=0.0)
    fps = Column(Float, default=0.0)
    width = Column(Integer, default=0)
    height = Column(Integer, default=0)
    total_unique_people = Column(Integer, default=0)
    peak_people_count = Column(Integer, default=0)
    total_violations = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

class DetectionEvent(Base):
    __tablename__ = "detection_events"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    source_type = Column(String(30), default="video")  # "video", "webcam", "image"
    source_id = Column(String(50), nullable=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    frame_number = Column(Integer, default=0)
    person_count = Column(Integer, default=0)
    active_track_ids = Column(Text, default="[]")  # JSON string e.g. [1, 2, 4]
    violation_count = Column(Integer, default=0)

class TrackedPerson(Base):
    __tablename__ = "tracked_persons"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    source_id = Column(String(50), nullable=False, index=True)
    track_id = Column(Integer, nullable=False, index=True)
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)
    duration_seconds = Column(Float, default=0.0)
    max_confidence = Column(Float, default=0.0)
    violation_count = Column(Integer, default=0)

class SafetyAlert(Base):
    __tablename__ = "safety_alerts"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    source_id = Column(String(50), nullable=True, index=True)
    source_type = Column(String(30), default="video")  # "video", "webcam", "image"
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    alert_type = Column(String(50), default="RESTRICTED_ZONE_INTRUSION")
    zone_name = Column(String(100), default="Restricted Area")
    track_id = Column(Integer, nullable=True)
    confidence = Column(Float, default=0.0)
    severity = Column(String(20), default="CRITICAL")  # "CRITICAL", "WARNING", "INFO"
    snapshot_path = Column(String(500), nullable=True)
    is_acknowledged = Column(Boolean, default=False)
    description = Column(Text, nullable=True)

class RestrictedZone(Base):
    __tablename__ = "restricted_zones"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    name = Column(String(100), nullable=False)
    zone_type = Column(String(50), default="danger")  # "danger", "warning", "restricted"
    coordinates = Column(Text, nullable=False)  # JSON string [[x1, y1], [x2, y2], ...] normalized 0-1
    color = Column(String(20), default="#EF4444")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
