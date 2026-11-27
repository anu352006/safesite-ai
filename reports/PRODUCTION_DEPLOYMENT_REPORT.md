# SafeSite AI — Production Deployment & Cloud Integration Report

**Date**: November 2026  
**Document Version**: 1.0.0  
**Project**: SafeSite AI – AI-Based Construction Site Safety Monitoring System  
**Repository**: [https://github.com/anu352006/safesite-ai](https://github.com/anu352006/safesite-ai)  
**Frontend Production URL**: [https://safesite-ai-psi.vercel.app](https://safesite-ai-psi.vercel.app)  
**Vercel Project**: `safesite-ai` (Root Directory: `frontend`)

---

## 1. Executive Summary

The SafeSite AI platform deployment is actively progressing in accordance with the decoupled cloud architecture:
1. **GitHub Repository**: Synchronized with `main` branch containing all core application logic, AI models (`models/ppe_yolo11.pt`, `models/yolo11n.pt`, `models/yolo11n-pose.pt`), and multi-platform deployment descriptors.
2. **Vercel Frontend**: Live and operational at `https://safesite-ai-psi.vercel.app`. Git integration is active with automatic redeployment on push.
3. **Backend Hardening**: Audited and enhanced with headless OpenCV (`opencv-python-headless`), dynamic storage/database overrides, dual health endpoints (`/health` and `/api/health`), and cloud deployment specifications (`render.yaml`, `railway.json`, `nixpacks.toml`, `Dockerfile`).
4. **Backend Hosting Integration**: Ready for instant activation on Render (Blueprint) or Railway (CLI device authentication).

---

## 2. Phase 1 — Full Backend Deployment Audit

| Audit Area | Findings & Action Taken |
| :--- | :--- |
| **Startup Command** | `python backend/run.py` parses dynamic `$PORT` (default 8000), `$HOST` (0.0.0.0), and `$DEBUG`. |
| **Python Compatibility** | Standardized on Python 3.10–3.13 (Nixpacks/Render pinned to Python 3.11). |
| **OpenCV Headless** | Switched from `opencv-python` to `opencv-python-headless>=4.8.0` to eliminate Linux X11/OpenGL library dependencies (`libGL.so.1`). |
| **AI Models** | Singleton caching confirmed for `yolo11n.pt` (5.35 MB), `ppe_yolo11.pt` (18.3 MB), and `yolo11n-pose.pt` (5.96 MB). Loaded once into memory. |
| **CORS Origins** | Configured to allow `https://safesite-ai-psi.vercel.app`, `https://safesite-ai.vercel.app`, and `http://localhost:5173`. |
| **Database & Migrations** | Automatic SQLite migration initializes all 10 tables on startup (`init_and_migrate_db()`). Environment variable `DATABASE_URL` supported for PostgreSQL scaling. |
| **Storage Persistence** | `STORAGE_DIR` configurable via environment variable. Subdirectories `uploads/`, `processed/`, and `snapshots/` auto-created if missing. |
| **Video Processing** | Asynchronous FFmpeg transcoding (`imageio-ffmpeg`) with 5-color HUD overlay and 500 MB upload limit. |
| **Dual Health Check** | Implemented both `GET /health` and `GET /api/health` returning `{"status": "healthy", "database": "sqlite", "detector": "loaded"}`. |

---

## 3. Phase 2 & 3 — Cloud Hosting Configuration & Costs

### Option 1: Render (User's Top Preference)
- **Deployment Descriptor**: `render.yaml` committed to repository root.
- **Auto-Deploy**: Enabled via Render Blueprint.
- **Health Check Path**: `/api/health`
- **Cost**:
  - **Free Tier ($0/mo)**: 512 MB RAM, ephemeral storage (videos persist during session, reset on container sleep). Spins down after 15 minutes of inactivity.
  - **Starter Tier ($7/mo)**: 1 GB–2 GB RAM, 24/7 persistent execution, supports 10 GB Persistent Disk ($0.25/GB/mo = $2.50/mo).

### Option 2: Railway (CLI Integration)
- **Deployment Descriptors**: `railway.json`, `nixpacks.toml` (packages `python311` and `ffmpeg`).
- **Tooling**: `@railway/cli 5.76.2` installed locally.
- **Cost**:
  - $5 free trial credit included for new accounts.
  - Hobby plan: $5/mo platform fee + resource usage. Supports volume mounts at `/backend/storage`.

---

## 4. Current Status & Next Actions

1. **GitHub Commit**: Pushed `7714983` containing `render.yaml`, `railway.json`, `nixpacks.toml`, `Dockerfile`, and dependency fixes.
2. **Vercel Build**: Automatically compiled deployment `safesite-ac5bwuyn3` in 15 seconds.
3. **Pending Backend Activation**:
   - For **Railway**: User approves CLI device code at official link.
   - For **Render**: User connects repository via Render Blueprint.
