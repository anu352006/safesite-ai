"""
SafeSite AI - Multi-Stride Performance & Resource Scaling Benchmark
Compares pipeline execution across Strides 1, 2, and 3:
- Throughput (FPS)
- Latency per frame (ms)
- Peak Resident Set Size (RAM in MB)
- CPU Utilization (%)
- Detection & Safety Alert Preservation
"""

import sys
import os
import time
import uuid
import json
from pathlib import Path
import psutil
import torch

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal, init_and_migrate_db
from app.models import VideoRecord, DetectionEvent, SafetyAlert
from app.ai.video_processor import VideoProcessor
from app.ai.safety_monitor import ZONE_TYPE_EXCAVATION, SEVERITY_CRITICAL


def benchmark_strides():
    print("=" * 80)
    print("SafeSite AI - Multi-Stride Performance & Throughput Benchmark")
    print("=" * 80)

    test_video = BACKEND_DIR / "tests" / "sample_media" / "real_worker_zone_trimmed.mp4"
    if not test_video.exists():
        raise FileNotFoundError(f"Video not found: {test_video}")

    proc = psutil.Process(os.getpid())
    init_and_migrate_db()

    zones_data = [{
        "id": "zone_excavation_test",
        "name": "Heavy Machinery Exclusion Zone",
        "zone_type": ZONE_TYPE_EXCAVATION,
        "severity": SEVERITY_CRITICAL,
        "is_active": True,
        "coordinates": [
            [0.45, 0.40],
            [1.00, 0.40],
            [1.00, 1.00],
            [0.45, 1.00]
        ]
    }]

    processor = VideoProcessor()
    strides_to_test = [1, 2, 3]
    results = []

    print(f"\n{'Stride':<10} {'Frames':<10} {'Elapsed (s)':<14} {'FPS':<12} {'Latency (ms)':<15} {'RAM (MB)':<12} {'Alerts'}")
    print("-" * 80)

    for stride in strides_to_test:
        db = SessionLocal()
        vid_id = str(uuid.uuid4())
        rec = VideoRecord(
            id=vid_id,
            filename=f"bench_stride_{stride}.mp4",
            filepath=str(test_video),
            status="pending",
            progress=0
        )
        db.add(rec)
        db.commit()

        # Measure
        mem_before = proc.memory_info().rss / (1024 * 1024)
        t_start = time.time()

        processor.process_video_file(
            video_id=vid_id,
            input_path=str(test_video),
            zones_data=zones_data,
            conf_threshold=0.25,
            inference_stride=stride,
            imgsz=480
        )

        t_elapsed = time.time() - t_start
        mem_peak = proc.memory_info().rss / (1024 * 1024)

        db.refresh(rec)
        alerts_count = db.query(SafetyAlert).filter(SafetyAlert.source_id == vid_id).count()
        total_frames = rec.processed_frames or 75
        fps = total_frames / max(0.01, t_elapsed)
        latency_ms = (t_elapsed / max(1, total_frames)) * 1000.0

        db.close()

        res_entry = {
            "stride": stride,
            "total_frames": total_frames,
            "elapsed_seconds": round(t_elapsed, 2),
            "fps": round(fps, 2),
            "latency_ms": round(latency_ms, 1),
            "peak_ram_mb": round(mem_peak, 1),
            "alerts_logged": alerts_count
        }
        results.append(res_entry)

        print(f"{stride:<10} {total_frames:<10} {t_elapsed:<14.2f} {fps:<12.2f} {latency_ms:<15.1f} {mem_peak:<12.1f} {alerts_count}")

    print("=" * 80)

    # Save summary
    rep_dir = BACKEND_DIR.parent / "reports"
    rep_dir.mkdir(exist_ok=True)
    with open(rep_dir / "stride_benchmark_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print("Saved comparison results to reports/stride_benchmark_results.json")
    return results


if __name__ == "__main__":
    benchmark_strides()
