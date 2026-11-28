# SafeSite AI – Construction Site Safety Monitoring Platform
### Intelligent Human Detection, Worker Tracking, PPE Compliance, and Danger-Zone Geofencing System Powered by YOLOv11 & ByteTrack

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-1.0.0-emerald.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-cyan.svg)](https://react.dev/)
[![YOLOv11](https://img.shields.io/badge/YOLOv11-Ultralytics-orange.svg)](https://docs.ultralytics.com/)
[![License](https://img.shields.io/badge/License-MIT-slate.svg)](#license)

---

## 1. PROJECT OVERVIEW

**SafeSite AI** is an advanced, production-ready computer vision platform engineered to transform standard construction site CCTV cameras and video streams into an automated safety monitoring network.

By unifying deep learning detection, multi-object motion tracking, geometric spatial association, and geofenced polygon logic, SafeSite AI provides 24/7 autonomous surveillance to protect construction workers, prevent fatal struck-by and fall accidents, and enforce OSHA safety regulations.

---

## 2. KEY FEATURES

- 👷 **Human Detection & Tracking**: High-precision person detection powered by **YOLOv11 Nano** coupled with **ByteTrack** for persistent trajectory tracking across camera frames.
- 🪖 **Automated PPE Auditing**: Detects hard hats (helmets) and high-visibility safety vests using a production-validated YOLOv11 model. Spatial head (top 20%) and torso (20%–75%) containment algorithms eliminate misattribution.
- 🚧 **Danger-Zone Polygon Geofencing**: Interactive canvas allowing safety managers to draw custom multi-point polygon boundaries (Crane Swing Zones, Excavation Pits, Heavy Machinery Loading Zones) with full `ENTRY \to INSIDE \to EXIT` lifecycle dwell tracking.
- 🚨 **Advisory Fall & Posture Detection**: Analyzes 17 COCO skeletal keypoints via **YOLO11-Pose** to detect horizontal torso inclinations ($\le 45^\circ$) and ground immobility persisting over multi-frame windows.
- 📊 **Industrial Mission-Control Dashboard**: 9 responsive dark-theme pages featuring real-time KPI telemetry, activity timelines, risk registries, and alert acknowledgment workflows.
- 🎥 **CCTV Video Ingestion & H.264 Web Playback**: Asynchronous background video processing with dynamic 5-color HUD overlays and instant browser playback via FFmpeg `+faststart` transcoding.
- 📹 **Live Hardware & Browser Camera Streaming**: Supports both physical server capture cards and client-side browser webcam streaming.
- 📑 **Comprehensive Safety Audit Reports**: One-click multi-task CSV export containing unified safety alerts, PPE infraction logs, posture incidents, zone lifecycle events, and worker safety profiles.

---

## 3. TECHNOLOGY STACK

| Layer | Technologies |
| :--- | :--- |
| **AI / Computer Vision** | Python 3.13, Ultralytics YOLOv11, ByteTrack, YOLO11-Pose, OpenCV, PyTorch |
| **Backend API** | FastAPI, Uvicorn, Pydantic v2, SQLAlchemy ORM, imageio-ffmpeg |
| **Database** | SQLite 3 (10 operational relational tables with automatic column migrations) |
| **Frontend Client** | React 18, Vite 6, Tailwind CSS 3, Lucide React, Recharts, Axios |
| **Deployment / Shell** | Windows Batch Scripts (`start_all.bat`, `run_backend.bat`, `run_frontend.bat`) |

---

## 4. PROJECT STRUCTURE

```
construction-monitoring/
├── backend/
│   ├── run.py                          # Backend launcher (Uvicorn server)
│   ├── requirements.txt                # Python dependencies
│   ├── storage/                        # Persistent media & database storage
│   │   ├── data.db                     # SQLite database file
│   │   ├── uploads/                    # Uploaded raw CCTV footage
│   │   ├── processed/                  # H.264 web-compatible processed videos
│   │   └── snapshots/                  # Evidence JPEG snapshots
│   ├── tests/                          # Master test suites & sample media
│   └── app/
│       ├── main.py                     # FastAPI application bootstrap & static mounts
│       ├── config.py                   # Global constants, paths, thresholds
│       ├── database.py                 # SQLAlchemy engine, sessions, migrations
│       ├── models.py                   # 10 database table ORM models
│       ├── schemas.py                  # Pydantic v2 validation models
│       ├── ai/                         # Computer vision & deep learning core
│       │   ├── detector.py             # Human detection & ByteTrack tracking
│       │   ├── ppe_detector.py         # Production PPE detection engine
│       │   ├── ppe_association.py      # Spatial containment & temporal voting
│       │   ├── pose_analyzer.py        # Skeletal geometry & torso angles
│       │   ├── fall_detector.py        # Posture state machine & fall detection
│       │   ├── safety_monitor.py       # Polygon danger-zone geofencing
│       │   ├── alert_engine.py         # Cooldown debouncing & profile updates
│       │   ├── video_processor.py      # 5-layer multi-task video pipeline & HUD
│       │   └── webcam_stream.py        # Hardware OpenCV & browser MJPEG streams
│       └── api/                        # 10 REST API route modules
├── frontend/
│   ├── index.html                      # HTML5 template
│   ├── package.json                    # NPM package specifications
│   ├── vite.config.js                  # Vite configuration & backend proxy
│   ├── dist/                           # Production pre-built SPA bundle
│   └── src/
│       ├── App.jsx                     # Root component & global routing
│       ├── components/                 # Header, Sidebar, StatCard, ZoneCanvas
│       ├── pages/                      # 9 complete mission-control pages
│       └── services/api.js             # Typed Axios backend API client
├── models/
│   ├── yolo11n.pt                      # Pretrained YOLOv11 Nano detector (5.37 MB)
│   ├── ppe_yolo11.pt                   # Production PPE detector (5.37 MB)
│   └── yolo11n-pose.pt                 # Pretrained YOLO11 Pose estimator (6.25 MB)
├── reports/                            # Comprehensive documentation & test reports
│   ├── FINAL_PROJECT_REPORT.md         # Full engineering capstone report
│   ├── SYSTEM_ARCHITECTURE.md          # Technical architectural specification
│   ├── INSTALLATION_AND_USER_GUIDE.md  # Step-by-step operation manual
│   ├── FINAL_TEST_REPORT.md            # Master test scorecard & benchmarks
│   ├── PROJECT_PRESENTATION_GUIDE.md   # Slide-by-slide demonstration guide
│   └── FINAL_PPE_MODEL_INTEGRATION_REPORT.md # PPE empirical evaluation report
├── run_backend.bat                     # Windows backend launcher
├── run_frontend.bat                    # Windows frontend launcher
├── start_all.bat                       # Master one-click platform startup
└── README.md                           # This document
```

---

## 5. INSTALLATION & SETUP

### Prerequisites
- **Python**: 3.10 to 3.13 (verified on Python 3.13.5).
- **Node.js**: v18.0.0 or higher with `npm`.
- **Operating System**: Windows 10/11, Linux, or macOS.

### Quick Setup Steps
1. **Clone or Open Project Directory**:
   ```powershell
   cd "d:\Srinidhi\clg prjs\construction-monitoring"
   ```
2. **Install Backend Dependencies**:
   ```powershell
   pip install -r backend/requirements.txt
   ```
3. **Install Frontend Dependencies**:
   ```powershell
   cd frontend
   npm install
   cd ..
   ```

---

## 6. RUNNING THE PLATFORM

### Method A: One-Click Startup (Windows)
Double-click or run:
```powershell
.\start_all.bat
```
The script runs pre-flight checks, verifies listening ports to prevent duplicate processes, starts both servers, and opens your default browser automatically.

### Method B: Manual Startup
Open two separate terminal windows:
- **Terminal 1 (Backend)**:
  ```powershell
  cd backend
  python run.py
  ```
- **Terminal 2 (Frontend)**:
  ```powershell
  cd frontend
  npm run dev
  ```

---

## 7. APPLICATION URLS

### Production Cloud URLs
| Service | Live Production URL | Platform | Description |
| :--- | :--- | :--- | :--- |
| **Frontend Dashboard** | [`https://safesite-ai-psi.vercel.app`](https://safesite-ai-psi.vercel.app) | Vercel Edge CDN | React 18 mission-control interface (9 pages) |
| **Backend REST API** | [`https://safesite-ai-backend-production.up.railway.app`](https://safesite-ai-backend-production.up.railway.app) | Railway Container | FastAPI + YOLOv11 deep learning engine |
| **Interactive API Docs** | [`https://safesite-ai-backend-production.up.railway.app/docs`](https://safesite-ai-backend-production.up.railway.app/docs) | Swagger UI | Live API testing & OpenAPI schema reference |
| **Alternative API Docs** | [`https://safesite-ai-backend-production.up.railway.app/redoc`](https://safesite-ai-backend-production.up.railway.app/redoc) | ReDoc | Structured API documentation |

### Local Development URLs
| Service | Local URL | Description |
| :--- | :--- | :--- |
| **Frontend Dashboard** | `http://localhost:5173` | Local Vite development server |
| **Backend REST API** | `http://localhost:8000` | Local Uvicorn application server |
| **Interactive API Docs** | `http://localhost:8000/docs` | Local Swagger UI documentation |

---

## 8. AI MODEL SPECIFICATIONS & PRODUCTION DECISION

SafeSite AI utilizes three deep learning models maintained under singleton memory management:

1. **Human Detection**: `models/yolo11n.pt` ($5.37\text{ MB}$, Class 0 COCO Person).
2. **Production PPE Detection**: `models/ppe_yolo11.pt` ($5.37\text{ MB}$, 5 classes: helmet, no-helmet, no-vest, person, vest).
   - *Model Selection Decision*: Empirical testing on real-world construction CCTV footage demonstrated that `models/ppe_yolo11.pt` achieved **97.7% compliance detection accuracy** on active construction footage. An experimental custom fine-tuned model (`best_exported.pt`) suffered from domain narrowing (failing on live CCTV with 29 false violations), and was therefore retained on disk for research while preserving the baseline in production.
3. **Pose Estimation**: `models/yolo11n-pose.pt` ($6.25\text{ MB}$, 17 skeletal keypoints).

---

## 9. TESTING & SYSTEM VERIFICATION

Run the master test suite to verify all 10 platform modules:
```powershell
python backend/tests/run_master_delivery_audit.py
```

Run end-to-end pipeline hardening:
```powershell
python backend/tests/verify_pipeline_hardening.py
```

Run REST API & video processing delivery validation:
```powershell
python backend/tests/test_full_system_delivery.py
```

All 41 core functional test assertions pass with 100% reliability.

---

## 10. SYSTEM LIMITATIONS & DEPLOYMENT CLASSIFICATION

### Known Limitations
- **CPU Throughput**: Operates at ~5 FPS on commodity multi-core CPUs via inference striding ($S=2$). GPU acceleration is recommended for native 30 FPS multi-stream processing.
- **Extreme Distance**: Personnel under 40 pixels in height have reduced PPE confidence scores.
- **Advisory Fall Monitoring**: Skeletal pose estimation is affected by heavy occlusions and low lighting. Fall detection is strictly advisory and requires supervisor-in-the-loop verification.

### Deployment Classification
- ✅ **Ready for Academic Demonstration**: Complete, verified capstone implementation.
- ✅ **Ready for Recorded CCTV Analysis**: Excellent accuracy on uploaded site surveillance files.
- ⚠️ **Conditionally Suitable for Supervised Live Monitoring**: Requires safety officer in the loop to verify alerts.
- 🛑 **Not Approved for Autonomous Safety Enforcement**: Prohibited from operating without human oversight per standard industrial safety protocol.

---

## 11. CLOUD DEPLOYMENT (VERCEL & PERSISTENT BACKEND)

SafeSite AI is designed with a **decoupled cloud architecture**:

```
[ End User / CCTV ] 
       │
       ├─► [ Vercel Edge CDN ] ────► React 18 SPA (Static UI, Tailwind, Routing)
       │
       └─► [ Persistent Cloud ] ───► FastAPI Backend (YOLOv11, ByteTrack, FFmpeg, SQLite/Postgres)
           (Render / Railway / AWS)
```

### Why Decoupled Cloud Hosting?
Standard serverless execution environments (e.g. AWS Lambda, Vercel Functions) have strict execution timeouts (10–60s) and memory caps. Heavy AI workloads like 1080p CCTV video processing, persistent PyTorch model weights (~500MB resident RAM), and continuous tracking require **persistent Python hosting** (Render, Railway, Fly.io, or AWS EC2), while the React frontend deploys globally on **Vercel's Edge CDN**.

### Quick Cloud Deployment Steps

#### 1. Push Repository to GitHub
```powershell
git add .
git commit -m "chore(deploy): prepare SafeSite AI for GitHub and Vercel"
git branch -M main
git remote add origin https://github.com/<YOUR-USERNAME>/<REPO-NAME>.git
git push -u origin main
```
*(Sensitive files like `data.db`, `.env`, and raw video uploads are automatically excluded by `.gitignore`).*

#### 2. Deploy Frontend on Vercel
1. Import your GitHub repository in the [Vercel Dashboard](https://vercel.com).
2. Set **Root Directory** to `frontend`.
3. Set **Framework Preset** to `Vite`.
4. Add Environment Variable:
   - `VITE_API_BASE_URL`: `https://your-backend.onrender.com/api` (points to your deployed backend).
5. Click **Deploy**. Vercel compiles and deploys the Single Page App with automatic SPA routing rewrites configured via `frontend/vercel.json`.

#### 3. Deploy Backend on Render or Railway
1. Create a new **Web Service** on [Render](https://render.com) or [Railway](https://railway.app) connected to the same GitHub repo.
2. Build Command: `pip install -r requirements.txt`
3. Start Command: `python backend/run.py`
4. Set Environment Variables:
   - `PORT`: `10000` (dynamic port assigned by cloud host)
   - `CORS_ORIGINS`: `https://your-safesite.vercel.app,http://localhost:5173`
   - `CPU_NUM_THREADS`: `2`
   - `INFERENCE_STRIDE`: `2`
5. *(Recommended)* Attach a **Persistent Disk** mounted at `/backend/storage` to preserve SQLite records and processed videos across redeploys.

> For an exhaustive, step-by-step walkthrough covering GitHub authentication, custom domains, CORS resolution, PostgreSQL migration, and Docker configurations, read the complete guide:  
> 📖 [reports/GITHUB_AND_VERCEL_DEPLOYMENT_GUIDE.md](reports/GITHUB_AND_VERCEL_DEPLOYMENT_GUIDE.md)

---

## 12. LICENSE
This project is licensed under the MIT License — see the project repository for details.
