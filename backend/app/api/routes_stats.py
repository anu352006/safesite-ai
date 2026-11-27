import json
from datetime import datetime, timedelta
from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.database import get_db
from app.models import VideoRecord, DetectionEvent, TrackedPerson, SafetyAlert
from app.schemas import DashboardStats, AnalyticsData, SafetyAlertResponse, TimeSeriesPoint
from app.api.routes_webcam import get_webcam_manager

router = APIRouter(prefix="/api/stats", tags=["Dashboard Statistics"])

@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    # 1. Total people detected (sum of unique tracks across all videos + images)
    unique_tracks_count = db.query(TrackedPerson).count()
    # Image detections count
    image_events_people = db.query(func.sum(DetectionEvent.person_count))\
        .filter(DetectionEvent.source_type == "image").scalar() or 0
    total_people = unique_tracks_count + image_events_people

    # 2. Current active people
    mgr = get_webcam_manager()
    if mgr and mgr.is_running:
        current_active = mgr.current_stats.get("person_count", 0)
    else:
        # Check if there is any very recent event in the last 2 minutes
        cutoff = datetime.utcnow() - timedelta(minutes=2)
        latest_event = db.query(DetectionEvent)\
            .filter(DetectionEvent.timestamp >= cutoff)\
            .order_by(DetectionEvent.timestamp.desc()).first()
        current_active = latest_event.person_count if latest_event else 0

    # 3. Total detection events
    total_events = db.query(DetectionEvent).count()

    # 4. Total restricted violations
    total_violations = db.query(SafetyAlert).count()

    # 5. Total videos processed
    videos_processed = db.query(VideoRecord).filter(VideoRecord.status == "completed").count()

    # 6. Critical alerts count
    crit_count = db.query(SafetyAlert)\
        .filter(SafetyAlert.severity == "CRITICAL", SafetyAlert.is_acknowledged == False).count()

    # 7. Latest alerts
    recent_alerts_raw = db.query(SafetyAlert)\
        .order_by(SafetyAlert.timestamp.desc()).limit(6).all()
    recent_alerts = [SafetyAlertResponse.from_orm(a) for a in recent_alerts_raw]

    # 8. Recent activity feed
    recent_events_raw = db.query(DetectionEvent)\
        .order_by(DetectionEvent.timestamp.desc()).limit(10).all()
    recent_activity = []
    for ev in recent_events_raw:
        recent_activity.append({
            "id": ev.id,
            "source_type": ev.source_type,
            "source_id": ev.source_id,
            "timestamp": ev.timestamp.isoformat(),
            "person_count": ev.person_count,
            "violation_count": ev.violation_count
        })

    return DashboardStats(
        total_people_detected=total_people,
        current_active_people=current_active,
        total_detection_events=total_events,
        total_restricted_violations=total_violations,
        total_videos_processed=videos_processed,
        critical_alerts_count=crit_count,
        latest_alerts=recent_alerts,
        recent_activity=recent_activity
    )

@router.get("/analytics", response_model=AnalyticsData)
def get_analytics_data(db: Session = Depends(get_db)):
    # 1. Activity timeline from detection events
    events = db.query(DetectionEvent)\
        .order_by(DetectionEvent.timestamp.asc()).all()

    timeline = []
    for ev in events:
        time_label = ev.timestamp.strftime("%H:%M:%S")
        timeline.append(TimeSeriesPoint(
            timestamp=time_label,
            people_count=ev.person_count,
            violations=ev.violation_count
        ))

    # 2. Zone violation distribution from safety alerts
    zone_counts = db.query(SafetyAlert.zone_name, func.count(SafetyAlert.id))\
        .group_by(SafetyAlert.zone_name).all()
    zone_distribution = {z_name: count for z_name, count in zone_counts if z_name}

    # 3. Hourly distribution
    hourly_distribution = {}
    for ev in events:
        hr = ev.timestamp.strftime("%H:00")
        hourly_distribution[hr] = hourly_distribution.get(hr, 0) + ev.person_count

    # 4. Tracked workers summary
    workers_raw = db.query(TrackedPerson)\
        .order_by(TrackedPerson.violation_count.desc(), TrackedPerson.duration_seconds.desc()).all()
    workers_summary = []
    for w in workers_raw:
        workers_summary.append({
            "track_id": w.track_id,
            "source_id": w.source_id,
            "duration_seconds": round(w.duration_seconds, 1),
            "max_confidence": round(w.max_confidence, 1),
            "violation_count": w.violation_count,
            "first_seen": w.first_seen.isoformat(),
            "last_seen": w.last_seen.isoformat()
        })

    return AnalyticsData(
        activity_timeline=timeline,
        zone_violation_distribution=zone_distribution,
        hourly_distribution=hourly_distribution,
        tracked_workers_summary=workers_summary
    )
