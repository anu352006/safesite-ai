import csv
import io
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import VideoRecord, DetectionEvent, TrackedPerson, SafetyAlert, RestrictedZone

router = APIRouter(prefix="/api/reports", tags=["Reports & Export"])

@router.get("/summary")
def get_report_summary(db: Session = Depends(get_db)):
    total_videos = db.query(VideoRecord).count()
    completed_videos = db.query(VideoRecord).filter(VideoRecord.status == "completed").count()
    total_workers_tracked = db.query(TrackedPerson).count()
    total_events = db.query(DetectionEvent).count()
    total_alerts = db.query(SafetyAlert).count()
    unack_alerts = db.query(SafetyAlert).filter(SafetyAlert.is_acknowledged == False).count()

    zones_count = db.query(RestrictedZone).count()

    # Most violated zones
    top_zones = db.query(SafetyAlert.zone_name, func.count(SafetyAlert.id))\
        .group_by(SafetyAlert.zone_name)\
        .order_by(func.count(SafetyAlert.id).desc()).limit(5).all()

    top_zones_list = [{"zone": z, "violations": c} for z, c in top_zones if z]

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "total_videos_uploaded": total_videos,
        "completed_videos": completed_videos,
        "total_workers_tracked": total_workers_tracked,
        "total_detection_events": total_events,
        "total_safety_alerts": total_alerts,
        "unacknowledged_alerts": unack_alerts,
        "active_restricted_zones": zones_count,
        "most_violated_zones": top_zones_list
    }

@router.get("/export/csv")
def export_csv_report(db: Session = Depends(get_db)):
    output = io.StringIO()
    writer = csv.writer(output)

    # 1. Header & Summary
    writer.writerow(["=== CONSTRUCTION SITE SAFETY MONITORING REPORT ==="])
    writer.writerow(["Generated Timestamp", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")])
    writer.writerow([])

    # 2. Safety Alerts Section
    writer.writerow(["--- SAFETY ALERTS & ZONE INTRUSIONS ---"])
    writer.writerow(["Alert ID", "Timestamp", "Source Type", "Source ID", "Zone Name", "Track ID", "Confidence (%)", "Severity", "Acknowledged", "Description"])
    
    alerts = db.query(SafetyAlert).order_by(SafetyAlert.timestamp.desc()).all()
    for a in alerts:
        writer.writerow([
            a.id,
            a.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            a.source_type,
            a.source_id,
            a.zone_name,
            a.track_id or "N/A",
            a.confidence,
            a.severity,
            "YES" if a.is_acknowledged else "NO",
            a.description or ""
        ])

    writer.writerow([])
    # 3. Tracked Personnel Section
    writer.writerow(["--- TRACKED PERSONNEL SUMMARY ---"])
    writer.writerow(["Worker ID", "Source Video/Session", "First Seen", "Last Seen", "Duration (s)", "Max Confidence (%)", "Violation Count"])
    
    persons = db.query(TrackedPerson).order_by(TrackedPerson.track_id.asc()).all()
    for p in persons:
        writer.writerow([
            f"Person #{p.track_id}",
            p.source_id,
            p.first_seen.strftime("%Y-%m-%d %H:%M:%S"),
            p.last_seen.strftime("%Y-%m-%d %H:%M:%S"),
            p.duration_seconds,
            p.max_confidence,
            p.violation_count
        ])

    writer.writerow([])
    # 4. Processed CCTV Videos
    writer.writerow(["--- PROCESSED CCTV FOOTAGE ---"])
    writer.writerow(["Video ID", "Filename", "Status", "Total Frames", "Duration (s)", "FPS", "Unique People", "Peak Count", "Total Violations", "Uploaded At"])
    videos = db.query(VideoRecord).order_by(VideoRecord.created_at.desc()).all()
    for v in videos:
        writer.writerow([
            v.id,
            v.filename,
            v.status,
            v.total_frames,
            v.duration,
            v.fps,
            v.total_unique_people,
            v.peak_people_count,
            v.total_violations,
            v.created_at.strftime("%Y-%m-%d %H:%M:%S")
        ])

    csv_data = output.getvalue()
    filename = f"safety_monitoring_report_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
