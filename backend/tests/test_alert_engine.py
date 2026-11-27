"""
Test Suite for SafeSite AI Unified Safety Alert Engine
Tests alert ingestion, deduplication, worker safety profiles,
acknowledgement, and resolution lifecycles.
"""

import sys
import os
from pathlib import Path
from datetime import datetime

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.database import SessionLocal, init_and_migrate_db
from app.models import (
    SafetyAlert,
    PPEViolation,
    FallIncident,
    ZoneEvent,
    WorkerSafetyProfile
)
from app.ai.alert_engine import (
    AlertEngine,
    SEVERITY_CRITICAL,
    SEVERITY_DANGER,
    SEVERITY_WARNING,
    STATUS_OPEN,
    STATUS_ACKNOWLEDGED,
    STATUS_RESOLVED
)


def test_alert_engine_pipeline():
    print("\n--- TEST: AlertEngine Ingestion & Lifecycle ---")
    init_and_migrate_db()
    db = SessionLocal()
    engine = AlertEngine(cooldown_seconds=10.0)

    try:
        # 1. Test Ingestion of PPE Violations
        ppe_mock_summary = {
            "workers": [
                {
                    "track_id": 99,
                    "is_compliant": False,
                    "is_violation": True,
                    "violation_details": ["Missing Helmet"],
                    "helmet_status": "HELMET_MISSING",
                    "vest_status": "VEST_DETECTED",
                    "confidence": 92.0
                }
            ]
        }

        alerts_1 = engine.ingest_ppe_violations(db, ppe_mock_summary, source_id="test_run", source_type="video")
        assert len(alerts_1) == 1, f"Expected 1 PPE alert, got {len(alerts_1)}"
        alert = alerts_1[0]
        assert alert.alert_type == "PPE_VIOLATION"
        assert alert.resolution_status == STATUS_OPEN
        print(f"Created PPE Alert: ID={alert.id}, Type={alert.alert_type}, Severity={alert.severity}")

        # 2. Test Debounce: Immediate second ingestion of same violation
        alerts_dup = engine.ingest_ppe_violations(db, ppe_mock_summary, source_id="test_run", source_type="video")
        assert len(alerts_dup) == 0, "Duplicate PPE violation within cooldown must be debounced"
        print("Deduplication Verified: Duplicate PPE alert was debounced.")

        # 3. Test Ingestion of Fall Incident
        fall_mock_summary = {
            "fall_alerts": [
                {
                    "track_id": 99,
                    "posture": "CONFIRMED_FALL_CANDIDATE",
                    "torso_angle": 12.5,
                    "evidence_file": "snapshots/test_fall.jpg",
                    "disclaimer": "AI-generated potential safety incident requiring human verification"
                }
            ]
        }
        fall_alerts = engine.ingest_fall_incidents(db, fall_mock_summary, source_id="test_run", source_type="video")
        assert len(fall_alerts) == 1
        f_alert = fall_alerts[0]
        assert f_alert.severity == SEVERITY_CRITICAL
        print(f"Created Fall Alert: ID={f_alert.id}, Severity={f_alert.severity}")

        # 4. Check Worker Safety Profile
        profile = db.query(WorkerSafetyProfile).filter(WorkerSafetyProfile.track_id == 99).first()
        assert profile is not None
        print(f"Worker #99 Profile: Compliance Score={profile.compliance_score}%, Violations={profile.violation_frames}, Falls={profile.fall_incidents}, Risk Level={profile.risk_level}")
        assert profile.fall_incidents >= 1
        assert profile.risk_level == SEVERITY_CRITICAL

        # 5. Test Alert Acknowledgement
        acked = engine.acknowledge_alert(db, alert.id)
        assert acked is not None
        assert acked.is_acknowledged is True
        assert acked.resolution_status == STATUS_ACKNOWLEDGED
        print(f"Alert ID {alert.id} Acknowledged: Status={acked.resolution_status}")

        # 6. Test Alert Resolution
        resolved = engine.resolve_alert(db, alert.id, resolved_by="Officer Jane Doe", resolution_notes="Worker instructed to wear helmet")
        assert resolved is not None
        assert resolved.resolution_status == STATUS_RESOLVED
        assert resolved.resolved_by == "Officer Jane Doe"
        assert resolved.resolved_at is not None
        print(f"Alert ID {alert.id} Resolved: Status={resolved.resolution_status}, By={resolved.resolved_by}")

        print("\n[PASS] AlertEngine Unit & Integration Tests Succeeded!")
    finally:
        db.close()


if __name__ == "__main__":
    test_alert_engine_pipeline()
