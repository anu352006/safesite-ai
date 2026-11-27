import os
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

STORAGE_DIR = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "storage")))
UPLOADS_DIR = STORAGE_DIR / "uploads"
PROCESSED_DIR = STORAGE_DIR / "processed"
SNAPSHOTS_DIR = STORAGE_DIR / "snapshots"

for d in [STORAGE_DIR, UPLOADS_DIR, PROCESSED_DIR, SNAPSHOTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Model configuration
MODEL_PATH = ROOT_DIR / "models" / "yolo11n.pt"
if not MODEL_PATH.exists():
    MODEL_PATH = ROOT_DIR / "yolo11n.pt"

PPE_MODEL_PATH = ROOT_DIR / "models" / "ppe_yolo11.pt"
POSE_MODEL_PATH = ROOT_DIR / "models" / "yolo11n-pose.pt"

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{STORAGE_DIR / 'data.db'}")

# Detection & Tracking constants
HUMAN_CLASS_ID = 0  # COCO class 0 is person
DEFAULT_CONFIDENCE_THRESHOLD = 0.35
DEFAULT_IOU_THRESHOLD = 0.5
TRACKER_TYPE = "bytetrack.yaml"

# PPE Detection constants
PPE_CONFIDENCE_THRESHOLD = 0.30
PPE_CLASSES = {
    0: "helmet",
    1: "no-helmet",
    2: "no-vest",
    3: "person",
    4: "vest"
}

# Fall & Pose Detection constants
FALL_CONFIDENCE_THRESHOLD = 0.35
FALL_PERSISTENCE_FRAMES = 5  # Posture must persist across frames to confirm
MAX_TORSO_ANGLE_FALL = 45.0  # Degrees from ground (horizontal) indicating prone/fallen

# Classification labels
PPE_STATUS_COMPLIANT = "PPE_COMPLIANT"
PPE_STATUS_VIOLATION = "PPE_VIOLATION"
PPE_STATUS_UNCERTAIN = "PPE_UNCERTAIN"

HELMET_STATUS_DETECTED = "HELMET_DETECTED"
HELMET_STATUS_MISSING = "HELMET_MISSING"
HELMET_STATUS_UNCERTAIN = "HELMET_UNCERTAIN"

VEST_STATUS_DETECTED = "VEST_DETECTED"
VEST_STATUS_MISSING = "VEST_MISSING"
VEST_STATUS_UNCERTAIN = "VEST_UNCERTAIN"

# Inference & Performance Optimization
INFERENCE_IMAGE_SIZE = int(os.getenv("INFERENCE_IMAGE_SIZE", "480"))
INFERENCE_STRIDE = int(os.getenv("INFERENCE_STRIDE", "2"))
ENABLE_SELECTIVE_INFERENCE = os.getenv("ENABLE_SELECTIVE_INFERENCE", "true").lower() == "true"
CPU_NUM_THREADS = int(os.getenv("CPU_NUM_THREADS", str(min(8, os.cpu_count() or 4))))
ENABLE_INFERENCE_MODE = os.getenv("ENABLE_INFERENCE_MODE", "true").lower() == "true"

# CORS Configuration
DEFAULT_CORS = [
    "https://safesite-ai-psi.vercel.app",
    "https://safesite-ai.vercel.app",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "*"
]
env_cors = os.getenv("CORS_ORIGINS", "")
if env_cors:
    CORS_ORIGINS = [orig.strip() for orig in env_cors.split(",") if orig.strip()]
    for d in DEFAULT_CORS:
        if d not in CORS_ORIGINS:
            CORS_ORIGINS.append(d)
else:
    CORS_ORIGINS = DEFAULT_CORS
