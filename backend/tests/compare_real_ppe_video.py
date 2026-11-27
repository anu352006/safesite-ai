"""
Compare PPE Baseline vs Custom Model on Real Construction Media
Tests detection raw outputs, worker association, and full video processing
on real construction footage.
"""
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2
import json
import numpy as np
from ultralytics import YOLO

from app.config import (
    ROOT_DIR,
    BASE_DIR,
    PPE_CLASSES,
    PPE_STATUS_COMPLIANT,
    PPE_STATUS_VIOLATION,
    PPE_STATUS_UNCERTAIN,
    HELMET_STATUS_DETECTED,
    HELMET_STATUS_MISSING,
    VEST_STATUS_DETECTED,
    VEST_STATUS_MISSING,
)
from app.ai.detector import YOLOv11Detector
from app.ai.ppe_detector import PPEDetector

BASELINE_PATH = ROOT_DIR / "models" / "ppe_yolo11.pt"
CUSTOM_PATH = ROOT_DIR / "training" / "runs" / "train" / "ppe_expanded_run" / "weights" / "best_exported.pt"

SAMPLE_MEDIA_DIR = BASE_DIR / "tests" / "sample_media"

def test_image(img_path: Path, conf_thresholds=[0.15, 0.25, 0.30]):
    print(f"\n==========================================")
    print(f"Testing Image: {img_path.name}")
    print(f"==========================================")
    img = cv2.imread(str(img_path))
    if img is None:
        print(f"Failed to load {img_path}")
        return

    det_baseline = PPEDetector(model_path=str(BASELINE_PATH), conf_threshold=0.25)
    det_custom = PPEDetector(model_path=str(CUSTOM_PATH), conf_threshold=0.25)

    human_detector = YOLOv11Detector()
    _, f_data = human_detector.track_frame(img)
    tracked_workers = f_data["detections"]
    print(f"Detected {len(tracked_workers)} human tracks with YOLOv11:")
    for w in tracked_workers:
        print(f"  Worker Track #{w['track_id']} at [{w['x1']:.1f}, {w['y1']:.1f}, {w['x2']:.1f}, {w['y2']:.1f}], conf={w['confidence']:.2f}")

    for conf in conf_thresholds:
        raw_b = det_baseline.detect_raw_ppe(img, conf_threshold=conf)
        raw_c = det_custom.detect_raw_ppe(img, conf_threshold=conf)
        print(f"\n--- Conf Threshold: {conf} ---")
        print(f"Baseline raw detections ({len(raw_b)}):")
        for d in raw_b:
            print(f"  [Baseline] {d['class_name']} ({d['confidence'] * 100:.1f}%) at [{d['x1']:.1f}, {d['y1']:.1f}, {d['x2']:.1f}, {d['y2']:.1f}]")
        print(f"Custom raw detections ({len(raw_c)}):")
        for d in raw_c:
            print(f"  [Custom] {d['class_name']} ({d['confidence'] * 100:.1f}%) at [{d['x1']:.1f}, {d['y1']:.1f}, {d['x2']:.1f}, {d['y2']:.1f}]")

    # Full frame association test
    _, summary_b = det_baseline.process_frame(img, tracked_workers, conf_threshold=0.25)
    _, summary_c = det_custom.process_frame(img, tracked_workers, conf_threshold=0.25)

    print("\n--- Worker Association Summary (conf=0.25) ---")
    print(f"Baseline: Compliant={summary_b['compliant_count']}, Violation={summary_b['violation_count']}, Uncertain={summary_b['uncertain_count']}")
    for w in summary_b["workers"]:
        print(f"  Track #{w['track_id']}: Helmet={w['helmet_status']}, Vest={w['vest_status']}, Status={w['overall_status']}")

    print(f"Custom:   Compliant={summary_c['compliant_count']}, Violation={summary_c['violation_count']}, Uncertain={summary_c['uncertain_count']}")
    for w in summary_c["workers"]:
        print(f"  Track #{w['track_id']}: Helmet={w['helmet_status']}, Vest={w['vest_status']}, Status={w['overall_status']}")

def test_video(video_path: Path, max_frames=60):
    print(f"\n==========================================")
    print(f"Testing Video: {video_path.name} (Max {max_frames} frames)")
    print(f"==========================================")
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"Failed to open video: {video_path}")
        return

    human_detector = YOLOv11Detector()
    det_baseline = PPEDetector(model_path=str(BASELINE_PATH), conf_threshold=0.25)
    det_custom = PPEDetector(model_path=str(CUSTOM_PATH), conf_threshold=0.25)

    stats_b = {"frames": 0, "worker_detections": 0, "helmets": 0, "vests": 0, "compliant": 0, "violations": 0}
    stats_c = {"frames": 0, "worker_detections": 0, "helmets": 0, "vests": 0, "compliant": 0, "violations": 0}

    frame_idx = 0
    while cap.isOpened() and frame_idx < max_frames:
        ret, frame = cap.read()
        if not ret:
            break
        frame_idx += 1

        _, f_data = human_detector.track_frame(frame)
        tracked_workers = f_data["detections"]

        _, sum_b = det_baseline.process_frame(frame, tracked_workers, conf_threshold=0.25)
        _, sum_c = det_custom.process_frame(frame, tracked_workers, conf_threshold=0.25)

        stats_b["frames"] += 1
        stats_b["worker_detections"] += len(tracked_workers)
        stats_b["compliant"] += sum_b["compliant_count"]
        stats_b["violations"] += sum_b["violation_count"]
        for w in sum_b["workers"]:
            if w["helmet_status"] == HELMET_STATUS_DETECTED:
                stats_b["helmets"] += 1
            if w["vest_status"] == VEST_STATUS_DETECTED:
                stats_b["vests"] += 1

        stats_c["frames"] += 1
        stats_c["worker_detections"] += len(tracked_workers)
        stats_c["compliant"] += sum_c["compliant_count"]
        stats_c["violations"] += sum_c["violation_count"]
        for w in sum_c["workers"]:
            if w["helmet_status"] == HELMET_STATUS_DETECTED:
                stats_c["helmets"] += 1
            if w["vest_status"] == VEST_STATUS_DETECTED:
                stats_c["vests"] += 1

    cap.release()
    print("\n--- Video Processing Comparative Results ---")
    print(f"Frames Analyzed: {frame_idx}")
    print(f"Baseline: Total Worker-Frames={stats_b['worker_detections']}, Helmets={stats_b['helmets']}, Vests={stats_b['vests']}, Compliant={stats_b['compliant']}, Violations={stats_b['violations']}")
    print(f"Custom:   Total Worker-Frames={stats_c['worker_detections']}, Helmets={stats_c['helmets']}, Vests={stats_c['vests']}, Compliant={stats_c['compliant']}, Violations={stats_c['violations']}")

if __name__ == "__main__":
    test_image(SAMPLE_MEDIA_DIR / "real_worker_frame.jpg")
    test_image(SAMPLE_MEDIA_DIR / "frame_real_worker_zone_cctv.jpg")
    test_video(SAMPLE_MEDIA_DIR / "real_worker_zone_trimmed.mp4", max_frames=50)
