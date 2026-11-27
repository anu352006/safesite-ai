# SAFESITE AI – SYSTEM ARCHITECTURE DOCUMENTATION
**Detailed Technical Specification of Software Modules, Data Flows, and Pipeline Design**

* **System Name**: SafeSite AI – Construction Site Safety Monitoring Platform
* **Version**: 1.0.0 Production Delivery
* **Artifact Path**: `reports/SYSTEM_ARCHITECTURE.md`

---

## 1. HIGH-LEVEL ARCHITECTURE OVERVIEW

SafeSite AI is designed with a layered, decoupled architecture separating user interaction, REST API services, AI model orchestration, and relational data persistence.

```mermaid
graph TD
    Client["React 18 SPA (Vite + Tailwind CSS)"] <-->|JSON REST API & SSE / MJPEG| Backend["FastAPI Backend Application"]
    Backend <-->|SQLAlchemy ORM| DB[(SQLite Database: data.db)]
    Backend <-->|Local File Storage| Storage["Storage: uploads/, processed/, snapshots/"]
    Backend -->|Model Inference| AI_Pipelines["AI Multi-Task Safety Pipeline"]
    
    subgraph AI_Pipelines
        Det["YOLOv11 Human Detector (yolo11n.pt)"]
        Track["ByteTrack Multi-Object Tracker"]
        PPE["YOLOv11 PPE Detector (ppe_yolo11.pt)"]
        Assoc["Spatial PPE Associator Engine"]
        Pose["YOLO11 Pose Estimation (yolo11n-pose.pt)"]
        Fall["Temporal Posture & Fall Analyzer"]
        Zones["SafetyMonitor Polygon Geofencing"]
        Alerts["Unified Alert Engine & Debouncer"]
    end
```

---

## 2. FRONTEND ARCHITECTURE

The frontend is a single-page application (SPA) built with React 18, Vite 6, and Tailwind CSS. It communicates asynchronously with the FastAPI backend via Axios.

### 2.1 Component & Page Hierarchy
```
frontend/src/
├── App.jsx                     # Root component, global routing, alert poller
├── main.jsx                    # React DOM entry point
├── index.css                   # Tailwind CSS utilities and custom themes
├── components/
│   ├── Header.jsx              # Top app bar with page title, status, refresh
│   ├── Sidebar.jsx             # Navigation menu, brand badge, live alert counter
│   ├── StatCard.jsx            # Reusable metric card with icons and trends
│   └── ZoneCanvas.jsx          # Interactive polygon drawing canvas over video
├── pages/
│   ├── DashboardPage.jsx       # Real-time multi-task overview & KPI widgets
│   ├── LiveMonitoringPage.jsx  # Live CCTV hardware stream & browser camera
│   ├── VideoUploadPage.jsx     # CCTV video ingestion & HTML5 playback
│   ├── PPEMonitoringPage.jsx   # Dedicated PPE compliance inspector & image test
│   ├── FallDetectionPage.jsx   # Worker fall incidents & verification workflow
│   ├── RestrictedZonesPage.jsx # Polygon zone manager & intrusion event log
│   ├── SafetyAlertsPage.jsx    # Unified alert feed with supervisor resolution
│   ├── AnalyticsPage.jsx       # Time-series activity, hours & risk profiles
│   └── ReportsPage.jsx         # Executive audit summary & CSV export button
└── services/
    └── api.js                  # Centralized Axios client & typed API calls
```

### 2.2 Design System & Theming
- **Theme**: Industrial Mission-Control Dark Theme.
- **Base Background**: Navy Deep Slate (`bg-navy-950: #0a0e17`, `bg-navy-900: #0f172a`).
- **Surface Panels**: Slate with subtle cyan/slate borders (`border-navy-800: #1e293b`).
- **Semantic Accents**:
  - `Cyan (#06b6d4)`: General active state, tracking IDs, telemetry.
  - `Emerald (#10b981)`: Compliant workers, safe conditions, resolved alerts.
  - `Amber (#f59e0b)`: PPE violations, warnings, non-critical hazards.
  - `Rose (#f43f5e)`: Danger zone intrusions, critical emergencies, unacknowledged alerts.
  - `Purple (#a855f7)`: Worker fall incidents and skeletal pose links.

---

## 3. BACKEND ARCHITECTURE

The backend is built with FastAPI and runs on an asynchronous event loop with multi-threaded background workers for video processing.

