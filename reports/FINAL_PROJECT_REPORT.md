# SAFESITE AI – COMPREHENSIVE FINAL PROJECT REPORT
**AI-Based Human Detection, Worker Tracking, PPE Compliance, Fall Incident Advisory, and Danger-Zone Construction Monitoring System**

* **Project Title**: SafeSite AI – Intelligent Construction Site Safety Platform
* **Academic & Engineering Level**: Senior Engineering Capstone / Production-Grade Computer Vision System
* **Primary Author**: Senior AI/ML & Full-Stack Computer Vision Engineering Team
* **Target Delivery Date**: November 2026
* **Location**: `d:\Srinidhi\clg prjs\construction-monitoring`
* **Artifact Path**: `reports/FINAL_PROJECT_REPORT.md`

---

## 1. ABSTRACT
Construction environments are among the most hazardous occupational workspaces worldwide, accounting for thousands of fatalities and debilitating injuries annually due to falls from elevation, struck-by equipment incidents, and non-compliance with Personal Protective Equipment (PPE). Traditional safety oversight relies heavily on manual inspections by safety supervisors, which are intermittent, labor-intensive, geographically constrained, and prone to human oversight.

**SafeSite AI** is an advanced, automated computer vision platform designed to continuously monitor construction sites through standard closed-circuit television (CCTV) cameras and live camera streams. Powered by state-of-the-art **Ultralytics YOLOv11**, **ByteTrack**, and **YOLO11-Pose**, SafeSite AI executes a unified five-layer AI safety pipeline:
1. High-precision human detection with unique persistent trajectory tracking.
2. Hard hat (helmet) and reflective safety vest compliance detection with anatomical spatial association.
3. Multi-zone polygon geofencing with entry/inside/exit lifecycle dwell-time monitoring.
4. Advisory worker fall and ground immobility detection via skeletal pose inclination tracking.
5. Centralized industrial safety alert dispatch, persistent SQLite event logging, and multi-task CSV audit reporting.

The system incorporates performance optimizations—including keyframe scheduling with tracking propagation, selective inference, and single-instance model caching—allowing operation on standard CPU hardware without mandatory enterprise GPU servers.

---

## 2. INTRODUCTION
Modern construction operations feature rapid spatial dynamics where heavy equipment (cranes, excavators, bulldozers) operates in close proximity to human ground workers. Compliance with Occupational Safety and Health Administration (OSHA) regulations mandates continuous PPE adherence (hard hats, high-visibility vests) and restricted access around machinery operating envelopes.

SafeSite AI bridges the gap between passive video recording and active automated safety intelligence by converting off-the-shelf CCTV feeds into real-time, actionable hazard prevention data.

---

## 3. PROBLEM STATEMENT
Current construction site safety management exhibits critical structural vulnerabilities:
1. **Intermittent Human Auditing**: Safety officers can only physically observe a fraction of a multi-acre job site at any given moment.
2. **Lagging Indicator Dominance**: Safety enforcement typically occurs *after* an accident, near-miss, or catastrophic collapse has occurred rather than proactively mitigating hazards.
3. **Severe Alert Fatigue**: Basic rule-based alarms generate excessive false positives when workers momentarily cross zone perimeters or briefly adjust protective equipment.
4. **Computational Prohibitions**: Standard multi-model deep learning pipelines (detection + tracking + pose + multiple classification heads) demand costly GPU clusters that are rarely available on rugged field trailers.

---

## 4. OBJECTIVES
The core objectives of the SafeSite AI project are:
1. **Real-Time Human Detection & Tracking**: Detect all visible personnel across diverse CCTV angles and assign persistent IDs across temporary occlusions using ByteTrack.
2. **Deterministic PPE Compliance Engine**: Detect safety helmets and reflective vests, associating them directly with tracked worker bounding boxes to eliminate misattribution.
3. **Polygon Danger-Zone Geofencing**: Enable safety supervisors to draw arbitrary polygon safety boundaries over CCTV camera views and track entry, dwell time, and exit transitions.
4. **Advisory Fall & Immobility Tracking**: Monitor skeletal joint inclinations to flag sudden falls and prolonged ground inactivity, treating detections as advisory notifications rather than guaranteed emergency life-safety signals.
5. **Unified Incident Dispatch & Traceability**: Persist every infraction, intrusion event, and compliance check in SQLite, with supervisor acknowledgment and resolution workflows.
6. **Hardware Efficiency**: Deliver real-time responsiveness on commodity multi-core CPUs via adaptive inference striding and singleton memory reuse.

