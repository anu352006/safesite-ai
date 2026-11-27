import sys
import os
import io
import time
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import cv2
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models import VideoRecord, DetectionEvent, SafetyAlert

def audit_webcam_and_edge_cases():
    print("=" * 60)
    print(" AUDIT: WEBCAM MONITORING, EDGE CASES & ERROR RESILIENCE")
    print("=" * 60)

    client = TestClient(app)
    results = {}

    media_dir = backend_dir / "tests" / "sample_media"
    bus_path = media_dir / "real_bus.jpg"

    # -------------------------------------------------------------
    # 1. Test Browser Webcam Real-time Frame Endpoint (Item 11)
    # -------------------------------------------------------------
    print("\n[TEST 1] Testing Browser Webcam Live Frame Processing (/api/detection/frame)...")
    # Simulate canvas sending a JPEG blob
    with open(bus_path, "rb") as f:
        frame_bytes = f.read()

    r_frame = client.post(
        "/api/detection/frame",
        files={"file": ("webcam_frame.jpg", frame_bytes, "image/jpeg")},
        data={"confidence": "0.35"}
    )
    assert r_frame.status_code == 200, f"Frame detection failed: {r_frame.text}"
    frame_res = r_frame.json()
    print("-> Frame Detection Response Keys:", list(frame_res.keys()))
    print(f"-> Humans detected in frame: {frame_res['person_count']}")
    print(f"-> Violations: {frame_res['violations']}")
    print(f"-> Zone Alerts returned: {len(frame_res.get('zone_alerts', []))}")
    assert frame_res["person_count"] == 4
    assert "annotated_frame_base64" in frame_res
    assert frame_res["annotated_frame_base64"].startswith("data:image/jpeg;base64,")
    assert "zone_alerts" in frame_res, "zone_alerts key missing from frame response!"
    results["Item 11: Browser Webcam Frame Detection"] = "PASS"

    # -------------------------------------------------------------
    # 2. Test Missing Hardware Camera Handling (Item 15)
    # -------------------------------------------------------------
    print("\n[TEST 2] Testing Graceful Handling of Missing / Disconnected Camera (Item 15)...")
    # Camera index 999 is guaranteed not to exist on standard machines
    r_cam = client.post("/api/webcam/start?camera_index=999")
    print(f"-> Missing camera response code: {r_cam.status_code}")
    print(f"-> Missing camera message: {r_cam.json()}")
    assert r_cam.status_code == 400, f"Expected 400 Bad Request for missing camera, got {r_cam.status_code}"
    assert "unavailable or not connected" in r_cam.json()["detail"].lower()
    print("-> [AUDIT CONFIRMED] Missing hardware camera handled gracefully with informative 400 message.")
    results["Item 15A: Missing Camera Graceful Handling"] = "PASS"

    # -------------------------------------------------------------
    # 3. Test Invalid & Corrupt Video Files (Item 15)
    # -------------------------------------------------------------
    print("\n[TEST 3] Testing Graceful Handling of Invalid & Corrupt Videos (Item 15)...")
    # A) Uploading a text file with .mp4 extension (corrupted video)
    fake_video_content = b"THIS IS NOT A VALID MP4 VIDEO FILE. CORRUPT DATA TEST."
    r_corrupt = client.post(
        "/api/videos/upload",
        files={"file": ("corrupted_footage.mp4", fake_video_content, "video/mp4")},
        data={"confidence": "0.35"}
    )
    assert r_corrupt.status_code == 200
    corrupt_id = r_corrupt.json()["id"]

    # Poll status: background processor must safely mark it as 'failed' with error_message rather than crashing
    time.sleep(3)
    r_check_corrupt = client.get(f"/api/videos/{corrupt_id}")
    corrupt_rec = r_check_corrupt.json()
    print(f"-> Corrupt video final status: {corrupt_rec['status']}")
    print(f"-> Corrupt video error message: {corrupt_rec.get('error_message')}")
    assert corrupt_rec["status"] == "failed"
    assert corrupt_rec.get("error_message") is not None
    print("-> [AUDIT CONFIRMED] Corrupted video caught and safely recorded as failed without crashing backend.")
    results["Item 15B: Corrupted Video Handling"] = "PASS"

    # B) Disallowed file extension (.exe or .txt)
    r_bad_ext = client.post(
        "/api/videos/upload",
        files={"file": ("malicious_payload.exe", b"binary", "application/octet-stream")},
        data={"confidence": "0.35"}
    )
    assert r_bad_ext.status_code == 400
    print(f"-> Invalid extension rejected with 400: {r_bad_ext.json()['detail']}")
    results["Item 15C: Invalid Extension Rejection"] = "PASS"

    # C) Corrupt image frame
    r_bad_img = client.post(
        "/api/detection/image",
        files={"file": ("empty.jpg", b"not an image", "image/jpeg")},
        data={"confidence": "0.35"}
    )
    assert r_bad_img.status_code == 400
    print(f"-> Invalid image rejected with 400: {r_bad_img.json()['detail']}")
    results["Item 15D: Corrupt Image Handling"] = "PASS"

    # -------------------------------------------------------------
    # 4. Check Frontend Pages & Static Distribution (Item 12, 13)
    # -------------------------------------------------------------
    print("\n[TEST 4] Testing Frontend SPA routes & static assets...")
    spa_routes = ["/", "/live", "/upload", "/analytics", "/alerts", "/zones", "/reports"]
    for route in spa_routes:
        r_spa = client.get(route)
        assert r_spa.status_code == 200, f"Route {route} failed: {r_spa.status_code}"
        assert "SafeSite AI" in r_spa.text, f"Route {route} did not return SafeSite AI SPA HTML!"
        print(f"   Route {route:<15} : 200 OK (HTML Loaded)")

    # Test unknown API route returns 404
    r_404 = client.get("/api/unknown_endpoint")
    assert r_404.status_code == 404, f"Expected 404 for unknown API, got {r_404.status_code}"
    print("   Unknown API route    : 404 Not Found (Correctly rejected)")

    results["Item 12 & 13: Dashboard Pages & SPA Routes"] = "PASS"

    print("\n" + "=" * 60)
    print(" WEBCAM & RESILIENCE AUDIT RESULTS")
    print("=" * 60)
    for k, v in results.items():
        print(f" {k:<45} : {v}")

    return True

if __name__ == "__main__":
    audit_webcam_and_edge_cases()
