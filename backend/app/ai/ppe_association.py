"""
SafeSite AI - PPE Association Engine
Associates detected PPE elements (helmets, vests, no-helmet, no-vest)
with tracked ByteTrack workers using spatial containment, anatomical region overlap,
and temporal state smoothing.
"""

from typing import List, Dict, Any, Tuple, Optional
from collections import deque
import numpy as np

from app.config import (
    PPE_STATUS_COMPLIANT,
    PPE_STATUS_VIOLATION,
    PPE_STATUS_UNCERTAIN,
    HELMET_STATUS_DETECTED,
    HELMET_STATUS_MISSING,
    HELMET_STATUS_UNCERTAIN,
    VEST_STATUS_DETECTED,
    VEST_STATUS_MISSING,
    VEST_STATUS_UNCERTAIN,
)


def compute_iou(boxA: List[float], boxB: List[float]) -> float:
    """Computes Intersection-over-Union between two boxes [x1, y1, x2, y2]."""
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])

    interArea = max(0.0, xB - xA) * max(0.0, yB - yA)
    boxAArea = max(0.0, boxA[2] - boxA[0]) * max(0.0, boxA[3] - boxA[1])
    boxBArea = max(0.0, boxB[2] - boxB[0]) * max(0.0, boxB[3] - boxB[1])

    denom = boxAArea + boxBArea - interArea
    return interArea / denom if denom > 0 else 0.0


def compute_containment(inner_box: List[float], outer_box: List[float]) -> float:
    """Computes what fraction of inner_box is contained within outer_box."""
    xA = max(inner_box[0], outer_box[0])
    yA = max(inner_box[1], outer_box[1])
    xB = min(inner_box[2], outer_box[2])
    yB = min(inner_box[3], outer_box[3])

    interArea = max(0.0, xB - xA) * max(0.0, yB - yA)
    innerArea = max(0.0, inner_box[2] - inner_box[0]) * max(0.0, inner_box[3] - inner_box[1])
    return interArea / innerArea if innerArea > 0 else 0.0