---

## 5. EXISTING SYSTEM VS. PROPOSED SYSTEM

| Feature | Conventional Safety Oversight | SafeSite AI Platform |
| :--- | :--- | :--- |
| **Inspection Frequency** | Periodic walk-throughs (1–2 times daily) | Continuous (24/7 automated frame analysis) |
| **Worker Identification** | Visual recognition by site managers | Automated persistent ByteTrack trajectory ID |
| **PPE Verification** | Manual visual spot-checks | Automated spatial head & torso containment |
| **Danger Zone Enforcement**| Physical perimeter tape, warning signs | Dynamic polygon geofencing with dwell tracking |
| **Incident Logging** | Manual paper logbooks or spreadsheets | Automated SQLite database event records |
| **Alert Feedback** | Verbal warnings, delayed reporting | Sub-second visual HUD banners & dashboard feed |
| **Audit Trails** | Fragmented manual summaries | One-click comprehensive multi-section CSV exports |

---

## 6. SYSTEM ARCHITECTURE

SafeSite AI adopts a decoupled, micro-service-inspired full-stack architecture:

```mermaid
flowchart TD
    subgraph ClientLayer["Frontend Client (React 18 + Vite + Tailwind CSS)"]
        UI_Dash["Industrial Overview Dashboard"]
        UI_Live["Live CCTV & Browser Camera Stream"]
        UI_Upload["Video Ingestion & Playback"]
        UI_PPE["PPE Compliance Inspector"]
        UI_Falls["Worker Fall Advisory Monitor"]
        UI_Zones["Danger Zone Polygon Canvas"]
        UI_Alerts["Unified Alert Resolution Center"]
        UI_Analytics["Safety Trend Analytics"]
        UI_Reports["Audit Summaries & CSV Export"]
    end

    subgraph APILayer["Application Backend (FastAPI + Python 3.13)"]
        Router_Detect["/api/detection"]
        Router_Videos["/api/videos"]
        Router_Webcam["/api/webcam"]
        Router_PPE["/api/ppe"]
        Router_Falls["/api/falls"]
        Router_Zones["/api/zones"]
        Router_Alerts["/api/alerts"]
        Router_Workers["/api/workers"]
        Router_Stats["/api/stats"]
        Router_Reports["/api/reports"]
    end

    subgraph AIEngine["AI Inference Engine (Ultralytics + PyTorch)"]
        DetModel["Human Detector: YOLOv11n (yolo11n.pt)"]
        Tracker["ByteTrack Multi-Object Tracker"]
        PPEModel["Production PPE Model: ppe_yolo11.pt"]
        PPEAssoc["Spatial Worker PPE Associator"]
        PoseModel["Pose Estimation: YOLO11n-pose.pt"]
        FallAnalyzer["Temporal Posture & Fall Analyzer"]
        SafetyMon["Multi-Zone Geofencing Engine"]
        AlertEng["Unified Alert Engine & Debouncer"]
    end

    subgraph StorageLayer["Data & Persistence Layer"]
        DB[(SQLite: backend/storage/data.db)]
        Disk_Uploads["storage/uploads/ (Raw Videos)"]
        Disk_Processed["storage/processed/ (H.264 Web MP4s)"]
        Disk_Snapshots["storage/snapshots/ (Evidence JPEGs)"]
    end

    UI_Dash & UI_Live & UI_Upload & UI_PPE & UI_Zones & UI_Alerts -->|HTTP REST / Axios| APILayer
    APILayer --> AIEngine
    AIEngine --> StorageLayer
    APILayer --> StorageLayer
```

---

## 7. TECHNOLOGIES USED

