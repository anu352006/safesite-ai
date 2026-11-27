import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
PROCESSED_DIR = STORAGE_DIR / "processed"
SNAPSHOTS_DIR = STORAGE_DIR / "snapshots"

for d in [STORAGE_DIR, UPLOADS_DIR, PROCESSED_DIR, SNAPSHOTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Model configuration
MODEL_PATH = ROOT_DIR / "models" / "yolo11n.pt"
if not MODEL_PATH.exists():
    MODEL_PATH = ROOT_DIR / "yolo11n.pt"

# Database configuration
DATABASE_URL = f"sqlite:///{STORAGE_DIR / 'data.db'}"

# Detection & Tracking constants
HUMAN_CLASS_ID = 0  # COCO class 0 is person
DEFAULT_CONFIDENCE_THRESHOLD = 0.35
DEFAULT_IOU_THRESHOLD = 0.5
TRACKER_TYPE = "bytetrack.yaml"

# CORS
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "*"
]