class PPEAssociator:
    """
    Spatially maps PPE detections to tracked workers and maintains
    temporal consistency across consecutive video frames.
    """

    def __init__(self, history_len: int = 8, min_worker_height: int = 45):
        self.history_len = history_len
        self.min_worker_height = min_worker_height
        # History per track_id: deque of recent worker ppe records
        self.track_history: Dict[int, deque] = {}

    def associate_frame(
        self,
        tracked_workers: List[Dict[str, Any]],
        ppe_detections: List[Dict[str, Any]],
        frame_shape: Tuple[int, int]
    ) -> List[Dict[str, Any]]:
        """
        Associates raw PPE detections with tracked workers.

        tracked_workers: list of dicts with 'x1', 'y1', 'x2', 'y2', 'track_id', 'confidence'
        ppe_detections: list of dicts with 'class_name', 'confidence', 'x1', 'y1', 'x2', 'y2'
        frame_shape: (height, width)
        """
        h_frame, w_frame = frame_shape[:2]
        associated_workers = []

        # Separate PPE detections by category
        helmets = [d for d in ppe_detections if d["class_name"] == "helmet"]
        no_helmets = [d for d in ppe_detections if d["class_name"] == "no-helmet"]
        vests = [d for d in ppe_detections if d["class_name"] == "vest"]
        no_vests = [d for d in ppe_detections if d["class_name"] == "no-vest"]

        for worker in tracked_workers:
            wx1 = float(worker["x1"])
            wy1 = float(worker["y1"])
            wx2 = float(worker["x2"])
            wy2 = float(worker["y2"])
            track_id = worker.get("track_id")
            w_h = wy2 - wy1
            w_w = wx2 - wx1

            # 1. Check worker visibility & edge boundaries
            is_edge = (
                wx1 <= 5 or wy1 <= 5 or wx2 >= (w_frame - 5) or wy2 >= (h_frame - 5)
            )
            is_too_small = w_h < self.min_worker_height

            # Worker anatomical zones
            # Head: top 0% to 35% of worker height with small horizontal margin
            head_box = [
                wx1 - 0.05 * w_w,
                wy1 - 0.05 * w_h,
                wx2 + 0.05 * w_w,
                wy1 + 0.35 * w_h
            ]

            # Torso: 20% to 75% of worker height
            torso_box = [
                wx1 - 0.08 * w_w,
                wy1 + 0.18 * w_h,
                wx2 + 0.08 * w_w,
                wy1 + 0.75 * w_h
            ]

            # --- HELMET ASSOCIATION ---
            best_helmet_conf = 0.0
            best_no_helmet_conf = 0.0

            for h in helmets:
                hb = [h["x1"], h["y1"], h["x2"], h["y2"]]
                containment = compute_containment(hb, head_box)
                # Check center point containment
                cx = (hb[0] + hb[2]) / 2.0
                cy = (hb[1] + hb[3]) / 2.0
                center_in_head = (head_box[0] <= cx <= head_box[2]) and (head_box[1] <= cy <= head_box[3])
                
                if containment > 0.35 or center_in_head:
                    if h["confidence"] > best_helmet_conf:
                        best_helmet_conf = h["confidence"]

            for nh in no_helmets:
                nhb = [nh["x1"], nh["y1"], nh["x2"], nh["y2"]]
                containment = compute_containment(nhb, head_box)
                cx = (nhb[0] + nhb[2]) / 2.0
                cy = (nhb[1] + nhb[3]) / 2.0
                center_in_head = (head_box[0] <= cx <= head_box[2]) and (head_box[1] <= cy <= head_box[3])
                
                if containment > 0.35 or center_in_head:
                    if nh["confidence"] > best_no_helmet_conf:
                        best_no_helmet_conf = nh["confidence"]

            if best_helmet_conf > 0.30:
                helmet_status = HELMET_STATUS_DETECTED
                helmet_conf = best_helmet_conf
            elif best_no_helmet_conf > 0.30:
                helmet_status = HELMET_STATUS_MISSING
                helmet_conf = best_no_helmet_conf
            elif is_too_small or is_edge:
                # Poor visibility, do not falsely penalize
                helmet_status = HELMET_STATUS_UNCERTAIN
                helmet_conf = 0.0
            else:
                # Fully in view with good resolution, but no helmet found
                helmet_status = HELMET_STATUS_MISSING
                helmet_conf = 0.50

            # --- VEST ASSOCIATION ---
            best_vest_conf = 0.0
            best_no_vest_conf = 0.0

            for v in vests:
                vb = [v["x1"], v["y1"], v["x2"], v["y2"]]
                containment = compute_containment(vb, torso_box)
                cx = (vb[0] + vb[2]) / 2.0
                cy = (vb[1] + vb[3]) / 2.0
                center_in_torso = (torso_box[0] <= cx <= torso_box[2]) and (torso_box[1] <= cy <= torso_box[3])
                
                if containment > 0.30 or center_in_torso:
                    if v["confidence"] > best_vest_conf:
                        best_vest_conf = v["confidence"]

            for nv in no_vests:
                nvb = [nv["x1"], nv["y1"], nv["x2"], nv["y2"]]
                containment = compute_containment(nvb, torso_box)
                cx = (nvb[0] + nvb[2]) / 2.0
                cy = (nvb[1] + nvb[3]) / 2.0
                center_in_torso = (torso_box[0] <= cx <= torso_box[2]) and (torso_box[1] <= cy <= torso_box[3])
                
                if containment > 0.30 or center_in_torso:
                    if nv["confidence"] > best_no_vest_conf:
                        best_no_vest_conf = nv["confidence"]

            if best_vest_conf > 0.30:
                vest_status = VEST_STATUS_DETECTED
                vest_conf = best_vest_conf
            elif best_no_vest_conf > 0.30:
                vest_status = VEST_STATUS_MISSING
                vest_conf = best_no_vest_conf
            elif is_too_small or is_edge:
                vest_status = VEST_STATUS_UNCERTAIN
                vest_conf = 0.0
            else:
                vest_status = VEST_STATUS_MISSING
                vest_conf = 0.50

            # --- OVERALL PPE STATUS DETERMINATION ---
            violations = []
            if helmet_status == HELMET_STATUS_MISSING:
                violations.append("Missing Helmet")
            if vest_status == VEST_STATUS_MISSING:
                violations.append("Missing Safety Vest")

            if helmet_status == HELMET_STATUS_DETECTED and vest_status == VEST_STATUS_DETECTED:
                raw_overall = PPE_STATUS_COMPLIANT
            elif len(violations) > 0:
                raw_overall = PPE_STATUS_VIOLATION
            else:
                raw_overall = PPE_STATUS_UNCERTAIN

            # --- TEMPORAL SMOOTHING PER TRACK ID ---
            smoothed_overall = raw_overall
            smoothed_helmet = helmet_status
            smoothed_vest = vest_status

            if track_id is not None:
                if track_id not in self.track_history:
                    self.track_history[track_id] = deque(maxlen=self.history_len)

                self.track_history[track_id].append({
                    "overall": raw_overall,
                    "helmet": helmet_status,
                    "vest": vest_status
                })

                # Compute majority vote over temporal window if enough history
                hist = list(self.track_history[track_id])
                if len(hist) >= 3:
                    # Require at least 2 consistent violation observations to avoid 1-frame spikes
                    viol_count = sum(1 for h in hist if h["overall"] == PPE_STATUS_VIOLATION)
                    comp_count = sum(1 for h in hist if h["overall"] == PPE_STATUS_COMPLIANT)
                    
                    if viol_count >= 2 and raw_overall == PPE_STATUS_VIOLATION:
                        smoothed_overall = PPE_STATUS_VIOLATION
                    elif comp_count > (len(hist) // 2):
                        smoothed_overall = PPE_STATUS_COMPLIANT

            associated_workers.append({
                "track_id": track_id,
                "x1": round(wx1, 1),
                "y1": round(wy1, 1),
                "x2": round(wx2, 1),
                "y2": round(wy2, 1),
                "confidence": worker.get("confidence", 0.0),
                "foot_x": round((wx1 + wx2) / 2.0, 1),
                "foot_y": round(wy2, 1),
                "overall_status": smoothed_overall,
                "helmet_status": smoothed_helmet,
                "helmet_conf": round(helmet_conf * 100, 1) if helmet_conf <= 1.0 else round(helmet_conf, 1),
                "vest_status": smoothed_vest,
                "vest_conf": round(vest_conf * 100, 1) if vest_conf <= 1.0 else round(vest_conf, 1),
                "is_compliant": smoothed_overall == PPE_STATUS_COMPLIANT,
                "is_violation": smoothed_overall == PPE_STATUS_VIOLATION,
                "is_uncertain": smoothed_overall == PPE_STATUS_UNCERTAIN,
                "violation_details": violations,
                "in_restricted_zone": worker.get("in_restricted_zone", False),
                "zone_name": worker.get("zone_name")
            })

        return associated_workers