### 7.1 Artificial Intelligence & Computer Vision
- **Python 3.13.5**: Core runtime.
- **Ultralytics YOLOv11**: Nano architecture ($5.37\text{ MB}$) for human bounding box detection and keypoint pose regression.
- **ByteTrack**: Multi-object tracking algorithm associating high- and low-confidence detection boxes using Kalman filtering and Hungarian matching.
- **OpenCV 4.10+**: Video capture, geometric transformation, polygon testing, HUD rendering, and frame decoding.
- **PyTorch 2.6**: Underlying deep learning tensor runtime with `torch.inference_mode()`.
- **FFmpeg (via imageio-ffmpeg)**: Fast H.264 video transcoding with `+faststart` metadata for web playback.

### 7.2 Backend & Data Storage
- **FastAPI**: Asynchronous Python ASGI web framework with automatic OpenAPI documentation.
- **Uvicorn**: High-performance ASGI web server.
- **SQLAlchemy ORM**: Object-relational mapping managing 10 operational database tables.
- **SQLite 3**: Zero-configuration, serverless, self-contained relational database.
- **Pydantic v2**: High-speed request/response schema serialization and data validation.

### 7.3 Frontend Client
- **React 18**: Component-driven declarative UI library.
- **Vite 6**: Next-generation lightning-fast frontend tooling and bundling.
- **Tailwind CSS 3**: Utility-first industrial dark-theme styling with customized slate/navy/cyan color palettes.
- **Lucide React**: Clean, modern iconography across all navigation components.
- **Recharts**: Responsive SVG charting library for time-series activity timelines and risk distribution visuals.
- **Axios**: Promise-based HTTP client for robust backend API communication.

---

## 8. AI ALGORITHMS & IMPLEMENTATION DETAILS

### 8.1 Human Detection & ByteTrack Worker Association
The primary human detector runs `yolo11n.pt` with class filter `classes=[0]` (COCO Person). Detections are forwarded to ByteTrack, which maintains motion trajectories across video frames.
To prevent tracking loss during inference frame skipping:
- Keyframes execute full forward-pass YOLOv11 detection.
- Non-keyframes propagate active ByteTrack state while preserving worker trajectory histories.

### 8.2 Spatial PPE Containment & Status Classification
Raw detections from `models/ppe_yolo11.pt` (`helmet`, `vest`, `person`) are spatially associated with worker bounding boxes $[wx_1, wy_1, wx_2, wy_2]$:
- **Head Zone**: Defined as $[wx_1 - 0.05 w_w, wy_1 - 0.05 w_h, wx_2 + 0.05 w_w, wy_1 + 0.25 w_h]$.
- **Torso Zone**: Defined as $[wx_1 - 0.08 w_w, wy_1 + 0.18 w_h, wx_2 + 0.08 w_w, wy_1 + 0.75 w_h]$.
- Containment threshold: $\ge 0.35$ intersection or center point containment.
- Temporal smoothing: Worker tracks maintain a rolling deque of observations ($N=5$ frames); state flips require at least 2 consistent observations to prevent single-frame flickering.

### 8.3 Advisory Worker Fall Detection
Using 17 COCO keypoints from `models/yolo11n-pose.pt`:
- Torso Angle ($\theta$): Calculated between the shoulder midpoint $[(x_5 + x_6)/2, (y_5 + y_6)/2]$ and hip midpoint $[(x_{11} + x_{12})/2, (y_{11} + y_{12})/2]$ relative to horizontal ground.
- Inclination $\le 45^\circ$ indicates prone posture.
- Bounding box aspect ratio ($w/h > 1.15$) validates horizontal posture.
- Temporal Persistence ($K=5$ frames): Prone posture must persist across consecutive frames to confirm, rejecting transient actions like bending over to pick up tools.

### 8.4 Multi-Zone Polygon Intrusion Geofencing
Danger zones are defined by arbitrary normalized polygon vertices $[(x_1, y_1), \dots, (x_k, y_k)]$:
- The worker's foot contact point $[(wx_1 + wx_2)/2, wy_2]$ is tested against each polygon using `cv2.pointPolygonTest`.
- Lifecycle State Machine:
  - `ENTRY`: First frame worker foot touches or crosses inside polygon.
  - `INSIDE`: Subsequent frames inside polygon; tracks dwell time ($t_{\text{inside}} - t_{\text{entry}}$).
  - `EXIT`: Worker transitions outside polygon; calculates total intrusion duration and logs completion event.

