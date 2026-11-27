import cv2
import numpy as np
import time
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
from ultralytics import YOLO
from app.config import MODEL_PATH, HUMAN_CLASS_ID, DEFAULT_CONFIDENCE_THRESHOLD, TRACKER_TYPE
from app.ai.safety_monitor import SafetyMonitor

class YOLOv11Detector:
    def __init__(self, model_path: Optional[str] = None, conf_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD):
        self.model_path = str(model_path or MODEL_PATH)
        self.conf_threshold = conf_threshold
        print(f"Loading YOLOv11 model from {self.model_path}...")
        self.model = YOLO(self.model_path)
        print("YOLOv11 model initialized successfully.")

    def detect_image(
        self, 
        image: np.ndarray, 
        safety_monitor: Optional[SafetyMonitor] = None,
        conf_threshold: Optional[float] = None
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Runs human detection on a single image (no temporal tracking).
        Returns: (annotated_image, detection_data)
        """
        conf = conf_threshold if conf_threshold is not None else self.conf_threshold
        # classes=[0] filters for 'person' class in COCO
        results = self.model.predict(
            source=image,
            conf=conf,
            classes=[HUMAN_CLASS_ID],
            verbose=False
        )

        h, w = image.shape[:2]
        annotated_frame = image.copy()

        # Draw safety zones first as background overlay
        if safety_monitor:
            annotated_frame = safety_monitor.draw_zones(annotated_frame)

        detections = []
        violations = 0
        zone_alerts = []

        if results and len(results) > 0:
            result = results[0]
            boxes = result.boxes

            for box in boxes:
                xyxy = box.xyxy[0].cpu().numpy()
                x1, y1, x2, y2 = float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])
                confidence = float(box.conf[0].cpu().numpy())

                # Foot point: bottom-center of bounding box
                foot_x = (x1 + x2) / 2.0
                foot_y = y2

                in_zone = False
                zone_name = None
                if safety_monitor:
                    in_zone, zone_name, zone_dict = safety_monitor.check_point_in_zone(
                        (foot_x, foot_y), w, h
                    )

                if in_zone:
                    violations += 1
                    zone_alerts.append({
                        "zone_name": zone_name,
                        "track_id": None,
                        "confidence": round(confidence * 100, 1),
                        "timestamp": datetime.utcnow().isoformat()
                    })

                det = {
                    "x1": round(x1, 1),
                    "y1": round(y1, 1),
                    "x2": round(x2, 1),
                    "y2": round(y2, 1),
                    "confidence": round(confidence * 100, 1),
                    "track_id": None,
                    "in_restricted_zone": in_zone,
                    "zone_name": zone_name
                }
                detections.append(det)

                # Draw bounding box and badges
                self._draw_detection_box(annotated_frame, det, foot_x, foot_y)

        # Draw HUD stats overlay
        annotated_frame = self._draw_hud(annotated_frame, len(detections), violations)

        data = {
            "person_count": len(detections),
            "violations": violations,
            "detections": detections,
            "zone_alerts": zone_alerts
        }

        return annotated_frame, data

    def track_frame(
        self,
        frame: np.ndarray,
        safety_monitor: Optional[SafetyMonitor] = None,
        conf_threshold: Optional[float] = None,
        persist: bool = True
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Runs human detection and ByteTrack tracking on a frame sequence.
        Returns: (annotated_frame, frame_data)
        """
        conf = conf_threshold if conf_threshold is not None else self.conf_threshold

        results = self.model.track(
            source=frame,
            conf=conf,
            persist=persist,
            tracker=TRACKER_TYPE,
            classes=[HUMAN_CLASS_ID],
            verbose=False
        )

        h, w = frame.shape[:2]
        annotated_frame = frame.copy()

        # Draw zones background
        if safety_monitor:
            annotated_frame = safety_monitor.draw_zones(annotated_frame)

        detections = []
        violations = 0
        zone_alerts = []

        if results and len(results) > 0:
            result = results[0]
            boxes = result.boxes

            if boxes is not None and len(boxes) > 0:
                for box in boxes:
                    xyxy = box.xyxy[0].cpu().numpy()
                    x1, y1, x2, y2 = float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])
                    confidence = float(box.conf[0].cpu().numpy())

                    # ByteTrack assigns tracking id if available
                    track_id = int(box.id[0].cpu().numpy()) if box.id is not None else None

                    # Foot point
                    foot_x = (x1 + x2) / 2.0
                    foot_y = y2

                    in_zone = False
                    zone_name = None
                    if safety_monitor:
                        in_zone, zone_name, _ = safety_monitor.check_point_in_zone(
                            (foot_x, foot_y), w, h
                        )

                    if in_zone:
                        violations += 1
                        zone_alerts.append({
                            "zone_name": zone_name,
                            "track_id": track_id,
                            "confidence": round(confidence * 100, 1),
                            "timestamp": datetime.utcnow().isoformat()
                        })

                    det = {
                        "x1": round(x1, 1),
                        "y1": round(y1, 1),
                        "x2": round(x2, 1),
                        "y2": round(y2, 1),
                        "confidence": round(confidence * 100, 1),
                        "track_id": track_id,
                        "in_restricted_zone": in_zone,
                        "zone_name": zone_name
                    }
                    detections.append(det)

                    # Draw bounding box
                    self._draw_detection_box(annotated_frame, det, foot_x, foot_y)

        # Draw HUD stats overlay
        annotated_frame = self._draw_hud(annotated_frame, len(detections), violations)

        data = {
            "person_count": len(detections),
            "violations": violations,
            "detections": detections,
            "zone_alerts": zone_alerts
        }

        return annotated_frame, data

    def _draw_detection_box(self, frame: np.ndarray, det: Dict[str, Any], foot_x: float, foot_y: float):
        x1, y1, x2, y2 = int(det["x1"]), int(det["y1"]), int(det["x2"]), int(det["y2"])
        track_id = det["track_id"]
        conf = det["confidence"]
        is_violation = det["in_restricted_zone"]
        zone_name = det.get("zone_name")

        # Color scheme: Red for violation, Cyan/Emerald for normal
        color = (30, 40, 235) if is_violation else (210, 210, 30)  # BGR
        glow_color = (0, 0, 180) if is_violation else (160, 160, 10)

        # Draw bounding box with rounded corner effect / industrial bracket corners
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2, cv2.LINE_AA)

        # Draw foot point indicator
        fx, fy = int(foot_x), int(foot_y)
        cv2.circle(frame, (fx, fy), 4, color, -1, cv2.LINE_AA)
        cv2.circle(frame, (fx, fy), 7, glow_color, 1, cv2.LINE_AA)

        # Corner brackets for high-tech industrial aesthetic
        corner_len = min(15, int((x2 - x1) * 0.25), int((y2 - y1) * 0.25))
        # Top-left
        cv2.line(frame, (x1, y1), (x1 + corner_len, y1), (255, 255, 255), 3, cv2.LINE_AA)
        cv2.line(frame, (x1, y1), (x1, y1 + corner_len), (255, 255, 255), 3, cv2.LINE_AA)
        # Top-right
        cv2.line(frame, (x2, y1), (x2 - corner_len, y1), (255, 255, 255), 3, cv2.LINE_AA)
        cv2.line(frame, (x2, y1), (x2, y1 + corner_len), (255, 255, 255), 3, cv2.LINE_AA)
        # Bottom-left
        cv2.line(frame, (x1, y2), (x1 + corner_len, y2), (255, 255, 255), 3, cv2.LINE_AA)
        cv2.line(frame, (x1, y2), (x1, y2 - corner_len), (255, 255, 255), 3, cv2.LINE_AA)
        # Bottom-right
        cv2.line(frame, (x2, y2), (x2 - corner_len, y2), (255, 255, 255), 3, cv2.LINE_AA)
        cv2.line(frame, (x2, y2), (x2, y2 - corner_len), (255, 255, 255), 3, cv2.LINE_AA)

        # Label text
        id_str = f"ID #{track_id}" if track_id is not None else "PERSON"
        if is_violation:
            badge_text = f"ALERT: {id_str} | {zone_name or 'RESTRICTED'} ({conf:.0f}%)"
            badge_bg = (30, 30, 210)
        else:
            badge_text = f"{id_str} | {conf:.0f}%"
            badge_bg = (20, 25, 30)

        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.48
        thickness = 1
        (tw, th), bl = cv2.getTextSize(badge_text, font, font_scale, thickness)

        badge_y1 = max(0, y1 - th - 8)
        badge_y2 = badge_y1 + th + 8
        badge_x1 = max(0, x1)
        badge_x2 = min(frame.shape[1], badge_x1 + tw + 10)

        cv2.rectangle(frame, (badge_x1, badge_y1), (badge_x2, badge_y2), badge_bg, -1)
        cv2.rectangle(frame, (badge_x1, badge_y1), (badge_x2, badge_y2), color, 1)
        cv2.putText(frame, badge_text, (badge_x1 + 5, badge_y2 - 5), font, font_scale, (255, 255, 255), thickness, cv2.LINE_AA)

    def _draw_hud(self, frame: np.ndarray, person_count: int, violations: int) -> np.ndarray:
        """
        Draws sleek industrial HUD banner across top of frame.
        """
        h, w = frame.shape[:2]
        hud_h = 36
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, hud_h), (12, 16, 24), -1)
        cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

        # Bottom HUD divider line
        cv2.line(frame, (0, hud_h), (w, hud_h), (50, 60, 80), 1)

        font = cv2.FONT_HERSHEY_SIMPLEX
        
        # System title
        cv2.putText(frame, "CCTV SITE MONITOR", (15, 24), font, 0.55, (200, 215, 230), 1, cv2.LINE_AA)

        # People count badge
        people_str = f"HUMANS: {person_count}"
        cv2.rectangle(frame, (210, 6), (330, 30), (20, 35, 25), -1)
        cv2.rectangle(frame, (210, 6), (330, 30), (46, 204, 113), 1)
        cv2.putText(frame, people_str, (218, 23), font, 0.48, (46, 204, 113), 1, cv2.LINE_AA)

        # Violations badge
        viol_bg = (20, 20, 60) if violations > 0 else (20, 30, 40)
        viol_border = (50, 50, 240) if violations > 0 else (90, 105, 120)
        viol_color = (60, 60, 255) if violations > 0 else (160, 175, 190)
        cv2.rectangle(frame, (340, 6), (490, 30), viol_bg, -1)
        cv2.rectangle(frame, (340, 6), (490, 30), viol_border, 1)
        viol_str = f"VIOLATIONS: {violations}"
        cv2.putText(frame, viol_str, (348, 23), font, 0.48, viol_color, 1, cv2.LINE_AA)

        # Time stamp
        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        (tw, _), _ = cv2.getTextSize(time_str, font, 0.45, 1)
        cv2.putText(frame, time_str, (w - tw - 15, 23), font, 0.45, (140, 155, 170), 1, cv2.LINE_AA)

        return frame
