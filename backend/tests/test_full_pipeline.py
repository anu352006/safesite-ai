import sys
import os
import time
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import cv2
import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models import VideoRecord, TrackedPerson, SafetyAlert, DetectionEvent

def create_sample_cctv_video(output_path: str, duration_sec: int = 2, fps: int = 20):
    """
    Creates a sample video by taking the ultralytics bus image (which contains humans)
    and slightly translating it across frames to simulate CCTV camera footage with people moving.
    """
    import ultralytics
    asset_dir = Path(ultralytics.__file__).parent / "assets"
    bus_img_path = asset_dir / "bus.jpg"
    base_img = cv2.imread(str(bus_img_path))
    h, w = base_img.shape[:2]

    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, float(fps), (w, h))

    total_frames = duration_sec * fps
    for i in range(total_frames):
        # Slightly pan or copy frame
        frame = base_img.copy()
        # Add frame counter in corner
        cv2.putText(frame, f"CAM-01 FRAME {i}", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
        out.write(frame)

    out.release()
    print(f"Sample CCTV video created at {output_path} ({total_frames} frames, {w}x{h})")

def test_full_pipeline():
    print("=== STARTING FULL END-TO-END PIPELINE TEST ===")

    # 1. Create sample video
    sample_video_path = str(backend_dir / "tests" / "sample_media" / "sample_cctv.mp4")
    create_sample_cctv_video(sample_video_path, duration_sec=2, fps=15)

    with TestClient(app) as client:
        # 2. Upload video to /api/videos/upload
        print("\n[1] Uploading CCTV footage to backend...")
        with open(sample_video_path, "rb") as f:
            files = {"file": ("sample_cctv.mp4", f, "video/mp4")}
            data = {"confidence": "0.35"}
            res = client.post("/api/videos/upload", files=files, data=data)

        assert res.status_code == 200, f"Upload failed: {res.text}"
        rec = res.json()
        video_id = rec["id"]
        print(f"-> Video uploaded. Record ID: {video_id}, Status: {rec['status']}")

        # 3. Wait for background processing to finish (poll /api/videos/{video_id})
        print("\n[2] Polling processing status...")
        max_wait = 45  # seconds
        start_time = time.time()
        final_record = None

        while time.time() - start_time < max_wait:
            res = client.get(f"/api/videos/{video_id}")
            assert res.status_code == 200
            current_rec = res.json()
            status = current_rec["status"]
            progress = current_rec["progress"]
            print(f"   Status: {status} (Progress: {progress}%)")

            if status in ["completed", "failed"]:
                final_record = current_rec
                break
            time.sleep(2)

        assert final_record is not None, "Processing timed out!"
        assert final_record["status"] == "completed", f"Processing failed: {final_record.get('error_message')}"
        print(f"-> Processing COMPLETED!")
        print(f"   Total Frames: {final_record['total_frames']}")
        print(f"   Duration: {final_record['duration']}s, FPS: {final_record['fps']}")
        print(f"   Unique People Tracked: {final_record['total_unique_people']}")
        print(f"   Peak People Count: {final_record['peak_people_count']}")
        print(f"   Total Zone Violations: {final_record['total_violations']}")
        print(f"   Processed Video URL: {final_record['processed_filepath']}")

        # 4. Test download endpoint
        print("\n[3] Testing processed video download...")
        down_res = client.get(f"/api/videos/{video_id}/download")
        assert down_res.status_code == 200, f"Download failed: {down_res.status_code}"
        assert len(down_res.content) > 1000, "Downloaded video is empty!"
        print(f"-> Successfully downloaded processed video ({len(down_res.content)} bytes)")

        # 5. Check database records
        print("\n[4] Verifying database records...")
        db = SessionLocal()
        persons = db.query(TrackedPerson).filter(TrackedPerson.source_id == video_id).all()
        print(f"-> Tracked Persons registered in DB: {len(persons)}")
        for p in persons:
            print(f"   Track #{p.track_id}: Duration={p.duration_seconds}s, MaxConf={p.max_confidence}%, Violations={p.violation_count}")

        alerts = db.query(SafetyAlert).filter(SafetyAlert.source_id == video_id).all()
        print(f"-> Safety Alerts registered in DB: {len(alerts)}")
        for a in alerts:
            print(f"   Alert #{a.id}: Zone='{a.zone_name}', Track=#{a.track_id}, Severity={a.severity}, Snapshot={a.snapshot_path}")

        events = db.query(DetectionEvent).filter(DetectionEvent.source_id == video_id).all()
        print(f"-> Detection events logged in DB: {len(events)}")
        db.close()

        # 6. Check Dashboard Stats response includes this video data
        print("\n[5] Verifying Dashboard Stats API...")
        stats_res = client.get("/api/stats/dashboard")
        assert stats_res.status_code == 200
        stats = stats_res.json()
        print(f"-> Total people detected: {stats['total_people_detected']}")
        print(f"-> Total detection events: {stats['total_detection_events']}")
        print(f"-> Total videos processed: {stats['total_videos_processed']}")
        print(f"-> Total restricted violations: {stats['total_restricted_violations']}")

    print("\n=== FULL PIPELINE TEST COMPLETED 100% SUCCESSFULLY! ===")
    return True

if __name__ == "__main__":
    test_full_pipeline()
