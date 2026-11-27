"""
SafeSite AI - Comprehensive Head-to-Head PPE Model Evaluation
Compares:
1. Baseline Production Model: models/ppe_yolo11.pt
2. Custom Expanded Model: training/runs/train/ppe_expanded_run/weights/best_exported.pt

Evaluates all 5 classes on the independent holdout test dataset (75 images, 225 ground truth objects):
- helmet (class 0)
- no-helmet (class 1)
- no-vest (class 2)
- person (class 3)
- vest (class 4)

Computes:
- Per-class and overall Precision, Recall, F1-Score
- mAP@50 and mAP@50-95
- Confusion Matrix & False Positive / False Negative counts
- Output saved to reports/ppe_model_comparison_results.json
"""

import sys
import os
import json
import time
from pathlib import Path
import numpy as np
from ultralytics import YOLO

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent

DATASET_YAML = str(ROOT_DIR / "training" / "ppe_dataset.yaml")
BASELINE_MODEL = str(ROOT_DIR / "models" / "ppe_yolo11.pt")
CUSTOM_MODEL = str(ROOT_DIR / "training" / "runs" / "train" / "ppe_expanded_run" / "weights" / "best_exported.pt")


def evaluate_model(model_path: str, model_name: str):
    print("=" * 80)
    print(f"Evaluating Model: {model_name}")
    print(f"Path: {model_path}")
    print("=" * 80)

    model = YOLO(model_path)
    # Run validation on test split
    metrics = model.val(
        data=DATASET_YAML,
        split="test",
        batch=8,
        imgsz=480,
        conf=0.25,
        iou=0.5,
        verbose=True,
        save_json=False,
        plots=True
    )

    class_names = model.names
    results_per_class = {}

    # Extract overall metrics
    p_all = float(metrics.box.p.mean()) if hasattr(metrics.box.p, 'mean') else float(metrics.box.mp)
    r_all = float(metrics.box.r.mean()) if hasattr(metrics.box.r, 'mean') else float(metrics.box.mr)
    f1_all = 2 * (p_all * r_all) / max(1e-6, (p_all + r_all))
    map50_all = float(metrics.box.map50)
    map50_95_all = float(metrics.box.map)

    # Confusion matrix extraction if available
    cm = metrics.confusion_matrix.matrix if hasattr(metrics, 'confusion_matrix') and metrics.confusion_matrix is not None else None

    # Per-class metrics
    # metrics.box.p, metrics.box.r, metrics.box.maps are arrays per class
    p_classes = metrics.box.p if hasattr(metrics.box, 'p') else []
    r_classes = metrics.box.r if hasattr(metrics.box, 'r') else []
    map50_classes = metrics.box.all_ap[:, 0] if hasattr(metrics.box, 'all_ap') and metrics.box.all_ap.shape[1] > 0 else []
    map_classes = metrics.box.maps if hasattr(metrics.box, 'maps') else []

    # Map class indices
    for idx, cname in class_names.items():
        p_c = float(p_classes[idx]) if idx < len(p_classes) else 0.0
        r_c = float(r_classes[idx]) if idx < len(r_classes) else 0.0
        f1_c = 2 * (p_c * r_c) / max(1e-6, (p_c + r_c))
        m50_c = float(map50_classes[idx]) if idx < len(map50_classes) else 0.0
        m_c = float(map_classes[idx]) if idx < len(map_classes) else 0.0

        # Confusion counts from matrix: TP = cm[idx, idx], FP = sum(cm[:, idx]) - TP, FN = sum(cm[idx, :]) - TP
        tp_c, fp_c, fn_c = 0, 0, 0
        if cm is not None and idx < cm.shape[0] and idx < cm.shape[1]:
            tp_c = int(cm[idx, idx])
            fp_c = int(np.sum(cm[:, idx]) - tp_c)
            fn_c = int(np.sum(cm[idx, :]) - tp_c)

        results_per_class[cname] = {
            "class_id": idx,
            "precision": round(p_c, 4),
            "recall": round(r_c, 4),
            "f1_score": round(f1_c, 4),
            "map50": round(m50_c, 4),
            "map50_95": round(m_c, 4),
            "true_positives": tp_c,
            "false_positives": fp_c,
            "false_negatives": fn_c
        }

    total_tp = sum(c["true_positives"] for c in results_per_class.values())
    total_fp = sum(c["false_positives"] for c in results_per_class.values())
    total_fn = sum(c["false_negatives"] for c in results_per_class.values())

    return {
        "model_name": model_name,
        "model_path": model_path,
        "test_dataset": {
            "split": "test",
            "total_images": 75,
            "total_objects": 225,
            "source": "Camera 3 (Zero Data Leakage CCTV Holdout)"
        },
        "overall": {
            "precision": round(p_all, 4),
            "recall": round(r_all, 4),
            "f1_score": round(f1_all, 4),
            "map50": round(map50_all, 4),
            "map50_95": round(map50_95_all, 4),
            "total_tp": total_tp,
            "total_fp": total_fp,
            "total_fn": total_fn
        },
        "per_class": results_per_class
    }


