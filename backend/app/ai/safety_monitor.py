"""
SafeSite AI - Advanced Danger-Zone Monitoring Engine
Provides multi-zone polygon intrusion detection, lifecycle event tracking
(ENTRY -> INSIDE -> EXIT), cooldown duplicate suppression, and severity management.
Supports Crane, Excavation, Machinery, and Restricted zones.
"""

import cv2
import numpy as np
import time
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime


# Zone Types
ZONE_TYPE_CRANE = "crane"
ZONE_TYPE_EXCAVATION = "excavation"
ZONE_TYPE_MACHINERY = "machinery"
ZONE_TYPE_RESTRICTED = "restricted"

# Severity Levels
SEVERITY_LOW = "LOW"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_HIGH = "HIGH"
SEVERITY_CRITICAL = "CRITICAL"

# Lifecycle Events
EVENT_ENTRY = "ENTRY"
EVENT_INSIDE = "INSIDE"
EVENT_EXIT = "EXIT"

# Default visual styling per zone type
ZONE_TYPE_DEFAULTS = {
    ZONE_TYPE_CRANE: {"color": "#F97316", "severity": SEVERITY_HIGH, "label": "CRANE SWING ZONE"},
    ZONE_TYPE_EXCAVATION: {"color": "#DC2626", "severity": SEVERITY_CRITICAL, "label": "EXCAVATION PIT"},
    ZONE_TYPE_MACHINERY: {"color": "#F59E0B", "severity": SEVERITY_HIGH, "label": "MACHINERY OPERATING ZONE"},
    ZONE_TYPE_RESTRICTED: {"color": "#E11D48", "severity": SEVERITY_MEDIUM, "label": "RESTRICTED ACCESS ZONE"}
}


