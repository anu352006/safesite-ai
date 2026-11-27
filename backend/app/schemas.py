from datetime import datetime
from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field

# Restricted Zone schemas
class ZonePoint(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0)
    y: float = Field(..., ge=0.0, le=1.0)

class RestrictedZoneCreate(BaseModel):
    name: str
    zone_type: str = "danger"
    coordinates: List[List[float]]  # list of [x, y] points (normalized 0-1)
    color: str = "#EF4444"
    is_active: bool = True

class RestrictedZoneResponse(BaseModel):
    id: int
    name: str
    zone_type: str
    coordinates: List[List[float]]
    color: str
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
    description: Optional[str] = None

    class Config:
        from_attributes = True

# Dashboard Stats schemas
class DashboardStats(BaseModel):
    total_people_detected: int
    current_active_people: int
    total_detection_events: int
    total_restricted_violations: int
    total_videos_processed: int
    critical_alerts_count: int
    latest_alerts: List[SafetyAlertResponse]
    recent_activity: List[Dict[str, Any]]

class TimeSeriesPoint(BaseModel):
    timestamp: str
    people_count: int
    violations: int

class AnalyticsData(BaseModel):
    activity_timeline: List[TimeSeriesPoint]
    zone_violation_distribution: Dict[str, int]
    hourly_distribution: Dict[str, int]
    tracked_workers_summary: List[Dict[str, Any]]
