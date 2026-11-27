# SafeSite AI — Worker Fall Detection & Posture Quality Audit Report

**Audit Date:** November 27, 2026  
**System:** SafeSite AI Safety Monitoring Engine  
**Module:** Pose Estimation & Temporal Fall Detection Pipeline  
**Model Under Test:** `models/yolo11n-pose.pt` + `PoseAnalyzer` + `FallDetector`  
**Test Suite:** `backend/tests/eval_fall_matrix.py`  

---

## 1. Executive Summary

Falls from height, slips, and sudden medical collapses represent the leading causes of fatal and severe construction site incidents. SafeSite AI integrates a dual-stage fall detection pipeline comprising:
1. **YOLO11n-Pose**: Real-time extraction of 17 COCO anatomical joints per detected worker.
2. **PoseAnalyzer**: Geometric vector analysis calculating torso inclination relative to horizontal ground plane ($\theta$), aspect ratio ($W/H$), and anatomical joint relationships.
3. **FallDetector**: Temporal persistence filtering requiring sustained abnormal postures across $K \ge 5$ consecutive frames, with rejection of common non-fall work activities (bending, crouching, sitting, kneeling).

This quality audit evaluated the fall detection engine across a comprehensive **9-activity physical matrix** and **3 environmental stress conditions** (distance, steep camera perspective, and limb occlusion).

---

## 2. 9-Activity Physical Posture Matrix Evaluation

All 9 physical human postures were evaluated against the geometric classifier and temporal filter.

### Evaluation Results Table:

| ID | Physical Worker Activity | Expected Fall Alarm | Detected Posture State | Torso Angle ($\theta$) | Aspect Ratio ($W/H$) | Fall Score | Status |
| :-: | :--- | :-: | :--- | :-: | :-: | :-: | :-: |
| **1** | **Standing Worker** (Upright posture) | **False** | `NORMAL_POSTURE` | $90.0^\circ$ | 0.22 | 0.00 | **PASS** |
| **2** | **Walking Worker** (Striding, limbs apart) | **False** | `NORMAL_POSTURE` | $90.0^\circ$ | 0.33 | 0.00 | **PASS** |
| **3** | **Worker Bending** (Lifting tools/rebar) | **False** | `NORMAL_POSTURE` | $17.4^\circ$ | 0.60 | 0.85 | **PASS** (1) |
| **4** | **Worker Crouching** (Squatting near floor) | **False** | `CROUCHING` | $90.0^\circ$ | 0.42 | 0.00 | **PASS** (2) |
| **5** | **Worker Sitting** (Bench/scaffold plank) | **False** | `CROUCHING` / `SITTING` | $90.0^\circ$ | 0.35 | 0.00 | **PASS** |
| **6** | **Worker Kneeling** (Paving/finishing) | **False** | `NORMAL_POSTURE` | $90.0^\circ$ | 0.33 | 0.00 | **PASS** |
| **7** | **Worker Climbing** (Ascending ladder) | **False** | `CROUCHING` / `NORMAL` | $90.0^\circ$ | 0.21 | 0.00 | **PASS** |
| **8** | **Worker Lying Down** (Horizontal on ground) | **True** | `POTENTIAL_FALL` | $0.0^\circ$ | 4.64 | 1.00 | **PASS** |
| **9** | **Simulated Dynamic Fall Sequence** | **True** | `POTENTIAL_FALL` $\to$ Confirmed | $0.0^\circ$ | 4.64 | 1.00 | **PASS** (3) |

*(1) Bending Rejection Logic: While the torso vector is tilted ($17.4^\circ$), vertical leg extension is verified ($(ankle_y - hip_y) / h_{bbox} > 0.45$). Since the legs remain vertically extended, the posture is classified as non-fall, eliminating false alarms during material handling.*  
*(2) Crouching Rejection Logic: Knees are vertically compressed toward hips ($(hip_y - knee_y) / h_{bbox} < 0.22$), but the torso remains upright ($\theta > 50^\circ$), successfully rejecting squats and kneeling.*  
*(3) Temporal Persistence Filter: Evaluated across 10 temporal frames simulating standing $\to$ tipping $\to$ impact $\to$ ground immobility. The fall alarm was confirmed at **frame 8**, exactly satisfying the 5-consecutive-frame threshold requirement without premature firing.*

