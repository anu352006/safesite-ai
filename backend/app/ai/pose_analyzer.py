"""
SafeSite AI - Human Pose Analysis Engine
Analyzes human skeletal keypoints, torso inclination angles, aspect ratios,
and anatomical geometry to classify body posture into:
- Normal posture
- Bending
- Crouching
- Sitting / kneeling
- Potential fall
- Confirmed fall candidate
- Ground-level inactivity
"""

import math
from typing import Dict, Any, List, Optional, Tuple
import numpy as np


# Posture Category Constants
POSTURE_NORMAL = "NORMAL_POSTURE"
POSTURE_BENDING = "BENDING"
POSTURE_CROUCHING = "CROUCHING"
POSTURE_SITTING = "SITTING_KNEELING"
POSTURE_POTENTIAL_FALL = "POTENTIAL_FALL"
POSTURE_CONFIRMED_FALL = "CONFIRMED_FALL_CANDIDATE"
POSTURE_GROUND_INACTIVITY = "GROUND_LEVEL_INACTIVITY"


# COCO Keypoint indices
NOSE = 0
LEFT_EYE = 1
RIGHT_EYE = 2
LEFT_EAR = 3
RIGHT_EAR = 4
LEFT_SHOULDER = 5
RIGHT_SHOULDER = 6
LEFT_ELBOW = 7
RIGHT_ELBOW = 8
LEFT_WRIST = 9
RIGHT_WRIST = 10
LEFT_HIP = 11
RIGHT_HIP = 12
LEFT_KNEE = 13
RIGHT_KNEE = 14
LEFT_ANKLE = 15
RIGHT_ANKLE = 16


