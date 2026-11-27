# SAFESITE AI – INSTALLATION AND USER GUIDE
**Complete Setup, Execution, Operation, and Troubleshooting Manual**

* **Product**: SafeSite AI – Construction Site Safety Monitoring Platform
* **Version**: 1.0.0
* **Target Audience**: Safety Officers, Construction Project Managers, AI/Systems Engineers
* **Artifact Path**: `reports/INSTALLATION_AND_USER_GUIDE.md`

---

## 1. SYSTEM PREREQUISITES

### 1.1 Hardware Specifications
- **Processor (CPU)**: 4-Core Intel Core i5 / AMD Ryzen 5 or higher (Intel Core i7/i9 or Ryzen 7 recommended).
- **RAM**: Minimum 8 GB (16 GB recommended for high-resolution video streams).
- **Storage**: At least 5 GB available free disk space for models, database records, and processed video storage.
- **Operating System**: Windows 10/11 (64-bit), Linux Ubuntu 20.04+, or macOS.
- **Display Resolution**: $1920 \times 1080$ Full HD recommended for optimal multi-panel dashboard visualization.

### 1.2 Software Dependencies
- **Python**: Version 3.10, 3.11, 3.12, or 3.13 (verified on Python 3.13.5).
- **Node.js**: Version 18.0.0 or higher with `npm` (verified on Node.js v20+ / npm 10.9.2).
- **Web Browser**: Google Chrome, Microsoft Edge, Mozilla Firefox, or Brave (modern Evergreen browser with HTML5 video support).

---

## 2. INSTALLATION & SETUP

### Step 1: Open Terminal in Project Directory
Navigate to the root project workspace:
```powershell
cd "d:\Srinidhi\clg prjs\construction-monitoring"
```

### Step 2: Install Python Backend Dependencies
Install the required computer vision, deep learning, web, and database libraries:
```powershell
pip install -r backend/requirements.txt
```

Key packages installed:
- `fastapi`, `uvicorn[standard]`, `pydantic`
- `torch`, `torchvision`, `ultralytics`
- `opencv-python-headless` (or `opencv-python`)
- `sqlalchemy`, `imageio-ffmpeg`
- `requests`, `numpy`, `python-multipart`

### Step 3: Verify AI Model Weights
Ensure the required pretrained model files exist in `models/`:
- `models/yolo11n.pt` (Human detection & ByteTrack tracking, 5.37 MB)
- `models/ppe_yolo11.pt` (Production PPE detection model, 5.37 MB)
- `models/yolo11n-pose.pt` (Skeletal pose estimation, 6.25 MB)

*(If any model is missing, it will automatically download from Ultralytics on first run).*

### Step 4: Install Frontend Node Modules
Navigate to `frontend/` and install npm packages:
```powershell
cd frontend
npm install
cd ..
```

---

## 3. STARTING THE PLATFORM

### Method A: One-Click Startup (Recommended for Windows)
Simply double-click or run the master startup batch script:
```powershell
.\start_all.bat
```
What this does:
1. Runs pre-flight environment checks for Python and Node.js.
2. Checks whether ports 8000 and 5173 are already listening to avoid duplicate processes.
3. Spawns the FastAPI backend server on `http://localhost:8000`.
4. Spawns the React/Vite development server on `http://localhost:5173`.
5. Automatically opens your default browser to `http://localhost:5173`.

---

### Method B: Manual Startup via Two Separate Consoles

#### Terminal 1 — Backend (FastAPI):
```powershell
cd "d:\Srinidhi\clg prjs\construction-monitoring\backend"
python run.py
```
*Backend URL*: `http://localhost:8000`  
*Interactive Swagger Documentation*: `http://localhost:8000/docs`

#### Terminal 2 — Frontend (React + Vite):
```powershell
cd "d:\Srinidhi\clg prjs\construction-monitoring\frontend"
npm run dev
```
*Frontend URL*: `http://localhost:5173`

---

## 4. USER GUIDE: OPERATING SAFESITE AI

### 4.1 Page 1: Overview Dashboard (`/`)
- **Key Performance Indicators (KPIs)**:
  - **Total Workers Detected**: Cumulative unique workers tracked across all sessions.
  - **Active Workers**: People currently in frame or active in the last 2 minutes.
  - **Danger Zone Intrusions**: Count of unauthorized entries into high-risk geofenced areas.
  - **PPE Compliance Rate**: Real-time percentage of compliant worker-frames.
- **Activity Timeline Chart**: Hourly distribution of site activity and incident spikes.
- **Live Incidents Ticker**: Most recent high-severity alerts with single-click acknowledgment.
- **Worker Risk Registry**: Top active workers with risk grade indicators (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).

---

### 4.2 Page 2: Live CCTV Stream & Webcam (`/live`)
SafeSite AI provides two flexible real-time monitoring modes:
1. **Server Webcam Mode (Physical Hardware)**:
   - Select camera device index (0 for default built-in/USB webcam, 1 for external CCTV capture card).
   - Click **Start Hardware Stream**.
   - If no physical camera is attached, the system displays a clear notification to switch to Browser Camera mode.
2. **Browser Camera Mode (Zero-Driver Client Streaming)**:
   - Click **Start Browser Camera**.
   - Your web browser prompts for camera access.
   - Live frames are streamed via HTTP POST to `/api/detection/frame`, annotated with bounding boxes, ByteTrack tracking IDs, and zone polygon overlays in real time.

---

