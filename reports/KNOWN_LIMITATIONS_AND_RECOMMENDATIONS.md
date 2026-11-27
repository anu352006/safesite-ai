# SafeSite AI — Known Limitations, Environmental Guidelines & Recommended Improvements

**Audit Date:** November 27, 2026  
**System:** SafeSite AI Safety Monitoring Engine  
**Document Type:** Technical Governance, Deployment Guidelines & Engineering Roadmap  

---

## 1. Test Methodology & Media Attribution Transparency

To ensure absolute scientific honesty and avoid metric fabrication, all testing and benchmarking conducted in this validation phase are strictly categorized into three distinct classes:

| Test Category | Media Source & Description | Purpose in Validation Phase |
| :--- | :--- | :--- |
| **Real CCTV Footage** | `real_worker_zone_trimmed.mp4` ($1920\times1080$), `real_cctv_people.mp4` ($768\times432$), `real_single_person_cctv.mp4` ($768\times432$) | Real-world pipeline throughput, ByteTrack identity stability, actual vest confidence variance, and database ingestion under real industrial lighting. |
| **Labeled Benchmark Tests** | Stratified Multi-Camera Dataset (`training/data/` across Camera 1, Camera 2, Camera 3) | Precision, Recall, mAP@50, mAP@50-95, confusion matrices, and custom fine-tuning evaluation under zero-data-leakage constraints. |
| **Synthetic Analytical Tests** | `eval_fall_matrix.py` (Geometric skeletal coordinate generation) and `eval_danger_zones_stress.py` (Polygon boundary precision math) | Exhaustive, deterministic edge-case verification: sub-pixel polygon boundaries, simultaneous multi-worker intrusions, and the 9-activity fall/non-fall posture matrix. |

---

## 2. Known Technical & Environmental Limitations

### Limitation 1: Pure CPU Latency & Single-Stream Throughput
- **Observation:** On host CPU hardware (11th Gen Intel Core i5 with 8 threads), running three deep neural networks sequentially (`yolo11n.pt` + `ppe_yolo11.pt` + `yolo11n-pose.pt`) yields **$2.23 - 2.46\text{ FPS}$** ($\approx 407 - 448\text{ ms}$ per frame).
- **Impact:** Offline CCTV batch video processing is fully functional and stable; however, multi-camera live 30 FPS RTSP streaming requires GPU acceleration.

### Limitation 2: Resolution Limits on Distant Small Targets
- **Observation:** In elevated wide-angle surveillance footage (Camera 3, $768\times432$), workers standing far from the camera subtend bounding box heights $< 25$ pixels.
- **Impact:** While primary human detection identifies the person, individual safety helmets ($< 6\text{px}$) and vest retroreflective stripes are below the Nyquist resolution required for high-confidence feature extraction.

### Limitation 3: Sensor Edge Clipping of Torso Vests
- **Observation:** When workers enter or exit along the camera sensor boundary (e.g. frame bottom at $y = 1080$), vests are clipped by the frame border, causing raw detection confidence to dip to $\sim 0.22 - 0.45$.
- **Mitigation:** SafeSite AI incorporates temporal smoothing ($K=8$ sliding window) and spatial head/torso ROI association to mitigate spurious violation alerts.

### Limitation 4: Extreme Overhead Camera Vantage Angles ($> 70^\circ$)
- **Observation:** When cameras are mounted directly overhead looking vertically downward (nadir view), human bodies undergo severe perspective foreshortening. The vertical torso vector collapses to a near-zero length, making tilt angle differentiation more challenging.
- **Guideline:** Fixed CCTV cameras should be mounted at an elevation angle of **$25^\circ - 45^\circ$** from horizontal.

### Limitation 5: Single-Camera Tracking Domain (No Cross-Camera ReID)
- **Observation:** ByteTrack maintains unique IDs within the visual field of a single camera. If a worker leaves Camera 1 and enters Camera 2, a new tracking ID is assigned.
- **Status:** Cross-camera deep feature Re-Identification (ReID) is outside the scope of single-stream tracking and is documented below as a recommended future phase.

---

## 3. Regulatory & Compliance Standards Statement

> [!WARNING]
> ### OSHA & Regulatory Compliance Disclaimer
> 1. **Visual Assistance Only:** SafeSite AI is an AI-powered visual assistance and decision-support tool. It is designed to assist site safety managers, superintendents, and control room operators by flagging potential hazards in real time.
> 2. **No Autonomous Certification:** SafeSite AI does **not** claim official OSHA, ISO 45001, or governmental regulatory certification.
> 3. **Human-in-the-Loop Requirement:** All automated alerts (PPE violations, danger-zone breaches, and potential fall incidents) must be visually reviewed and verified by a qualified human safety officer before any disciplinary, corrective, or regulatory enforcement action is initiated.
> 4. **No Replacement for Mechanical Safeguards:** The system is an observational monitoring platform and cannot physically prevent falls or equipment collisions. It is never a substitute for physical guardrails, safety harnesses, tethering, or certified equipment spotters.

---

## 4. Recommended System Improvements & Engineering Roadmap

### Recommendation 1: GPU Acceleration with TensorRT (Phase Next)
- **Action:** Deploy on NVIDIA hardware (e.g., NVIDIA RTX 4060, RTX A4000, or Jetson Orin Industrial).
- **Optimization:** Convert PyTorch `.pt` models to **TensorRT FP16 / INT8 engines** (`yolo export format=engine half=True`).
- **Target Performance:**
  - `yolo11n.engine`: $\sim 2.8\text{ ms}$
  - `ppe_yolo11.engine`: $\sim 4.5\text{ ms}$
  - `yolo11n-pose.engine`: $\sim 4.2\text{ ms}$
  - **Estimated Throughput:** $> 85\text{ FPS}$ on a single GPU, enabling **4 simultaneous 1080p 20 FPS RTSP streams** on one edge device.

### Recommendation 2: Deep Appearance Re-Identification (Cross-Camera ReID)
- **Action:** Integrate an OSNet or FastReID lightweight feature extractor into `TrackedPerson` management.
- **Benefit:** When a worker walks from the Crane Zone camera to the Fabrication Yard camera, their visual feature vector re-identifies them, preserving unified risk profiling and cumulative dwell telemetry across the entire construction site.

### Recommendation 3: Camera Extrinsics & Ground-Plane Homography
- **Action:** Implement a 4-point ground-plane calibration tool in the frontend `RestrictedZonesPage.jsx`.
- **Benefit:** Maps image pixel coordinates directly to real-world metric distances (meters), enabling true physical speed calculation ($\text{km/h}$), accurate proximity warnings to moving machinery, and exact zone area measurements.

### Recommendation 4: Camera Hardware & Optical Specifications for Industrial Deployment
For new CCTV installations on industrial construction sites, the following optical specifications are recommended:
- **Sensor Resolution:** $4\text{K}$ ($3840 \times 2160$) or minimum $1080\text{p}$ ($1920 \times 1080$).
- **Optical Zoom:** $4\times - 12\times$ motorized varifocal lens to ensure workers at $> 30\text{m}$ distance have at least $80\text{px}$ vertical height.
- **Lighting / Night Vision:** High-output IR illumination ($850\text{nm}$) or ColorVu / Full-Color low-light sensors for night-shift safety monitoring.
- **Mounting Height:** $4.5 - 7.5\text{ meters}$ above ground plane with a $30^\circ - 40^\circ$ downward depression angle.
