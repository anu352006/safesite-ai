# SafeSite AI — Production Deployment & Cloud Integration Report

**System Name**: SafeSite AI – AI-Based Construction Site Safety Monitoring System  
**Date**: November 2026  
**Document Version**: 2.0.0 (Production Verified)  
**Repository**: [https://github.com/anu352006/safesite-ai](https://github.com/anu352006/safesite-ai)  

---

## 1. Verified Live Production Deployments

| Component | Platform | Live URL | Status | Health Verification |
| :--- | :--- | :--- | :---: | :--- |
| **Frontend Dashboard (SPA)** | Vercel Edge CDN | [https://safesite-ai-psi.vercel.app](https://safesite-ai-psi.vercel.app) | 🟢 **LIVE** | HTTP 200 (Vite React 18, dark theme, SPA rewrites active) |
| **Backend REST API & AI Engine** | Railway (Persistent Container) | [https://safesite-ai-backend-production.up.railway.app](https://safesite-ai-backend-production.up.railway.app) | 🟢 **LIVE** | `HTTP 200 {"status": "healthy", "database": "sqlite", "detector": "loaded"}` |
| **Interactive API Documentation** | Swagger UI | [https://safesite-ai-backend-production.up.railway.app/docs](https://safesite-ai-backend-production.up.railway.app/docs) | 🟢 **LIVE** | HTTP 200 (Interactive OpenAPI schema) |
| **Alternative API Reference** | ReDoc | [https://safesite-ai-backend-production.up.railway.app/redoc](https://safesite-ai-backend-production.up.railway.app/redoc) | 🟢 **LIVE** | HTTP 200 |
| **Persistent Storage Volume** | Railway Volume | `safesite-ai-backend-volume` (ID: `517c9695-ebb7-4b52-b6e9-8b25caa5742c`) | 🟢 **MOUNTED** | Mounted at `/app/backend/storage` |

---

## 2. Decoupled Cloud Architecture

```
                                      +------------------------------------+
                                      |            END USER / CCTV         |
                                      |   Browser (Desktop, Tablet, CCTV)  |
                                      +-----------------+------------------+
                                                        |
                                +-----------------------+-----------------------+
                                | HTTPS (Static UI)                             | HTTPS (REST API & Frames)
                                v                                               v
                 +------------------------------+               +------------------------------+
                 |       VERCEL EDGE CDN        |               |   RAILWAY CLOUD CONTAINER    |
                 |      (Global Edge POPs)      |               |  (Python 3.11 + PyTorch VM)  |
                 +------------------------------+               +------------------------------+
                 | - React 18 + Vite SPA        |               | - FastAPI Asynchronous API   |
                 | - Tailwind CSS Design System |               | - Uvicorn Server (0.0.0.0)   |
                 | - Client-side Routing (SPA)  |               | - YOLOv11 Nano Human Model   |
                 | - VITE_API_BASE_URL injected |               | - YOLOv11 PPE Compliance     |
                 | - Browser Camera Streaming   |               | - YOLO11-Pose Fall Estimator |
                 +------------------------------+               | - FFmpeg Video Transcoder    |
                                                                +---------------+--------------+
                                                                                |
                                                                +---------------+--------------+
                                                                |   PERSISTENT STORAGE VOLUME  |
                                                                |  (/app/backend/storage)      |
                                                                +------------------------------+
                                                                | - data.db (SQLite database)  |
                                                                | - uploads/ (raw CCTV video)  |
                                                                | - processed/ (H.264 video)   |
                                                                | - snapshots/ (evidence JPG)  |
                                                                +------------------------------+
```

---

## 3. Deployment Configuration Details

### A. Frontend (Vercel)
- **Project**: `safesite-ai` under team `ananyas-projects-a69ee7fd`
- **Framework Preset**: `Vite`
- **Root Directory**: `frontend`
- **Output Directory**: `dist`
- **SPA Rewrites (`frontend/vercel.json`)**:
  ```json
  {
    "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }],
    "headers": [{ "source": "/assets/(.*)", "headers": [{ "key": "Cache-Control", "value": "public, max-age=31536000, immutable" }] }]
  }
  ```
- **Environment Variables**:
  - `VITE_API_BASE_URL` = `https://safesite-ai-backend-production.up.railway.app/api` (Injected into client bundle)

### B. Backend (Railway)
- **Project**: `safesite-ai-backend` (ID: `82b20b19-0ff9-4cd9-a0a9-b99307049bc6`)
- **Service**: `safesite-ai-backend` (ID: `be514be5-c24a-4595-ba85-7e1e13ca8f42`)
- **Builder**: Multi-stage `Dockerfile` (Python 3.11-slim + FFmpeg + libglib2.0-0)
- **Volume Mount**: `safesite-ai-backend-volume` mounted at `/app/backend/storage`
- **Git Auto-Deploy**: Connected to `anu352006/safesite-ai` (`main` branch)
- **Configured Environment Variables**:
  ```env
  HOST=0.0.0.0
  PORT=8000
  CORS_ORIGINS=https://safesite-ai-psi.vercel.app,https://safesite-ai.vercel.app,http://localhost:5173
  CPU_NUM_THREADS=2
  INFERENCE_STRIDE=2
  INFERENCE_IMAGE_SIZE=480
  STORAGE_DIR=/app/backend/storage
  DATABASE_URL=sqlite:////app/backend/storage/data.db
  ```

---

## 4. Empirical Production Test Scorecard

Every test below was executed live against `https://safesite-ai-backend-production.up.railway.app` and `https://safesite-ai-psi.vercel.app`:

| # | Test Item | Endpoint / Target | Result | Empirical Details | Status |
| :-: | :--- | :--- | :---: | :--- | :---: |
| **1** | Backend Health (Root & API) | `GET /health` & `GET /api/health` | HTTP 200 | Returns `{'status': 'healthy', 'database': 'sqlite', 'detector': 'loaded'}` | ✅ PASS |
| **2** | Interactive OpenAPI Schema | `GET /docs` | HTTP 200 | Swagger UI loaded with all 10 route modules | ✅ PASS |
| **3** | YOLOv11 Human Detection | `POST /api/detection/image` | HTTP 200 | Detected person at bbox `(352.2, 88.4, 511.5, 428.8)` with **91.7% confidence** | ✅ PASS |
| **4** | YOLOv11 PPE Compliance | `POST /api/ppe/detect-image` | HTTP 200 | Multi-worker spatial PPE audit completed; annotated JPEG generated at `/snapshots/...` | ✅ PASS |
| **5** | Fall Incidents & Statistics | `GET /api/falls/incidents` & `/stats` | HTTP 200 | Returns structured incident log and posture breakdown metrics | ✅ PASS |
| **6** | Danger-Zone Geofencing | `GET /api/zones` | HTTP 200 | 3 active default zones retrieved with 4-point polygon boundaries | ✅ PASS |
| **7** | Unified Safety Alerts | `GET /api/alerts` & `/summary` | HTTP 200 | Chronological alert feed and severity counts operational | ✅ PASS |
| **8** | Worker Safety Profiles | `GET /api/workers/profiles` | HTTP 200 | Worker risk profile registry loaded | ✅ PASS |
| **9** | Dashboard KPIs & Analytics | `GET /api/stats/dashboard` & `/analytics` | HTTP 200 | Real-time telemetry, 24h timelines, and compliance rates calculated from database | ✅ PASS |
| **10** | Safety Audit Reports (CSV) | `GET /api/reports/export/csv` | HTTP 200 | Multi-table CSV export generated with executive summary and incident logs (998 bytes) | ✅ PASS |
| **11** | CCTV Video Ingestion | `POST /api/videos/upload` | HTTP 200 | Uploaded `cctv_sample.mp4` (644 KB); video record `86a148bd-4d35-446b...` created | ✅ PASS |
| **12** | Background Video Processing | Background Worker (`process_video_file`) | HTTP 200 | 30 frames processed, 3 unique workers tracked with ByteTrack, completed in 8.2s | ✅ PASS |
| **13** | Processed Video Download | `GET /api/videos/{id}/download` | HTTP 200 | Downloaded H.264 MP4 with 5-color HUD overlays (1.37 MB) | ✅ PASS |
| **14** | Production CORS Headers | Preflight `OPTIONS` & `GET` with Origin | HTTP 200 | `Access-Control-Allow-Origin: https://safesite-ai-psi.vercel.app` confirmed | ✅ PASS |
| **15** | Persistent Disk Storage | Volume Mount `/app/backend/storage` | Verified | SQLite database, uploaded video, and processed video persist across reboots | ✅ PASS |
| **16** | Frontend Bundle Integration | `https://safesite-ai-psi.vercel.app/assets/...` | HTTP 200 | Client bundle verified to contain live Railway URL `https://safesite-ai-backend-production.up.railway.app` | ✅ PASS |

**Overall Score**: **16 / 16 (100% Pass Rate)**

---

## 5. Security and Production Hygiene Audit

1. **No Credentials Committed**: `.gitignore` strictly excludes `.env`, `*.key`, `*.pem`, and secrets. Verified clean GitHub history.
2. **Payload Protection**: Maximum video upload size enforced at 500 MB in `routes_videos.py` with HTTP 413 error handling.
3. **Path Traversal Protection**: Upload filenames sanitized via `Path(file.filename).name` in `routes_detection.py`, `routes_ppe.py`, and `routes_videos.py`.
4. **CORS Hardening**: Access restricted to production Vercel domain (`https://safesite-ai-psi.vercel.app`) and verified development origins.
5. **Headless Python**: Standardized on `opencv-python-headless>=4.8.0` to eliminate unnecessary desktop X11/OpenGL packages.
6. **Model Protection**: Pretrained deep learning models (`ppe_yolo11.pt`, `yolo11n.pt`, `yolo11n-pose.pt`) loaded under thread-safe singleton cache.

---

## 6. How to Run Locally

To run SafeSite AI locally with zero dependencies on cloud infrastructure:

```powershell
# 1. Clone repository
git clone https://github.com/anu352006/safesite-ai.git
cd safesite-ai

# 2. Start all services with one command (Windows)
.\start_all.bat
```

Or manually:
```powershell
# Terminal 1: Backend
cd backend
python run.py

# Terminal 2: Frontend
cd frontend
npm run dev
```

Local URLs:
- **Frontend**: `http://localhost:5173`
- **Backend**: `http://localhost:8000`
- **Swagger Docs**: `http://localhost:8000/docs`

---
*SafeSite AI is fully deployed, connected, and operating online in production.*