### 4.3 Page 3: CCTV Video Ingestion & Playback (`/upload`)
1. Click **Choose Video File** or drag and drop CCTV footage (`.mp4`, `.avi`, `.mov`, `.mkv`, `.webm`).
2. Adjust the **Detection Confidence Threshold** slider (default: `0.35`).
3. Click **Upload & Process CCTV Video**.
4. The system executes background processing while you freely navigate other dashboard pages.
5. Watch the real-time progress bar (0% $\to$ 100%).
6. Upon completion:
   - Click the video card to play the processed video directly inside your browser.
   - Click **Download Processed Video** to save the watermarked, annotated H.264 file with 5-color HUD banner.

---

### 4.4 Page 4: PPE Compliance Engine (`/ppe`)
- **Compliance Telemetry**: View total PPE audits, compliant checks, open violations, and missing helmet/vest counters.
- **Still Photo Instant Inspector**:
  - Upload a high-resolution site photo (`.jpg`, `.png`).
  - Click **Run PPE Safety Inspection**.
  - Review annotated output showing worker bounding boxes, head/torso sub-badges (`[H:OK]`, `[V:NO]`), and confidence percentages.
- **Violations Feed**: Filter chronological violations by resolution status (`OPEN`, `RESOLVED`) and severity (`WARNING`, `DANGER`).

---

### 4.5 Page 5: Worker Fall Detection (`/falls`)
- **Advisory Posture Feed**: Chronological list of detected fall candidates and ground immobility events.
- **Torso Angle Telemetry**: Review measured torso inclination (degrees relative to ground) and fall confidence scores.
- **Supervisor Verification Workflow**:
  - Click **Verify & Resolve** on any open incident.
  - Enter the Safety Supervisor's name and verification notes (e.g., *"Worker tripped over conduit, uninjured, area cleared"*).
  - Click **Confirm Resolution** to close the incident across the platform.

---

### 4.6 Page 6: Danger & Hazard Zones (`/zones`)
1. **Interactive Polygon Canvas**:
   - Select a background reference frame from uploaded CCTV videos.
   - Click **Draw New Zone**.
   - Click on the video frame to place at least 3 polygon boundary points.
   - Enter Zone Name (e.g., *"Excavation Trench 4"*), Hazard Type (Crane, Excavation, Machinery, Restricted), Severity level, and Color.
   - Click **Save Danger Zone**.
2. **Intrusion Lifecycle Event Log**:
   - Review chronological `ENTRY`, `INSIDE` (with dwell times in seconds), and `EXIT` events.

---

### 4.7 Page 7: Unified Alert Center (`/alerts`)
- **Multi-Dimensional Filters**: Filter alerts by Severity (`CRITICAL`, `DANGER`, `WARNING`), Category (Zone Intrusion, PPE Violation, Fall Incident), or Resolution Status (`OPEN`, `ACKNOWLEDGED`, `RESOLVED`).
- **Acknowledge Alert**: Acknowledges active alarms to silence repeated supervisor alerts.
- **Resolve Incident**: Opens modal to log supervisor sign-off, timestamp, and remedial notes.

---

### 4.8 Page 8: Safety Analytics & Trends (`/analytics`)
- **Site Activity Trends**: Visualizes worker density versus safety violations over time.
- **Danger Zone Distribution**: Identifies which site locations generate the most frequent intrusions.
- **Hourly Risk Curve**: Highlights peak shift hours with elevated safety infractions.
- **Tracked Workers Summary**: Table listing all worker IDs, total exposure time, max detection confidence, and violation tallies.

---

### 4.9 Page 9: Compliance Reports & Export (`/reports`)
- **Consolidated Executive Safety Summary**: High-level KPI metrics ready for safety committee presentations.
- **One-Click CSV Export**:
  - Click **Export Full Safety Audit (CSV)**.
  - Downloads a structured multi-section CSV report containing:
    1. Unified Safety Alerts Log
    2. PPE Safety Infractions Log
    3. Worker Fall & Posture Incidents Log
    4. Danger Zone Intrusion Lifecycle Events
    5. Worker Safety Risk Profiles
    6. Processed CCTV Footage Summary

---

## 5. TROUBLESHOOTING & FAQ

### Q1: The browser shows "Failed to connect to backend server" on the dashboard.
- **Cause**: The FastAPI backend is not running or crashed.
- **Solution**: Open terminal, navigate to `backend/`, and run `python run.py`. Check the terminal for missing dependencies or port 8000 conflicts.

### Q2: Port 8000 or Port 5173 is already in use.
- **Cause**: An earlier session of FastAPI or Vite is still running in the background.
- **Solution**: Open PowerShell and run:
  ```powershell
  # Find PID using port 8000
  netstat -ano | findstr :8000
  # Terminate PID
  Stop-Process -Id <PID> -Force
  ```

### Q3: Server Webcam shows "Camera index 0 is unavailable".
- **Cause**: No physical webcam is plugged into the computer, or another application (Zoom, Teams) is locking camera access.
- **Solution**: Either close other camera apps, or switch to **Browser Camera mode** on the Live Monitoring page, which uses your web browser's native camera permissions.

### Q4: Processed video does not play in the browser.
- **Cause**: The video was encoded in raw MJPEG without H.264 web headers.
- **Solution**: SafeSite AI automatically runs FFmpeg (`imageio-ffmpeg`) with `+faststart` to convert all processed videos to standard H.264 `yuv420p`. Ensure `imageio-ffmpeg` is installed (`pip install imageio-ffmpeg`).

### Q5: How do I reset or clear old test records without deleting the database?
- **Solution**: You can delete individual video records from the Video Ingestion page (`/upload`) or individual alerts from the Alert Center (`/alerts`). The system automatically cleans up associated physical files on disk.
