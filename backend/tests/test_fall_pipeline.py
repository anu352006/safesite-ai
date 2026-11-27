"""
Test Suite for SafeSite AI Worker Fall Detection Module
Tests PoseAnalyzer posture classification, FallDetector temporal confirmation,
and evidence snapshot generation.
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
    POSE_MODEL_PATH,
    SNAPSHOTS_DIR
)
from app.ai.pose_analyzer import (
    PoseAnalyzer,
    POSTURE_NORMAL,
    POSTURE_BENDING,
    POSTURE_CROUCHING,
    POSTURE_POTENTIAL_FALL,
    POSTURE_CONFIRMED_FALL,
    POSTURE_GROUND_INACTIVITY
)
from app.ai.fall_detector import FallDetector


def test_pose_analyzer_heuristics():
    print("\n--- TEST 1: PoseAnalyzer Heuristic Classifications ---")
    analyzer = PoseAnalyzer()

    # 1. Synthetic Upright Pose (Standing: head at y=50, shoulders at y=100, hips at y=200, ankles at y=400)
    # Bbox: [100, 50, 200, 400] -> w=100, h=350 -> aspect_ratio = 0.28
    kps_upright = np.zeros((17, 2), dtype=float)
    kps_upright[5] = [130, 100]  # L shoulder
    kps_upright[6] = [170, 100]  # R shoulder
    kps_upright[11] = [140, 200] # L hip
    kps_upright[12] = [160, 200] # R hip
    kps_upright[15] = [135, 380] # L ankle
    kps_upright[16] = [165, 380] # R ankle
    conf_upright = np.ones(17, dtype=float)

    res_upright = analyzer.analyze_pose(kps_upright, conf_upright, [100, 50, 200, 400])
    print(f"Upright Posture: {res_upright['posture']}, Torso Angle: {res_upright['torso_angle']} deg")
    assert res_upright["posture"] == POSTURE_NORMAL, f"Expected normal, got {res_upright['posture']}"

    # 2. Synthetic Fall / Lying Horizontal Pose:
    # Bbox: [50, 300, 400, 370] -> w=350, h=70 -> aspect_ratio = 5.0
    kps_fall = np.zeros((17, 2), dtype=float)
    kps_fall[5] = [100, 320]  # L shoulder
    kps_fall[6] = [100, 340]  # R shoulder
    kps_fall[11] = [250, 325] # L hip
    kps_fall[12] = [250, 345] # R hip
    kps_fall[15] = [380, 330] # L ankle
    kps_fall[16] = [380, 350] # R ankle
    conf_fall = np.ones(17, dtype=float)

    res_fall = analyzer.analyze_pose(kps_fall, conf_fall, [50, 300, 400, 370])
    print(f"Fallen Horizontal Posture: {res_fall['posture']}, Torso Angle: {res_fall['torso_angle']} deg, Fall Score: {res_fall['fall_score']}")
    assert res_fall["posture"] == POSTURE_POTENTIAL_FALL, f"Expected potential fall, got {res_fall['posture']}"
    print("[PASS] TEST 1: PoseAnalyzer Heuristic Classifications succeeded.")


def test_fall_detector_on_real_image():
    print("\n--- TEST 2: FallDetector on Real Worker Image ---")
    image_path = backend_dir / "tests" / "sample_media" / "frame_real_worker_zone_cctv.jpg"
    assert image_path.exists(), f"Image missing: {image_path}"

    image = cv2.imread(str(image_path))
    assert image is not None, "Failed to load image"

    detector = FallDetector()
    annotated_frame, summary = detector.process_frame(image)

    print(f"Workers detected with pose: {summary['total_workers']}")
    print(f"Fall incidents: {summary['fall_incidents_count']}")

    assert summary["total_workers"] >= 1, "Expected at least 1 person with pose estimation"
    worker = summary["workers"][0]
    print(f"Worker Posture: {worker['posture']}, Torso Angle: {worker['torso_angle']} deg, Aspect Ratio: {worker['aspect_ratio']}")

    # Standing/working worker must NOT trigger a fall incident
    assert not worker["is_fall_incident"], "Worker should not be flagged as fall incident in normal image"

    out_dir = backend_dir / "tests" / "test_outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "fall_real_worker_annotated.jpg"
    cv2.imwrite(str(out_path), annotated_frame)
    print(f"Saved annotated pose output to: {out_path}")
    print("[PASS] TEST 2: FallDetector on Real Worker Image succeeded.")


def test_temporal_fall_confirmation():
    print("\n--- TEST 3: Multi-Frame Temporal Fall Confirmation ---")
    detector = FallDetector(persistence_frames=4)

    # Simulate sequence: 2 frames normal, then 4 frames of fall
    # Track ID 42
    norm_posture, is_inc1 = detector._update_temporal_state(42, POSTURE_NORMAL, 85.0, (100, 100))
    assert not is_inc1

    norm_posture, is_inc2 = detector._update_temporal_state(42, POSTURE_NORMAL, 80.0, (102, 100))
    assert not is_inc2

    # Frame 1 of potential fall (should NOT confirm yet, preventing false spikes)
    p_fall1, is_inc3 = detector._update_temporal_state(42, POSTURE_POTENTIAL_FALL, 20.0, (110, 180))
    assert not is_inc3, "Single frame fall should not trigger incident"

    # Frame 2
    p_fall2, is_inc4 = detector._update_temporal_state(42, POSTURE_POTENTIAL_FALL, 15.0, (112, 185))
    assert not is_inc4

    # Frame 3 & 4: Persistence threshold reached
    p_fall3, is_inc5 = detector._update_temporal_state(42, POSTURE_POTENTIAL_FALL, 12.0, (112, 185))
    p_fall4, is_inc6 = detector._update_temporal_state(42, POSTURE_POTENTIAL_FALL, 10.0, (112, 185))

    print(f"After {detector.persistence_frames} persistent fall frames -> Posture: {p_fall4}, Incident Triggered: {is_inc6}")
    assert is_inc6, "Expected confirmed fall incident after persistent frames"
    assert p_fall4 in [POSTURE_CONFIRMED_FALL, POSTURE_GROUND_INACTIVITY]
    print("[PASS] TEST 3: Multi-Frame Temporal Fall Confirmation succeeded.")


if __name__ == "__main__":
    test_pose_analyzer_heuristics()
    test_fall_detector_on_real_image()
    test_temporal_fall_confirmation()
    print("\nALL FALL DETECTION TESTS PASSED SUCCESSFULLY!")
