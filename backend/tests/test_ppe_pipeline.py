"""
Test Suite for SafeSite AI PPE Detection & Association Module
Tests PPEDetector, PPEAssociator, and integration with YOLOv11 human detection.
"""

import sys
import os
from pathlib import Path
import cv2
import numpy as np

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.config import (
    PPE_MODEL_PATH,
    PPE_STATUS_COMPLIANT,
    PPE_STATUS_VIOLATION,
    PPE_STATUS_UNCERTAIN,
    HELMET_STATUS_DETECTED,
    VEST_STATUS_DETECTED,
)
from app.ai.detector import YOLOv11Detector
from app.ai.ppe_detector import PPEDetector
from app.ai.ppe_association import PPEAssociator


def test_ppe_image():
    print("\n--- TEST 1: PPE Detection on Real Worker Image ---")
    image_path = backend_dir / "tests" / "sample_media" / "frame_real_worker_zone_cctv.jpg"
    assert image_path.exists(), f"Sample image missing: {image_path}"

    image = cv2.imread(str(image_path))
    assert image is not None, "Failed to load image"

    human_detector = YOLOv11Detector()
    ppe_detector = PPEDetector()

    # Step 1: Detect humans
    _, human_data = human_detector.detect_image(image)
    print(f"Detected humans: {human_data['person_count']}")
    assert human_data["person_count"] >= 1, "Expected at least 1 person in test image"

    # Step 2: Detect PPE and associate
    tracked_workers = human_data["detections"]
    annotated_frame, ppe_summary = ppe_detector.process_frame(image, tracked_workers)

    print(f"PPE Summary: Total Workers = {ppe_summary['total_workers']}")
    print(f"Compliant = {ppe_summary['compliant_count']}, Violations = {ppe_summary['violation_count']}, Uncertain = {ppe_summary['uncertain_count']}")
    
    for i, w in enumerate(ppe_summary["workers"]):
        print(f"Worker {i+1}: Overall = {w['overall_status']}, Helmet = {w['helmet_status']} ({w['helmet_conf']}%), Vest = {w['vest_status']} ({w['vest_conf']}%)")

    # Save output for visual confirmation
    out_dir = backend_dir / "tests" / "test_outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_img_path = out_dir / "ppe_image_annotated.jpg"
    cv2.imwrite(str(out_img_path), annotated_frame)
    print(f"Saved annotated image to: {out_img_path}")

    # Verify worker ppe details
    assert len(ppe_summary["workers"]) >= 1
    worker = ppe_summary["workers"][0]
    assert worker["helmet_status"] == HELMET_STATUS_DETECTED, f"Expected helmet detected, got {worker['helmet_status']}"
    assert worker["vest_status"] == VEST_STATUS_DETECTED, f"Expected vest detected, got {worker['vest_status']}"
    assert worker["overall_status"] == PPE_STATUS_COMPLIANT, f"Expected compliant, got {worker['overall_status']}"
    print("[PASS] TEST 1: PPE Image Detection & Association succeeded.")


def test_ppe_video_sequence():
    print("\n--- TEST 2: PPE Detection on Real CCTV Video Stream ---")
    video_path = backend_dir / "tests" / "sample_media" / "real_worker_zone_trimmed.mp4"
    assert video_path.exists(), f"Sample video missing: {video_path}"

    cap = cv2.VideoCapture(str(video_path))
    assert cap.isOpened(), "Failed to open video"

    human_detector = YOLOv11Detector()
    ppe_detector = PPEDetector()

    frame_count = 0
    workers_tracked = 0
    compliant_observations = 0

    while frame_count < 30:
        ret, frame = cap.read()
        if not ret:
            break
        frame_count += 1

        # Track humans with ByteTrack
        _, track_data = human_detector.track_frame(frame, persist=True)
        tracked_workers = track_data["detections"]

        if len(tracked_workers) > 0:
            workers_tracked += 1
            _, ppe_summary = ppe_detector.process_frame(frame, tracked_workers)
            for w in ppe_summary["workers"]:
                if w["overall_status"] == PPE_STATUS_COMPLIANT:
                    compliant_observations += 1

    cap.release()
    print(f"Processed {frame_count} frames. Workers tracked in {workers_tracked} frames. Compliant observations: {compliant_observations}")
    assert workers_tracked > 0, "No workers tracked across video frames"
    print("[PASS] TEST 2: PPE Video Sequence Processing succeeded.")


if __name__ == "__main__":
    test_ppe_image()
    test_ppe_video_sequence()
    print("\nALL PPE TESTS PASSED SUCCESSFULLY!")