### 3.1 Directory Structure
```
backend/
├── run.py                      # Application bootstrap & Uvicorn launcher
├── storage/                    # Persistent runtime artifacts
│   ├── data.db                 # SQLite relational database file
│   ├── uploads/                # User-uploaded raw CCTV video files
│   ├── processed/              # H.264 web-compatible processed videos
│   └── snapshots/              # Evidence JPEG snapshots for incidents
└── app/
    ├── main.py                 # FastAPI app definition, CORS, static mounts
    ├── config.py               # Global constants, paths, thresholds, classes
    ├── database.py             # SQLAlchemy engine, session maker, migrations
    ├── models.py               # 10 SQLAlchemy ORM table definitions
    ├── schemas.py              # Pydantic v2 validation models
    ├── ai/                     # Computer vision & deep learning core
    │   ├── detector.py         # YOLOv11 human detection & ByteTrack
    │   ├── ppe_detector.py     # Production PPE model wrapper
    │   ├── ppe_association.py  # Spatial containment & temporal voting
    │   ├── pose_analyzer.py    # Skeletal geometry & torso angles
    │   ├── fall_detector.py    # Posture state machine & fall detection
    │   ├── safety_monitor.py   # Polygon danger zone geofencing
    │   ├── alert_engine.py     # Deduplication, debouncing & profile updates
    │   ├── video_processor.py  # 5-layer multi-task video pipeline & HUD
    │   └── webcam_stream.py    # Hardware OpenCV & browser MJPEG streams
    └── api/                    # REST API route handlers
        ├── routes_detection.py # /api/detection (image & frame analysis)
        ├── routes_videos.py    # /api/videos (upload, status, download)
        ├── routes_webcam.py    # /api/webcam (start, stop, status, stream)
        ├── routes_ppe.py       # /api/ppe (violations, stats, detect-image)
        ├── routes_falls.py     # /api/falls (incidents, resolve, stats)
        ├── routes_zones.py     # /api/zones (CRUD zones & intrusion events)
        ├── routes_alerts.py    # /api/alerts (feed, summary, acknowledge)
        ├── routes_workers.py   # /api/workers (profiles, individual history)
        ├── routes_stats.py     # /api/stats (dashboard KPIs & analytics)
        └── routes_reports.py   # /api/reports (summary & CSV download)
```

### 3.2 Service Lifecycle & Resource Management
1. **Lifespan Context Manager**:
   - On startup: Executes `init_and_migrate_db()`, verifying database schema, applying incremental column migrations, and pre-seeding default industrial danger zones.
   - On shutdown: Closes active OpenCV video capture threads (`WebcamStreamManager.stop()`) and flushes database connections.
2. **Singleton Model Pattern**:
   - `get_detector()`: Caches `YOLOv11Detector`.
   - `get_ppe_detector()`: Caches `PPEDetector` with `models/ppe_yolo11.pt`.
   - `get_fall_detector()`: Caches `FallDetector` with `models/yolo11n-pose.pt`.
   - `get_video_processor()`: Injects cached model singletons into `VideoProcessor`.
   - Memory footprint remains steady at **537.2 MB RSS** regardless of request volume.

---

## 4. AI PROCESSING PIPELINE

The core video processing engine (`VideoProcessor.process_video_file`) executes five coordinated analysis stages per keyframe:

```mermaid
sequenceDiagram
    autonumber
    participant Frame as Input Frame
    participant Det as YOLOv11 Detector
    participant Track as ByteTrack Tracker
    participant Zone as SafetyMonitor (Zones)
    participant PPE as YOLOv11 PPE Detector
    participant Assoc as PPE Spatial Associator
    participant Pose as YOLO11 Pose Detector
    participant Alert as Unified Alert Engine
    participant DB as SQLite Database

    Frame->>Det: Forward pass (Keyframe)
    Det-->>Track: Raw human bounding boxes
    Track-->>Frame: Persistent Track IDs [1, 2, ...]
    
    Track->>Zone: Worker Foot Coordinates [(x, y)]
    Zone->>Zone: Polygon containment check
    Zone-->>Alert: Zone Intrusion Events (ENTRY / INSIDE / EXIT)
    
    Track->>PPE: Crop / Full frame PPE check
    PPE-->>Assoc: Raw boxes (helmet, vest, person)
    Assoc->>Assoc: Head (top 20%) & Torso (20-75%) Containment
    Assoc-->>Alert: PPE Violations (Missing Helmet / Missing Vest)
    
    Track->>Pose: Worker Crops
    Pose-->>Alert: Skeletal angles & Fall Events (Torso angle < 45 deg)
    
    Alert->>Alert: Check Cooldown Debounce (12s window)
    Alert->>DB: Ingest SafetyAlert & Update Worker Profiles
```

