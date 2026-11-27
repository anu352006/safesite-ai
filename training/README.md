# SafeSite AI - Construction PPE Detection Training Pipeline

This directory contains the complete dataset configuration, training, validation, and inference pipeline for the SafeSite AI Construction PPE (Personal Protective Equipment) Detection module based on Ultralytics YOLOv11.

---

## 1. Classes & Annotation Schema

The model detects 5 core classes required for construction site safety monitoring:

| Class ID | Label | Description |
| :---: | :--- | :--- |
| `0` | `helmet` | Hard hat / safety helmet worn on head |
| `1` | `no-helmet` | Worker head without helmet / bare head / baseball cap |
| `2` | `no-vest` | Worker torso without high-visibility safety vest |
| `3` | `person` | Construction worker bounding box |
| `4` | `vest` | Reflective / high-visibility safety vest worn on torso |

---

## 2. Directory Structure

Datasets follow standard YOLO format:

```text
training/
├── ppe_dataset.yaml          # Dataset configuration
├── train_ppe.py              # Training script
├── val_ppe.py                # Validation & metrics script
├── infer_ppe.py              # Standalone inference script
├── README.md                 # This documentation
└── data/
    ├── images/
    │   ├── train/            # 70% of frames
    │   ├── val/              # 15% of frames
    │   └── test/             # 15% unseen site viewpoints
    └── labels/
        ├── train/            # YOLO format .txt annotations
        ├── val/
        └── test/
```

Each label `.txt` file contains one line per object:
`<class_id> <x_center> <y_center> <width> <height>` (all coordinates normalized to 0.0 - 1.0).

---

## 3. Data Leakage Prevention

To ensure unbiased evaluation and prevent data leakage:
1. **Site & Camera Separation**: Consecutive frames from the exact same video stream or camera angle MUST NOT be mixed across train and test splits.
2. **Temporal Decoupling**: Frames sampled from video sequences are separated by at least 15 seconds or assigned by sequence ID to splits.
3. **Stratification**: Validation and test sets include diverse illumination (bright daylight, overcast, twilight/dusk, high-glare) and viewing angles (elevated CCTV, crane-mounted, eye-level).

---

## 4. Training

To train a new PPE detection model from base YOLO11 weights:

```bash
# Using default parameters
python training/train_ppe.py --epochs 50 --batch 16 --imgsz 640

# Custom base model and learning rate
python training/train_ppe.py --model models/yolo11s.pt --epochs 100 --batch 8 --lr0 0.005 --name ppe_custom_experiment
```

Key arguments:
- `--data`: Path to `ppe_dataset.yaml` (default: `training/ppe_dataset.yaml`)
- `--model`: Base weights (default: `yolo11n.pt` or `models/yolo11n.pt`)
- `--epochs`: Number of training epochs (default: `50`)
- `--batch`: Batch size (default: `16`)
- `--imgsz`: Image resolution (default: `640`)
- `--export-model-path`: Target path to save best model (default: `models/ppe_yolo11.pt`)

---

## 5. Validation & Quality Auditing

Evaluate model performance on validation or hold-out test splits:

```bash
# Validate on validation split
python training/val_ppe.py --weights models/ppe_yolo11.pt --split val

# Validate on hold-out test split
python training/val_ppe.py --weights models/ppe_yolo11.pt --split test --conf 0.35
```

The script generates:
- Overall Precision, Recall, mAP@50, and mAP@50-95
- Per-class metrics breakdown
- JSON evaluation report in `training/runs/val/`

---

## 6. Standalone Inference

Run inference on single images, videos, or directories:

```bash
# Run on an image
python training/infer_ppe.py --source backend/tests/sample_media/frame_real_worker_zone_cctv.jpg

# Run on CCTV video footage
python training/infer_ppe.py --source backend/tests/sample_media/real_worker_zone_trimmed.mp4 --conf 0.35
```

Annotated outputs with color-coded bounding boxes are saved to `training/runs/infer/`.

---

## 7. Integration with SafeSite AI Pipeline

The trained model weights are saved at `models/ppe_yolo11.pt` and loaded by:
- `backend/app/ai/ppe_detector.py`: Detects PPE elements in video frames.
- `backend/app/ai/ppe_association.py`: Spatially associates helmets and vests with ByteTrack worker IDs.
