import cv2
import numpy as np
from typing import List, Dict, Any, Tuple

class SafetyMonitor:
    def __init__(self, zones: List[Dict[str, Any]] = None):
        """
        zones: list of dicts with:
        - name: str
        - coordinates: list of [x, y] in normalized (0..1) coordinates
        - color: tuple of BGR or hex string
        - zone_type: str ("danger", "warning", "restricted")
        """
        self.zones = zones or []

    def set_zones(self, zones: List[Dict[str, Any]]):
        self.zones = zones

    def _hex_to_bgr(self, hex_color: str) -> Tuple[int, int, int]:
        if not hex_color or not hex_color.startswith("#") or len(hex_color) != 7:
            return (0, 0, 255)  # default Red in BGR
        r = int(hex_color[1:3], 16)
        g = int(hex_color[3:5], 16)
        b = int(hex_color[5:7], 16)
        return (b, g, r)

    def check_point_in_zone(self, point: Tuple[float, float], frame_w: int, frame_h: int) -> Tuple[bool, str, Dict[str, Any]]:
        """
        point: (x, y) in pixel coordinates (e.g. bottom-center of bounding box)
        Returns: (is_inside, zone_name, zone_dict)
        """
        px, py = point
        for zone in self.zones:
            coords = zone.get("coordinates", [])
            if len(coords) < 3:
                continue

            # Convert normalized coordinates to pixel coordinates
            pts = []
            for pt in coords:
                x_norm, y_norm = pt[0], pt[1]
                # If coords are already in pixels or normalized
                x_px = int(x_norm * frame_w) if x_norm <= 1.0 else int(x_norm)
                y_px = int(y_norm * frame_h) if y_norm <= 1.0 else int(y_norm)
                pts.append([x_px, y_px])

            poly_pts = np.array(pts, dtype=np.int32)
            # pointPolygonTest: > 0 inside, == 0 on edge, < 0 outside
            dist = cv2.pointPolygonTest(poly_pts, (float(px), float(py)), False)
            if dist >= 0:
                return True, zone.get("name", "Restricted Area"), zone

        return False, "", {}

    def draw_zones(self, frame: np.ndarray, alpha: float = 0.25) -> np.ndarray:
        """
        Draws semi-transparent polygon overlays and labels for all active restricted zones.
        """
        if not self.zones:
            return frame

        h, w = frame.shape[:2]
        overlay = frame.copy()

        for zone in self.zones:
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
            hex_color = zone.get("color", "#EF4444")
            bgr_color = self._hex_to_bgr(hex_color)

            # Fill translucent polygon
            cv2.fillPoly(overlay, poly_pts, bgr_color)

            # Draw solid border
            cv2.polylines(frame, poly_pts, isClosed=True, color=bgr_color, thickness=2, lineType=cv2.LINE_AA)

            # Draw label
            zone_name = zone.get("name", "RESTRICTED ZONE").upper()
            first_pt = pts[0]
            label_text = f"ZONE: {zone_name}"
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.55
            thickness = 1
            (text_w, text_h), baseline = cv2.getTextSize(label_text, font, font_scale, thickness)

            lx = max(5, min(w - text_w - 10, first_pt[0]))
            ly = max(text_h + 10, min(h - 10, first_pt[1] - 5))

            # Label badge
            cv2.rectangle(frame, (lx - 4, ly - text_h - 4), (lx + text_w + 4, ly + 4), (20, 20, 30), -1)
            cv2.rectangle(frame, (lx - 4, ly - text_h - 4), (lx + text_w + 4, ly + 4), bgr_color, 1)
            cv2.putText(frame, label_text, (lx, ly), font, font_scale, (255, 255, 255), thickness, cv2.LINE_AA)

        # Blend overlay
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        return frame
