"""
SafeSite AI - Pipeline Component Profiling & Latency Breakdown
Measures isolated inference latency for each neural model and algorithmic layer:
1. YOLOv11 Human Detector + ByteTrack
2. YOLOv11 PPE Detector
3. YOLO11n Pose Estimator
4. PPE Spatial Association & Temporal Smoothing
5. Pose Analysis & Fall State Machine
6. Safety Monitor Polygon Tests
"""

import sys
import time
import json
from pathlib import Path
import numpy as np
import cv2

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.detector import YOLOv11Detector
from app.ai.ppe_detector import PPEDetector
from app.ai.ppe_association import PPEAssociator
from app.ai.fall_detector import FallDetector
from app.ai.pose_analyzer import PoseAnalyzer
from app.ai.safety_monitor import SafetyMonitor, ZONE_TYPE_EXCAVATION, SEVERITY_CRITICAL


def run_pipeline_profiling(num_frames=20):
    print("=" * 70)
    print("SafeSite AI - Granular Pipeline Component Profiling")
    print(f"Sampling across {num_frames} frames of real industrial CCTV footage...")
    print("=" * 70)

    video_path = BACKEND_DIR / "tests" / "sample_media" / "real_worker_zone_trimmed.mp4"
    cap = cv2.VideoCapture(str(video_path))
    frames = []
    while len(frames) < num_frames:
        ret, frame = cap.read()
        if not ret:
            break
        frames.append(frame)
    cap.release()

    if not frames:
        raise RuntimeError("No frames could be read for profiling.")

    print(f"Loaded {len(frames)} frames ({frames[0].shape[1]}x{frames[0].shape[0]}).")

    # 1. Profile Human Detector + ByteTrack
    print("\n[1/6] Profiling YOLOv11 Human Detector + ByteTrack...")
    t_load_start = time.time()
    detector = YOLOv11Detector()
    detector_load_time = time.time() - t_load_start

    # Warmup
    _ = detector.model.track(source=frames[0], conf=0.25, persist=True, tracker="bytetrack.yaml", classes=[0], verbose=False)

    det_times = []
    for f in frames:
        t0 = time.time()
        _ = detector.model.track(source=f, conf=0.25, persist=True, tracker="bytetrack.yaml", classes=[0], verbose=False)
        det_times.append((time.time() - t0) * 1000.0)

    mean_det = float(np.mean(det_times))
    std_det = float(np.std(det_times))
    print(f"  -> Mean Latency: {mean_det:.2f} ms (+/- {std_det:.2f} ms)")

    # 2. Profile PPE Detector
    print("\n[2/6] Profiling YOLOv11 PPE Detector...")
    t_load_start = time.time()
    ppe_detector = PPEDetector()
    ppe_load_time = time.time() - t_load_start

    # Warmup
    _ = ppe_detector.model.predict(source=frames[0], conf=0.25, verbose=False)

    ppe_times = []
    for f in frames:
        t0 = time.time()
        _ = ppe_detector.model.predict(source=f, conf=0.25, verbose=False)
        ppe_times.append((time.time() - t0) * 1000.0)

    mean_ppe = float(np.mean(ppe_times))
    std_ppe = float(np.std(ppe_times))
    print(f"  -> Mean Latency: {mean_ppe:.2f} ms (+/- {std_ppe:.2f} ms)")

    # 3. Profile Pose Estimator
    print("\n[3/6] Profiling YOLO11n-Pose Estimator...")
    t_load_start = time.time()
    fall_detector = FallDetector()
    fall_load_time = time.time() - t_load_start

    # Warmup
    _ = fall_detector.model.predict(source=frames[0], conf=0.35, verbose=False)

    pose_times = []
    for f in frames:
        t0 = time.time()
        _ = fall_detector.model.predict(source=f, conf=0.35, verbose=False)
        pose_times.append((time.time() - t0) * 1000.0)

    mean_pose = float(np.mean(pose_times))
    std_pose = float(np.std(pose_times))
    print(f"  -> Mean Latency: {mean_pose:.2f} ms (+/- {std_pose:.2f} ms)")

    # 4. Profile PPE Association & Spatial IoU
    print("\n[4/6] Profiling PPE Spatial Association & Temporal Smoothing...")
    associator = PPEAssociator()
    dummy_worker = [{"track_id": 1, "x1": 100, "y1": 50, "x2": 250, "y2": 400}]
    dummy_ppe = [
        {"class_name": "helmet", "confidence": 0.85, "x1": 130, "y1": 55, "x2": 210, "y2": 130},
        {"class_name": "vest", "confidence": 0.80, "x1": 110, "y1": 150, "x2": 240, "y2": 320}
    ]
    assoc_times = []
    for _ in range(num_frames):
        t0 = time.time()
        _ = associator.associate_frame(dummy_worker, dummy_ppe, frame_shape=(1080, 1920))
        assoc_times.append((time.time() - t0) * 1000.0)

    mean_assoc = float(np.mean(assoc_times))
    print(f"  -> Mean Latency: {mean_assoc:.3f} ms")

    # 5. Profile Pose Analyzer
    print("\n[5/6] Profiling Pose Geometric Analysis...")
    analyzer = PoseAnalyzer()
    dummy_kp = np.random.uniform(50, 300, (17, 2)).astype(np.float32)
    dummy_conf = np.ones(17, dtype=np.float32) * 0.9
    analyzer_times = []
    for _ in range(num_frames):
        t0 = time.time()
        _ = analyzer.analyze_pose(dummy_kp, dummy_conf, [100, 50, 250, 400])
        analyzer_times.append((time.time() - t0) * 1000.0)

    mean_analyzer = float(np.mean(analyzer_times))
    print(f"  -> Mean Latency: {mean_analyzer:.3f} ms")

    # 6. Profile Safety Monitor Polygon Intrusions
    print("\n[6/6] Profiling Safety Monitor Polygon Testing...")
    zone = {
        "id": "z1", "name": "Excavation", "zone_type": ZONE_TYPE_EXCAVATION,
        "severity": SEVERITY_CRITICAL, "is_active": True,
        "coordinates": [[0.3, 0.3], [0.7, 0.3], [0.7, 0.8], [0.3, 0.8]]
    }
    monitor = SafetyMonitor(zones=[zone])
    zone_times = []
    for _ in range(num_frames):
        t0 = time.time()
        _ = monitor.update_worker_zones([{"track_id": 1, "x1": 600, "y1": 500, "x2": 700, "y2": 800}], 1920, 1080)
        zone_times.append((time.time() - t0) * 1000.0)

    mean_zone = float(np.mean(zone_times))
    print(f"  -> Mean Latency: {mean_zone:.3f} ms")

    total_ai_latency = mean_det + mean_ppe + mean_pose + mean_assoc + mean_analyzer + mean_zone
    theoretical_fps = 1000.0 / total_ai_latency

    print("\n" + "=" * 70)
    print("PROFILING SUMMARY & BOTTLENECK IDENTIFICATION")
    print("=" * 70)
    print(f"1. Human Detector + ByteTrack: {mean_det:6.2f} ms ({mean_det / total_ai_latency * 100:4.1f}%)")
    print(f"2. PPE Detector (YOLOv11s):    {mean_ppe:6.2f} ms ({mean_ppe / total_ai_latency * 100:4.1f}%)")
    print(f"3. Pose Estimator (YOLO11n):   {mean_pose:6.2f} ms ({mean_pose / total_ai_latency * 100:4.1f}%)")
    print(f"4. PPE Association:            {mean_assoc:6.3f} ms ({mean_assoc / total_ai_latency * 100:4.2f}%)")
    print(f"5. Pose Analysis:              {mean_analyzer:6.3f} ms ({mean_analyzer / total_ai_latency * 100:4.2f}%)")
    print(f"6. Danger Zone Geometry:       {mean_zone:6.3f} ms ({mean_zone / total_ai_latency * 100:4.2f}%)")
    print("-" * 70)
    print(f"Total AI Inference Latency:    {total_ai_latency:.2f} ms / frame")
    print(f"Max Theoretical AI FPS:        {theoretical_fps:.2f} FPS (without I/O & Encoding)")
    print(f"Primary Bottleneck:            {'PPE Detector' if mean_ppe > mean_det else 'Human Detector'}")
    print(f"Model Load Latencies:          Det={detector_load_time:.2f}s, PPE={ppe_load_time:.2f}s, Pose={fall_load_time:.2f}s")
    print("=" * 70)

    profile_data = {
        "num_frames_sampled": num_frames,
        "detector_latency_ms": round(mean_det, 2),
        "ppe_detector_latency_ms": round(mean_ppe, 2),
        "pose_estimator_latency_ms": round(mean_pose, 2),
        "ppe_association_latency_ms": round(mean_assoc, 4),
        "pose_analyzer_latency_ms": round(mean_analyzer, 4),
        "danger_zone_latency_ms": round(mean_zone, 4),
        "total_ai_latency_ms": round(total_ai_latency, 2),
        "theoretical_fps": round(theoretical_fps, 2),
        "primary_bottleneck": "PPE Detector" if mean_ppe > mean_det else "Human Detector",
        "model_load_times_s": {
            "detector": round(detector_load_time, 2),
            "ppe_detector": round(ppe_load_time, 2),
            "pose_estimator": round(fall_load_time, 2)
        }
    }

    rep_dir = BACKEND_DIR.parent / "reports"
    rep_dir.mkdir(exist_ok=True)
    with open(rep_dir / "pipeline_profiling_results.json", "w") as f:
        json.dump(profile_data, f, indent=2)

    print("Profile results exported to reports/pipeline_profiling_results.json")
    return profile_data


if __name__ == "__main__":
    run_pipeline_profiling()
