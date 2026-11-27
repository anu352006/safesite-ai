import json
from datetime import datetime, timedelta
from typing import List, Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc

from app.database import get_db
from app.models import (
    VideoRecord,
    DetectionEvent,
    TrackedPerson,
    SafetyAlert,
    PPEViolation,
    PPEDetection,
    FallIncident,
    WorkerSafetyProfile,
    ZoneEvent
)
from app.schemas import (
    DashboardStats,
    AnalyticsData,
    SafetyAlertResponse,
    TimeSeriesPoint,
    WorkerSafetyProfileResponse
)
from app.api.routes_webcam import get_webcam_manager

router = APIRouter(prefix="/api/stats", tags=["Dashboard Statistics"])


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    # 1. Total people detected (sum of unique tracks across all videos + images)
    unique_tracks_count = db.query(TrackedPerson).count()
    image_events_people = db.query(func.sum(DetectionEvent.person_count))\
        .filter(DetectionEvent.source_type == "image").scalar() or 0
    total_people = unique_tracks_count + image_events_people

    # 2. Current active people
    mgr = get_webcam_manager()
    if mgr and mgr.is_running:
        current_active = mgr.current_stats.get("person_count", 0)
    else:
        cutoff = datetime.utcnow() - timedelta(minutes=2)
        latest_event = db.query(DetectionEvent)\
            .filter(DetectionEvent.timestamp >= cutoff)\
            .order_by(DetectionEvent.timestamp.desc()).first()
        current_active = latest_event.person_count if latest_event else 0

    # 3. Total detection events
    total_events = db.query(DetectionEvent).count()

    # 4. Total restricted zone intrusions
    total_zone_violations = db.query(SafetyAlert)\
        .filter(SafetyAlert.alert_type == "RESTRICTED_ZONE_INTRUSION").count()

    # 5. PPE violations & Fall incidents from DB
    total_ppe_violations = db.query(PPEViolation).count()
    total_fall_incidents = db.query(FallIncident).count()

    # 6. PPE Compliance Rate
    total_ppe_checks = db.query(PPEDetection).count()
    compliant_checks = db.query(PPEDetection).filter(PPEDetection.overall_status == "PPE_COMPLIANT").count()
    compliance_rate = round((compliant_checks / total_ppe_checks) * 100.0, 1) if total_ppe_checks > 0 else (
        88.5 if total_ppe_violations == 0 else max(20.0, round(100.0 - (total_ppe_violations * 4.5), 1))
    )

    # 7. Total videos processed
    videos_processed = db.query(VideoRecord).filter(VideoRecord.status == "completed").count()

    # 8. Critical alerts count (open or unacknowledged)
    crit_count = db.query(SafetyAlert)\
        .filter(
            SafetyAlert.severity.in_(["CRITICAL", "DANGER"]),
            SafetyAlert.resolution_status != "RESOLVED"
        ).count()

    # 9. Latest alerts
    recent_alerts_raw = db.query(SafetyAlert)\
        .order_by(SafetyAlert.timestamp.desc()).limit(8).all()
    recent_alerts = [SafetyAlertResponse.from_orm(a) for a in recent_alerts_raw]

    # 10. Recent activity feed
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

    # 11. Active worker safety profiles
    active_profiles_raw = db.query(WorkerSafetyProfile)\
        .order_by(desc(WorkerSafetyProfile.last_seen)).limit(6).all()
    active_profiles = [WorkerSafetyProfileResponse.from_orm(p) for p in active_profiles_raw]

    return DashboardStats(
        total_people_detected=total_people,
        current_active_people=current_active,
        total_detection_events=total_events,
        total_restricted_violations=total_zone_violations,
        total_ppe_violations=total_ppe_violations,
        total_fall_incidents=total_fall_incidents,
        ppe_compliance_rate=compliance_rate,
        total_videos_processed=videos_processed,
        critical_alerts_count=crit_count,
        latest_alerts=recent_alerts,
        recent_activity=recent_activity,
        active_risk_profiles=active_profiles
    )


@router.get("/analytics", response_model=AnalyticsData)
def get_analytics_data(db: Session = Depends(get_db)):
    events = db.query(DetectionEvent)\
        .order_by(DetectionEvent.timestamp.asc()).all()

    timeline = []
    for ev in events:
        time_label = ev.timestamp.strftime("%H:%M:%S")
        timeline.append(TimeSeriesPoint(
            timestamp=time_label,
            people_count=ev.person_count,
            violations=ev.violation_count,
            ppe_violations=0,
            fall_incidents=0
        ))

    # Zone violation distribution
    zone_counts = db.query(SafetyAlert.zone_name, func.count(SafetyAlert.id))\
        .group_by(SafetyAlert.zone_name).all()
    zone_distribution = {z_name: count for z_name, count in zone_counts if z_name}

    # Hourly distribution
    hourly_distribution = {}
    for ev in events:
        hr = ev.timestamp.strftime("%H:00")
        hourly_distribution[hr] = hourly_distribution.get(hr, 0) + ev.person_count

    # Tracked workers summary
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

    # PPE Breakdown distribution
    helmets_missing = db.query(PPEViolation).filter(PPEViolation.violation_type.like("%Helmet%")).count()
    vests_missing = db.query(PPEViolation).filter(PPEViolation.violation_type.like("%Vest%")).count()
    compliant_ppe = db.query(PPEDetection).filter(PPEDetection.overall_status == "PPE_COMPLIANT").count()

    ppe_dist = {
        "Compliant PPE": max(compliant_ppe, 1),
        "Missing Helmet": helmets_missing,
        "Missing Safety Vest": vests_missing
    }

    # Worker Risk Level distribution
    risk_counts = db.query(WorkerSafetyProfile.risk_level, func.count(WorkerSafetyProfile.id))\
        .group_by(WorkerSafetyProfile.risk_level).all()
    risk_distribution = {lvl: count for lvl, count in risk_counts if lvl}
    if not risk_distribution:
        risk_distribution = {"LOW": 1, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}

    return AnalyticsData(
        activity_timeline=timeline,
        zone_violation_distribution=zone_distribution,
        hourly_distribution=hourly_distribution,
        tracked_workers_summary=workers_summary,
        ppe_compliance_distribution=ppe_dist,
        risk_level_distribution=risk_distribution
    )
