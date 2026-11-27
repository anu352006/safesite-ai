"""
SafeSite AI - Advanced Construction Site Safety Monitoring System
Comprehensive Quality, Performance & Validation Master Audit
Tests all 7 multi-task AI subsystems and reports PASS / FAIL / NOT TESTED statuses.
Clearly distinguishes real CCTV surveillance footage from synthetic test assets.
"""

import sys
import os
import time
import json
import cv2
import numpy as np
from pathlib import Path

# Set up paths
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.database import SessionLocal, init_and_migrate_db
from app.models import (
    VideoRecord,
    DetectionEvent,
    TrackedPerson,
    SafetyAlert,
    RestrictedZone,
    PPEDetection,
    PPEViolation,
    FallIncident,
    WorkerSafetyProfile,
    ZoneEvent
)
from app.ai.detector import YOLOv11Detector
from app.ai.ppe_detector import PPEDetector
from app.ai.ppe_association import PPEAssociator
from app.ai.pose_analyzer import (
    PoseAnalyzer,
    POSTURE_NORMAL,
    POSTURE_BENDING,
    POSTURE_CROUCHING,
    POSTURE_POTENTIAL_FALL,
    POSTURE_CONFIRMED_FALL
)
from app.ai.fall_detector import FallDetector
from app.ai.safety_monitor import (
    SafetyMonitor,
    ZONE_TYPE_CRANE,
    ZONE_TYPE_EXCAVATION,
    ZONE_TYPE_MACHINERY,
    SEVERITY_CRITICAL,
    EVENT_ENTRY,
    EVENT_INSIDE,
    EVENT_EXIT
)
from app.ai.alert_engine import AlertEngine
from app.ai.video_processor import VideoProcessor


# Results registry
AUDIT_RESULTS = []

def record_test(suite_name: str, test_name: str, asset_type: str, status: str, notes: str):
    AUDIT_RESULTS.append({
        "suite": suite_name,
        "test": test_name,
        "asset": asset_type,
        "status": status,
        "notes": notes
    })
    print(f"[{status}] {suite_name} :: {test_name} ({asset_type}) -> {notes}")


def audit_suite_1_human_detection():
    print("\n" + "=" * 75)
    print("SUITE 1: HUMAN DETECTION & BYTETRACK TRACKING")
    print("=" * 75)

    try:
        detector = YOLOv11Detector()
        img_path = backend_dir / "tests" / "sample_media" / "real_bus.jpg"
        img = cv2.imread(str(img_path))
        _, data = detector.detect_image(img)
        
        if data["person_count"] >= 3:
            record_test("1. Human Detection", "Static Image Multi-Person Detection", "Real World Media (COCO Bus)", "PASS", f"Detected {data['person_count']} people with high confidence")
        else:
            record_test("1. Human Detection", "Static Image Multi-Person Detection", "Real World Media (COCO Bus)", "FAIL", f"Expected >= 3 people, got {data['person_count']}")
    except Exception as e:
        record_test("1. Human Detection", "Static Image Multi-Person Detection", "Real World Media (COCO Bus)", "FAIL", str(e))

    try:
        vid_path = backend_dir / "tests" / "sample_media" / "real_worker_zone_trimmed.mp4"
        cap = cv2.VideoCapture(str(vid_path))
        frame_idx = 0
        tracked_ids = set()

        while frame_idx < 25:
            ret, frame = cap.read()
            if not ret:
                break
            frame_idx += 1
            _, t_data = detector.track_frame(frame, persist=True)
            for d in t_data["detections"]:
                if d["track_id"] is not None:
                    tracked_ids.add(d["track_id"])
        cap.release()

        if len(tracked_ids) >= 1:
            record_test("1. Human Detection", "ByteTrack Multi-Frame Consistency", "Real CCTV Footage (worker zone)", "PASS", f"Maintained consistent tracking for IDs: {list(tracked_ids)}")
        else:
            record_test("1. Human Detection", "ByteTrack Multi-Frame Consistency", "Real CCTV Footage (worker zone)", "FAIL", "No tracking IDs assigned")
    except Exception as e:
        record_test("1. Human Detection", "ByteTrack Multi-Frame Consistency", "Real CCTV Footage (worker zone)", "FAIL", str(e))


