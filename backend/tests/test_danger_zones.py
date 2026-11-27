"""
Test Suite for SafeSite AI Advanced Danger-Zone Monitoring Engine
Tests multi-zone polygon checks, lifecycle events (ENTRY -> INSIDE -> EXIT),
cooldown duplicate suppression, and zone rendering.
"""

import sys
import os
from pathlib import Path
import cv2
import numpy as np

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.ai.safety_monitor import (
    SafetyMonitor,
    ZONE_TYPE_CRANE,
    ZONE_TYPE_EXCAVATION,
    ZONE_TYPE_MACHINERY,
    SEVERITY_CRITICAL,
    SEVERITY_HIGH,
    EVENT_ENTRY,
    EVENT_INSIDE,
    EVENT_EXIT
)


def test_danger_zones_lifecycle():
    print("\n--- TEST 1: Danger Zone Lifecycle & Duplicate Suppression ---")

    test_zones = [
        {
            "id": 1,
            "name": "Excavation Pit A",
            "zone_type": ZONE_TYPE_EXCAVATION,
            "severity": SEVERITY_CRITICAL,
            "coordinates": [[0.1, 0.1], [0.5, 0.1], [0.5, 0.5], [0.1, 0.5]],
            "is_active": True,
            "color": "#DC2626"
        },
        {
            "id": 2,
            "name": "Crane Swing Sector 1",
            "zone_type": ZONE_TYPE_CRANE,
            "severity": SEVERITY_HIGH,
            "coordinates": [[0.6, 0.1], [0.9, 0.1], [0.9, 0.5], [0.6, 0.5]],
            "is_active": True,
            "color": "#F97316"
        },
        {
            "id": 3,
            "name": "Inactive Maintenance Zone",
            "zone_type": ZONE_TYPE_MACHINERY,
            "severity": SEVERITY_HIGH,
            "coordinates": [[0.1, 0.6], [0.5, 0.6], [0.5, 0.9], [0.1, 0.9]],
            "is_active": False,
            "color": "#F59E0B"
        }
    ]

    monitor = SafetyMonitor(zones=test_zones, alert_cooldown_seconds=10.0)
    frame_w, frame_h = 1000, 1000

    # Step 1: Worker 10 outside zones (at x=50, y=50)
    w_outside = [{"track_id": 10, "x1": 40, "y1": 20, "x2": 60, "y2": 50, "foot_x": 50, "foot_y": 50}]
    ev_0 = monitor.update_worker_zones(w_outside, frame_w, frame_h, current_timestamp=100.0)
    assert len(ev_0) == 0, "Outside worker should generate no zone events"

    # Step 2: Worker 10 ENTERS Excavation Pit A (at x=250, y=250)
    w_inside = [{"track_id": 10, "x1": 240, "y1": 200, "x2": 260, "y2": 250, "foot_x": 250, "foot_y": 250}]
    ev_entry = monitor.update_worker_zones(w_inside, frame_w, frame_h, current_timestamp=101.0)
    assert len(ev_entry) == 1, f"Expected 1 entry event, got {len(ev_entry)}"
    assert ev_entry[0]["event_type"] == EVENT_ENTRY
    assert ev_entry[0]["zone_name"] == "Excavation Pit A"
    assert ev_entry[0]["is_new_alert"] is True
    print(f"Triggered: {ev_entry[0]['event_type']} -> Zone: {ev_entry[0]['zone_name']}, Severity: {ev_entry[0]['severity']}")

    # Step 3: Worker 10 remains INSIDE on next frame (timestamp 102.0)
    # Duplicate suppression test: is_new_alert should be FALSE
    ev_inside = monitor.update_worker_zones(w_inside, frame_w, frame_h, current_timestamp=102.0)
    assert len(ev_inside) == 1
    assert ev_inside[0]["event_type"] == EVENT_INSIDE
    assert ev_inside[0]["is_new_alert"] is False, "Duplicate alert must be suppressed during continuous presence"
    assert ev_inside[0]["duration_seconds"] == 1.0
    print(f"Triggered: {ev_inside[0]['event_type']} -> Dwell: {ev_inside[0]['duration_seconds']}s, Duplicate Suppressed: True")

    # Step 4: After cooldown elapsed (timestamp 115.0: 14s later), is_new_alert should be True (reminder)
    ev_cooldown = monitor.update_worker_zones(w_inside, frame_w, frame_h, current_timestamp=115.0)
    assert len(ev_cooldown) == 1
    assert ev_cooldown[0]["event_type"] == EVENT_INSIDE
    assert ev_cooldown[0]["is_new_alert"] is True, "Expected cooldown reminder alert"
    print(f"Triggered: Cooldown Reminder Alert after {ev_cooldown[0]['duration_seconds']}s")

    # Step 5: Worker 10 EXITS the zone (moves back to x=50, y=50 at timestamp 118.0)
    ev_exit = monitor.update_worker_zones(w_outside, frame_w, frame_h, current_timestamp=118.0)
    assert len(ev_exit) == 1
    assert ev_exit[0]["event_type"] == EVENT_EXIT
    assert ev_exit[0]["duration_seconds"] == 17.0
    print(f"Triggered: {ev_exit[0]['event_type']} -> Total Duration: {ev_exit[0]['duration_seconds']}s")

    # Step 6: Test Inactive Zone (point inside inactive zone should NOT trigger)
    pt_inactive = (300, 750)
    is_in, z_name, _ = monitor.check_point_in_zone(pt_inactive, frame_w, frame_h)
    assert not is_in, "Inactive zone must not detect intrusion"

    print("[PASS] TEST 1: Danger Zone Lifecycle & Duplicate Suppression succeeded.")


def test_zone_drawing():
    print("\n--- TEST 2: Danger Zone Polygon Rendering ---")
    image_path = backend_dir / "tests" / "sample_media" / "frame_real_worker_zone_cctv.jpg"
    assert image_path.exists()
    img = cv2.imread(str(image_path))

    test_zones = [
        {
            "id": 1,
            "name": "Excavation Pit North",
            "zone_type": ZONE_TYPE_EXCAVATION,
            "severity": SEVERITY_CRITICAL,
            "coordinates": [[0.05, 0.6], [0.45, 0.6], [0.45, 0.95], [0.05, 0.95]],
            "is_active": True,
            "color": "#DC2626"
        },
        {
            "id": 2,
            "name": "Tower Crane Swing Radius",
            "zone_type": ZONE_TYPE_CRANE,
            "severity": SEVERITY_HIGH,
            "coordinates": [[0.55, 0.1], [0.95, 0.1], [0.95, 0.55], [0.55, 0.55]],
            "is_active": True,
            "color": "#F97316"
        }
    ]

    monitor = SafetyMonitor(zones=test_zones)
    annotated = monitor.draw_zones(img)

    out_dir = backend_dir / "tests" / "test_outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "danger_zones_rendered.jpg"
    cv2.imwrite(str(out_path), annotated)
    print(f"Saved danger zone render to: {out_path}")
    print("[PASS] TEST 2: Danger Zone Polygon Rendering succeeded.")


if __name__ == "__main__":
    test_danger_zones_lifecycle()
    test_zone_drawing()
    print("\nALL DANGER ZONE TESTS PASSED SUCCESSFULLY!")