class PoseAnalyzer:
    """
    Extracts geometric vectors and calculates human posture categories
    from 17 COCO keypoints.
    """

    def __init__(
        self,
        min_keypoint_conf: float = 0.30,
        fall_angle_threshold: float = 40.0,
        aspect_ratio_fall_threshold: float = 1.05
    ):
        self.min_kp_conf = min_keypoint_conf
        self.fall_angle_threshold = fall_angle_threshold
        self.aspect_ratio_fall_threshold = aspect_ratio_fall_threshold

    def analyze_pose(
        self,
        keypoints_xy: np.ndarray,
        keypoints_conf: Optional[np.ndarray],
        bbox: List[float]
    ) -> Dict[str, Any]:
        """
        Analyzes a single person's keypoints and bounding box.
        keypoints_xy: array of shape (17, 2)
        keypoints_conf: array of shape (17,)
        bbox: [x1, y1, x2, y2]
        """
        x1, y1, x2, y2 = bbox
        bw = max(1.0, x2 - x1)
        bh = max(1.0, y2 - y1)
        aspect_ratio = bw / bh

        # Helper to get keypoint if valid
        def get_kp(idx: int) -> Optional[Tuple[float, float]]:
            if keypoints_conf is not None and keypoints_conf[idx] < self.min_kp_conf:
                return None
            pt = keypoints_xy[idx]
            if pt[0] == 0.0 and pt[1] == 0.0:
                return None
            return (float(pt[0]), float(pt[1]))

        # Anatomical joints
        l_sh = get_kp(LEFT_SHOULDER)
        r_sh = get_kp(RIGHT_SHOULDER)
        l_hip = get_kp(LEFT_HIP)
        r_hip = get_kp(RIGHT_HIP)
        l_knee = get_kp(LEFT_KNEE)
        r_knee = get_kp(RIGHT_KNEE)
        l_ank = get_kp(LEFT_ANKLE)
        r_ank = get_kp(RIGHT_ANKLE)

        # 1. Shoulder Midpoint
        if l_sh and r_sh:
            shoulder_mid = ((l_sh[0] + r_sh[0]) / 2.0, (l_sh[1] + r_sh[1]) / 2.0)
        elif l_sh:
            shoulder_mid = l_sh
        elif r_sh:
            shoulder_mid = r_sh
        else:
            shoulder_mid = None

        # 2. Hip Midpoint
        if l_hip and r_hip:
            hip_mid = ((l_hip[0] + r_hip[0]) / 2.0, (l_hip[1] + r_hip[1]) / 2.0)
        elif l_hip:
            hip_mid = l_hip
        elif r_hip:
            hip_mid = r_hip
        else:
            hip_mid = None

        # 3. Knee Midpoint
        if l_knee and r_knee:
            knee_mid = ((l_knee[0] + r_knee[0]) / 2.0, (l_knee[1] + r_knee[1]) / 2.0)
        elif l_knee:
            knee_mid = l_knee
        elif r_knee:
            knee_mid = r_knee
        else:
            knee_mid = None

        # 4. Ankle Midpoint
        if l_ank and r_ank:
            ankle_mid = ((l_ank[0] + r_ank[0]) / 2.0, (l_ank[1] + r_ank[1]) / 2.0)
        elif l_ank:
            ankle_mid = l_ank
        elif r_ank:
            ankle_mid = r_ank
        else:
            ankle_mid = None

        # --- Calculate Torso Angle ---
        # Angle from horizontal ground plane (0 deg = flat on ground, 90 deg = upright vertical)
        torso_angle = 90.0  # default upright
        has_torso_vector = False

        if shoulder_mid is not None and hip_mid is not None:
            dx = shoulder_mid[0] - hip_mid[0]
            dy = shoulder_mid[1] - hip_mid[1]  # positive downwards in image coordinates
            # Vector angle from horizontal
            angle_rad = math.atan2(abs(dy), abs(dx) + 1e-6)
            torso_angle = math.degrees(angle_rad)
            has_torso_vector = True

        # --- Distinguish Postures ---
        # Heuristics:
        # A) Fall:
        #    1. Torso angle < fall_angle_threshold (e.g. < 40 deg horizontal)
        #    2. OR Aspect ratio > 1.0 (width >= height)
        #    3. Both shoulder and hips are vertically close (small vertical separation)
        # B) Crouching / Kneeling:
        #    - Aspect ratio moderate (0.6 - 0.95)
        #    - Torso still fairly upright (torso_angle > 50 deg)
        #    - Distance between hip and knee is compressed
        # C) Bending:
        #    - Torso angle 35 deg - 65 deg
        #    - Legs are still upright (ankle is substantially below hip: dy_hip_ankle > 0.4 * bh)
        # D) Normal:
        #    - Torso angle > 65 deg, aspect ratio < 0.65

        is_potential_fall = False
        posture = POSTURE_NORMAL
        fall_score = 0.0

        # Check for fall indicators
        if has_torso_vector:
            if torso_angle < self.fall_angle_threshold:
                # Highly horizontal torso
                is_potential_fall = True
                fall_score += 0.65
            elif torso_angle < 55.0 and aspect_ratio > 0.90:
                is_potential_fall = True
                fall_score += 0.50

        # Check aspect ratio
        if aspect_ratio >= 1.20:
            is_potential_fall = True
            fall_score += 0.55
        elif aspect_ratio >= self.aspect_ratio_fall_threshold:
            is_potential_fall = True
            fall_score += 0.35

        # Check vertical height of shoulder vs hip
        if shoulder_mid and hip_mid:
            vert_sep = abs(shoulder_mid[1] - hip_mid[1]) / bh
            if vert_sep < 0.25:
                # Shoulder and hip are nearly on the same horizontal level
                fall_score += 0.20

        # Leg extension check (distinguish bending from fall)
        leg_extended = False
        if hip_mid and ankle_mid:
            leg_vert = (ankle_mid[1] - hip_mid[1]) / bh
            if leg_vert > 0.45:
                leg_extended = True

        # Crouching check (knees close to hips, torso upright)
        is_crouching = False
        if hip_mid and knee_mid:
            hip_knee_dist = abs(hip_mid[1] - knee_mid[1]) / bh
            if hip_knee_dist < 0.22 and torso_angle > 50.0:
                is_crouching = True

        # Decision tree
        if is_potential_fall and not leg_extended and fall_score >= 0.50:
            posture = POSTURE_POTENTIAL_FALL
        elif leg_extended and 35.0 <= torso_angle <= 65.0:
            posture = POSTURE_BENDING
        elif is_crouching:
            posture = POSTURE_CROUCHING
        elif 50.0 <= torso_angle <= 75.0 and aspect_ratio > 0.65:
            posture = POSTURE_SITTING
        else:
            posture = POSTURE_NORMAL

        return {
            "posture": posture,
            "torso_angle": round(torso_angle, 1),
            "aspect_ratio": round(aspect_ratio, 2),
            "fall_score": round(min(1.0, fall_score), 2),
            "has_torso_vector": has_torso_vector,
            "shoulder_mid": shoulder_mid,
            "hip_mid": hip_mid,
            "knee_mid": knee_mid,
            "ankle_mid": ankle_mid,
            "keypoints_count": int(np.sum(keypoints_conf >= self.min_kp_conf)) if keypoints_conf is not None else 17
        }