### 4.1 Keyframe Scheduling & Inference Stride
To achieve high efficiency on multi-core CPUs:
- **Keyframe ($f \pmod S == 0$, default $S=2$)**: Executes the complete 5-layer pipeline.
- **Inter-Frame ($f \pmod S \ne 0$)**: Skips expensive deep learning forward passes; updates ByteTrack Kalman filter trajectories, draws polygon zone backgrounds, and maintains HUD overlays.
- **Selective Inference**: If no humans are present in the frame, PPE detection and Pose estimation forward passes are completely bypassed.

---

## 5. DATABASE ARCHITECTURE

The database schema is implemented in SQLite 3 via SQLAlchemy ORM across 10 tables:

```mermaid
erDiagram
    VIDEO_RECORDS ||--o{ DETECTION_EVENTS : logs
    VIDEO_RECORDS ||--o{ TRACKED_PERSONS : detects
    VIDEO_RECORDS ||--o{ SAFETY_ALERTS : triggers
    
    RESTRICTED_ZONES ||--o{ ZONE_EVENTS : generates
    RESTRICTED_ZONES ||--o{ SAFETY_ALERTS : monitors
    
    TRACKED_PERSONS ||--|| WORKER_SAFETY_PROFILES : aggregates
    TRACKED_PERSONS ||--o{ PPE_DETECTIONS : tracks
    TRACKED_PERSONS ||--o{ PPE_VIOLATIONS : incurs
    TRACKED_PERSONS ||--o{ FALL_INCIDENTS : suffers
    TRACKED_PERSONS ||--o{ ZONE_EVENTS : commits
    
    VIDEO_RECORDS {
        string id PK
        string filename
        string filepath
        string processed_filepath
        string status
        int progress
        int total_frames
        float duration
        float fps
        int total_unique_people
        int total_violations
        datetime created_at
        datetime completed_at
    }

    RESTRICTED_ZONES {
        int id PK
        string name
        string zone_type
        string severity
        text coordinates
        string color
        int cooldown_seconds
        bool is_active
        datetime created_at
    }

    SAFETY_ALERTS {
        int id PK
        string source_id
        string source_type
        datetime timestamp
        string alert_type
        string zone_name
        int track_id
        float confidence
        string severity
        string snapshot_path
        bool is_acknowledged
        string resolution_status
        datetime resolved_at
        string resolved_by
        text description
    }

    PPE_VIOLATIONS {
        int id PK
        string source_id
        int track_id
        string violation_type
        string severity
        datetime timestamp
        string resolution_status
        datetime resolved_at
        string resolved_by
    }

    FALL_INCIDENTS {
        int id PK
        string source_id
        int track_id
        string incident_category
        float torso_angle
        float fall_score
        string severity
        datetime timestamp
        string resolution_status
        datetime resolved_at
        string resolved_by
    }

    WORKER_SAFETY_PROFILES {
        int id PK
        int track_id UK
        int total_detections
        int compliant_frames
        int violation_frames
        int fall_incidents
        int zone_intrusions
        float compliance_score
        string risk_level
        datetime first_seen
        datetime last_seen
    }
```

---

## 6. VIDEO PROCESSING & TRANSCODING WORKFLOW

When an operator uploads a CCTV video file (`.mp4`, `.avi`, `.mov`, `.mkv`, `.webm`):
1. **Validation & Storage**: Validates file extension, streams in 1 MB chunks to `backend/storage/uploads/<uuid>_<filename>`.
2. **Background Task Execution**: Spawns an asynchronous background thread via FastAPI `BackgroundTasks`.
3. **Multi-Task Video Annotation**:
   - Reads frames via `cv2.VideoCapture`.
   - Annotates worker bounding boxes with tracking IDs and confidence scores.
   - Annotates head/torso sub-badges (`[H:OK] [V:OK]` or `[H:NO] [V:NO]`).
   - Draws danger zone polygons with dynamic intrusion alerts.
   - Overlays top industrial multi-task HUD banner.
   - Writes intermediate frames using OpenCV `cv2.VideoWriter`.
4. **H.264 Browser Transcoding**:
   - Executes FFmpeg via `imageio-ffmpeg`:
     ```bash
     ffmpeg -y -i <temp_path> -vcodec libx264 -pix_fmt yuv420p -preset ultrafast -movflags +faststart <final_path>
     ```
   - Moves `moov` atom to video header (`+faststart`) to guarantee instant web playback in standard HTML5 video elements without preloading entire file.
5. **Database Finalization**:
   - Updates `VideoRecord` to `status="completed"`, `progress=100`, records peak people and violation counts.
   - Cleans up temporary intermediate files.
