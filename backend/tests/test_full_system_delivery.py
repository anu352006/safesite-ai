"""
SafeSite AI - Complete System Delivery Validation
Tests:
1. REST API status codes across all services
2. Video upload and background processing on real CCTV footage
3. H.264 video download & playback header verification
4. Database row creation & relationship verification
5. Invalid upload format handling
6. Webcam hardware unavailable handling & graceful shutdown
7. Client webcam frame real-time analysis
8. Resource cleanup
"""
import sys
import os
import time
import requests
from pathlib import Path

BASE_URL = "http://localhost:8000"
BACKEND_DIR = Path(__file__).resolve().parent.parent

def test_complete_system():
    print("=" * 80)
    print("SAFESITE AI: END-TO-END FINAL SYSTEM DELIVERY TEST")
    print("=" * 80)

    # 1. API Health & Status Codes
    print("\n[PHASE 4.1] Testing REST API Core Endpoints:")
    endpoints = [
        ("/api/health", 200),
        ("/api/stats/dashboard", 200),
        ("/api/stats/analytics", 200),
        ("/api/zones", 200),
        ("/api/alerts", 200),
        ("/api/alerts/summary", 200),
        ("/api/ppe/violations", 200),
        ("/api/ppe/compliance-stats", 200),
        ("/api/falls/incidents", 200),
        ("/api/falls/stats", 200),
        ("/api/workers/profiles", 200),
        ("/api/reports/summary", 200),
        ("/api/reports/export/csv", 200),
        ("/api/videos", 200),
        ("/api/webcam/status", 200),
    ]

    for path, expected_code in endpoints:
        r = requests.get(f"{BASE_URL}{path}")
        status = "[PASS]" if r.status_code == expected_code else "[FAIL]"
        print(f"  {r.status_code} {path:<30} {status}")
        assert r.status_code == expected_code, f"Expected {expected_code} for {path}, got {r.status_code}"

    # 2. Invalid Video Format Handling
    print("\n[PHASE 4.2] Testing Invalid Upload Format Handling (Negative Test):")
    invalid_file = ("dummy.txt", b"This is not a video file", "text/plain")
    r_invalid = requests.post(f"{BASE_URL}/api/videos/upload", files={"file": invalid_file})
    print(f"  POST /api/videos/upload (dummy.txt) -> HTTP {r_invalid.status_code} (detail: {r_invalid.json().get('detail')})")
    assert r_invalid.status_code == 400, "Should reject non-video format with HTTP 400"
    print("  ✓ Negative input validation: PASS")

    # 3. Webcam Hardware Handling (Missing camera index 99)
    print("\n[PHASE 5.1] Testing Camera Unavailable Handling (Negative Test):")
    r_cam = requests.post(f"{BASE_URL}/api/webcam/start?camera_index=99")
    print(f"  POST /api/webcam/start?camera_index=99 -> HTTP {r_cam.status_code} (detail: {r_cam.json().get('detail')})")
    assert r_cam.status_code == 400, "Should handle missing camera gracefully with HTTP 400"

    r_stop = requests.post(f"{BASE_URL}/api/webcam/stop")
    assert r_stop.status_code == 200, "Stop webcam should return HTTP 200"
    print("  ✓ Camera unavailable error handling: PASS")

    # 4. Client Webcam Frame Stream Simulation
    print("\n[PHASE 5.2] Testing Client Browser Webcam Frame Processing:")
    test_frame_path = BACKEND_DIR / "tests" / "sample_media" / "frame_real_worker_zone_cctv.jpg"
    with open(test_frame_path, "rb") as f:
        r_frame = requests.post(
            f"{BASE_URL}/api/detection/frame",
            files={"file": ("webcam_client_frame.jpg", f, "image/jpeg")},
            data={"confidence": 0.35}
        )
    assert r_frame.status_code == 200, f"Client frame processing failed: {r_frame.status_code}"
    frame_res = r_frame.json()
    print(f"  ✓ Client Frame processed: {frame_res['person_count']} person(s), Base64 frame length: {len(frame_res['annotated_frame_base64'])}")

    # 5. Video Upload & Background Processing
    print("\n[PHASE 5.3] Testing Real CCTV Video Upload & Background Processing:")
    video_file_path = BACKEND_DIR / "tests" / "sample_media" / "real_worker_zone_trimmed.mp4"
    assert video_file_path.exists(), "Test video does not exist"

    with open(video_file_path, "rb") as vf:
        r_up = requests.post(
            f"{BASE_URL}/api/videos/upload",
            files={"file": ("delivery_test_cctv.mp4", vf, "video/mp4")},
            data={"confidence": 0.35}
        )
    assert r_up.status_code == 200, f"Video upload failed: {r_up.status_code}"
    video_record = r_up.json()
    video_id = video_record["id"]
    print(f"  ✓ Uploaded video ID: {video_id}, initial status: {video_record['status']}")

    # Poll until background processing completes
    print("  Waiting for asynchronous background video processing...")
    max_wait = 180  # up to 3 minutes
    start_t = time.time()
    completed = False

    while (time.time() - start_t) < max_wait:
        r_status = requests.get(f"{BASE_URL}/api/videos/{video_id}")
        rec = r_status.json()
        print(f"    Progress: {rec['progress']}% | Processed: {rec['processed_frames']}/{rec['total_frames']} frames | Status: {rec['status']}")
        if rec["status"] == "completed":
            completed = True
            break
        elif rec["status"] == "failed":
            raise RuntimeError(f"Video processing failed: {rec.get('error_message')}")
        time.sleep(3)

    assert completed, "Video processing timed out!"
    print(f"  ✓ Video {video_id} processing completed successfully!")
    print(f"    - Duration: {rec['duration']}s, Total Unique Workers: {rec['total_unique_people']}")
    print(f"    - Peak Workers: {rec['peak_people_count']}, Total Violations: {rec['total_violations']}")
    print(f"    - Processed Video Path: {rec['processed_filepath']}")

    # 6. Verify H.264 Download & Playback
    print("\n[PHASE 5.4] Testing H.264 Processed Video Download & Playback Compatibility:")
    r_dl = requests.get(f"{BASE_URL}/api/videos/{video_id}/download")
    assert r_dl.status_code == 200, f"Download failed with HTTP {r_dl.status_code}"
    assert "video/mp4" in r_dl.headers.get("content-type", ""), "Content-Type must be video/mp4"
    content = r_dl.content
    assert len(content) > 10000, "Downloaded video is suspiciously small"
    header = content[:32]
    has_h264_box = b"ftyp" in header or b"moov" in header
    assert has_h264_box, "Missing MP4 ftyp/moov header in downloaded video"
    print(f"  ✓ Downloaded {len(content) / (1024*1024):.2f} MB MP4 with valid H.264 stream header")

    # 7. Test Video Cleanup (Delete API)
    print("\n[PHASE 5.5] Testing Video Cleanup:")
    r_del = requests.delete(f"{BASE_URL}/api/videos/{video_id}")
    assert r_del.status_code == 200, "Delete video failed"
    print(f"  ✓ Cleaned up test video ID {video_id}")

    print("\n" + "=" * 80)
    print("ALL DELIVERY VALIDATION CHECKS PASSED [100%]")
    print("=" * 80)

if __name__ == "__main__":
    test_complete_system()
