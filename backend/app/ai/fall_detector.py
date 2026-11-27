"""
SafeSite AI - Worker Fall Detection Engine
Utilizes YOLO11-pose and temporal posture analysis to detect worker falls,
slips, and ground-level inactivity while rejecting normal crouching/bending activities.
"""

import cv2
import numpy as np
import time
import math
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
from pathlib import Path
from collections import deque
from ultralytics import YOLO

from app.config import (
    POSE_MODEL_PATH,
    FALL_CONFIDENCE_THRESHOLD,
    FALL_PERSISTENCE_FRAMES,
    SNAPSHOTS_DIR
)
from app.ai.pose_analyzer import (
    PoseAnalyzer,
    POSTURE_NORMAL,
    POSTURE_BENDING,
    POSTURE_CROUCHING,
    POSTURE_SITTING,
    POSTURE_POTENTIAL_FALL,
    POSTURE_CONFIRMED_FALL,
    POSTURE_GROUND_INACTIVITY,
)

# Skeleton bone pairs for drawing
SKELETON_PAIRS = [
    (0, 1), (0, 2), (1, 3), (2, 4),           # Facial
    (5, 6),                                   # Shoulder span
    (5, 7), (7, 9), (6, 8), (8, 10),          # Arms
    (5, 11), (6, 12), (11, 12),               # Torso
    (11, 13), (13, 15), (12, 14), (14, 16)    # Legs
]


