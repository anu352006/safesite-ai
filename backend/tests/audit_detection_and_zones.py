import sys
import os
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import cv2
import numpy as np
from app.ai.detector import YOLOv11Detector
from app.ai.safety_monitor import SafetyMonitor
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models import DetectionEvent, SafetyAlert

def audit_detection_and_zones():
    print("=" * 60)
    print(" AUDIT: IMAGE DETECTION, COUNTING ACCURACY & ZONE INTRUSIONS")
    print("=" * 60)

    detector = YOLOv11Detector()
    results = {}

    media_dir = backend_dir / "tests" / "sample_media"
    zidane_path = media_dir / "real_zidane.jpg"
    bus_path = media_dir / "real_bus.jpg"
    worker_path = media_dir / "frame_real_worker_zone_cctv.jpg"

    # 1. Test image human detection & counting accuracy on real_zidane.jpg
    print("\n[TEST 1] Ground truth verification on real_zidane.jpg (Expected: 2 people)...")
    img_zidane = cv2.imread(str(zidane_path))
    assert img_zidane is not None, f"Failed to load {zidane_path}"
    annotated_z, data_z = detector.detect_image(img_zidane)
    print(f"-> Detected count: {data_z['person_count']} people")
    for i, d in enumerate(data_z["detections"]):
        print(f"   Person {i+1}: BBox=({d['x1']}, {d['y1']}, {d['x2']}, {d['y2']}), Conf={d['confidence']}%")
        assert 0.0 <= d['confidence'] <= 100.0, f"Invalid confidence {d['confidence']}"
        assert d['x2'] > d['x1'] and d['y2'] > d['y1'], "Invalid bbox dimensions"

    assert data_z['person_count'] == 2, f"Expected 2 people in zidane.jpg, got {data_z['person_count']}"
    print("-> Counting accuracy for real_zidane.jpg: 100% (2/2)")
    results["Detection on real_zidane.jpg (2 people)"] = "PASS"

    # 2. Test counting accuracy on real_bus.jpg
    print("\n[TEST 2] Ground truth verification on real_bus.jpg (Expected: 4 people)...")
    img_bus = cv2.imread(str(bus_path))
    assert img_bus is not None, f"Failed to load {bus_path}"
    annotated_b, data_b = detector.detect_image(img_bus)
    print(f"-> Detected count: {data_b['person_count']} people")
    for i, d in enumerate(data_b["detections"]):
        print(f"   Person {i+1}: BBox=({d['x1']}, {d['y1']}, {d['x2']}, {d['y2']}), Conf={d['confidence']}%")

    assert data_b['person_count'] == 4, f"Expected 4 people in bus.jpg, got {data_b['person_count']}"
    print("-> Counting accuracy for real_bus.jpg: 100% (4/4)")
    results["Detection on real_bus.jpg (4 people)"] = "PASS"

    # 3. Test on real worker frame from CCTV
    print("\n[TEST 3] Detection on real industrial CCTV worker frame...")
    img_w = cv2.imread(str(worker_path))
    assert img_w is not None, f"Failed to load {worker_path}"
    annotated_w, data_w = detector.detect_image(img_w)
    print(f"-> Detected count in real industrial CCTV frame: {data_w['person_count']} worker(s)")
    assert data_w['person_count'] >= 1, "Failed to detect workers in real industrial frame"
    results["Detection on real industrial worker frame"] = "PASS"

    # 4. Test Restricted Zone Intrusion with DIFFERENT Polygon Coordinates (Item 8)
    print("\n[TEST 4] Testing Restricted-Zone Intrusion with Diverse Polygon Geometries (Item 8)...")
    # Config A: Left half polygon [[0.0, 0.0], [0.5, 0.0], [0.5, 1.0], [0.0, 1.0]]
    zone_left = [{
        "name": "Zone Left Half",
        "zone_type": "danger",
        "coordinates": [[0.0, 0.0], [0.5, 0.0], [0.5, 1.0], [0.0, 1.0]],
        "color": "#EF4444"
    }]
    monitor_left = SafetyMonitor(zones=zone_left)
    _, res_left = detector.detect_image(img_bus, safety_monitor=monitor_left)
    print(f"-> Config A (Left Polygon): Violations = {res_left['violations']}")

    # Config B: Right half polygon [[0.5, 0.0], [1.0, 0.0], [1.0, 1.0], [0.5, 1.0]]
    zone_right = [{
        "name": "Zone Right Half",
        "zone_type": "danger",
        "coordinates": [[0.5, 0.0], [1.0, 0.0], [1.0, 1.0], [0.5, 1.0]],
        "color": "#3B82F6"
    }]
    monitor_right = SafetyMonitor(zones=zone_right)
    _, res_right = detector.detect_image(img_bus, safety_monitor=monitor_right)
    print(f"-> Config B (Right Polygon): Violations = {res_right['violations']}")

    # In bus.jpg: 3 people are on the left, 1 person is on the right
    # Sum of violations must equal total people (4)
    assert res_left['violations'] + res_right['violations'] == 4, \
        f"Partition violation count mismatch: {res_left['violations']} + {res_right['violations']} != 4"
    assert res_left['violations'] == 3, f"Expected 3 in left zone, got {res_left['violations']}"
    assert res_right['violations'] == 1, f"Expected 1 in right zone, got {res_right['violations']}"
    print("-> [AUDIT CONFIRMED] Polygon coordinate partitioning accurately detected left (3) and right (1) intrusions.")

    # Config C: Small triangle in corner where no one stands
    zone_triangle = [{
        "name": "Top-Left Corner",
        "zone_type": "warning",
        "coordinates": [[0.0, 0.0], [0.1, 0.0], [0.0, 0.1]],
        "color": "#F59E0B"
    }]
    monitor_tri = SafetyMonitor(zones=zone_triangle)
    _, res_tri = detector.detect_image(img_bus, safety_monitor=monitor_tri)
    assert res_tri['violations'] == 0, f"Expected 0 violations for corner triangle, got {res_tri['violations']}"
    print("-> Config C (Corner Triangle): 0 violations as expected.")

    results["Diverse Polygon Coordinates Testing"] = "PASS"

    # 5. Verify SQLite persistence via API upload (Item 9)
    print("\n[TEST 5] Testing Image Detection API & SQLite Record Persistence (Item 9)...")
    db = SessionLocal()
    count_before_events = db.query(DetectionEvent).count()
    count_before_alerts = db.query(SafetyAlert).count()
    db.close()

    client = TestClient(app)
    with open(bus_path, "rb") as f:
        r_api = client.post("/api/detection/image", files={"file": ("real_bus.jpg", f, "image/jpeg")})
    assert r_api.status_code == 200, f"API detection failed: {r_api.text}"
    api_res = r_api.json()
    assert api_res["person_count"] == 4, f"API person_count was {api_res['person_count']}"
    assert api_res["annotated_image_url"].startswith("/snapshots/")

    db = SessionLocal()
    count_after_events = db.query(DetectionEvent).count()
    count_after_alerts = db.query(SafetyAlert).count()
    latest_event = db.query(DetectionEvent).order_by(DetectionEvent.id.desc()).first()
    latest_alert = db.query(SafetyAlert).order_by(SafetyAlert.id.desc()).first()
    db.close()

    assert count_after_events == count_before_events + 1, "DetectionEvent was not added to SQLite!"
    assert latest_event.source_type == "image", f"Unexpected source_type: {latest_event.source_type}"
    assert latest_event.person_count == 4, f"Unexpected person_count in DB: {latest_event.person_count}"
    print(f"-> DetectionEvent verified in SQLite: ID={latest_event.id}, People={latest_event.person_count}")

    if api_res["violations"] > 0:
        assert count_after_alerts > count_before_alerts, "SafetyAlert was not persisted to SQLite!"
        print(f"-> SafetyAlert verified in SQLite: ID={latest_alert.id}, Zone='{latest_alert.zone_name}', Severity={latest_alert.severity}")

    results["Item 9: SQLite Detection & Alert Persistence"] = "PASS"

    print("\n" + "=" * 60)
    print(" DETECTION & ZONE AUDIT RESULTS SUMMARY")
    print("=" * 60)
    for k, v in results.items():
        print(f" {k:<45} : {v}")

    return True

if __name__ == "__main__":
    audit_detection_and_zones()
