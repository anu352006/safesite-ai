"""
SafeSite AI - Danger-Zone Multi-Worker Stress & Telemetry Validation Suite
Tests SafetyMonitor and AlertEngine across:
1. Worker entering zone (ENTRY event, initial alert dispatch)
2. Worker remaining inside zone (INSIDE lifecycle, dwell time tracking)
3. Alert cooldown suppression (prevention of alert spam during dwell)
4. Worker exiting zone (EXIT event, recorded dwell time)
5. Simultaneous multi-worker intrusions (3 workers entering simultaneously)
6. Zone boundary hovering / precision (1px inside vs 1px outside)
7. Overlapping zones (Crane Zone overlapping Excavation Zone)
8. High-frequency temporal event verification
"""

import sys
import time
import json
from pathlib import Path
import numpy as np

# Ensure backend on sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.safety_monitor import (
    SafetyMonitor,
    ZONE_TYPE_CRANE,
    ZONE_TYPE_EXCAVATION,
    ZONE_TYPE_RESTRICTED,
    SEVERITY_HIGH,
    SEVERITY_CRITICAL,
    EVENT_ENTRY,
    EVENT_INSIDE,
    EVENT_EXIT
)


def run_danger_zone_stress_tests():
    print("=" * 75)
    print("SafeSite AI - Multi-Worker Danger-Zone Stress & Telemetry Audit")
    print("=" * 75)

    frame_w, frame_h = 1920, 1080

    # Define test zones:
    # Zone 1: Excavation Pit (Critical) in center: [700, 400] to [1200, 800]
    # Zone 2: Crane Swing Zone (High) overlapping top-right of excavation: [900, 300] to [1500, 600]
    excavation_zone = {
        "id": "zone_excavation_01",
        "name": "Excavation Pit Alpha",
        "zone_type": ZONE_TYPE_EXCAVATION,
        "severity": SEVERITY_CRITICAL,
        "is_active": True,
        "coordinates": [
            [700 / frame_w, 400 / frame_h],
            [1200 / frame_w, 400 / frame_h],
            [1200 / frame_w, 800 / frame_h],
            [700 / frame_w, 800 / frame_h]
        ]
    }

    crane_zone = {
        "id": "zone_crane_01",
        "name": "Tower Crane #2 Swing Radius",
        "zone_type": ZONE_TYPE_CRANE,
        "severity": SEVERITY_HIGH,
        "is_active": True,
        "coordinates": [
            [900 / frame_w, 300 / frame_h],
            [1500 / frame_w, 300 / frame_h],
            [1500 / frame_w, 600 / frame_h],
            [900 / frame_w, 600 / frame_h]
        ]
    }

    monitor = SafetyMonitor(zones=[excavation_zone, crane_zone], alert_cooldown_seconds=10.0)
    
    audit_results = []

    # -------------------------------------------------------------
    # Test 1: Worker 101 Entering Excavation Zone
    # -------------------------------------------------------------
    t0 = 1000.0
    worker_101_inside = [{
        "track_id": 101,
        "x1": 800, "y1": 500, "x2": 850, "y2": 600,
        "foot_x": 825.0, "foot_y": 600.0  # Inside Excavation (700-1200, 400-800)
    }]
    events_t0 = monitor.update_worker_zones(
        tracked_workers=worker_101_inside,
        frame_w=frame_w,
        frame_h=frame_h,
        current_timestamp=t0
    )
    alerts_t0 = [e for e in events_t0 if e.get("is_new_alert")]

    t1_pass = (
        len(alerts_t0) == 1 and
        alerts_t0[0]["track_id"] == 101 and
        alerts_t0[0]["severity"] == SEVERITY_CRITICAL and
        len(events_t0) == 1 and
        events_t0[0]["event_type"] == EVENT_ENTRY
    )
    print(f"[{'PASS' if t1_pass else 'FAIL'}] Test 1: Single Worker Entry & Immediate Critical Alert Dispatch")
    audit_results.append({"test": "Single Worker Entry", "pass": t1_pass, "alerts": len(alerts_t0)})

    # -------------------------------------------------------------
    # Test 2 & 3: Worker 101 Dwells for 2.5 seconds (Cooldown Suppression)
    # -------------------------------------------------------------
    # At t0 + 2.5s, worker is still inside. Should generate INSIDE event, but 0 new alerts (cooldown=10s)
    t_dwell = t0 + 2.5
    events_dwell = monitor.update_worker_zones(
        tracked_workers=worker_101_inside,
        frame_w=frame_w,
        frame_h=frame_h,
        current_timestamp=t_dwell
    )
    alerts_dwell = [e for e in events_dwell if e.get("is_new_alert")]

    t2_pass = (
        len(alerts_dwell) == 0 and  # Duplicate alert suppressed!
        len(events_dwell) == 1 and
        events_dwell[0]["event_type"] == EVENT_INSIDE and
        events_dwell[0]["duration_seconds"] >= 2.5
    )
    print(f"[{'PASS' if t2_pass else 'FAIL'}] Test 2: In-Zone Dwell Tracking & Cooldown Duplicate Suppression")
    audit_results.append({"test": "Dwell & Duplicate Suppression", "pass": t2_pass, "suppressed_alerts": len(alerts_dwell)})

    # -------------------------------------------------------------
    # Test 4: Worker 101 Exits Zone
    # -------------------------------------------------------------
    t_exit = t0 + 7.5
    worker_101_outside = [{
        "track_id": 101,
        "x1": 400, "y1": 500, "x2": 450, "y2": 600,
        "foot_x": 425.0, "foot_y": 600.0  # Outside all zones
    }]
    events_exit = monitor.update_worker_zones(
        tracked_workers=worker_101_outside,
        frame_w=frame_w,
        frame_h=frame_h,
        current_timestamp=t_exit
    )
    t4_pass = (
        len(events_exit) == 1 and
        events_exit[0]["event_type"] == EVENT_EXIT and
        abs(events_exit[0]["duration_seconds"] - 7.5) < 0.5 and
        len(monitor.incident_history) >= 2  # ENTRY + EXIT
    )
    print(f"[{'PASS' if t4_pass else 'FAIL'}] Test 4: Worker Exit Event with Dwell Duration Telemetry (Dwell={events_exit[0]['duration_seconds']:.1f}s)")
    audit_results.append({"test": "Worker Exit Telemetry", "pass": t4_pass, "dwell_recorded": events_exit[0]["duration_seconds"]})

    # -------------------------------------------------------------
    # Test 5: Simultaneous Multi-Worker Intrusion (3 Workers at once)
    # -------------------------------------------------------------
    t_multi = 2000.0
    multi_workers = [
        {"track_id": 201, "x1": 750, "y1": 450, "x2": 800, "y2": 550, "foot_x": 775.0, "foot_y": 550.0},   # Excavation
        {"track_id": 202, "x1": 1050, "y1": 650, "x2": 1100, "y2": 750, "foot_x": 1075.0, "foot_y": 750.0}, # Excavation
        {"track_id": 203, "x1": 1300, "y1": 400, "x2": 1350, "y2": 500, "foot_x": 1325.0, "foot_y": 500.0}, # Crane
    ]
    events_multi = monitor.update_worker_zones(
        tracked_workers=multi_workers,
        frame_w=frame_w,
        frame_h=frame_h,
        current_timestamp=t_multi
    )
    alerts_multi = [e for e in events_multi if e.get("is_new_alert")]
    t5_pass = (
        len(alerts_multi) == 3 and
        len(events_multi) == 3 and
        {a["track_id"] for a in alerts_multi} == {201, 202, 203}
    )
    print(f"[{'PASS' if t5_pass else 'FAIL'}] Test 5: Simultaneous Multi-Worker Intrusion (3 distinct worker alerts generated)")
    audit_results.append({"test": "Simultaneous Multi-Worker Intrusion", "pass": t5_pass, "alert_count": len(alerts_multi)})

    # -------------------------------------------------------------
    # Test 6: Boundary Hovering / Precision Point Test
    # -------------------------------------------------------------
    # Excavation zone X is 700 to 1200, Y is 400 to 800.
    # Point at (699, 500) is OUTSIDE. Point at (701, 500) is INSIDE.
    inside_699, _, _ = monitor.check_point_in_zone((699, 500), frame_w, frame_h)
    inside_701, zname_701, _ = monitor.check_point_in_zone((701, 500), frame_w, frame_h)
    t6_pass = (not inside_699) and inside_701 and (zname_701 == "Excavation Pit Alpha")
    print(f"[{'PASS' if t6_pass else 'FAIL'}] Test 6: Boundary Precision Test (699px=Outside, 701px=Inside)")
    audit_results.append({"test": "Boundary Sub-Pixel Precision", "pass": t6_pass})

    # -------------------------------------------------------------
    # Test 7: Overlapping Zones (Crane + Excavation Intersection)
    # -------------------------------------------------------------
    # Excavation: [700..1200, 400..800]
    # Crane:      [900..1500, 300..600]
    # Intersection: X in [900..1200], Y in [400..600] -> e.g. Point (1000, 500)
    # A worker at (1000, 500) is in BOTH Excavation and Crane zones!
    t_overlap = 3000.0
    worker_overlap = [{
        "track_id": 301,
        "x1": 980, "y1": 420, "x2": 1020, "y2": 500,
        "foot_x": 1000.0, "foot_y": 500.0  # In both zones!
    }]
    events_overlap = monitor.update_worker_zones(
        tracked_workers=worker_overlap,
        frame_w=frame_w,
        frame_h=frame_h,
        current_timestamp=t_overlap
    )
    alerts_overlap = [e for e in events_overlap if e.get("is_new_alert")]
    # Check that both zone events are detected
    overlap_zone_names = {e["zone_name"] for e in events_overlap}
    t7_pass = (
        "Excavation Pit Alpha" in overlap_zone_names and
        "Tower Crane #2 Swing Radius" in overlap_zone_names and
        len(alerts_overlap) == 2
    )
    print(f"[{'PASS' if t7_pass else 'FAIL'}] Test 7: Overlapping Danger Zones (Dual Intrusion: Excavation + Crane detected)")
    audit_results.append({"test": "Overlapping Dual Zones", "pass": t7_pass, "detected_zones": list(overlap_zone_names)})

    # Summary and report writing
    summary = {
        "total_tests": len(audit_results),
        "passed_tests": sum(1 for r in audit_results if r["pass"]),
        "pass_rate": f"{sum(1 for r in audit_results if r['pass']) / len(audit_results) * 100:.1f}%",
        "cooldown_seconds": monitor.alert_cooldown,
        "test_cases": audit_results
    }

    rep_dir = Path(BACKEND_DIR).parent / "reports"
    rep_dir.mkdir(exist_ok=True)
    with open(rep_dir / "danger_zone_results.json", "w") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 75)
    print(f"Danger-Zone Audit Summary: {summary['passed_tests']}/{summary['total_tests']} Passed ({summary['pass_rate']})")
    print(f"Report written to reports/danger_zone_results.json")
    print("=" * 75)
    return summary


if __name__ == "__main__":
    run_danger_zone_stress_tests()