class FallDetector:
    """
    Detects potential worker falls and ground-level emergencies using
    skeletal pose estimation and multi-frame temporal confirmation.
    """

    def __init__(
        self,
        model_path: Optional[str] = None,
        conf_threshold: float = FALL_CONFIDENCE_THRESHOLD,
        persistence_frames: int = FALL_PERSISTENCE_FRAMES
    ):
        self.model_path = str(model_path or POSE_MODEL_PATH)
        self.conf_threshold = conf_threshold
        self.persistence_frames = persistence_frames
        print(f"Loading YOLO11 Pose model from {self.model_path}...")
        self.model = YOLO(self.model_path)
        self.analyzer = PoseAnalyzer()
        
        # Temporal tracking per track_id
        # Stores history of: {posture, torso_angle, centroid, timestamp}
        self.track_history: Dict[int, deque] = {}
        # Track confirmed falls to prevent re-alerting continuously
        self.alerted_falls: Dict[int, float] = {}  # track_id -> timestamp

        print("YOLO11 Pose Fall Detector initialized successfully.")

    def process_frame(
        self,
        frame: np.ndarray,
        tracked_workers: Optional[List[Dict[str, Any]]] = None,
        conf_threshold: Optional[float] = None,
        imgsz: Optional[int] = None
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Runs pose estimation, analyzes posture, matches with ByteTrack worker IDs,
        performs temporal fall confirmation, and annotates the frame.
        Returns: (annotated_frame, fall_summary)
        """
        conf = conf_threshold if conf_threshold is not None else self.conf_threshold
        predict_kwargs = {"source": frame, "conf": conf, "verbose": False}
        if imgsz is not None:
            predict_kwargs["imgsz"] = imgsz
        results = self.model.predict(**predict_kwargs)

        annotated_frame = frame.copy()
        h_frame, w_frame = frame.shape[:2]

        pose_workers = []
        fall_alerts = []

        if results and len(results) > 0:
            result = results[0]
            boxes = result.boxes
            keypoints = result.keypoints

            if boxes is not None and keypoints is not None and len(boxes) > 0:
                xyxy_list = boxes.xyxy.cpu().numpy()
                conf_list = boxes.conf.cpu().numpy()
                kpts_xy = keypoints.xy.cpu().numpy()
                kpts_conf = keypoints.conf.cpu().numpy() if keypoints.conf is not None else None

                for i in range(len(boxes)):
                    bx1, by1, bx2, by2 = xyxy_list[i]
                    bconf = float(conf_list[i])
                    kp_xy = kpts_xy[i]
                    kp_c = kpts_conf[i] if kpts_conf is not None else None

                    # Associate with ByteTrack tracked worker if available
                    matched_track_id = None
                    if tracked_workers:
                        matched_track_id = self._match_worker_box(
                            [bx1, by1, bx2, by2], tracked_workers
                        )

                    # Analyze single-frame posture
                    analysis = self.analyzer.analyze_pose(
                        keypoints_xy=kp_xy,
                        keypoints_conf=kp_c,
                        bbox=[bx1, by1, bx2, by2]
                    )

                    instant_posture = analysis["posture"]
                    torso_angle = analysis["torso_angle"]
                    aspect_ratio = analysis["aspect_ratio"]
                    fall_score = analysis["fall_score"]

                    # Temporal analysis
                    centroid = ((bx1 + bx2) / 2.0, (by1 + by2) / 2.0)
                    confirmed_posture, is_incident = self._update_temporal_state(
                        track_id=matched_track_id or (1000 + i),
                        instant_posture=instant_posture,
                        torso_angle=torso_angle,
                        centroid=centroid
                    )

                    worker_record = {
                        "track_id": matched_track_id,
                        "x1": round(float(bx1), 1),
                        "y1": round(float(by1), 1),
                        "x2": round(float(bx2), 1),
                        "y2": round(float(by2), 1),
                        "confidence": round(bconf * 100, 1),
                        "posture": confirmed_posture,
                        "instant_posture": instant_posture,
                        "torso_angle": torso_angle,
                        "aspect_ratio": aspect_ratio,
                        "fall_score": fall_score,
                        "is_fall_incident": is_incident
                    }
                    pose_workers.append(worker_record)

                    # Check if new incident alert should be generated
                    if is_incident:
                        alert_id = matched_track_id or (1000 + i)
                        now = time.time()
                        last_alert_time = self.alerted_falls.get(alert_id, 0.0)

                        if (now - last_alert_time) > 15.0:  # 15s cooldown per worker
                            self.alerted_falls[alert_id] = now
                            # Capture snapshot snippet
                            evidence_filename = f"fall_evidence_{alert_id}_{int(now)}.jpg"
                            evidence_path = SNAPSHOTS_DIR / evidence_filename
                            cv2.imwrite(str(evidence_path), frame)

                            fall_alerts.append({
                                "alert_type": "FALL_DETECTED",
                                "track_id": matched_track_id,
                                "posture": confirmed_posture,
                                "torso_angle": torso_angle,
                                "evidence_file": str(evidence_path),
                                "timestamp": datetime.utcnow().isoformat(),
                                "disclaimer": "AI-generated potential safety incident requiring human verification"
                            })

                    # Draw skeleton & posture box
                    self._draw_pose_and_badge(
                        annotated_frame,
                        worker_record,
                        kp_xy,
                        kp_c
                    )

        total_falls = sum(1 for w in pose_workers if w["is_fall_incident"])

        summary = {
            "total_workers": len(pose_workers),
            "fall_incidents_count": total_falls,
            "workers": pose_workers,
            "fall_alerts": fall_alerts
        }

        return annotated_frame, summary

    def _match_worker_box(
        self,
        pose_box: List[float],
        tracked_workers: List[Dict[str, Any]]
    ) -> Optional[int]:
        """Matches a pose detection box to a ByteTrack tracked worker by maximum IoU."""
        best_iou = 0.0
        best_id = None
        for tw in tracked_workers:
            tw_box = [tw["x1"], tw["y1"], tw["x2"], tw["y2"]]
            xA = max(pose_box[0], tw_box[0])
            yA = max(pose_box[1], tw_box[1])
            xB = min(pose_box[2], tw_box[2])
            yB = min(pose_box[3], tw_box[3])
            inter = max(0.0, xB - xA) * max(0.0, yB - yA)
            area1 = (pose_box[2] - pose_box[0]) * (pose_box[3] - pose_box[1])
            area2 = (tw_box[2] - tw_box[0]) * (tw_box[3] - tw_box[1])
            denom = area1 + area2 - inter
            iou = inter / denom if denom > 0 else 0.0

            if iou > best_iou and iou > 0.40:
                best_iou = iou
                best_id = tw.get("track_id")
        return best_id

    def _update_temporal_state(
        self,
        track_id: int,
        instant_posture: str,
        torso_angle: float,
        centroid: Tuple[float, float]
    ) -> Tuple[str, bool]:
        """
        Maintains sliding window of posture observations to confirm falls
        and identify ground-level inactivity.
        Returns: (confirmed_posture, is_incident)
        """
        if track_id not in self.track_history:
            self.track_history[track_id] = deque(maxlen=25)

        self.track_history[track_id].append({
            "posture": instant_posture,
            "torso_angle": torso_angle,
            "centroid": centroid,
            "time": time.time()
        })

        hist = list(self.track_history[track_id])
        if len(hist) < self.persistence_frames:
            return instant_posture, False

        # Count consecutive potential falls in recent window
        recent_window = hist[-self.persistence_frames:]
        fall_count = sum(1 for item in recent_window if item["posture"] == POSTURE_POTENTIAL_FALL)

        # Check for confirmed fall
        if fall_count >= (self.persistence_frames - 1):
            # Check for ground-level inactivity if persistent over > 15 frames
            if len(hist) >= 15:
                long_fall_count = sum(1 for item in hist[-15:] if item["posture"] == POSTURE_POTENTIAL_FALL)
                # Compute centroid movement
                init_c = hist[-15]["centroid"]
                curr_c = hist[-1]["centroid"]
                dist = math.hypot(curr_c[0] - init_c[0], curr_c[1] - init_c[1])

                if long_fall_count >= 12 and dist < 20.0:
                    return POSTURE_GROUND_INACTIVITY, True

            return POSTURE_CONFIRMED_FALL, True

        return instant_posture, False

    def _draw_pose_and_badge(
        self,
        frame: np.ndarray,
        worker: Dict[str, Any],
        kp_xy: np.ndarray,
        kp_conf: Optional[np.ndarray]
    ):
        """Draws skeletal links, joints, and status badges."""
        x1, y1 = int(worker["x1"]), int(worker["y1"])
        x2, y2 = int(worker["x2"]), int(worker["y2"])
        track_id = worker.get("track_id")
        posture = worker["posture"]
        is_fall = worker["is_fall_incident"]
        angle = worker["torso_angle"]

        # Color schemes:
        # Fall / Inactivity: Vivid Purple / Crimson (BGR: 220, 20, 180 / 30, 30, 240)
        # Bending / Crouching / Sitting: Amber / Orange (BGR: 30, 160, 240)
        # Normal: Cyan / Light Teal (BGR: 200, 210, 30)
        if is_fall or posture in [POSTURE_CONFIRMED_FALL, POSTURE_GROUND_INACTIVITY, POSTURE_POTENTIAL_FALL]:
            color = (220, 30, 170) if posture != POSTURE_GROUND_INACTIVITY else (30, 30, 240)
            badge_bg = (50, 10, 45)
            badge_title = "ALERT: FALL INCIDENT" if posture != POSTURE_GROUND_INACTIVITY else "ALERT: GROUND INACTIVITY"
        elif posture in [POSTURE_BENDING, POSTURE_CROUCHING, POSTURE_SITTING]:
            color = (30, 165, 245)
            badge_bg = (20, 40, 50)
            badge_title = posture.replace("_", " ")
        else:
            color = (200, 210, 30)
            badge_bg = (15, 25, 25)
            badge_title = "NORMAL POSTURE"

        # 1. Draw skeleton links
        for p1_idx, p2_idx in SKELETON_PAIRS:
            if kp_conf is not None:
                if kp_conf[p1_idx] < 0.25 or kp_conf[p2_idx] < 0.25:
                    continue
            pt1 = (int(kp_xy[p1_idx][0]), int(kp_xy[p1_idx][1]))
            pt2 = (int(kp_xy[p2_idx][0]), int(kp_xy[p2_idx][1]))
            if pt1 != (0, 0) and pt2 != (0, 0):
                cv2.line(frame, pt1, pt2, (180, 240, 255), 2, cv2.LINE_AA)

        # 2. Draw joints
        for j in range(17):
            if kp_conf is not None and kp_conf[j] < 0.25:
                continue
            pt = (int(kp_xy[j][0]), int(kp_xy[j][1]))
            if pt != (0, 0):
                cv2.circle(frame, pt, 3, color, -1, cv2.LINE_AA)

        # 3. Draw bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2, cv2.LINE_AA)

        # 4. Badge header
        id_str = f"ID #{track_id}" if track_id is not None else "WORKER"
        header_text = f"{id_str} | {badge_title} ({angle:.0f} deg)"

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.44
        (tw, th), _ = cv2.getTextSize(header_text, font, font_scale, 1)

        badge_y1 = max(0, y1 - th - 8)
        badge_y2 = badge_y1 + th + 8
        badge_x1 = max(0, x1)
        badge_x2 = min(frame.shape[1], badge_x1 + tw + 10)

        cv2.rectangle(frame, (badge_x1, badge_y1), (badge_x2, badge_y2), badge_bg, -1)
        cv2.rectangle(frame, (badge_x1, badge_y1), (badge_x2, badge_y2), color, 1)
        cv2.putText(
            frame,
            header_text,
            (badge_x1 + 5, badge_y2 - 5),
            font,
            font_scale,
            (255, 255, 255),
            1,
            cv2.LINE_AA
        )