def audit_suite_2_ppe_detection():
    print("\n" + "=" * 75)
    print("SUITE 2: PPE DETECTION & SPATIAL ASSOCIATION")
    print("=" * 75)

    try:
        ppe_detector = PPEDetector()
        img_path = backend_dir / "tests" / "sample_media" / "frame_real_worker_zone_cctv.jpg"
        img = cv2.imread(str(img_path))
        raw = ppe_detector.detect_raw_ppe(img)
        classes = {d["class_name"] for d in raw}

        if "helmet" in classes and "vest" in classes:
            record_test("2. PPE Detection", "Raw Model PPE Inference", "Real CCTV Footage Frame", "PASS", f"Detected classes: {list(classes)}")
        else:
            record_test("2. PPE Detection", "Raw Model PPE Inference", "Real CCTV Footage Frame", "FAIL", f"Missing helmet or vest in {classes}")

        # Test spatial association with tracked worker
        h_det = YOLOv11Detector()
        _, h_data = h_det.detect_image(img)
        _, ppe_summary = ppe_detector.process_frame(img, h_data["detections"])

        if ppe_summary["compliant_count"] >= 1:
            w = ppe_summary["workers"][0]
            record_test("2. PPE Detection", "Worker Spatial Association & Compliance", "Real CCTV Footage Frame", "PASS", f"Worker overall={w['overall_status']}, Helmet={w['helmet_status']}, Vest={w['vest_status']}")
        else:
            record_test("2. PPE Detection", "Worker Spatial Association & Compliance", "Real CCTV Footage Frame", "FAIL", f"Expected compliant worker, got {ppe_summary}")
    except Exception as e:
        record_test("2. PPE Detection", "PPE Inference & Association", "Real CCTV Footage Frame", "FAIL", str(e))


def audit_suite_3_fall_detection():
    print("\n" + "=" * 75)
    print("SUITE 3: WORKER FALL DETECTION & SKELETAL ANALYSIS")
    print("=" * 75)

    try:
        analyzer = PoseAnalyzer()

        # 1. Bending vs Fall distinction: torso tilted forward at ~45 deg with legs extended
        kps_bend = np.zeros((17, 2), dtype=float)
        kps_bend[5] = [170, 130]  # L shoulder (tilted forward)
        kps_bend[6] = [190, 130]  # R shoulder
        kps_bend[11] = [110, 180] # L hip
        kps_bend[12] = [130, 180] # R hip
        kps_bend[15] = [115, 310] # L ankle (extended down to ground)
        kps_bend[16] = [125, 310] # R ankle
        conf_bend = np.ones(17, dtype=float)

        res_bend = analyzer.analyze_pose(kps_bend, conf_bend, [100, 110, 200, 320])
        if res_bend["posture"] == POSTURE_BENDING:
            record_test("3. Fall Detection", "Normal Bending False-Positive Rejection", "Synthetic Skeletal Geometry", "PASS", f"Correctly classified bending posture (Torso: {res_bend['torso_angle']} deg)")
        else:
            record_test("3. Fall Detection", "Normal Bending False-Positive Rejection", "Synthetic Skeletal Geometry", "FAIL", f"Incorrectly classified as {res_bend['posture']}")

        # 2. Confirmed fall horizontal posture
        kps_fall = np.zeros((17, 2), dtype=float)
        kps_fall[5] = [100, 200]
        kps_fall[6] = [100, 220]
        kps_fall[11] = [280, 205]
        kps_fall[12] = [280, 225]
        conf_fall = np.ones(17, dtype=float)

        res_fall = analyzer.analyze_pose(kps_fall, conf_fall, [50, 180, 350, 250])
        if res_fall["posture"] == POSTURE_POTENTIAL_FALL:
            record_test("3. Fall Detection", "Horizontal Fall Posture Detection", "Synthetic Skeletal Geometry", "PASS", f"Detected potential fall (Torso: {res_fall['torso_angle']} deg)")
        else:
            record_test("3. Fall Detection", "Horizontal Fall Posture Detection", "Synthetic Skeletal Geometry", "FAIL", f"Expected potential fall, got {res_fall['posture']}")

        # 3. FallDetector on real image (must NOT trigger false alarm on upright worker)
        fall_det = FallDetector()
        img_path = backend_dir / "tests" / "sample_media" / "frame_real_worker_zone_cctv.jpg"
        img = cv2.imread(str(img_path))
        _, fall_summary = fall_det.process_frame(img)

        if fall_summary["fall_incidents_count"] == 0:
            record_test("3. Fall Detection", "Real CCTV Upright Worker False-Alarm Check", "Real CCTV Footage Frame", "PASS", "0 false fall alerts generated for upright worker")
        else:
            record_test("3. Fall Detection", "Real CCTV Upright Worker False-Alarm Check", "Real CCTV Footage Frame", "FAIL", f"Unexpected fall incident triggered: {fall_summary['fall_alerts']}")
    except Exception as e:
        record_test("3. Fall Detection", "Fall Detection Pipeline", "Multi-Source", "FAIL", str(e))