class SafetyMonitor:
    """
    Advanced multi-zone polygon monitor tracking worker intrusions,
    dwell times, and lifecycle transitions.
    """

    def __init__(
        self,
        zones: Optional[List[Dict[str, Any]]] = None,
        alert_cooldown_seconds: float = 12.0
    ):
        self.zones: List[Dict[str, Any]] = zones or []
        self.alert_cooldown = alert_cooldown_seconds

        # Worker zone state tracking:
        # (track_id, zone_name) -> { "entry_time": float, "last_seen_time": float, "last_alerted_time": float }
        self.active_intrusions: Dict[Tuple[int, str], Dict[str, Any]] = {}
        # Historical completed intrusion events
        self.incident_history: List[Dict[str, Any]] = []

    def set_zones(self, zones: List[Dict[str, Any]]):
        """Updates monitored danger zones."""
        self.zones = zones

    def _hex_to_bgr(self, hex_color: str) -> Tuple[int, int, int]:
        if not hex_color or not hex_color.startswith("#") or len(hex_color) != 7:
            return (0, 0, 255)
        r = int(hex_color[1:3], 16)
        g = int(hex_color[3:5], 16)
        b = int(hex_color[5:7], 16)
        return (b, g, r)

    def check_point_in_zone(
        self,
        point: Tuple[float, float],
        frame_w: int,
        frame_h: int
    ) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Backward-compatible point-in-zone check.
        Returns: (is_inside, zone_name, zone_dict)
        """
        px, py = point
        for zone in self.zones:
            if not zone.get("is_active", True):
                continue

            coords = zone.get("coordinates", [])
            if len(coords) < 3:
                continue

            pts = []
            for pt in coords:
                x_norm, y_norm = pt[0], pt[1]
                x_px = int(x_norm * frame_w) if x_norm <= 1.0 else int(x_norm)
                y_px = int(y_norm * frame_h) if y_norm <= 1.0 else int(y_norm)
                pts.append([x_px, y_px])

            poly_pts = np.array(pts, dtype=np.int32)
            dist = cv2.pointPolygonTest(poly_pts, (float(px), float(py)), False)
            if dist >= 0:
                return True, zone.get("name", "Restricted Area"), zone

        return False, "", {}

    def get_all_zones_for_point(
        self,
        point: Tuple[float, float],
        frame_w: int,
        frame_h: int
    ) -> List[Dict[str, Any]]:
        """Finds all overlapping active danger zones that contain the given point."""
        px, py = point
        matched = []
        for zone in self.zones:
            if not zone.get("is_active", True):
                continue
            coords = zone.get("coordinates", [])
            if len(coords) < 3:
                continue

            pts = []
            for pt in coords:
                x_norm, y_norm = pt[0], pt[1]
                x_px = int(x_norm * frame_w) if x_norm <= 1.0 else int(x_norm)
                y_px = int(y_norm * frame_h) if y_norm <= 1.0 else int(y_norm)
                pts.append([x_px, y_px])

            poly_pts = np.array(pts, dtype=np.int32)
            dist = cv2.pointPolygonTest(poly_pts, (float(px), float(py)), False)
            if dist >= 0:
                matched.append(zone)
        return matched

    def update_worker_zones(
        self,
        tracked_workers: List[Dict[str, Any]],
        frame_w: int,
        frame_h: int,
        current_timestamp: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Updates worker tracking state across danger zones.
        Detects lifecycle transitions: ENTRY, INSIDE, EXIT.
        Applies duplicate suppression using cooldown periods.
        Returns: list of zone events generated in this step.
        """
        now = current_timestamp if current_timestamp is not None else time.time()
        events = []

        # Current set of (track_id, zone_name) observed inside in this frame
        current_inside = set()

        for worker in tracked_workers:
            track_id = worker.get("track_id")
            if track_id is None:
                # If unassigned tracking id, skip lifecycle state machine
                continue

            # Footpoint: bottom-center of bounding box
            if "foot_x" in worker and worker["foot_x"] is not None:
                foot_x = float(worker["foot_x"])
            elif "x1" in worker and "x2" in worker:
                foot_x = float(worker["x1"] + worker["x2"]) / 2.0
            else:
                foot_x = 0.0

            if "foot_y" in worker and worker["foot_y"] is not None:
                foot_y = float(worker["foot_y"])
            elif "y2" in worker:
                foot_y = float(worker["y2"])
            else:
                foot_y = 0.0

            matched_zones = self.get_all_zones_for_point((foot_x, foot_y), frame_w, frame_h)

            for zone in matched_zones:
                z_name = zone.get("name", "Restricted Area")
                z_type = zone.get("zone_type", ZONE_TYPE_RESTRICTED)
                z_sev = zone.get("severity", SEVERITY_HIGH)
                z_id = zone.get("id")

                key = (track_id, z_name)
                current_inside.add(key)

                if key not in self.active_intrusions:
                    # New ENTRY event!
                    self.active_intrusions[key] = {
                        "entry_time": now,
                        "last_seen_time": now,
                        "last_alerted_time": now,
                        "zone_name": z_name,
                        "zone_type": z_type,
                        "severity": z_sev,
                        "zone_id": z_id,
                        "track_id": track_id
                    }

                    event = {
                        "event_type": EVENT_ENTRY,
                        "track_id": track_id,
                        "zone_name": z_name,
                        "zone_type": z_type,
                        "severity": z_sev,
                        "zone_id": z_id,
                        "duration_seconds": 0.0,
                        "is_new_alert": True,
                        "timestamp": datetime.utcnow().isoformat(),
                        "foot_point": [foot_x, foot_y]
                    }
                    events.append(event)
                    self.incident_history.append(event)
                else:
                    # Worker continues INSIDE zone
                    entry_info = self.active_intrusions[key]
                    entry_info["last_seen_time"] = now
                    dwell = round(now - entry_info["entry_time"], 1)

                    # Check alert cooldown for repeated warnings
                    should_alert = False
                    if (now - entry_info["last_alerted_time"]) >= self.alert_cooldown:
                        should_alert = True
                        entry_info["last_alerted_time"] = now

                    event = {
                        "event_type": EVENT_INSIDE,
                        "track_id": track_id,
                        "zone_name": z_name,
                        "zone_type": z_type,
                        "severity": z_sev,
                        "zone_id": z_id,
                        "duration_seconds": dwell,
                        "is_new_alert": should_alert,
                        "timestamp": datetime.utcnow().isoformat(),
                        "foot_point": [foot_x, foot_y]
                    }
                    events.append(event)

        # Check for workers that exited the zones in this frame
        # If an intrusion was active but key not in current_inside
        active_keys = list(self.active_intrusions.keys())
        for key in active_keys:
            if key not in current_inside:
                info = self.active_intrusions.pop(key)
                duration = round(now - info["entry_time"], 1)

                exit_event = {
                    "event_type": EVENT_EXIT,
                    "track_id": info["track_id"],
                    "zone_name": info["zone_name"],
                    "zone_type": info["zone_type"],
                    "severity": info["severity"],
                    "zone_id": info["zone_id"],
                    "duration_seconds": duration,
                    "is_new_alert": False,
                    "timestamp": datetime.utcnow().isoformat()
                }
                events.append(exit_event)
                self.incident_history.append(exit_event)

        return events

    def draw_zones(self, frame: np.ndarray, alpha: float = 0.28) -> np.ndarray:
        """
        Draws stylish semi-transparent danger polygons, hazard borders,
        and severity banners.
        """
        if not self.zones:
            return frame

        h, w = frame.shape[:2]
        overlay = frame.copy()

        # Find which zones currently have active intrusions
        active_zone_names = {k[1] for k in self.active_intrusions.keys()}

        for zone in self.zones:
            if not zone.get("is_active", True):
                continue

            coords = zone.get("coordinates", [])
            if len(coords) < 3:
                continue

            pts = []
            for pt in coords:
                x_norm, y_norm = pt[0], pt[1]
                x_px = int(x_norm * w) if x_norm <= 1.0 else int(x_norm)
                y_px = int(y_norm * h) if y_norm <= 1.0 else int(y_norm)
                pts.append([x_px, y_px])

            poly_pts = np.array([pts], dtype=np.int32)
            z_type = zone.get("zone_type", ZONE_TYPE_RESTRICTED)
            type_cfg = ZONE_TYPE_DEFAULTS.get(z_type, ZONE_TYPE_DEFAULTS[ZONE_TYPE_RESTRICTED])
            
            hex_color = zone.get("color", type_cfg["color"])
            bgr_color = self._hex_to_bgr(hex_color)
            severity = zone.get("severity", type_cfg["severity"]).upper()
            zone_name = zone.get("name", type_cfg["label"]).upper()

            is_occupied = zone_name in active_zone_names or zone.get("name", "") in active_zone_names

            # If occupied, increase fill intensity and add flashing border
            border_thickness = 3 if is_occupied else 2
            border_color = (0, 0, 255) if is_occupied else bgr_color

            # Fill translucent polygon
            cv2.fillPoly(overlay, poly_pts, bgr_color)

            # Draw perimeter border
            cv2.polylines(
                frame,
                poly_pts,
                isClosed=True,
                color=border_color,
                thickness=border_thickness,
                lineType=cv2.LINE_AA
            )

            # Draw hazard corner pins / vertices
            for p in pts:
                cv2.circle(frame, (p[0], p[1]), 4, (255, 255, 255), -1, cv2.LINE_AA)
                cv2.circle(frame, (p[0], p[1]), 6, border_color, 1, cv2.LINE_AA)

            # Header badge
            status_tag = "[INTRUSION ALERT]" if is_occupied else f"[{severity}]"
            badge_text = f"{zone_name} {status_tag}"

            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.46
            thickness = 1
            (tw, th), _ = cv2.getTextSize(badge_text, font, font_scale, thickness)

            first_pt = pts[0]
            lx = max(5, min(w - tw - 12, first_pt[0]))
            ly = max(th + 10, min(h - 10, first_pt[1] - 6))

            badge_bg = (20, 20, 60) if is_occupied else (15, 20, 28)
            cv2.rectangle(frame, (lx - 4, ly - th - 6), (lx + tw + 6, ly + 4), badge_bg, -1)
            cv2.rectangle(frame, (lx - 4, ly - th - 6), (lx + tw + 6, ly + 4), border_color, 1)
            cv2.putText(frame, badge_text, (lx + 2, ly - 2), font, font_scale, (255, 255, 255), thickness, cv2.LINE_AA)

        # Blend polygon overlay
        cv2.addWeighted(overlay, 0.35, frame, 0.65, 0, frame)
        return frame
