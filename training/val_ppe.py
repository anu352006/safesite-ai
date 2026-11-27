#!/usr/bin/env python3
"""
SafeSite AI - YOLOv11 PPE Model Validation Script
Evaluates trained PPE model on validation or test splits.
Outputs precision, recall, mAP50, and mAP50-95 per class and overall.
"""

import os
import sys
import argparse
import json
from pathlib import Path
from datetime import datetime

try:
    from ultralytics import YOLO
except ImportError:
    print("Error: ultralytics is not installed. Install via: pip install ultralytics")
    sys.exit(1)


def parse_args():
    parser = argparse.ArgumentParser(description="Validate YOLOv11 PPE Detection Model")
    parser.add_argument(
        "--weights",
        type=str,
        default=str(Path(__file__).parent.parent / "models" / "ppe_yolo11.pt"),
        help="Path to trained PPE model weights (.pt)"
    )
    parser.add_argument(
        "--data",
        type=str,
        default=str(Path(__file__).parent / "ppe_dataset.yaml"),
        help="Path to dataset configuration YAML"
    )
    parser.add_argument(
        "--split",
        type=str,
        default="val",
        choices=["val", "test", "train"],
        help="Dataset split to evaluate on ('val', 'test', or 'train')"
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="Inference image resolution"
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.25,
        help="Confidence threshold for evaluation"
    )
    parser.add_argument(
        "--iou",
        type=float,
        default=0.6,
        help="NMS IoU threshold"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=str(Path(__file__).parent / "runs" / "val"),
        help="Directory to save validation outputs"
    )
    return parser.parse_args()


def validate_ppe(args):
    print("=" * 70)
    print("SafeSite AI - YOLOv11 PPE Model Validation & Quality Audit")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Model weights: {args.weights}")
    print(f"Dataset config: {args.data}")
    print(f"Split: {args.split} | ImgSz: {args.imgsz} | Conf: {args.conf}")
    print("=" * 70)

    weights_path = Path(args.weights).resolve()
    if not weights_path.exists():
        raise FileNotFoundError(f"Model weights not found at: {weights_path}")

    data_path = Path(args.data).resolve()
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset YAML not found at: {data_path}")

    model = YOLO(str(weights_path))

    # Run validation
    metrics = model.val(
        data=str(data_path),
        split=args.split,
        imgsz=args.imgsz,
        conf=args.conf,
        iou=args.iou,
        project=args.output_dir,
        name=f"val_{args.split}",
        exist_ok=True,
        verbose=True
    )

    print("\n" + "=" * 70)
    print("DETAILED PPE VALIDATION METRICS")
    print("=" * 70)

    # Ultralytics metrics extraction
    results = {
        "timestamp": datetime.now().isoformat(),
        "model": str(weights_path),
        "split": args.split,
        "classes": model.names,
        "overall": {
            "precision": float(metrics.box.mp),
            "recall": float(metrics.box.mr),
            "map50": float(metrics.box.map50),
            "map50_95": float(metrics.box.map)
        },
        "per_class": {}
    }

    print(f"{'Class':<15} {'Precision':<12} {'Recall':<12} {'mAP@50':<12} {'mAP@50-95':<12}")
    print("-" * 65)

    for i, class_name in enumerate(model.names.values()):
        if i < len(metrics.box.p):
            p = float(metrics.box.p[i])
            r = float(metrics.box.r[i])
            m50 = float(metrics.box.ap50[i])
            m50_95 = float(metrics.box.ap[i])
            results["per_class"][class_name] = {
                "precision": round(p, 4),
                "recall": round(r, 4),
                "map50": round(m50, 4),
                "map50_95": round(m50_95, 4)
            }
            print(f"{class_name:<15} {p:<12.4f} {r:<12.4f} {m50:<12.4f} {m50_95:<12.4f}")

    print("-" * 65)
    print(f"{'ALL (Overall)':<15} {metrics.box.mp:<12.4f} {metrics.box.mr:<12.4f} {metrics.box.map50:<12.4f} {metrics.box.map:<12.4f}")
    print("=" * 70)

    # Save summary report
    out_dir = Path(args.output_dir) / f"val_{args.split}"
    out_dir.mkdir(parents=True, exist_ok=True)
    report_file = out_dir / "ppe_val_report.json"
    with open(report_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nReport written to: {report_file}")

    return results


if __name__ == "__main__":
    args = parse_args()
    validate_ppe(args)
