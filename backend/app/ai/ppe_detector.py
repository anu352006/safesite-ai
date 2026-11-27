"""
SafeSite AI - Construction PPE Detector
Detects construction workers, hard hats (helmets), and reflective safety vests
using YOLOv11 and spatial worker association.
"""

import cv2
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime
from pathlib import Path
from ultralytics import YOLO

from app.config import (
    PPE_MODEL_PATH,
    PPE_CONFIDENCE_THRESHOLD,
    PPE_CLASSES,
    PPE_STATUS_COMPLIANT,
    PPE_STATUS_VIOLATION,
    PPE_STATUS_UNCERTAIN,
    HELMET_STATUS_DETECTED,
    HELMET_STATUS_MISSING,
    VEST_STATUS_DETECTED,
    VEST_STATUS_MISSING,
)
from app.ai.ppe_association import PPEAssociator


class PPEDetector:
    """
    Dedicated PPE detection engine wrapping YOLOv11 and PPEAssociator.
    """

    def __init__(
        self,
        model_path: Optional[str] = None,
        conf_threshold: float = PPE_CONFIDENCE_THRESHOLD
    ):
        self.model_path = str(model_path or PPE_MODEL_PATH)
        self.conf_threshold = conf_threshold
        print(f"Loading YOLOv11 PPE model from {self.model_path}...")
        self.model = YOLO(self.model_path)
        self.associator = PPEAssociator()
        print(f"YOLOv11 PPE detector initialized with classes: {self.model.names}")

    def detect_raw_ppe(
        self,
        image: np.ndarray,
        conf_threshold: Optional[float] = None,
        imgsz: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Runs YOLO11 PPE inference to extract raw bounding boxes for
        helmet, no-helmet, vest, no-vest, and person.
        """
        conf = conf_threshold if conf_threshold is not None else self.conf_threshold
        predict_kwargs = {"source": image, "conf": conf, "verbose": False}
        if imgsz is not None:
            predict_kwargs["imgsz"] = imgsz
        results = self.model.predict(**predict_kwargs)

        detections = []
        if results and len(results) > 0:
            result = results[0]
            boxes = result.boxes
            if boxes is not None and len(boxes) > 0:
                for box in boxes:
                    xyxy = box.xyxy[0].cpu().numpy()
                    x1, y1, x2, y2 = float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])
                    confidence = float(box.conf[0].cpu().numpy())
                    cls_id = int(box.cls[0].cpu().numpy())
                    class_name = self.model.names.get(cls_id, str(cls_id))

                    detections.append({
                        "class_id": cls_id,
                        "class_name": class_name,
                        "confidence": confidence,
                        "x1": x1,
                        "y1": y1,
                        "x2": x2,
                        "y2": y2
                    })
        return detections

    def process_frame(
        self,
        frame: np.ndarray,
        tracked_workers: List[Dict[str, Any]],
        conf_threshold: Optional[float] = None,
        imgsz: Optional[int] = None
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Detects PPE elements, associates them with tracked workers,
        and annotates the frame with individual PPE badges.
        Returns: (annotated_frame, ppe_summary)
        """
        raw_ppe = self.detect_raw_ppe(frame, conf_threshold=conf_threshold, imgsz=imgsz)
        associated_workers = self.associator.associate_frame(
            tracked_workers=tracked_workers,
            ppe_detections=raw_ppe,
            frame_shape=frame.shape[:2]
        )

        annotated_frame = self.annotate_frame(frame, associated_workers, raw_ppe)

        # Aggregate summary statistics
        compliant_count = sum(1 for w in associated_workers if w["is_compliant"])
        violation_count = sum(1 for w in associated_workers if w["is_violation"])
        uncertain_count = sum(1 for w in associated_workers if w["is_uncertain"])

        ppe_alerts = []
        for w in associated_workers:
            if w["is_violation"]:
                ppe_alerts.append({
                    "alert_type": "PPE_VIOLATION",
                    "track_id": w["track_id"],
                    "violations": w["violation_details"],
                    "helmet_status": w["helmet_status"],
                    "vest_status": w["vest_status"],
                    "timestamp": datetime.utcnow().isoformat()
                })

        summary = {
            "total_workers": len(associated_workers),
            "compliant_count": compliant_count,
            "violation_count": violation_count,
            "uncertain_count": uncertain_count,
            "workers": associated_workers,
            "ppe_alerts": ppe_alerts,
            "raw_detections_count": len(raw_ppe)
        }

        return annotated_frame, summary

    def annotate_frame(
        self,
        frame: np.ndarray,
        associated_workers: List[Dict[str, Any]],
        raw_ppe: Optional[List[Dict[str, Any]]] = None
    ) -> np.ndarray:
        """
        Draws high-tech industrial visual overlays for PPE compliance.
        """
        annotated = frame.copy()

        # Draw individual workers with PPE status
        for worker in associated_workers:
            x1, y1 = int(worker["x1"]), int(worker["y1"])
            x2, y2 = int(worker["x2"]), int(worker["y2"])
            track_id = worker.get("track_id")
            overall = worker["overall_status"]
            helmet_stat = worker["helmet_status"]
            vest_stat = worker["vest_status"]

            # Palette:
            # Compliant: Emerald Green (BGR: 50, 205, 50)
            # Violation: Vivid Crimson (BGR: 30, 30, 235)
            # Uncertain: Amber Gold (BGR: 30, 190, 230)
            if overall == PPE_STATUS_COMPLIANT:
                box_color = (50, 205, 50)
                badge_bg = (20, 50, 20)
                status_text = "COMPLIANT"
            elif overall == PPE_STATUS_VIOLATION:
                box_color = (30, 30, 235)
                badge_bg = (20, 20, 70)
                viol_str = ", ".join(worker.get("violation_details", ["VIOLATION"]))
                status_text = f"VIOLATION: {viol_str}"
            else:
                box_color = (30, 190, 230)
                badge_bg = (30, 45, 50)
                status_text = "PPE UNCERTAIN"

            # Draw worker bounding box
            cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, 2, cv2.LINE_AA)

            # High-tech corner accents
            c_len = min(14, int((x2 - x1) * 0.25), int((y2 - y1) * 0.25))
            cv2.line(annotated, (x1, y1), (x1 + c_len, y1), (255, 255, 255), 2, cv2.LINE_AA)
            cv2.line(annotated, (x1, y1), (x1, y1 + c_len), (255, 255, 255), 2, cv2.LINE_AA)
            cv2.line(annotated, (x2, y1), (x2 - c_len, y1), (255, 255, 255), 2, cv2.LINE_AA)
            cv2.line(annotated, (x2, y1), (x2, y1 + c_len), (255, 255, 255), 2, cv2.LINE_AA)

            # Worker Header Badge: [ID #X | STATUS]
            id_str = f"ID #{track_id}" if track_id is not None else "WORKER"
            header_text = f"{id_str} | {status_text}"

            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.44
            thickness = 1
            (tw, th), _ = cv2.getTextSize(header_text, font, font_scale, thickness)

            badge_y1 = max(0, y1 - th - 8)
            badge_y2 = badge_y1 + th + 8
            badge_x1 = max(0, x1)
            badge_x2 = min(annotated.shape[1], badge_x1 + tw + 10)

            cv2.rectangle(annotated, (badge_x1, badge_y1), (badge_x2, badge_y2), badge_bg, -1)
            cv2.rectangle(annotated, (badge_x1, badge_y1), (badge_x2, badge_y2), box_color, 1)
            cv2.putText(
                annotated,
                header_text,
                (badge_x1 + 5, badge_y2 - 5),
                font,
                font_scale,
                (255, 255, 255),
                thickness,
                cv2.LINE_AA
            )

            # Sub-badges for Helmet and Vest at the bottom of bounding box
            h_icon = "H:OK" if helmet_stat == HELMET_STATUS_DETECTED else ("H:NO" if helmet_stat == HELMET_STATUS_MISSING else "H:?")
            v_icon = "V:OK" if vest_stat == VEST_STATUS_DETECTED else ("V:NO" if vest_stat == VEST_STATUS_MISSING else "V:?")
            sub_text = f"[{h_icon}] [{v_icon}]"
            
            (stw, sth), _ = cv2.getTextSize(sub_text, font, 0.40, 1)
            sub_y1 = min(annotated.shape[0] - 2, y2)
            sub_y2 = min(annotated.shape[0], sub_y1 + sth + 6)
            sub_x1 = max(0, x1)
            sub_x2 = min(annotated.shape[1], sub_x1 + stw + 8)

            cv2.rectangle(annotated, (sub_x1, sub_y1), (sub_x2, sub_y2), (15, 20, 25), -1)
            cv2.rectangle(annotated, (sub_x1, sub_y1), (sub_x2, sub_y2), (80, 95, 110), 1)
            cv2.putText(
                annotated,
                sub_text,
                (sub_x1 + 4, sub_y2 - 4),
                font,
                0.40,
                (220, 230, 240),
                1,
                cv2.LINE_AA
            )

        return annotated