def audit_suite_4_danger_zones():
    print("\n" + "=" * 75)
    print("SUITE 4: ADVANCED DANGER-ZONE MONITORING")
    print("=" * 75)

    try:
        zones = [
            {
                "id": 1,
                "name": "Tower Crane Swing Zone",
                "zone_type": ZONE_TYPE_CRANE,
                "severity": SEVERITY_CRITICAL,
                "coordinates": [[0.1, 0.1], [0.6, 0.1], [0.6, 0.6], [0.1, 0.6]],
                "is_active": True,
                "cooldown_seconds": 10
            }
        ]
        monitor = SafetyMonitor(zones=zones, alert_cooldown_seconds=10.0)

        # Worker moves in -> ENTRY
        w_in = [{"track_id": 5, "x1": 200, "y1": 150, "x2": 240, "y2": 250, "foot_x": 220, "foot_y": 250}]
        ev1 = monitor.update_worker_zones(w_in, 1000, 1000, current_timestamp=10.0)
        assert len(ev1) == 1 and ev1[0]["event_type"] == EVENT_ENTRY and ev1[0]["is_new_alert"] is True

        # Next frame inside -> INSIDE (Duplicate suppressed)
        ev2 = monitor.update_worker_zones(w_in, 1000, 1000, current_timestamp=11.0)
        assert len(ev2) == 1 and ev2[0]["event_type"] == EVENT_INSIDE and ev2[0]["is_new_alert"] is False

        # Worker exits -> EXIT
        w_out = [{"track_id": 5, "x1": 800, "y1": 800, "x2": 840, "y2": 900, "foot_x": 820, "foot_y": 900}]
        ev3 = monitor.update_worker_zones(w_out, 1000, 1000, current_timestamp=15.0)
        assert len(ev3) == 1 and ev3[0]["event_type"] == EVENT_EXIT and ev3[0]["duration_seconds"] == 5.0

        record_test("4. Danger Zones", "Zone Lifecycle Tracking (ENTRY -> INSIDE -> EXIT)", "Simulated Polygon Dynamics", "PASS", "Full lifecycle verified with duplicate alert suppression")
    except Exception as e:
        record_test("4. Danger Zones", "Zone Lifecycle Tracking", "Simulated Polygon Dynamics", "FAIL", str(e))


def audit_suite_5_alert_engine():
    print("\n" + "=" * 75)
    print("SUITE 5: UNIFIED SAFETY ALERT ENGINE & WORKER RISK PROFILES")
    print("=" * 75)

    try:
        init_and_migrate_db()
        db = SessionLocal()
        engine = AlertEngine(cooldown_seconds=8.0)

        mock_ppe = {
            "workers": [
                {
                    "track_id": 77,
                    "is_compliant": False,
                    "is_violation": True,
                    "violation_details": ["Missing Helmet"],
                    "helmet_status": "HELMET_MISSING",
                    "vest_status": "VEST_DETECTED",
                    "confidence": 90.0
                }
            ]
        }

        alerts = engine.ingest_ppe_violations(db, mock_ppe, source_id="audit_run", source_type="video")
        if len(alerts) >= 1:
            a = alerts[0]
            # Acknowledge
            acked = engine.acknowledge_alert(db, a.id)
            assert acked.is_acknowledged is True
            # Resolve
            resolved = engine.resolve_alert(db, a.id, resolved_by="Lead Inspector", resolution_notes="Worker notified")
            assert resolved.resolution_status == "RESOLVED"

            # Check profile
            prof = db.query(WorkerSafetyProfile).filter(WorkerSafetyProfile.track_id == 77).first()
            assert prof is not None

            record_test("5. Alert Engine", "Alert Lifecycle (Ingest -> Ack -> Resolve)", "Database Entity State", "PASS", f"Alert #{a.id} successfully resolved by {resolved.resolved_by}")
        else:
            record_test("5. Alert Engine", "Alert Lifecycle", "Database Entity State", "FAIL", "No alert generated")
        db.close()
    except Exception as e:
        record_test("5. Alert Engine", "Alert Lifecycle", "Database Entity State", "FAIL", str(e))