def run_comparison():
    print("=" * 80)
    print("SafeSite AI - Head-to-Head Production vs Custom PPE Model Benchmark")
    print("=" * 80)

    # 1. Baseline production model
    res_baseline = evaluate_model(BASELINE_MODEL, "Baseline Production Model (ppe_yolo11.pt)")

    # 2. Custom expanded model
    res_custom = evaluate_model(CUSTOM_MODEL, "Custom Expanded Model (best_exported.pt)")

    # 3. Print side-by-side comparison table
    print("\n" + "=" * 90)
    print("HEAD-TO-HEAD PPE EVALUATION RESULTS (75 Holdout Test Images / 225 Objects)")
    print("=" * 90)
    print(f"{'Class / Metric':<20} {'Baseline (ppe_yolo11)':<32} {'Custom (best_exported)':<32}")
    print("-" * 90)
    print(f"{'Overall Precision':<20} {res_baseline['overall']['precision']:<32.4f} {res_custom['overall']['precision']:<32.4f}")
    print(f"{'Overall Recall':<20} {res_baseline['overall']['recall']:<32.4f} {res_custom['overall']['recall']:<32.4f}")
    print(f"{'Overall F1-Score':<20} {res_baseline['overall']['f1_score']:<32.4f} {res_custom['overall']['f1_score']:<32.4f}")
    print(f"{'Overall mAP@50':<20} {res_baseline['overall']['map50']:<32.4f} {res_custom['overall']['map50']:<32.4f}")
    print(f"{'Overall mAP@50-95':<20} {res_baseline['overall']['map50_95']:<32.4f} {res_custom['overall']['map50_95']:<32.4f}")
    print(f"{'Total True Positives':<20} {res_baseline['overall']['total_tp']:<32} {res_custom['overall']['total_tp']:<32}")
    print(f"{'Total False Positives':<20} {res_baseline['overall']['total_fp']:<32} {res_custom['overall']['total_fp']:<32}")
    print(f"{'Total False Negatives':<20} {res_baseline['overall']['total_fn']:<32} {res_custom['overall']['total_fn']:<32}")

    print("-" * 90)
    print("PER-CLASS BREAKDOWN (Precision / Recall / mAP@50):")
    for cname in ["helmet", "no-helmet", "no-vest", "person", "vest"]:
        b_c = res_baseline["per_class"].get(cname, {})
        c_c = res_custom["per_class"].get(cname, {})
        b_str = f"P:{b_c.get('precision', 0):.2f} R:{b_c.get('recall', 0):.2f} mAP50:{b_c.get('map50', 0):.2f}"
        c_str = f"P:{c_c.get('precision', 0):.2f} R:{c_c.get('recall', 0):.2f} mAP50:{c_c.get('map50', 0):.2f}"
        print(f"{cname:<20} {b_str:<32} {c_str:<32}")

    print("=" * 90)

    # Save to reports
    out_dir = ROOT_DIR / "reports"
    out_dir.mkdir(exist_ok=True)
    report_data = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "test_split": "test (75 images, 225 objects)",
        "baseline_model": res_baseline,
        "custom_model": res_custom
    }
    with open(out_dir / "ppe_model_comparison_results.json", "w") as f:
        json.dump(report_data, f, indent=2)

    print("Saved comparison results to reports/ppe_model_comparison_results.json")
    return report_data


if __name__ == "__main__":
    run_comparison()
