# SafeSite AI — AI-Based Human Detection and Construction Site Monitoring System

[![YOLOv11](https://img.shields.io/badge/Model-YOLOv11%20Nano-blue.svg)](https://github.com/ultralytics/ultralytics)
[![Tracking](https://img.shields.io/badge/Tracker-ByteTrack-emerald.svg)](https://github.com/ultralytics/ultralytics)
[![Backend](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com)
[![Frontend](https://img.shields.io/badge/Frontend-React%20%2B%20Vite%20%2B%20Tailwind-61DAFB.svg)](https://react.dev)
[![Database](https://img.shields.io/badge/Database-SQLite-003B57.svg)](https://sqlite.org)

An enterprise-grade, industrial AI surveillance and safety monitoring system designed for modern construction sites. Powered by **Ultralytics YOLOv11** and **ByteTrack**, the system detects humans, assigns persistent tracking IDs across video frames, identifies unauthorized entry into configurable restricted polygon zones, logs telemetry into an SQLite database, and presents real-time analytics on a dark navy and charcoal monitoring dashboard.

---

## 1. System Architecture

```
                    ┌───────────────────────────────────┐
                    │    CCTV Footage / Webcam Feed     │
                    └─────────────────┬─────────────────┘
                                      │
                                      ▼
       ┌─────────────────────────────────────────────────────────────┐
       │                YOLOv11 AI Detection Engine                 │
       │  - Filters COCO Class 0 (Human/Person)                     │
       │  - ByteTrack Multi-Object Tracking (Persistent IDs)        │
       │  - Bounding Boxes, Confidence Scores, Footpoint Extraction │
       └──────────────────────────────┬──────────────────────────────┘
                                      │
                                      ▼
       ┌─────────────────────────────────────────────────────────────┐
       │               Safety Geo-Fence Audit Engine                 │
       │  - Configurable Polygon Boundaries (Ray-casting / PIP)     │
       │  - Real-Time Intrusion Detection & Severity Classification  │
       │  - Snapshot Evidence Capture & Telemetry Logging            │
       └──────────────────────────────┬──────────────────────────────┘
                                      │
                   ┌──────────────────┴──────────────────┐
                   ▼                                     ▼
        ┌───────────────────────┐            ┌───────────────────────┐
        │    SQLite Database    │            │   FastAPI Endpoints   │
        │ - Videos & Telemetry  │            │ - Video Processing    │
        │ - Tracked Workers     │            │ - Live Stream / MJPEG │
        │ - Safety Alerts       │            │ - REST API & Reports  │
        │ - Restricted Zones    │            │ - Static Storage      │
        └───────────────────────┘            └───────────┬───────────┘
                                                         │
                                                         ▼
                                             ┌───────────────────────┐
                                             │ React + Vite Frontend │
                                             │ - Live CCTV Viewport  │
                                             │ - Zone Polygon Canvas │
                                             │ - Telemetry Analytics │
                                             │ - OSHA CSV Reports    │
                                             └───────────────────────┘
```

---

## 2. Technology Stack

- **AI Model**: YOLOv11 (`yolo11n.pt` from Ultralytics)
- **Object Tracking**: ByteTrack (`bytetrack.yaml`)
- **Deep Learning Framework**: PyTorch 2.x
- **Computer Vision**: OpenCV (`cv2`) + `imageio-ffmpeg` (Web-ready H.264 transcoding)
- **Backend API**: FastAPI, Uvicorn, SQLAlchemy, Pydantic
- **Frontend**: React 18, Vite 6, Tailwind CSS, Lucide React, Recharts
- **Database**: SQLite (ACID compliant local relational storage)
- **Environment**: Native Windows (No Docker required)

---

## 3. Key Features

### 3.1 AI Detection & Tracking
- **YOLOv11 Human Detection**: Filters specifically for human presence (`classes=[0]`).
- **Persistent ID Tracking**: Uses ByteTrack to maintain unique worker identities across frames.
- **Bounding Boxes & Badges**: Clean industrial corner brackets, confidence percentages, and footpoint indicators.
- **Dynamic HUD**: Real-time HUD banner embedded in video showing live human counts, active violations, and timestamps.

### 3.2 Safety Monitoring & Restricted Zones
- **Configurable Polygon Geo-fences**: Define arbitrary polygon zones with custom danger/warning types and colors.
- **Intrusion Detection**: Uses ray-casting point-in-polygon tests on each worker's ground footpoint `((x1+x2)/2, y2)`.
- **Evidence Snapshots**: Automatically captures and stores high-resolution snapshot images when an intrusion is detected.
- **Safety Alerts Feed**: Filterable alerts by severity, source, and acknowledgment status.
- *Safety Compliance Note*: Detects human presence and zone intrusions; PPE compliance (helmets/vests) is not claimed without a dedicated PPE classifier.

### 3.3 CCTV Video Ingestion & Processing
- Upload CCTV footage (`.mp4`, `.avi`, `.mov`, `.mkv`).
- Asynchronous background processing with real-time percentage progress bar.
- Web-compatible H.264 MP4 encoding for instant HTML5 playback.
- Download annotated videos with bounding boxes and tracking IDs.

### 3.4 Live Monitoring
- **Browser Camera Mode**: Captures webcam directly in browser and streams frames to backend for low-latency YOLOv11 tracking.
- **Server CCTV Stream Mode**: Connects to host CCTV cameras / RTSP streams via OpenCV MJPEG.

### 3.5 Real-Time Telemetry & Reports
- Activity timeline charts (humans detected vs. violations).
- Violations breakdown by zone.
- Tracked workers registry (site presence duration, max confidence, violations).
- Official CSV safety compliance audit log export.

---

## 4. Directory Structure

```
construction-monitoring/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI application & SPA fallback
│   │   ├── config.py            # Global paths and constants
│   │   ├── database.py          # SQLite engine & session
│   │   ├── models.py            # SQLAlchemy tables
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── ai/
│   │   │   ├── detector.py      # YOLOv11 human detection & ByteTrack
│   │   │   ├── safety_monitor.py# Polygon point-in-polygon zone checker
│   │   │   ├── video_processor.py # CCTV video pipeline & H.264 encoding
│   │   │   └── webcam_stream.py # Live stream & frame processing manager
│   │   └── api/
│   │       ├── routes_detection.py # Image & frame detection endpoints
│   │       ├── routes_videos.py    # Video upload & download endpoints
│   │       ├── routes_webcam.py    # Live webcam stream endpoints
│   │       ├── routes_stats.py     # Dashboard & analytics metrics
│   │       ├── routes_alerts.py    # Safety alert endpoints
│   │       ├── routes_zones.py     # Restricted zones CRUD
│   │       └── routes_reports.py   # Summary & CSV export
│   ├── storage/
│   │   ├── uploads/             # Raw CCTV video uploads
│   │   ├── processed/           # Annotated H.264 videos
│   │   ├── snapshots/           # Intrusion snapshot evidence
│   │   └── data.db              # SQLite database
│   ├── tests/
│   │   ├── test_yolo_detection.py # Independent YOLOv11 test
│   │   ├── test_api.py            # API endpoint integration test
│   │   └── test_full_pipeline.py  # End-to-end pipeline test
│   ├── requirements.txt         # Backend Python dependencies
│   └── run.py                   # Backend entry point
├── frontend/
│   ├── src/
│   │   ├── components/          # Sidebar, Header, StatCard, ZoneCanvas
│   │   ├── pages/               # Dashboard, Live, Upload, Analytics, Alerts, Zones, Reports
│   │   ├── services/api.js      # Axios API client
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── dist/                    # Compiled production assets
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── models/
│   └── yolo11n.pt               # YOLOv11 nano model weights
├── run_backend.bat              # Windows script to launch backend
├── run_frontend.bat             # Windows script to launch frontend dev
├── start_all.bat                # Windows 1-click launcher for both
└── README.md
```

---

## 5. Windows Installation & Execution Guide

### Prerequisites
1. **Python 3.10+** (Tested on Python 3.13)
2. **Node.js 18+** and **npm**
3. **PowerShell** or Command Prompt

### Step 1: Install Backend Dependencies
Open PowerShell in the project directory:
```powershell
pip install -r backend/requirements.txt
```

*(Optional verification: Run independent YOLOv11 test)*
```powershell
python backend/tests/test_yolo_detection.py
```

### Step 2: Install Frontend Dependencies
```powershell
cd frontend
npm install
npm run build
cd ..
```

---

## 6. How to Run the Application

### Option A: 1-Click Launch (Recommended)
Double-click `start_all.bat` or run:
```powershell
.\start_all.bat
```
This automatically launches:
1. **Backend Server** on `http://localhost:8000`
2. **Frontend Dashboard** on `http://localhost:5173`
3. Opens the dashboard in your default browser.

### Option B: Manual Terminal Execution

#### Terminal 1 (Backend):
```powershell
cd backend
python run.py
```
Backend runs on `http://localhost:8000` (API docs: `http://localhost:8000/docs`).

#### Terminal 2 (Frontend Development Server):
```powershell
cd frontend
npm run dev
```
Frontend runs on `http://localhost:5173`.

### Option C: Single Server Production Mode
Because `frontend/dist` has been pre-compiled, you can run just the backend:
```powershell
python backend/run.py
```
Then navigate directly to `http://localhost:8000` in your browser. The FastAPI server serves both the REST API and the React single-page application!

---

## 7. Verification & Testing

Three standalone test suites are included to verify functionality:

1. **Test YOLOv11 & ByteTrack Independently**:
   ```powershell
   python backend/tests/test_yolo_detection.py
   ```
2. **Test FastAPI Endpoints & SQLite Database**:
   ```powershell
   python backend/tests/test_api.py
   ```
3. **Test Full End-to-End Pipeline (Upload, Detection, Tracking, Alerts, CSV)**:
   ```powershell
   python backend/tests/test_full_pipeline.py
   ```

---

## 8. Safety & Compliance Disclosure

> **Note on PPE Compliance:**
> This system focuses on high-precision human detection, ByteTrack worker presence tracking, and restricted polygon zone intrusion enforcement using YOLOv11. It does **not** claim to detect hard hats or safety vests without training or integrating a dedicated secondary PPE classification model.
