#!/usr/bin/env python3
"""
SafeSite AI - YOLOv11 PPE Model Training Pipeline
Trains a YOLOv11 model on construction PPE datasets (helmets, vests, workers).
Records Precision, Recall, mAP50, mAP50-95, and saves best model checkpoints.
"""

import os
import sys
import argparse
import json
import shutil
from pathlib import Path
from datetime import datetime

try:
    from ultralytics import YOLO
except ImportError:
    print("Error: ultralytics is not installed. Install via: pip install ultralytics")
    sys.exit(1)


def parse_args():
    parser = argparse.ArgumentParser(description="Train YOLOv11 PPE Detection Model")
    parser.add_argument(
        "--data",
        type=str,
        default=str(Path(__file__).parent / "ppe_dataset.yaml"),
        help="Path to ppe_dataset.yaml configuration file"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="yolo11n.pt",
        help="Base pretrained YOLO11 model checkpoint (e.g. yolo11n.pt, yolo11s.pt, or models/yolo11n.pt)"
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=50,
        help="Number of training epochs"
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=16,
        help="Batch size"
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=640,
        help="Input image resolution"
    )
    parser.add_argument(
        "--lr0",
        type=float,
        default=0.01,
        help="Initial learning rate"
    )
    parser.add_argument(
        "--patience",
        type=int,
        default=5,
        help="Early stopping patience (number of epochs with no improvement)"
    )
    parser.add_argument(
        "--cos-lr",
        action="store_true",
        default=True,
        help="Use cosine learning rate scheduler"
    )
    parser.add_argument(
        "--device",
        type=str,
        default="",
        help="CUDA device (e.g. '0', 'cpu', or leave empty for auto-detect)"
    )
    parser.add_argument(
        "--project",
        type=str,
        default=str(Path(__file__).parent / "runs" / "train"),
        help="Directory to save training artifacts and checkpoints"
    )
    parser.add_argument(
        "--name",
        type=str,
        default="ppe_yolo11_run",
        help="Experiment name"
    )
    parser.add_argument(
        "--export-model-path",
        type=str,
        default=str(Path(__file__).parent.parent / "models" / "ppe_yolo11.pt"),
        help="Path to copy the best trained weights upon completion"
    )
    return parser.parse_args()


def train_model(args):
    print("=" * 60)
    print("SafeSite AI - YOLOv11 Construction PPE Training Pipeline")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Dataset config: {args.data}")
    print(f"Base architecture: {args.model}")
    print(f"Epochs: {args.epochs} | Batch size: {args.batch} | Image size: {args.imgsz}")
    print("=" * 60)

    data_path = Path(args.data).resolve()
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset config not found at: {data_path}")

    # Check for base model weights locally or let ultralytics download
    model_path = args.model
    local_weights = Path(args.model)
    if not local_weights.exists():
        # Check in project models/ folder
        alt_path = Path(__file__).parent.parent / "models" / args.model
        if alt_path.exists():
            model_path = str(alt_path)

    print(f"Loading base YOLO11 weights from: {model_path}...")
    model = YOLO(model_path)

    # Launch training with early stopping and cosine lr scheduler
    results = model.train(
        data=str(data_path),
        epochs=args.epochs,
        batch=args.batch,
        imgsz=args.imgsz,
        lr0=args.lr0,
        patience=args.patience,
        cos_lr=args.cos_lr,
        device=args.device if args.device else None,
        project=args.project,
        name=args.name,
        exist_ok=True,
        verbose=True,
        plots=True
    )

    print("\nTraining completed successfully.")
    
    # Extract validation metrics
    run_dir = Path(args.project) / args.name
    best_weights = run_dir / "weights" / "best.pt"
    eval_model_weights = str(best_weights) if best_weights.exists() else model_path
    eval_model = YOLO(eval_model_weights)

    print("\n" + "=" * 60)
    print("INDEPENDENT HOLDOUT TEST EVALUATION (Camera 3 - Zero Leakage)")
    print("=" * 60)
    test_metrics = eval_model.val(
        data=str(data_path),
        split="test",
        imgsz=args.imgsz,
        verbose=False
    )
    test_p = float(test_metrics.box.mp)
    test_r = float(test_metrics.box.mr)
    test_m50 = float(test_metrics.box.map50)
    test_m50_95 = float(test_metrics.box.map)
    print(f"Holdout Test Precision: {test_p:.4f}")
    print(f"Holdout Test Recall:    {test_r:.4f}")
    print(f"Holdout Test mAP@50:    {test_m50:.4f}")
    print(f"Holdout Test mAP@50-95: {test_m50_95:.4f}")

    print("\n" + "=" * 60)
    print("EVALUATION & METRICS SUMMARY")
    print("=" * 60)
    
    metrics_summary = {
        "timestamp": datetime.now().isoformat(),
        "epochs": args.epochs,
        "batch": args.batch,
        "imgsz": args.imgsz,
        "best_weights": str(best_weights),
        "holdout_test": {
            "precision": round(test_p, 4),
            "recall": round(test_r, 4),
            "map50": round(test_m50, 4),
            "map50_95": round(test_m50_95, 4)
        }
    }

    if hasattr(results, "results_dict"):
        rd = results.results_dict
        precision = rd.get("metrics/precision(B)", 0.0)
        recall = rd.get("metrics/recall(B)", 0.0)
        map50 = rd.get("metrics/mAP50(B)", 0.0)
        map50_95 = rd.get("metrics/mAP50-95(B)", 0.0)
        
        metrics_summary.update({
            "precision": round(float(precision), 4),
            "recall": round(float(recall), 4),
            "mAP50": round(float(map50), 4),
            "mAP50_95": round(float(map50_95), 4)
        })
        print(f"Precision:  {precision:.4f}")
        print(f"Recall:     {recall:.4f}")
        print(f"mAP@50:     {map50:.4f}")
        print(f"mAP@50-95:  {map50_95:.4f}")
    
    # Save metrics log
    metrics_file = run_dir / "ppe_training_metrics.json"
    with open(metrics_file, "w") as f:
        json.dump(metrics_summary, f, indent=2)
    print(f"Metrics saved to: {metrics_file}")

    # Copy best model to target export path if available
    if best_weights.exists() and args.export_model_path:
        dest = Path(args.export_model_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(best_weights, dest)
        print(f"Exported best weights to: {dest}")

    return metrics_summary


if __name__ == "__main__":
    args = parse_args()
    train_model(args)
