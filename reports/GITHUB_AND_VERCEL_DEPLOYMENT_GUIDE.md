# SafeSite AI — GitHub Publishing & Cloud Deployment Guide
### Complete Production Deployment Blueprint for Vercel, Render/Railway, and Cloud Infrastructure

**Author**: SafeSite AI Engineering Team  
**Date**: November 2026  
**Document Version**: 1.0.0  
**Target Environment**: GitHub + Vercel (Frontend SPA) + Render / Railway / AWS / Docker (Backend API & AI Engine)

---

## 1. Executive Deployment Architecture

SafeSite AI utilizes a **modern decoupled cloud architecture** separating the client-side user experience from compute-intensive computer vision workloads:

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
                 |       VERCEL EDGE CDN        |               |   PERSISTENT CLOUD BACKEND   |
                 |      (Global Edge POPs)      |               |  (Render / Railway / AWS)   |
                 +------------------------------+               +------------------------------+
                 | - React 18 + Vite SPA        |               | - Python 3.10-3.13 + FastAPI |
                 | - Tailwind CSS Design System |               | - Uvicorn Asynchronous Server|
                 | - Client-side Routing (SPA)  |               | - In-Memory YOLOv11 Engines  |
                 | - Immutable Asset Caching    |               | - ByteTrack Motion Tracker   |
                 | - Browser Camera Capture     |               | - FFmpeg Video Transcoder    |
                 +------------------------------+               +---------------+--------------+
                                                                                |
                                                                +---------------+--------------+
                                                                |   PERSISTENT STORAGE / DB    |
                                                                | (Disk Volume / SQLite / S3)  |
                                                                +------------------------------+
                                                                | - backend/storage/data.db    |
                                                                | - Processed H.264 MP4 videos |
                                                                | - Evidence JPEG Snapshots    |
                                                                +------------------------------+
