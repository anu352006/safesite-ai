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
    alert_type = Column(String(50), default="RESTRICTED_ZONE_INTRUSION")  # PPE_VIOLATION, ZONE_INTRUSION, FALL_INCIDENT, etc.
    zone_name = Column(String(100), default="Restricted Area")
    track_id = Column(Integer, nullable=True)
    confidence = Column(Float, default=0.0)
    severity = Column(String(20), default="CRITICAL")  # "CRITICAL", "DANGER", "WARNING", "INFO"
    snapshot_path = Column(String(500), nullable=True)
    is_acknowledged = Column(Boolean, default=False)
    resolution_status = Column(String(30), default="OPEN")  # "OPEN", "ACKNOWLEDGED", "RESOLVED"
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(String(100), nullable=True)
    location_coords = Column(String(100), nullable=True)  # "[x, y]"
    metadata_json = Column(Text, nullable=True)
    description = Column(Text, nullable=True)


class RestrictedZone(Base):
    __tablename__ = "restricted_zones"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    name = Column(String(100), nullable=False)
    zone_type = Column(String(50), default="danger")  # "crane", "excavation", "machinery", "restricted"
    severity = Column(String(20), default="HIGH")     # "LOW", "MEDIUM", "HIGH", "CRITICAL"
    coordinates = Column(Text, nullable=False)        # JSON string [[x1, y1], [x2, y2], ...] normalized 0-1
    color = Column(String(20), default="#EF4444")
    cooldown_seconds = Column(Integer, default=12)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PPEDetection(Base):
    __tablename__ = "ppe_detections"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    source_id = Column(String(50), nullable=True, index=True)
    source_type = Column(String(30), default="video")
    frame_number = Column(Integer, default=0)
    track_id = Column(Integer, nullable=True, index=True)
    helmet_status = Column(String(30), default="HELMET_DETECTED")
    helmet_confidence = Column(Float, default=0.0)
    vest_status = Column(String(30), default="VEST_DETECTED")
    vest_confidence = Column(Float, default=0.0)
    overall_status = Column(String(30), default="PPE_COMPLIANT")
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class PPEViolation(Base):
    __tablename__ = "ppe_violations"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    source_id = Column(String(50), nullable=True, index=True)
    source_type = Column(String(30), default="video")
    track_id = Column(Integer, nullable=True, index=True)
    violation_type = Column(String(100), default="MISSING_HELMET")
    severity = Column(String(20), default="WARNING")
    snapshot_path = Column(String(500), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    is_acknowledged = Column(Boolean, default=False)
    resolution_status = Column(String(30), default="OPEN")  # "OPEN", "ACKNOWLEDGED", "RESOLVED"
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(String(100), nullable=True)


class FallIncident(Base):
    __tablename__ = "fall_incidents"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    source_id = Column(String(50), nullable=True, index=True)
    source_type = Column(String(30), default="video")
    track_id = Column(Integer, nullable=True, index=True)
    incident_category = Column(String(50), default="POTENTIAL_FALL")
    torso_angle = Column(Float, default=0.0)
    fall_score = Column(Float, default=0.0)
    severity = Column(String(20), default="CRITICAL")
    snapshot_path = Column(String(500), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    resolution_status = Column(String(30), default="OPEN")
    resolved_at = Column(DateTime, nullable=True)
    resolved_by = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)


class WorkerSafetyProfile(Base):
    __tablename__ = "worker_safety_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    track_id = Column(Integer, nullable=False, unique=True, index=True)
    source_id = Column(String(50), nullable=True)
    total_detections = Column(Integer, default=0)
    compliant_frames = Column(Integer, default=0)
    violation_frames = Column(Integer, default=0)
    fall_incidents = Column(Integer, default=0)
    zone_intrusions = Column(Integer, default=0)
    compliance_score = Column(Float, default=100.0)  # 0 to 100%
    risk_level = Column(String(20), default="LOW")   # LOW, MEDIUM, HIGH, CRITICAL
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow)


class ZoneEvent(Base):
    __tablename__ = "zone_events"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    zone_id = Column(Integer, nullable=True)
    zone_name = Column(String(100), default="Restricted Area")
    zone_type = Column(String(50), default="restricted")
    severity = Column(String(20), default="HIGH")
    track_id = Column(Integer, nullable=True, index=True)
    event_type = Column(String(20), default="ENTRY")  # ENTRY, INSIDE, EXIT
    duration_seconds = Column(Float, default=0.0)
    source_id = Column(String(50), nullable=True)
    source_type = Column(String(30), default="video")
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