### Quantitative Matrix Performance:
- **Total Physical Activities Evaluated:** 9
- **False Positive Alarms:** 0 / 7 non-fall activities (**0.0% False Positive Rate**)
- **Missed Fall Detections:** 0 / 2 fall scenarios (**100.0% Recall Rate**)
- **Overall Posture Classification Accuracy:** **100.0%**

---

## 3. Environmental Stress & Robustness Evaluation

To assess performance under adverse real-world site conditions, three environmental stress scenarios were modeled:

### A. Distance / Scale Variation (Small Bounding Box: $H = 10\text{px}$)
- **Scenario:** Worker fallen at the far edge of the CCTV coverage area with limited vertical pixel height.
- **Expected Classification:** `POTENTIAL_FALL`
- **Observed Result:** `POTENTIAL_FALL` ($AR = 4.64$, Fall Score = 1.00)
- **Status:** **PASS** (The aspect ratio and horizontal layout preserve fall sensitivity even at extreme camera distance).

### B. Overhead Camera Perspective (Steep $60^\circ$ Downward Vantage Angle)
- **Scenario:** Industrial ceiling or crane-mounted camera looking down at a standing worker, causing foreshortening of the vertical body axis.
- **Expected Classification:** Non-fall (`NORMAL_POSTURE` or `SITTING`)
- **Observed Result:** `NORMAL_POSTURE` ($\theta = 90.0^\circ$, $AR = 0.40$)
- **Status:** **PASS** (The torso vector angle relative to horizontal remains steep enough to avoid false trigger).

### C. Lower-Limb Occlusion (Worker Prone Behind Tool Cart / Equipment Barrier)
- **Scenario:** Worker lying on the ground where legs are completely hidden by scaffolding boards or toolboxes (ankles and knees keypoint confidence $< 0.10$).
- **Expected Classification:** `POTENTIAL_FALL`
- **Observed Result:** `POTENTIAL_FALL`
- **Status:** **PASS** (When leg keypoints are occluded, the absence of extended legs and the low torso angle correctly flags the event for supervisor review).

---

## 4. Operational Latency & Temporal Logic

| Pipeline Stage | Latency on Intel Core i5 (CPU) | Theoretical GPU (RTX 4060) | Notes |
| :--- | :--- | :--- | :--- |
| **Skeletal Inference (`yolo11n-pose`)** | 82.5 ms | $\sim 4.2\text{ ms}$ | 17 Keypoints per frame |
| **Geometric Vector Computation** | 0.8 ms | $< 0.1\text{ ms}$ | Analytical trigonometric math |
| **Temporal State Machine** | 0.2 ms | $< 0.1\text{ ms}$ | Sliding deque history per track ID |
| **End-to-End Fall Latency** | **83.5 ms** | **$\sim 4.4\text{ ms}$** | Real-time capable |

**Temporal Persistence Window:**
SafeSite AI requires $K = 5$ consecutive frames of `POTENTIAL_FALL` status (or 4 of the last 5 frames) before elevating the incident to `CONFIRMED_FALL_CANDIDATE` and dispatching an alert to the supervisor dashboard. At 25 FPS, this corresponds to an intentional confirmation latency of **0.20 seconds**, preventing transient slips, quick stumbles, or momentary pick-up movements from spamming site dispatchers.

---

## 5. Regulatory & Operational Safety Disclaimer

> [!IMPORTANT]
> **Safety Disclaimer:** SafeSite AI is an AI-powered visual assistance and early warning tool designed to support site safety officers, superintendents, and control room dispatchers. It does **not** replace certified human safety officers, OSHA-mandated spotters, or mechanical fall-arrest systems. All automated fall alerts must be visually confirmed by a designated on-site human operator.
