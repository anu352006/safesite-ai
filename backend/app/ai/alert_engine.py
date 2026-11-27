"""
SafeSite AI - Unified Safety Alert Engine
Ingests events from Human Tracking, PPE Detection, Fall Detection, and Danger Zones.
Applies intelligent deduplication, severity grading, resolution lifecycle management,
and worker safety profile computation.
"""

import json
import time
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session

from app.models import (
    SafetyAlert,
    PPEViolation,
    FallIncident,
    ZoneEvent,
    WorkerSafetyProfile,
    TrackedPerson
)

# Severity Constants
SEVERITY_CRITICAL = "CRITICAL"
SEVERITY_DANGER = "DANGER"
SEVERITY_HIGH = "HIGH"
SEVERITY_WARNING = "WARNING"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_LOW = "LOW"
SEVERITY_INFO = "INFO"

# Alert Type Constants
ALERT_TYPE_PPE_VIOLATION = "PPE_VIOLATION"
ALERT_TYPE_ZONE_INTRUSION = "RESTRICTED_ZONE_INTRUSION"
ALERT_TYPE_FALL_INCIDENT = "FALL_INCIDENT"
ALERT_TYPE_UNAUTHORIZED_PRESENCE = "UNAUTHORIZED_PRESENCE"
ALERT_TYPE_EQUIPMENT_PROXIMITY = "EQUIPMENT_PROXIMITY"

# Resolution Status
STATUS_OPEN = "OPEN"
STATUS_ACKNOWLEDGED = "ACKNOWLEDGED"
STATUS_RESOLVED = "RESOLVED"