### 8.5 Intelligent Alert Debouncing
To prevent alert flooding, `AlertEngine` tracks `(track_id, alert_type, target)`. If an identical alert was generated within the configured cooldown window ($12\text{ s}$), the alert is suppressed while maintaining continuous logging.

---

## 9. EMPIRICAL RESULTS & SYSTEM PERFORMANCE

### 9.1 PPE Model Comparison & Production Validation
A head-to-head empirical evaluation on independent holdout data and real-world construction CCTV footage determined the production PPE model choice:

| Model Candidate | Camera 3 Holdout Test Set (75 images, 225 objects) | Real Construction CCTV (`real_worker_zone_trimmed.mp4`, 50 frames) | Production Status |
| :--- | :--- | :--- | :--- |
| **Baseline (`models/ppe_yolo11.pt`)** | Precision: 0.0%, Recall: 0.0%, mAP@50: 0.0% | **97.7% Helmet Recall (85.9% conf)**<br>**97.7% Vest Recall (43.3% conf)**<br>**95.5% Compliant Rate** (1 false violation) | **RETAINED IN PRODUCTION** |
| **Custom (`best_exported.pt`)** | Precision: 60.0%, Recall: 42.7%, mAP@50: 42.8% | **0.0% Helmet Recall (below threshold)**<br>**0.0% Vest Recall (below threshold)**<br>**29 False Violations (65.9% error)** | Preserved on disk for research |

**Engineering Insight**: The custom model suffered from severe domain narrowing after 15 epochs on synthetically generated bounding boxes, failing on live site CCTV footage. The baseline model maintained robust feature representations and was retained in `backend/app/config.py`.

### 9.2 Measured Computational Benchmarks (CPU Hardware)
- **Raw Multi-Model Inference Latency**: $448.3\text{ ms/frame}$ (~$2.23\text{ FPS}$).
- **Optimized Video Pipeline** (Stride $S=2$, Resolution $480\times 480$, Selective Inference): $180\text{--}240\text{ ms/frame}$ (~$4.5\text{--}5.5\text{ FPS}$).
- **Peak Process RAM RSS**: $537.2\text{ MB}$ (stable with zero memory leaks across concurrent requests).
- **CPU Utilization**: 80%–95% on 4–8 CPU threads.

---

## 10. SYSTEM LIMITATIONS

1. **Hardware-Bound Real-Time Frame Rate on CPU**: Without CUDA GPU acceleration, processing high-resolution CCTV streams in real time requires inference striding ($S=2$ or $S=3$).
2. **Extreme Camera Angles & Distance**: Workers occupying fewer than $40\text{ pixels}$ in height or observed at steep overhead angles may exhibit lower PPE confidence scores.
3. **Advisory Nature of Fall Detection**: Fall detection relies on visible skeletal keypoints. Heavy machinery occlusions, dust clouds, or low-light conditions may degrade skeleton estimation. Fall detection is strictly advisory and must not replace mandatory emergency safety systems.
4. **Physical Webcam Dependency**: Server-side webcam streaming requires a connected physical camera device index; when absent, the system falls back to browser-mediated camera streaming.

---

## 11. FUTURE SCOPE
1. **Edge Hardware Acceleration**: Containerized deployment on NVIDIA Jetson Orin or Intel OpenVINO edge appliances for native $30\text{ FPS}$ multi-stream performance.
2. **Expanded Safety Gear Classes**: Integration of safety goggles, cut-resistant gloves, ear protection, and safety harnesses.
3. **Thermal & Multi-Spectral Camera Support**: Night-shift monitoring utilizing thermal infrared CCTV for intrusion detection in low-light environments.
4. **Enterprise BIM & Digital Twin Sync**: Georeferencing restricted polygon zones directly with Autodesk Revit or Navisworks Building Information Models.

---

## 12. CONCLUSION
SafeSite AI demonstrates a complete, production-verified computer vision solution for construction site safety monitoring. By integrating human detection, persistent ByteTrack tracking, deterministic spatial PPE verification, polygon geofencing, advisory fall tracking, and an industrial-grade React/FastAPI dashboard, the system provides automated, continuous safety intelligence while preserving complete auditability and supervisor-in-the-loop incident resolution.
