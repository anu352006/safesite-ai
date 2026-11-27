#!/usr/bin/env python3
"""
SafeSite AI - YOLOv11 PPE Standalone Inference Script
Runs PPE detection on images or videos with bounding boxes and confidence scores.
"""

import os
import sys
import argparse
from pathlib import Path
import cv2

try:
    from ultralytics import YOLO
except ImportError:
    print("Error: ultralytics is not installed. Install via: pip install ultralytics")
    sys.exit(1)


CLASS_COLORS = {
    "helmet": (50, 205, 50),     # Lime green (BGR)
    "no-helmet": (30, 30, 240),   # Red
    "vest": (0, 215, 255),       # Gold / yellow
    "no-vest": (30, 100, 255),   # Deep orange
    "person": (220, 200, 30),    # Cyan / light blue
}


def parse_args():
    parser = argparse.ArgumentParser(description="Run YOLOv11 PPE Detection Inference")
    parser.add_argument(
        "--weights",
        type=str,
        default=str(Path(__file__).parent.parent / "models" / "ppe_yolo11.pt"),
        help="Path to PPE model weights"
    )
    parser.add_argument(
        "--source",
        type=str,
        required=True,
        help="Path to input image, video, or folder"
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.35,
        help="Confidence threshold"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=str(Path(__file__).parent / "runs" / "infer"),
        help="Directory to save annotated results"
    )
    return parser.parse_args()


def run_inference(args):
    weights_path = Path(args.weights).resolve()
    if not weights_path.exists():
        raise FileNotFoundError(f"Weights not found: {weights_path}")

    source_path = Path(args.source).resolve()
    if not source_path.exists():
        raise FileNotFoundError(f"Input source not found: {source_path}")

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading YOLOv11 PPE model from: {weights_path}")
    model = YOLO(str(weights_path))

    results = model.predict(
        source=str(source_path),
        conf=args.conf,
        project=str(out_dir),
        name="ppe_predictions",
        save=True,
        exist_ok=True,
        verbose=True
    )

    print("\nInference Summary:")
    for i, res in enumerate(results):
        names = model.names
        counts = {}
        for b in res.boxes:
            c = int(b.cls[0])
            name = names.get(c, str(c))
            counts[name] = counts.get(name, 0) + 1
        print(f"Item {i+1} ({Path(res.path).name}): {counts}")

    print(f"\nAnnotated outputs saved to: {out_dir / 'ppe_predictions'}")


if __name__ == "__main__":
    args = parse_args()
    run_inference(args)