class AlertEngine:
    """
    Central coordinator for safety alerts and risk profiles.
    """

    def __init__(self, cooldown_seconds: float = 12.0):
        self.cooldown = cooldown_seconds
        # In-memory cooldown tracker: (track_id, alert_type, target) -> timestamp
        self._alert_cooldowns: Dict[Tuple[Optional[int], str, str], float] = {}

    def is_debounced(self, track_id: Optional[int], alert_type: str, target: str) -> bool:
        """Checks whether this alert is currently in a debounce cooldown window."""
        key = (track_id, alert_type, target)
        now = time.time()
        last_time = self._alert_cooldowns.get(key, 0.0)
        if (now - last_time) < self.cooldown:
            return True
        self._alert_cooldowns[key] = now
        return False

    def ingest_ppe_violations(
        self,
        db: Session,
        ppe_summary: Dict[str, Any],
        source_id: Optional[str] = None,
        source_type: str = "video"
    ) -> List[SafetyAlert]:
        """
        Processes PPE summary and records new violations and unified safety alerts.
        """
        new_alerts = []
        now_dt = datetime.utcnow()

        for worker in ppe_summary.get("workers", []):
            track_id = worker.get("track_id")
            self._update_worker_profile(
                db=db,
                track_id=track_id,
                source_id=source_id,
                is_compliant=worker.get("is_compliant", True),
                has_fall=False,
                has_zone=False
            )

            if worker.get("is_violation", False):
                viols = worker.get("violation_details", [])
                viol_str = " & ".join(viols) if viols else "Missing PPE"
                
                # Severity: CRITICAL if missing both helmet & vest, else WARNING
                sev = SEVERITY_DANGER if len(viols) > 1 else SEVERITY_WARNING

                # Debounce check
                if not self.is_debounced(track_id, ALERT_TYPE_PPE_VIOLATION, viol_str):
                    # 1. Create PPEViolation record
                    ppe_viol = PPEViolation(
                        source_id=source_id,
                        source_type=source_type,
                        track_id=track_id,
                        violation_type=viol_str,
                        severity=sev,
                        timestamp=now_dt,
                        resolution_status=STATUS_OPEN
                    )
                    db.add(ppe_viol)

                    # 2. Create Unified SafetyAlert record
                    desc = f"Worker #{track_id or 'UNKNOWN'} PPE Violation: {viol_str} (Helmet: {worker.get('helmet_status')}, Vest: {worker.get('vest_status')})"
                    alert = SafetyAlert(
                        source_id=source_id,
                        source_type=source_type,
                        timestamp=now_dt,
                        alert_type=ALERT_TYPE_PPE_VIOLATION,
                        zone_name="Construction Work Area",
                        track_id=track_id,
                        confidence=worker.get("confidence", 85.0),
                        severity=sev,
                        is_acknowledged=False,
                        resolution_status=STATUS_OPEN,
                        description=desc,
                        metadata_json=json.dumps({
                            "helmet_status": worker.get("helmet_status"),
                            "vest_status": worker.get("vest_status"),
                            "violations": viols
                        })
                    )
                    db.add(alert)
                    new_alerts.append(alert)

        db.commit()
        return new_alerts

    def ingest_fall_incidents(
        self,
        db: Session,
        fall_summary: Dict[str, Any],
        source_id: Optional[str] = None,
        source_type: str = "video"
    ) -> List[SafetyAlert]:
        """
        Processes fall incidents and records critical alerts and evidence.
        """
        new_alerts = []
        now_dt = datetime.utcnow()

        for alert_item in fall_summary.get("fall_alerts", []):
            track_id = alert_item.get("track_id")
            posture = alert_item.get("posture", "POTENTIAL_FALL")
            torso_angle = alert_item.get("torso_angle", 0.0)
            evidence_file = alert_item.get("evidence_file")

            # Update worker safety profile with fall event
            if track_id is not None:
                self._update_worker_profile(
                    db=db,
                    track_id=track_id,
                    source_id=source_id,
                    is_compliant=False,
                    has_fall=True,
                    has_zone=False
                )

            # Record in FallIncident table
            fall_record = FallIncident(
                source_id=source_id,
                source_type=source_type,
                track_id=track_id,
                incident_category=posture,
                torso_angle=torso_angle,
                severity=SEVERITY_CRITICAL,
                snapshot_path=evidence_file,
                timestamp=now_dt,
                resolution_status=STATUS_OPEN,
                notes=alert_item.get("disclaimer")
            )
            db.add(fall_record)

            # Record in Unified SafetyAlert table
            desc = f"CRITICAL: Potential Worker Fall Incident detected for Worker #{track_id or 'UNKNOWN'} (Posture: {posture}, Torso Angle: {torso_angle} deg). Requires immediate human verification."
            alert = SafetyAlert(
                source_id=source_id,
                source_type=source_type,
                timestamp=now_dt,
                alert_type=ALERT_TYPE_FALL_INCIDENT,
                zone_name="Ground Level / Work Site",
                track_id=track_id,
                confidence=95.0,
                severity=SEVERITY_CRITICAL,
                snapshot_path=evidence_file,
                is_acknowledged=False,
                resolution_status=STATUS_OPEN,
                description=desc,
                metadata_json=json.dumps({
                    "posture": posture,
                    "torso_angle": torso_angle,
                    "evidence_file": evidence_file,
                    "disclaimer": "AI-generated potential safety incident requiring human verification"
                })
            )
            db.add(alert)
            new_alerts.append(alert)

        db.commit()
        return new_alerts

    def ingest_zone_events(
        self,
        db: Session,
        zone_events: List[Dict[str, Any]],
        source_id: Optional[str] = None,
        source_type: str = "video"
    ) -> List[SafetyAlert]:
        """
        Processes danger-zone events (ENTRY, INSIDE, EXIT) and creates alerts.
        """
        new_alerts = []
        now_dt = datetime.utcnow()

        for ev in zone_events:
            track_id = ev.get("track_id")
            zone_name = ev.get("zone_name", "Restricted Area")
            zone_type = ev.get("zone_type", "restricted")
            severity = ev.get("severity", SEVERITY_HIGH)
            ev_type = ev.get("event_type", "ENTRY")
            duration = ev.get("duration_seconds", 0.0)

            # Record in ZoneEvent table
            ze = ZoneEvent(
                zone_id=ev.get("zone_id"),
                zone_name=zone_name,
                zone_type=zone_type,
                severity=severity,
                track_id=track_id,
                event_type=ev_type,
                duration_seconds=duration,
                source_id=source_id,
                source_type=source_type,
                timestamp=now_dt
            )
            db.add(ze)

            if ev_type in ["ENTRY", "INSIDE"]:
                if track_id is not None:
                    self._update_worker_profile(
                        db=db,
                        track_id=track_id,
                        source_id=source_id,
                        is_compliant=False,
                        has_fall=False,
                        has_zone=True
                    )

            # Only trigger safety alert if is_new_alert is True (debounced)
            if ev.get("is_new_alert", False):
                action_str = "entered" if ev_type == "ENTRY" else f"is dwelling in ({duration:.0f}s)"
                desc = f"DANGER ZONE INTRUSION: Worker #{track_id or 'UNKNOWN'} {action_str} {zone_name} [{severity}]"

                alert = SafetyAlert(
                    source_id=source_id,
                    source_type=source_type,
                    timestamp=now_dt,
                    alert_type=ALERT_TYPE_ZONE_INTRUSION,
                    zone_name=zone_name,
                    track_id=track_id,
                    confidence=95.0,
                    severity=severity,
                    is_acknowledged=False,
                    resolution_status=STATUS_OPEN,
                    description=desc,
                    location_coords=json.dumps(ev.get("foot_point", [])),
                    metadata_json=json.dumps({
                        "zone_name": zone_name,
                        "zone_type": zone_type,
                        "event_type": ev_type,
                        "duration_seconds": duration
                    })
                )
                db.add(alert)
                new_alerts.append(alert)

        db.commit()
        return new_alerts

    def _update_worker_profile(
        self,
        db: Session,
        track_id: Optional[int],
        source_id: Optional[str],
        is_compliant: bool,
        has_fall: bool,
        has_zone: bool
    ):
        """Updates or creates a WorkerSafetyProfile record."""
        if track_id is None:
            return

        profile = db.query(WorkerSafetyProfile).filter(WorkerSafetyProfile.track_id == track_id).first()
        now_dt = datetime.utcnow()

        if not profile:
            profile = WorkerSafetyProfile(
                track_id=track_id,
                source_id=source_id,
                total_detections=1,
                compliant_frames=1 if is_compliant else 0,
                violation_frames=0 if is_compliant else 1,
                fall_incidents=1 if has_fall else 0,
                zone_intrusions=1 if has_zone else 0,
                compliance_score=100.0 if is_compliant else 50.0,
                risk_level=SEVERITY_LOW if is_compliant else SEVERITY_MEDIUM,
                first_seen=now_dt,
                last_seen=now_dt
            )
            db.add(profile)
        else:
            profile.total_detections += 1
            if is_compliant:
                profile.compliant_frames += 1
            else:
                profile.violation_frames += 1

            if has_fall:
                profile.fall_incidents += 1
            if has_zone:
                profile.zone_intrusions += 1

            profile.last_seen = now_dt

            # Recalculate compliance score
            if profile.total_detections > 0:
                profile.compliance_score = round(
                    (profile.compliant_frames / profile.total_detections) * 100.0, 1
                )

            # Determine dynamic risk level
            if profile.fall_incidents > 0 or profile.zone_intrusions >= 4 or profile.compliance_score < 40.0:
                profile.risk_level = SEVERITY_CRITICAL
            elif profile.zone_intrusions >= 1 or profile.compliance_score < 70.0:
                profile.risk_level = SEVERITY_DANGER
            elif profile.violation_frames >= 2 or profile.compliance_score < 90.0:
                profile.risk_level = SEVERITY_WARNING
            else:
                profile.risk_level = SEVERITY_LOW

    def acknowledge_alert(self, db: Session, alert_id: int) -> Optional[SafetyAlert]:
        """Marks an alert as acknowledged."""
        alert = db.query(SafetyAlert).filter(SafetyAlert.id == alert_id).first()
        if alert:
            alert.is_acknowledged = True
            alert.resolution_status = STATUS_ACKNOWLEDGED
            db.commit()
            db.refresh(alert)
        return alert

    def resolve_alert(
        self,
        db: Session,
        alert_id: int,
        resolved_by: str = "Safety Supervisor",
        resolution_notes: Optional[str] = None
    ) -> Optional[SafetyAlert]:
        """Resolves an alert with timestamp and handler name."""
        alert = db.query(SafetyAlert).filter(SafetyAlert.id == alert_id).first()
        if alert:
            alert.is_acknowledged = True
            alert.resolution_status = STATUS_RESOLVED
            alert.resolved_at = datetime.utcnow()
            alert.resolved_by = resolved_by
            if resolution_notes:
                meta = json.loads(alert.metadata_json) if alert.metadata_json else {}
                meta["resolution_notes"] = resolution_notes
                alert.metadata_json = json.dumps(meta)
            db.commit()
            db.refresh(alert)
        return alert
