import os
import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import cv2
import numpy as np
from app.ai.detector import YOLOv11Detector
from app.ai.safety_monitor import SafetyMonitor

def test_yolo_detection():
    print("=== Testing YOLOv11 Independent Detection & Safety Zones ===")

    # Setup detector
    detector = YOLOv11Detector()

    # Define a sample test image: we can load ultralytics built-in bus.jpg or create a sample
    # Check if ultralytics sample image exists
    import ultralytics
    asset_dir = Path(ultralytics.__file__).parent / "assets"
    bus_img_path = asset_dir / "bus.jpg"
    
    if bus_img_path.exists():
        print(f"Loading sample image from {bus_img_path}...")
        img = cv2.imread(str(bus_img_path))
    else:
        print("Creating synthetic test image...")
        img = np.zeros((720, 1280, 3), dtype=np.uint8)
        # Draw some colored shapes
        cv2.rectangle(img, (200, 200), (400, 600), (100, 100, 100), -1)

    h, w = img.shape[:2]

    # Setup a sample safety monitor with a restricted zone polygon
    # A polygon occupying the right half or lower center
    sample_zones = [
        {
            "id": 1,
            "name": "Excavation Pit A",
            "zone_type": "danger",
            "color": "#EF4444",
            "coordinates": [
                [0.45, 0.40],
                [0.95, 0.40],
                [0.95, 0.95],
                [0.45, 0.95]
            ]
        }
    ]
    monitor = SafetyMonitor(zones=sample_zones)

    # Test single image detection
    print("\n[1] Testing single image human detection...")
    annotated_img, det_data = detector.detect_image(img, safety_monitor=monitor)
    print(f"-> Detected {det_data['person_count']} people.")
    print(f"-> Violations detected: {det_data['violations']}")
    for i, d in enumerate(det_data["detections"]):
        print(f"   Person {i+1}: Conf={d['confidence']}%, BBox=({d['x1']}, {d['y1']}, {d['x2']}, {d['y2']}), Violation={d['in_restricted_zone']}")

    # Save output to tests/sample_media/test_output.jpg
    out_dir = backend_dir / "tests" / "sample_media"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "test_image_annotated.jpg"
    cv2.imwrite(str(out_path), annotated_img)
    print(f"-> Saved annotated test image to {out_path}")

    # Test tracking on two consecutive frames
    print("\n[2] Testing ByteTrack tracking across frames...")
    frame1 = img.copy()
    frame2 = img.copy()
    
    _, track_data1 = detector.track_frame(frame1, safety_monitor=monitor, persist=True)
    print(f"-> Frame 1 Tracked {track_data1['person_count']} people.")
    for d in track_data1["detections"]:
        print(f"   Track ID: {d['track_id']}, Conf: {d['confidence']}%, Violation: {d['in_restricted_zone']}")

    _, track_data2 = detector.track_frame(frame2, safety_monitor=monitor, persist=True)
    print(f"-> Frame 2 Tracked {track_data2['person_count']} people.")
    for d in track_data2["detections"]:
        print(f"   Track ID: {d['track_id']}, Conf: {d['confidence']}%, Violation: {d['in_restricted_zone']}")

    print("\n=== YOLOv11 & Tracking Test Completed Successfully! ===")
    return True

if __name__ == "__main__":
    test_yolo_detection()