```

### Why Decoupled Deployment?
1. **Serverless Limitations for Deep Learning**: Standard serverless platforms (e.g. AWS Lambda, Vercel Serverless Functions) impose 50MB-250MB deployment size caps, 10-60 second execution timeouts, and cold-start latencies. Video processing pipelines require multi-minute execution, and PyTorch deep learning weights (`ppe_yolo11.pt`, `yolo11n.pt`, `yolo11n-pose.pt`) require resident memory caching (~500MB RAM) for high-speed frame processing.
2. **Vercel Edge Speed**: The React frontend is deployed to Vercel's Edge Network, achieving sub-50ms static asset delivery globally with automated SSL, Brotli compression, and immutable cache headers.
3. **Dedicated Python Engine**: The FastAPI backend runs on persistent container infrastructure (Render, Railway, Fly.io, or AWS EC2), providing dedicated CPU cores, PyTorch thread pools, FFmpeg transcoding binaries, and persistent storage.

---

## 2. Phase 1 — GitHub Repository Preparation & Push

### 2.1 Repository Sanitization Verification
The repository has been hardened with a strict `.gitignore` to guarantee security and repository hygiene:

| Category | Excluded From Git | Reason |
| :--- | :--- | :--- |
| **Secrets & Keys** | `.env`, `.env.*` (except `.env.example`), `*.key`, `*.pem` | Prevents credential and token leakage |
| **Virtual Environments** | `venv/`, `.venv/`, `env/` | Architecture-specific binaries |
| **Build Artifacts** | `frontend/dist/`, `node_modules/`, `__pycache__/` | Ephemeral compilation targets |
| **Databases** | `backend/storage/*.db`, `backend/storage/data.db` | Protects local surveillance records |
| **Video Files** | `backend/storage/uploads/*.mp4`, `processed/*.mp4` | Prevents GitHub LFS quota overflow |
| **Snapshots** | `backend/storage/snapshots/*.jpg` | Local camera evidence captures |
| **Training Runs** | `training/data/`, `training/runs/` | Large dataset archives |

*Note*: Empty directories (`uploads/`, `processed/`, `snapshots/`) contain `.gitkeep` markers so the backend storage directories exist automatically upon initial clone.

### 2.2 Model Weights Safety Check
The three production neural networks are stored under `models/`:
- `models/yolo11n.pt` (~5.35 MB)
- `models/ppe_yolo11.pt` (~18.3 MB)
- `models/yolo11n-pose.pt` (~5.96 MB)

All models are well within GitHub's 50 MB warning threshold and 100 MB hard limit. They are tracked directly in Git without requiring Git LFS.

### 2.3 Step-by-Step GitHub Push Instructions

#### Step 1: Create a New GitHub Repository
1. Log into your GitHub account: [https://github.com](https://github.com).
2. Click **New Repository** (or visit [https://github.com/new](https://github.com/new)).
3. Enter Repository Details:
   - **Repository Name**: `safesite-ai` (or `construction-monitoring`)
   - **Description**: `SafeSite AI — Intelligent Human Detection, Worker Tracking, PPE Compliance & Danger-Zone Monitoring System`
   - **Visibility**: Choose **Public** (to deploy on Vercel Free) or **Private**.
   - **Do NOT check** "Add a README file", "Add .gitignore", or "Choose a license" (the local project already has these configured).
4. Click **Create repository**.
5. Copy your repository's HTTPS URL (e.g. `https://github.com/<YOUR-USERNAME>/safesite-ai.git`).

#### Step 2: Push Local Code to GitHub
Open your terminal in the project root (`d:\Srinidhi\clg prjs\construction-monitoring`) and run:

```powershell
# 1. Verify working directory is clean
git status

# 2. Stage all prepared files and configuration templates
git add .

# 3. Commit with a structured message
git commit -m "chore(deploy): prepare SafeSite AI for GitHub publishing and Vercel cloud deployment"

# 4. Ensure current branch is named 'main'
git branch -M main

# 5. Link your local repository to your new GitHub remote
git remote add origin https://github.com/<YOUR-USERNAME>/safesite-ai.git

# If 'origin' already exists, update its URL instead:
# git remote set-url origin https://github.com/<YOUR-USERNAME>/safesite-ai.git

# 6. Push to GitHub
git push -u origin main
```

#### Step 3: Troubleshooting GitHub Authentication
If Git prompts for credentials:
- **Personal Access Token (PAT)**: GitHub does not accept account passwords over HTTPS. Go to **GitHub Settings -> Developer Settings -> Personal access tokens -> Tokens (classic)**, generate a token with `repo` scope, and paste it as your password.
- **GitHub CLI**: Alternatively, run `gh auth login` and complete browser authorization.
- **SSH Key**: If you have SSH configured, use `git remote set-url origin git@github.com:<YOUR-USERNAME>/safesite-ai.git`.

---

## 3. Phase 2 — Deploying the Frontend on Vercel

### 3.1 Why Vercel?
Vercel is the optimal hosting platform for modern React/Vite Single Page Applications, providing automatic preview deployments, atomic branch builds, global CDN edge caching, and zero-configuration SSL.

### 3.2 Pre-Configured Files
The following files are already configured in the repository:
- `frontend/vercel.json`: Handles client-side routing (`index.html` rewrites) and sets immutable cache control headers for JavaScript and CSS bundles.
- `frontend/src/services/api.js`: Dynamically reads `import.meta.env.VITE_API_BASE_URL` with an automatic fallback to `/api` for local development.

### 3.3 Step-by-Step Vercel Deployment

1. **Sign Up / Log In to Vercel**:
   - Go to [https://vercel.com](https://vercel.com) and log in with your GitHub account.

2. **Import Repository**:
   - Click **Add New...** -> **Project**.
   - Under "Import Git Repository", find `safesite-ai` and click **Import**.

3. **Configure Project Settings**:
   - **Project Name**: `safesite-ai` (or your choice)
   - **Framework Preset**: Select `Vite` (Vercel usually auto-detects this).
   - **Root Directory**: Click **Edit** and select `frontend`. **(CRITICAL)**
   - **Build and Output Settings**:
     - Build Command: `npm run build`
     - Output Directory: `dist`
     - Install Command: `npm install`

4. **Configure Environment Variables**:
   Expand the **Environment Variables** accordion and add:
   - **Name**: `VITE_API_BASE_URL`
   - **Value**: `https://your-safesite-backend.onrender.com/api`  
     *(Replace with your actual backend URL once deployed in Phase 3. If you haven't deployed the backend yet, you can leave it empty or update it in Vercel Project Settings at any time).*

5. **Deploy**:
   - Click **Deploy**.
   - Vercel will clone `frontend`, run `npm install`, compile the Vite bundle in ~30 seconds, and deploy to an edge URL such as:
     `https://safesite-ai.vercel.app`

6. **Custom Domain (Optional)**:
   - Navigate to **Project Settings -> Domains** to attach your custom domain or subdomain (e.g. `safety.yourdomain.com`).

---

## 4. Phase 3 — Deploying the FastAPI AI Backend

Because SafeSite AI performs heavy computer vision inference, PyTorch tensor calculations, ByteTrack trajectory tracking, and FFmpeg video transcoding, it must run on a persistent container or VM environment.

### Recommended Providers Comparison

| Platform | Free Tier / Price | Persistent Disk | RAM / CPU | Recommendation Level |
| :--- | :--- | :--- | :--- | :--- |
| **Render** | Free tier available; $7/mo Starter | Yes (Add-on Disk $0.25/GB) | 512MB–2GB+ | ⭐⭐⭐⭐⭐ **Best for simplicity** |
| **Railway** | $5 free trial / Usage-based | Yes (Volume mounts) | Scalable | ⭐⭐⭐⭐⭐ **Best for developer experience** |
| **Fly.io** | Generous free allowances | Yes (Fly Volumes) | Configurable | ⭐⭐⭐⭐ High performance |
| **AWS EC2 / LightSail** | $3.50–$10/mo | Yes (EBS / SSD) | Dedicated | ⭐⭐⭐⭐⭐ **Best for enterprise production** |

---

### Option A: Deploying on Render (Recommended)

1. Sign up at [https://render.com](https://render.com).
2. Click **New +** -> **Web Service**.
3. Select your GitHub repository (`safesite-ai`).
4. Configure the Web Service:
   - **Name**: `safesite-ai-backend`
   - **Region**: Select the region closest to your users (e.g., `Singapore`, `Frankfurt`, `Oregon`).
   - **Branch**: `main`
   - **Root Directory**: Leave blank (uses repository root).
   - **Runtime**: `Python 3`
   - **Build Command**:
     ```bash
     pip install -r requirements.txt
     ```
   - **Start Command**:
     ```bash
     python backend/run.py
     ```
   - **Instance Type**: Select **Starter** ($7/mo with 1GB or 2GB RAM).  
     *(Note: The free tier has 512MB RAM which may hit Out-Of-Memory when loading 3 YOLO models simultaneously. Starter 1GB+ is strongly recommended).*

5. **Environment Variables**:
   Under **Environment Variables**, add:
   ```env
   PYTHON_VERSION=3.11.9
   HOST=0.0.0.0
   PORT=10000
   DEBUG=False
   CORS_ORIGINS=https://safesite-ai.vercel.app,http://localhost:5173
   CPU_NUM_THREADS=2
   INFERENCE_STRIDE=2
   INFERENCE_IMAGE_SIZE=640
   ```

6. **Persistent Disk (For Storing Videos & SQLite DB)**:
   - Go to the **Disks** tab in your Render service settings.
   - Click **Add Disks**.
   - Name: `safesite-storage`
   - Mount Path: `/backend/storage`
   - Size: `10 GB` (or larger depending on video retention needs).
   - This ensures uploaded CCTV videos, processed H.264 clips, snapshots, and `data.db` persist across deployments and container restarts.

7. **Deploy**:
   - Click **Create Web Service**.
   - Render will build your environment and assign a public URL:  
     `https://safesite-ai-backend.onrender.com`
   - Test health endpoint: `https://safesite-ai-backend.onrender.com/api/health`

---

### Option B: Deploying on Railway

1. Sign up at [https://railway.app](https://railway.app).
2. Click **New Project** -> **Deploy from GitHub repo** -> Select `safesite-ai`.
3. Railway automatically detects `Procfile` (`web: python backend/run.py`) and `requirements.txt`.
4. Go to **Variables** tab and add:
   ```env
   CORS_ORIGINS=https://safesite-ai.vercel.app
   CPU_NUM_THREADS=2
   INFERENCE_STRIDE=2
   ```
5. Go to **Settings -> Volumes** and attach a persistent volume to mount at `/backend/storage`.
6. Under **Networking**, click **Generate Domain** to get a public HTTPS URL (e.g., `https://safesite-ai-backend-production.up.railway.app`).

---

### Option C: Self-Hosted Linux Server / AWS EC2 (Ubuntu 22.04 / 24.04 LTS)

For maximum performance on dedicated hardware or AWS EC2:

1. **Connect to Server & Clone Repo**:
   ```bash
   sudo apt update && sudo apt install -y python3-pip python3-venv ffmpeg git nginx
   git clone https://github.com/<YOUR-USERNAME>/safesite-ai.git
   cd safesite-ai
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Create Systemd Service (`/etc/systemd/system/safesite.service`)**:
   ```ini
   [Unit]
   Description=SafeSite AI Backend Daemon
   After=network.target

   [Service]
   User=ubuntu
   WorkingDirectory=/home/ubuntu/safesite-ai
   Environment="PATH=/home/ubuntu/safesite-ai/venv/bin"
   Environment="PORT=8000"
   Environment="HOST=127.0.0.1"
   Environment="CORS_ORIGINS=https://safesite-ai.vercel.app"
   ExecStart=/home/ubuntu/safesite-ai/venv/bin/python backend/run.py
   Restart=always
   RestartSec=5

   [Install]
   WantedBy=multi-user.target
   ```

3. **Start Service**:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable safesite
   sudo systemctl start safesite
   ```

4. **Configure Nginx Reverse Proxy with SSL (Certbot)**:
   ```nginx
   server {
       server_name api.yoursafesite.com;

       client_max_body_size 500M;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_http_version 1.1;
           proxy_set_header Upgrade $http_upgrade;
           proxy_set_header Connection "upgrade";
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
           proxy_read_timeout 600s;
           proxy_send_timeout 600s;
       }
   }
   ```
   Install free SSL via: `sudo certbot --nginx -d api.yoursafesite.com`.

---

## 5. Phase 4 — Connecting Frontend & Backend

Once your backend is live:

1. Go to your **Vercel Dashboard** -> Open `safesite-ai` project.
2. Navigate to **Settings -> Environment Variables**.
3. Set or update:
   - `VITE_API_BASE_URL` = `https://your-safesite-backend.onrender.com/api`
4. Click **Redeploy** on your latest deployment (Deployments -> Click three dots -> Redeploy) so Vite injects the new URL into the client bundle.
5. In your backend environment (Render / Railway / EC2), ensure `CORS_ORIGINS` includes your Vercel URL:
   ```env
   CORS_ORIGINS=https://safesite-ai.vercel.app
   ```
6. Open your Vercel URL:
   - Verify that the Dashboard loads real-time KPIs from the backend.
   - Verify that the status pill indicates "ONLINE".
   - Test an image detection upload.
   - Test a short CCTV video upload.

---

## 6. Phase 5 — Database & Storage Scaling Guide

### 6.1 SQLite vs PostgreSQL
- **Default (SQLite)**: SafeSite AI uses SQLite (`backend/storage/data.db`). For single-instance deployments (Render with Persistent Disk, single EC2, or Railway with Volume), SQLite supports millions of reads and writes with zero administration.
- **Multi-Instance Cloud Scaling (PostgreSQL)**:
  If running multiple backend containers behind a load balancer, migrate to managed PostgreSQL (e.g. Supabase, AWS RDS, Neon):
  1. Add `psycopg2-binary>=2.9.9` to `backend/requirements.txt`.
  2. Set `DATABASE_URL=postgresql://user:password@db.supabase.co:5432/postgres` in your backend environment variables.
  3. SQLAlchemy ORM models in `backend/app/models.py` are 100% ANSI-SQL compatible and will automatically create all 10 tables on first startup.

### 6.2 Object Storage for Videos (S3 / Cloudflare R2 / Supabase Storage)
For massive multi-gigabyte CCTV archiving:
- Replace local `storage/uploads/` and `storage/processed/` with an S3-compatible client (AWS S3, Cloudflare R2, or Supabase Storage).
- Update `routes_videos.py` to stream files directly to the S3 bucket using pre-signed upload URLs.

---

## 7. Phase 6 — Camera Streaming in the Cloud

### Hardware Webcam vs Browser Webcam

| Mode | Local Deployment (`localhost`) | Cloud Deployment (Vercel + Cloud Backend) |
| :--- | :--- | :--- |
| **Hardware OpenCV (`/api/webcam/start`)** | Connects to USB webcam or local capture card at index `0`. | Server has no physical USB webcam attached in the cloud data center. |
| **Browser Camera (`/api/detection/frame`)** | User browser streams video frames via base64 POST requests. | ✅ **Works perfectly anywhere in the world!** The user's device captures camera video and transmits frames over HTTPS. |

> **Recommendation for Cloud Users**: When using the Live Camera Monitoring page on your Vercel deployment, select **Browser Camera mode**.

---

## 8. Troubleshooting & Common Pitfalls

### 1. CORS Error: `No 'Access-Control-Allow-Origin' header is present`
- **Cause**: The backend is rejecting requests from the Vercel frontend origin.
- **Solution**: Set `CORS_ORIGINS` in your backend environment variables to include your exact Vercel frontend URL:
  ```env
  CORS_ORIGINS=https://safesite-ai.vercel.app,http://localhost:5173
  ```
  Ensure there is no trailing slash on the origin domain.

### 2. Single Page App (SPA) 404 on Page Refresh
- **Cause**: Navigating directly to `/videos` or `/alerts` causes the static server to search for a physical `/videos/index.html` file.
- **Solution**: Handled automatically by `frontend/vercel.json`:
  ```json
  {
    "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]
  }
  ```

### 3. Mixed Content Warning
- **Cause**: The Vercel frontend is loaded over HTTPS, but `VITE_API_BASE_URL` points to an unencrypted `http://` backend.
- **Solution**: Always use an HTTPS URL for your backend (`https://...`). Cloud platforms like Render and Railway provide free SSL certificates automatically.

### 4. Backend Out-Of-Memory (OOM) on Startup
- **Cause**: Loading YOLOv11 detector, PPE detector, and YOLO11-Pose estimator simultaneously requires ~500MB of resident RAM.
- **Solution**: Use an instance with at least 1 GB RAM (Render Starter plan or Railway). Set `CPU_NUM_THREADS=2` in environment variables to prevent thread contention.

### 5. Video Upload HTTP 413 "File Too Large"
- **Cause**: The uploaded video exceeds the server limit or proxy body size limit.
- **Solution**: The backend enforces a 500 MB limit in `routes_videos.py`. If using Nginx, ensure `client_max_body_size 500M;` is configured in `nginx.conf`.

---

## 9. Pre-Flight Deployment Checklist

- [x] Strict `.gitignore` active (no `.env`, `.db`, or `.mp4` committed).
- [x] Empty storage directories protected with `.gitkeep` files.
- [x] Configuration templates created (`backend/.env.example`, `frontend/.env.example`).
- [x] Vercel SPA routing configured (`frontend/vercel.json`).
- [x] Frontend API URL dynamically configurable via `VITE_API_BASE_URL`.
- [x] Dynamic cloud `$PORT` supported in `backend/run.py`.
- [x] Configurable `CORS_ORIGINS` supported in `backend/app/config.py`.
- [x] 500 MB video upload limit and filename path sanitization verified.
- [x] Frontend successfully compiles without errors (`npm run build`).
- [x] Master test suite verified (all 41 tests passing).
- [ ] User confirmed GitHub remote URL.
- [ ] User ran `git push -u origin main`.
- [ ] Vercel project imported and deployed.
- [ ] Backend hosted and `CORS_ORIGINS` matched.

---
*SafeSite AI is ready for production cloud deployment.*