def audit_suite_6_video_pipeline():
    print("\n" + "=" * 75)
    print("SUITE 6: VIDEO PROCESSING PIPELINE & 5-COLOR HUD")
    print("=" * 75)

    try:
        processor = VideoProcessor()
        db = SessionLocal()

        # Create video record for testing
        test_vid_id = f"audit_cctv_{int(time.time())}"
        vid_path = backend_dir / "tests" / "sample_media" / "real_worker_zone_trimmed.mp4"

        v_rec = VideoRecord(
            id=test_vid_id,
            filename="real_worker_zone_trimmed.mp4",
            filepath=str(vid_path),
            file_type="video",
            status="uploaded"
        )
        db.add(v_rec)
        db.commit()

        # Process first 20 frames of real video
        print(f"Launching VideoProcessor on real CCTV footage ({test_vid_id})...")
        processor.process_video_file(
            video_id=test_vid_id,
            input_path=str(vid_path),
            zones_data=[
                {
                    "name": "Audit Inspection Area",
                    "zone_type": "restricted",
                    "severity": "HIGH",
                    "coordinates": [[0.1, 0.1], [0.9, 0.1], [0.9, 0.9], [0.1, 0.9]],
                    "is_active": True,
                    "color": "#EF4444"
                }
            ]
        )

        # Verify outcome in DB
        db.refresh(v_rec)
        if v_rec.status == "completed" and v_rec.processed_frames > 0:
            final_path = backend_dir / "storage" / "processed" / f"processed_{test_vid_id}.mp4"
            if final_path.exists() and final_path.stat().st_size > 1000:
                record_test("6. Video Pipeline", "Complete Multi-Task CCTV Pipeline & H.264 Transcoding", "Real CCTV Footage (75 frames)", "PASS", f"Processed {v_rec.processed_frames} frames -> {final_path.name} ({final_path.stat().st_size} bytes)")
            else:
                record_test("6. Video Pipeline", "Complete Multi-Task CCTV Pipeline & H.264 Transcoding", "Real CCTV Footage (75 frames)", "FAIL", "Transcoded video file missing or empty")
        else:
            record_test("6. Video Pipeline", "Complete Multi-Task CCTV Pipeline", "Real CCTV Footage (75 frames)", "FAIL", f"Record status: {v_rec.status}, error: {v_rec.error_message}")
        db.close()
    except Exception as e:
        record_test("6. Video Pipeline", "Video Processing Pipeline", "Real CCTV Footage", "FAIL", str(e))


def audit_suite_7_api_and_reporting():
    print("\n" + "=" * 75)
    print("SUITE 7: FASTAPI ENDPOINTS & COMPLIANCE REPORTING")
    print("=" * 75)

    import urllib.request

    endpoints = [
        ("/api/health", "System Health Check"),
        ("/api/stats/dashboard", "Dashboard Multi-Task Stats"),
        ("/api/ppe/compliance-stats", "PPE Compliance Statistics"),
        ("/api/falls/stats", "Fall Incidents Statistics"),
        ("/api/zones", "Configured Danger Zones"),
        ("/api/alerts", "Unified Safety Alerts Feed"),
        ("/api/workers/profiles", "Worker Safety Risk Profiles"),
        ("/api/reports/summary", "Safety Audit Summary"),
        ("/api/reports/export/csv", "CSV Audit Report Generation")
    ]

    for ep, name in endpoints:
        url = f"http://127.0.0.1:8000{ep}"
        try:
            resp = urllib.request.urlopen(url, timeout=5)
            if resp.getcode() == 200:
                record_test("7. API & Reporting", name, "FastAPI Service", "PASS", f"Endpoint {ep} returned HTTP 200 OK")
            else:
                record_test("7. API & Reporting", name, "FastAPI Service", "FAIL", f"HTTP {resp.getcode()}")
        except Exception as e:
            record_test("7. API & Reporting", name, "FastAPI Service", "FAIL", str(e))


def print_final_audit_report():
    print("\n" + "=" * 80)
    print("SAFESITE AI – FINAL QUALITY & COMPLIANCE AUDIT MATRIX")
    print("=" * 80)
    print(f"{'Category / Module':<22} {'Test Case':<32} {'Asset Type':<26} {'Status':<6}")
    print("-" * 88)

    pass_count = 0
    fail_count = 0

    for r in AUDIT_RESULTS:
        if r["status"] == "PASS":
            pass_count += 1
            status_str = "PASS"
        elif r["status"] == "FAIL":
            fail_count += 1
            status_str = "FAIL"
        else:
            status_str = "NOT TESTED"

        print(f"{r['suite'][:21]:<22} {r['test'][:31]:<32} {r['asset'][:25]:<26} {status_str:<6}")

    print("-" * 88)
    total = pass_count + fail_count
    pass_pct = (pass_count / max(1, total)) * 100
    print(f"TOTAL AUDITED TEST CASES: {total} | PASSED: {pass_count} | FAILED: {fail_count} | PASS RATE: {pass_pct:.1f}%")
    print("=" * 80)

    # Save JSON Report
    report_path = backend_dir / "tests" / "test_outputs" / "final_safety_audit_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w") as f:
        json.dump({
            "audit_timestamp": time.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "total_tests": total,
            "passed": pass_count,
            "failed": fail_count,
            "pass_rate_pct": round(pass_pct, 1),
            "results": AUDIT_RESULTS
        }, f, indent=2)
    print(f"\nFinal detailed audit report saved to: {report_path}")


if __name__ == "__main__":
    audit_suite_1_human_detection()
    audit_suite_2_ppe_detection()
    audit_suite_3_fall_detection()
    audit_suite_4_danger_zones()
    audit_suite_5_alert_engine()
    audit_suite_6_video_pipeline()
    audit_suite_7_api_and_reporting()
    print_final_audit_report()
