# SAFESITE AI — Advanced Construction Site Safety Monitoring System

[![YOLOv11](https://img.shields.io/badge/Model-YOLOv11%20Nano%20%2B%20Pose-blue.svg)](https://github.com/ultralytics/ultralytics)
[![PPE Detection](https://img.shields.io/badge/PPE-YOLO11%20Helmet%20%26%20Vest-orange.svg)](https://github.com/ultralytics/ultralytics)
[![Tracking](https://img.shields.io/badge/Tracker-ByteTrack-emerald.svg)](https://github.com/ultralytics/ultralytics)
[![Backend](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com)
[![Frontend](https://img.shields.io/badge/Frontend-React%20%2B%20Vite%20%2B%20Tailwind-61DAFB.svg)](https://react.dev)
[![Database](https://img.shields.io/badge/Database-SQLite-003B57.svg)](https://sqlite.org)
[![Audit](https://img.shields.io/badge/Audit-100%25%20PASS-success.svg)](backend/tests/run_advanced_safety_audit.py)

**SafeSite AI** is an enterprise-grade, multi-task AI industrial surveillance and safety monitoring system designed for modern construction sites and dangerous industrial environments. Powered by **Ultralytics YOLOv11**, **YOLO11-Pose**, and **ByteTrack**, the system delivers automated multi-threat safety monitoring:

1. **Human Detection & Tracking**: Persistent tracking IDs across video frames and live CCTV cameras.
2. **PPE Compliance Enforcement**: Real-time hard hat (safety helmet) and reflective safety vest detection with anatomical spatial worker association.
3. **Worker Fall & Slip Detection**: Skeletal keypoint pose estimation, torso inclination angle analysis, and temporal confirmation that accurately distinguishes falls from bending and crouching.
4. **Advanced Danger-Zone Monitoring**: Configurable polygon geo-fences with lifecycle intrusion telemetry (`ENTRY` &rarr; `INSIDE` &rarr; `EXIT`) and duplicate alert suppression.
5. **Unified Alert Center & Resolution**: Multi-category incident feed with supervisor verification workflows (`OPEN` &rarr; `ACKNOWLEDGED` &rarr; `RESOLVED`).
6. **Worker Safety Risk Profiles**: Dynamic compliance scoring and automated risk categorization (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
7. **Comprehensive Reporting**: Multi-task analytics, peak-hour activity graphs, and downloadable CSV audit reports.

---

## 1. System Architecture

```text
                                 ┌───────────────────────────────────┐
                                 │    CCTV Footage / Webcam Feed     │
                                 └─────────────────┬─────────────────┘
                                                   │
                                                   ▼
                    ┌─────────────────────────────────────────────────────────────┐
                    │               YOLOv11 Multi-Task AI Engine                  │
                    │  - Human Detection & ByteTrack (Persistent IDs)             │
                    │  - PPE Detection: Hard Hat, Safety Vest, Spatial Linkage    │
                    │  - Pose Estimation: 17 Keypoints, Torso Angle & Fall Logic  │
                    │  - Footpoint Position & Polygon Geo-Fence Intersection      │
                    └──────────────────────────────┬──────────────────────────────┘
                                                   │
                                                   ▼
                    ┌─────────────────────────────────────────────────────────────┐
                    │                Unified Safety Alert Engine                  │
                    │  - Categorization: PPE Violation, Fall Incident, Zone Entry │
                    │  - Severity Grading: CRITICAL, DANGER, WARNING, INFO        │
                    │  - Intelligent Cooldown Deduplication & Snapshot Evidence   │
                    │  - Worker Safety Profile Risk Scoring & Dynamic Leveling    │
                    └──────────────────────────────┬──────────────────────────────┘
                                                   │
                                ┌──────────────────┴──────────────────┐
                                ▼                                     ▼
                     ┌───────────────────────┐            ┌───────────────────────┐
                     │    SQLite Database    │            │   FastAPI Endpoints   │
                     │ - Video Records       │            │ - Video Transcoding   │
                     │ - PPE Detections/Viols│            │ - PPE & Fall APIs     │
                     │ - Fall Incidents      │            │ - Worker Profiles     │
                     │ - Danger Zone Events  │            │ - Danger Zones CRUD   │
                     │ - Safety Alerts       │            │ - Unified Alert Center│
                     │ - Worker Profiles     │            │ - CSV Reports Export  │
                     └───────────────────────┘            └───────────┬───────────┘
                                                                      │
                                                                      ▼
                                                          ┌───────────────────────┐
                                                          │ React + Vite Frontend │
                                                          │ - Multi-Task Overview │
                                                          │ - PPE Compliance View │
                                                          │ - Fall Incident View  │
                                                          │ - Danger Zone Canvas  │
                                                          │ - Unified Alert Hub   │
                                                          │ - Analytics & CSV Log │
                                                          └───────────────────────┘
```

---

## 2. Visual Annotation Color Palette

The system renders a standardized 5-color visual schema across live video streams and processed CCTV footage:

| Color | BGR / Hex | Category | Description |
| :--- | :--- | :--- | :--- |
| **Emerald Green** | `(50, 205, 50)` / `#32CD32` | **Compliant** | Worker fully wearing helmet & vest, outside danger zones |
| **Amber Yellow** | `(30, 200, 240)` / `#F59E0B` | **PPE Warning** | Missing helmet, missing safety vest, or low-visibility gear |
| **Crimson Red** | `(30, 30, 235)` / `#DC2626` | **Zone Violation** | Unauthorized entry into high-risk danger zone |
| **Vivid Purple** | `(220, 30, 180)` / `#C026D3` | **Fall Incident** | Potential or confirmed worker fall or ground-level immobility |
| **Hazard Orange** | `(30, 140, 245)` / `#F97316` | **Hazard Zone** | Crane swing radius, machinery zone, excavation pit boundary |

---

## 3. Technology Stack

- **Human Detection**: YOLOv11 (`models/yolo11n.pt`)
- **PPE Classification**: YOLO11-PPE (`models/ppe_yolo11.pt`)
- **Pose Estimation**: YOLO11-Pose (`models/yolo11n-pose.pt`)
- **Object Tracker**: ByteTrack (`bytetrack.yaml`)
- **Deep Learning**: PyTorch 2.x, Torchvision, Ultralytics
- **Computer Vision**: OpenCV (`cv2`) + `imageio-ffmpeg` (Web-ready H.264 transcoding)
- **Backend API**: FastAPI, Uvicorn, SQLAlchemy, Pydantic
- **Frontend**: React 18, Vite 6, Tailwind CSS, Lucide React, Recharts
- **Database**: SQLite with dynamic zero-loss schema migrations
- **Operating System**: Native Windows (PowerShell / Command Prompt, no Docker required)

---

## 4. Key Capabilities by Phase

### Phase 1: Dedicated PPE Detection & Worker Association
- Pretrained & custom-trainable YOLO11 PPE model (`models/ppe_yolo11.pt`).
- Spatially links helmets to the upper 35% head region and safety vests to the 20%–75% torso region of tracked workers.
- Classifications: `HELMET_DETECTED`, `HELMET_MISSING`, `VEST_DETECTED`, `VEST_MISSING`, `PPE_COMPLIANT`, `PPE_VIOLATION`, `PPE_UNCERTAIN`.
- Standalone training pipeline in `training/` with dataset YAML, training, validation, and inference scripts.

### Phase 2: Worker Fall Detection & Temporal Posture Analysis
- YOLO11-Pose extracts 17 COCO skeletal keypoints.
- Calculates torso vector and inclination angle relative to ground horizontal.
- Temporal multi-frame persistence buffer confirms falls while eliminating false positives from normal bending, crouching, and sitting.
- Identifies prolonged ground-level inactivity.
- Includes mandatory safety disclaimer: *"AI-generated potential safety incident requiring human verification."*

### Phase 3: Advanced Danger-Zone Monitoring
- Supports Crane, Excavation, Heavy Machinery, and Restricted zones with configurable polygon coordinates and severity levels (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).
- Worker footpoint position tracking with full lifecycle event auditing: `ENTRY` &rarr; `INSIDE` &rarr; `EXIT`.
- Cooldown-based duplicate alert suppression prevents alert fatigue during continuous presence.

### Phase 4 & 5: Unified Alert Engine & Database Expansion
- Ingests events across all categories into a unified `SafetyAlert` repository.
- Manages incident lifecycle: `OPEN` &rarr; `ACKNOWLEDGED` &rarr; `RESOLVED`.
- Dynamic worker risk profiles (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) based on cumulative compliance history.
- Tables: `video_records`, `detection_events`, `tracked_persons`, `safety_alerts`, `restricted_zones`, `ppe_detections`, `ppe_violations`, `fall_incidents`, `worker_safety_profiles`, `zone_events`.

### Phase 6 & 7: Modern Industrial Dashboard & API Expansion
- Dark navy & charcoal industrial monitoring UI.
- Dedicated pages: Dashboard, Live CCTV, Video Upload, PPE Compliance Engine, Worker Fall Monitor, Danger Zones Editor, Unified Alert Center, Analytics & Trends, Reports & Export.
- Instant photo inspector tool for drag-and-drop PPE verification.
- Comprehensive REST API endpoints for all safety metrics.

### Phase 8 & 9: Video Processing Pipeline & Compliance Reporting
- Multi-task video processor with 5-color visual overlays and real-time top HUD banner.
- Automatic H.264 MP4 transcoding for immediate browser playback and download.
- Full CSV compliance audit export with executive summaries and categorized safety logs.

---

## 5. Directory Structure

```text
construction-monitoring/
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI application & router mounting
│   │   ├── config.py                   # Paths, thresholds & model configurations
│   │   ├── database.py                 # SQLite engine & schema migration logic
│   │   ├── models.py                   # SQLAlchemy database entity tables
│   │   ├── schemas.py                  # Pydantic schemas for request/response
│   │   ├── ai/
│   │   │   ├── detector.py             # Human detection & ByteTrack tracking
│   │   │   ├── ppe_detector.py         # YOLO11 PPE detection engine
│   │   │   ├── ppe_association.py      # Spatial containment & worker association
│   │   │   ├── fall_detector.py        # Pose-based fall detection engine
│   │   │   ├── pose_analyzer.py        # Skeletal vectors & torso angle analyzer
│   │   │   ├── safety_monitor.py       # Danger zones & lifecycle tracking
│   │   │   ├── alert_engine.py         # Unified alert engine & risk profiles
│   │   │   ├── video_processor.py      # Multi-task video processing & H.264
│   │   │   └── webcam_stream.py        # Live CCTV & browser stream manager
│   │   └── api/
│   │       ├── routes_detection.py     # Image & stream frame detection
│   │       ├── routes_videos.py        # CCTV video upload & download
│   │       ├── routes_webcam.py        # Live camera streaming
│   │       ├── routes_stats.py         # Dashboard metrics & analytics
│   │       ├── routes_alerts.py        # Unified Alert Center endpoints
│   │       ├── routes_zones.py         # Danger zones CRUD & event history
│   │       ├── routes_ppe.py           # PPE monitoring & photo inspector
│   │       ├── routes_falls.py         # Fall incident verification
│   │       ├── routes_workers.py       # Worker safety profiles & history
│   │       └── routes_reports.py       # Summary & CSV audit export
│   ├── storage/
│   │   ├── uploads/                    # Uploaded CCTV video footage
│   │   ├── processed/                  # Processed H.264 videos
│   │   ├── snapshots/                  # Incident evidence photos
│   │   └── data.db                     # SQLite relational database
│   ├── tests/
│   │   ├── sample_media/               # Real CCTV surveillance footage & images
│   │   ├── test_outputs/               # Annotated outputs and audit reports
│   │   ├── test_ppe_pipeline.py        # PPE unit & integration test
│   │   ├── test_fall_pipeline.py       # Fall detection test
│   │   ├── test_danger_zones.py        # Danger zones lifecycle test
│   │   ├── test_alert_engine.py        # Alert Engine test
│   │   └── run_advanced_safety_audit.py# Master Quality Audit (7 Suites)
│   ├── requirements.txt                # Python backend dependencies
│   └── run.py                          # Backend launch runner
├── frontend/
│   ├── src/
│   │   ├── components/                 # Sidebar, Header, StatCard, ZoneCanvas
│   │   ├── pages/                      # 9 Industrial dashboard views
│   │   │   ├── DashboardPage.jsx
│   │   │   ├── LiveMonitoringPage.jsx
│   │   │   ├── VideoUploadPage.jsx
│   │   │   ├── PPEMonitoringPage.jsx
│   │   │   ├── FallDetectionPage.jsx
│   │   │   ├── RestrictedZonesPage.jsx
│   │   │   ├── SafetyAlertsPage.jsx
│   │   │   ├── AnalyticsPage.jsx
│   │   │   └── ReportsPage.jsx
│   │   ├── services/api.js             # Axios API service client
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── dist/                           # Pre-compiled production build
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── models/
│   ├── yolo11n.pt                      # YOLOv11 human detection weights
│   ├── yolo11n-pose.pt                 # YOLO11 pose estimation weights
│   └── ppe_yolo11.pt                   # YOLO11 construction PPE weights
├── training/
│   ├── ppe_dataset.yaml                # Dataset split configuration
│   ├── train_ppe.py                    # PPE training script
│   ├── val_ppe.py                      # PPE validation & metrics script
│   ├── infer_ppe.py                    # Standalone PPE inference script
│   └── README.md                       # Training & data leakage guide
├── start_all.bat                       # 1-Click launcher (Backend + Frontend)
├── run_backend.bat                     # Windows script to launch backend
├── run_frontend.bat                    # Windows script to launch frontend dev
└── README.md
```

---

## 6. Windows Installation & Execution Guide

### Prerequisites
1. **Python 3.10+** (Fully tested and verified on Python 3.13)
2. **Node.js 18+** and **npm**
3. **PowerShell** or Command Prompt

### Step 1: Install Backend Dependencies
Open PowerShell in the project directory:
```powershell
pip install -r backend/requirements.txt
```

### Step 2: Install Frontend Dependencies & Build
```powershell
cd frontend
npm install
npm run build
cd ..
```

---

## 7. How to Run the System

### Option A: 1-Click Launch (Recommended)
Double-click `start_all.bat` or run in PowerShell:
```powershell
.\start_all.bat
```
This automatically starts:
- **FastAPI Backend Server**: `http://localhost:8000` (API documentation at `http://localhost:8000/docs`)
- **React Monitoring Dashboard**: `http://localhost:5173`
- Opens your default web browser to the dashboard.

### Option B: Manual Execution

#### Terminal 1 (FastAPI Backend):
```powershell
cd backend
python run.py
```

#### Terminal 2 (React Vite Frontend):
```powershell
cd frontend
npm run dev
```

### Option C: Single-Port Production Mode
Because `frontend/dist` is pre-compiled, the FastAPI server can serve both the REST API and the complete React single-page dashboard on port 8000:
```powershell
python backend/run.py
```
Open `http://localhost:8000` in any browser.

---

## 8. Master Quality Audit & Test Results

Run the complete 7-suite master audit covering every multi-task subsystem:
```powershell
python backend/tests/run_advanced_safety_audit.py
```

### Final Master Quality Audit Matrix:
| Category / Module | Test Case | Asset Type | Status |
| :--- | :--- | :--- | :---: |
| **1. Human Detection** | Static Image Multi-Person Detection | Real World Media (`real_bus.jpg`) | **PASS** |
| **1. Human Detection** | ByteTrack Multi-Frame Consistency | Real CCTV Footage (`real_worker_zone_trimmed.mp4`) | **PASS** |
| **2. PPE Detection** | Raw Model PPE Inference | Real CCTV Footage Frame | **PASS** |
| **2. PPE Detection** | Worker Spatial Association & Compliance | Real CCTV Footage Frame | **PASS** |
| **3. Fall Detection** | Normal Bending False-Positive Rejection | Synthetic Skeletal Geometry | **PASS** |
| **3. Fall Detection** | Horizontal Fall Posture Detection | Synthetic Skeletal Geometry | **PASS** |
| **3. Fall Detection** | Real CCTV Upright Worker False-Alarm Check | Real CCTV Footage Frame | **PASS** |
| **4. Danger Zones** | Zone Lifecycle (ENTRY &rarr; INSIDE &rarr; EXIT) | Simulated Polygon Dynamics | **PASS** |
| **5. Alert Engine** | Alert Lifecycle (Ingest &rarr; Ack &rarr; Resolve) | Database Entity State | **PASS** |
| **6. Video Pipeline** | Complete Multi-Task CCTV Pipeline & H.264 | Real CCTV Footage (75 frames) | **PASS** |
| **7. API & Reporting** | System Health Check (`/api/health`) | FastAPI Service | **PASS** |
| **7. API & Reporting** | Dashboard Multi-Task Stats (`/api/stats/dashboard`)| FastAPI Service | **PASS** |
| **7. API & Reporting** | PPE Compliance Statistics (`/api/ppe/compliance-stats`)| FastAPI Service | **PASS** |
| **7. API & Reporting** | Fall Incidents Statistics (`/api/falls/stats`) | FastAPI Service | **PASS** |
| **7. API & Reporting** | Configured Danger Zones (`/api/zones`) | FastAPI Service | **PASS** |
| **7. API & Reporting** | Unified Safety Alerts Feed (`/api/alerts`) | FastAPI Service | **PASS** |
| **7. API & Reporting** | Worker Safety Risk Profiles (`/api/workers/profiles`) | FastAPI Service | **PASS** |
| **7. API & Reporting** | Safety Audit Summary (`/api/reports/summary`) | FastAPI Service | **PASS** |
| **7. API & Reporting** | CSV Audit Report Generation (`/api/reports/export/csv`)| FastAPI Service | **PASS** |

**Summary: 19 / 19 Test Cases Passed (100.0% Pass Rate).**

---

## 9. Safety & Medical Verification Disclaimer

SafeSite AI is an AI-powered visual computer vision surveillance assistant. It provides automated anomaly detection and alerts to assist safety supervisors. 
- **PPE Detection**: Identifies visual features of hard hats and high-visibility vests. Does not replace physical safety gear certifications or mandatory on-site inspection.
- **Fall Detection**: Identifies abnormal skeletal postures, slip trajectories, and ground immobility. It is **not** a certified medical diagnostic device and results are presented as potential safety incidents requiring human verification.
