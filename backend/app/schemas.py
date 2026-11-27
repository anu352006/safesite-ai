from datetime import datetime
from typing import List, Optional, Any, Dict, Union
from pydantic import BaseModel, Field

# Restricted Zone schemas
class ZonePoint(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0)
    y: float = Field(..., ge=0.0, le=1.0)

class RestrictedZoneCreate(BaseModel):
    name: str
    zone_type: str = "restricted"  # crane, excavation, machinery, restricted
    severity: str = "HIGH"         # LOW, MEDIUM, HIGH, CRITICAL
    coordinates: List[List[float]]  # list of [x, y] points (normalized 0-1)
    color: str = "#EF4444"
    cooldown_seconds: int = 12
    is_active: bool = True

class RestrictedZoneResponse(BaseModel):
    id: int
    name: str
    zone_type: str
    severity: str
    coordinates: List[List[float]]
    color: str
    cooldown_seconds: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

# Detection schemas
class BoundingBox(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float
    track_id: Optional[int] = None
    in_restricted_zone: bool = False
    zone_name: Optional[str] = None
    overall_status: Optional[str] = None
    helmet_status: Optional[str] = None
    vest_status: Optional[str] = None
    posture: Optional[str] = None
    is_fall_incident: Optional[bool] = False

class FrameDetectionResult(BaseModel):
    frame_index: int = 0
    timestamp: Optional[datetime] = None
    person_count: int
    detections: List[BoundingBox]
    violations: int
    zone_alerts: List[Dict[str, Any]] = []

class ImageDetectionResponse(BaseModel):
    person_count: int
    violations: int
    detections: List[BoundingBox]
    annotated_image_url: str
    created_at: datetime
    ppe_summary: Optional[Dict[str, Any]] = None
    fall_summary: Optional[Dict[str, Any]] = None

# Video schemas
class VideoRecordResponse(BaseModel):
    id: str
    filename: str
    filepath: str
    processed_filepath: Optional[str] = None
    file_type: str
    file_size: int
    status: str
    progress: int
    total_frames: int
    processed_frames: int
    duration: float
    fps: float
    width: int
    height: int
    total_unique_people: int
    peak_people_count: int
    total_violations: int
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# Safety Alert schemas
class SafetyAlertResponse(BaseModel):
    id: int
    source_id: Optional[str] = None
    source_type: str
    timestamp: datetime
    alert_type: str
    zone_name: str
    track_id: Optional[int] = None
    confidence: float
    severity: str
    snapshot_path: Optional[str] = None
    is_acknowledged: bool
    resolution_status: str
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    location_coords: Optional[str] = None
    metadata_json: Optional[str] = None
    description: Optional[str] = None

    class Config:
        from_attributes = True

class AlertResolutionRequest(BaseModel):
    resolved_by: str = "Safety Supervisor"
    notes: Optional[str] = None

# PPE Schemas
class PPEViolationResponse(BaseModel):
    id: int
    source_id: Optional[str] = None
    source_type: str
    track_id: Optional[int] = None
    violation_type: str
    severity: str
    snapshot_path: Optional[str] = None
    timestamp: datetime
    is_acknowledged: bool
    resolution_status: str
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None

    class Config:
        from_attributes = True

# Fall Schemas
class FallIncidentResponse(BaseModel):
    id: int
    source_id: Optional[str] = None
    source_type: str
    track_id: Optional[int] = None
    incident_category: str
    torso_angle: float
    fall_score: float
    severity: str
    snapshot_path: Optional[str] = None
    timestamp: datetime
    resolution_status: str
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True

# Worker Safety Profile Schemas
class WorkerSafetyProfileResponse(BaseModel):
    id: int
    track_id: int
    source_id: Optional[str] = None
    total_detections: int
    compliant_frames: int
    violation_frames: int
    fall_incidents: int
    zone_intrusions: int
    compliance_score: float
    risk_level: str
    first_seen: datetime
    last_seen: datetime

    class Config:
        from_attributes = True

# Zone Event Schemas
class ZoneEventResponse(BaseModel):
    id: int
    zone_id: Optional[Union[int, str]] = None
    zone_name: str
    zone_type: str
    severity: str
    track_id: Optional[int] = None
    event_type: str
    duration_seconds: float
    source_id: Optional[str] = None
    source_type: str
    timestamp: datetime

    class Config:
        from_attributes = True

# Dashboard Stats schemas
class DashboardStats(BaseModel):
    total_people_detected: int
    current_active_people: int
    total_detection_events: int
    total_restricted_violations: int
    total_ppe_violations: int = 0
    total_fall_incidents: int = 0
    ppe_compliance_rate: float = 100.0
    total_videos_processed: int
    critical_alerts_count: int
    latest_alerts: List[SafetyAlertResponse]
    recent_activity: List[Dict[str, Any]]
    active_risk_profiles: List[WorkerSafetyProfileResponse] = []

class TimeSeriesPoint(BaseModel):
    timestamp: str
    people_count: int
    violations: int
    ppe_violations: int = 0
    fall_incidents: int = 0

class AnalyticsData(BaseModel):
    activity_timeline: List[TimeSeriesPoint]
    zone_violation_distribution: Dict[str, int]
    hourly_distribution: Dict[str, int]
    tracked_workers_summary: List[Dict[str, Any]]
    ppe_compliance_distribution: Dict[str, int] = {}
    risk_level_distribution: Dict[str, int] = {}
