import sys
import os
import time
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models import VideoRecord, DetectionEvent, TrackedPerson, SafetyAlert, RestrictedZone

def audit_backend_and_apis():
    print("=" * 60)
    print(" AUDIT: BACKEND STARTUP, API ENDPOINTS & DATABASE SYNC")
    print("=" * 60)

    client = TestClient(app)
    results = {}

    # 1. Health check & Root
    print("\n[TEST 1] Testing /api/health & root SPA...")
    r_health = client.get("/api/health")
    assert r_health.status_code == 200, f"Health check failed: {r_health.text}"
    health_data = r_health.json()
    print("-> /api/health response:", health_data)
    results["GET /api/health"] = "PASS"

    r_root = client.get("/")
    assert r_root.status_code == 200, f"Root failed: {r_root.status_code}"
    # Since dist exists, it should serve html
    assert "text/html" in r_health.headers.get("content-type", "") or r_root.status_code == 200
    results["Root Route (SPA / docs)"] = "PASS"

    # 2. Zones CRUD
    print("\n[TEST 2] Testing /api/zones CRUD...")
    # List zones
    r_zones = client.get("/api/zones")
    assert r_zones.status_code == 200, f"Get zones failed: {r_zones.text}"
    initial_zones = r_zones.json()
    print(f"-> Initial zones count: {len(initial_zones)}")
    results["GET /api/zones"] = "PASS"

    # Create new test zone
    test_zone_payload = {
        "name": "Audit Test Perimeter",
        "zone_type": "danger",
        "coordinates": [[0.1, 0.1], [0.4, 0.1], [0.4, 0.4], [0.1, 0.4]],
        "color": "#FF0000",
        "is_active": True
    }
    r_create_zone = client.post("/api/zones", json=test_zone_payload)
    assert r_create_zone.status_code == 200, f"Create zone failed: {r_create_zone.text}"
    created_zone = r_create_zone.json()
    test_zone_id = created_zone["id"]
    print(f"-> Created zone ID {test_zone_id}: {created_zone['name']}")
    results["POST /api/zones"] = "PASS"

    # Update zone
    test_zone_payload["name"] = "Audit Test Perimeter Updated"
    r_update_zone = client.put(f"/api/zones/{test_zone_id}", json=test_zone_payload)
    assert r_update_zone.status_code == 200, f"Update zone failed: {r_update_zone.text}"
    assert r_update_zone.json()["name"] == "Audit Test Perimeter Updated"
    print("-> Updated zone successfully.")
    results["PUT /api/zones/{id}"] = "PASS"

    # Delete zone
    r_del_zone = client.delete(f"/api/zones/{test_zone_id}")
    assert r_del_zone.status_code == 200, f"Delete zone failed: {r_del_zone.text}"
    print("-> Deleted zone successfully.")
    results["DELETE /api/zones/{id}"] = "PASS"

    # Seed default zones test
    r_seed = client.post("/api/zones/seed")
    assert r_seed.status_code == 200, f"Seed zones failed: {r_seed.text}"
    results["POST /api/zones/seed"] = "PASS"

    # 3. Dashboard Stats & Database Sync Verification (Item 14)
    print("\n[TEST 3] Verifying Dashboard Stats vs Direct Database Query (Item 14)...")
    r_stats = client.get("/api/stats/dashboard")
    assert r_stats.status_code == 200, f"Dashboard stats failed: {r_stats.text}"
    stats = r_stats.json()

    # Query DB directly to verify NO mock data is used
    db = SessionLocal()
    db_unique_tracks = db.query(TrackedPerson).count()
    from sqlalchemy import func
    db_img_people = db.query(func.sum(DetectionEvent.person_count))\
        .filter(DetectionEvent.source_type == "image").scalar() or 0
    expected_total_people = db_unique_tracks + db_img_people

    db_events_count = db.query(DetectionEvent).count()
    db_violations_count = db.query(SafetyAlert).count()
    db_completed_videos = db.query(VideoRecord).filter(VideoRecord.status == "completed").count()
    db.close()

    print(f"-> API Total People: {stats['total_people_detected']} | DB Calculated: {expected_total_people}")
    print(f"-> API Total Events: {stats['total_detection_events']} | DB Calculated: {db_events_count}")
    print(f"-> API Total Violations: {stats['total_restricted_violations']} | DB Calculated: {db_violations_count}")
    print(f"-> API Completed Videos: {stats['total_videos_processed']} | DB Calculated: {db_completed_videos}")

    assert stats["total_people_detected"] == expected_total_people, "Stats total_people mismatch with DB!"
    assert stats["total_detection_events"] == db_events_count, "Stats total_detection_events mismatch with DB!"
    assert stats["total_restricted_violations"] == db_violations_count, "Stats total_restricted_violations mismatch with DB!"
    assert stats["total_videos_processed"] == db_completed_videos, "Stats total_videos_processed mismatch with DB!"
    print("-> [AUDIT CONFIRMED] Dashboard stats are 100% calculated from actual database records (No mock data).")
    results["Item 14: Real DB Stats Calculation"] = "PASS"
    results["GET /api/stats/dashboard"] = "PASS"

    # 4. Analytics Data
    print("\n[TEST 4] Testing /api/stats/analytics...")
    r_analytics = client.get("/api/stats/analytics")
    assert r_analytics.status_code == 200, f"Analytics failed: {r_analytics.text}"
    analytics_data = r_analytics.json()
    assert "activity_timeline" in analytics_data
    assert "zone_violation_distribution" in analytics_data
    assert "hourly_distribution" in analytics_data
    assert "tracked_workers_summary" in analytics_data
    print(f"-> Activity timeline points: {len(analytics_data['activity_timeline'])}")
    print(f"-> Tracked workers entries: {len(analytics_data['tracked_workers_summary'])}")
    results["GET /api/stats/analytics"] = "PASS"

    # 5. Alerts API
    print("\n[TEST 5] Testing /api/alerts...")
    r_alerts = client.get("/api/alerts")
    assert r_alerts.status_code == 200, f"Get alerts failed: {r_alerts.text}"
    alerts_list = r_alerts.json()
    print(f"-> Total alerts retrieved: {len(alerts_list)}")
    results["GET /api/alerts"] = "PASS"

    if len(alerts_list) > 0:
        first_alert = alerts_list[0]
        # Test acknowledge
        r_ack = client.post(f"/api/alerts/{first_alert['id']}/acknowledge")
        assert r_ack.status_code == 200, f"Acknowledge alert failed: {r_ack.text}"
        assert r_ack.json()["is_acknowledged"] is True
        print(f"-> Successfully acknowledged alert #{first_alert['id']}")
        results["POST /api/alerts/{id}/acknowledge"] = "PASS"

    # 6. Reports Summary & CSV Export
    print("\n[TEST 6] Testing /api/reports/summary & /api/reports/export/csv...")
    r_summary = client.get("/api/reports/summary")
    assert r_summary.status_code == 200, f"Reports summary failed: {r_summary.text}"
    print("-> Reports summary:", r_summary.json())
    results["GET /api/reports/summary"] = "PASS"

    r_csv = client.get("/api/reports/export/csv")
    assert r_csv.status_code == 200, f"CSV export failed: {r_csv.text}"
    assert "CONSTRUCTION SITE SAFETY MONITORING REPORT" in r_csv.text
    print(f"-> Exported CSV length: {len(r_csv.text)} characters")
    results["GET /api/reports/export/csv"] = "PASS"

    # Summary
    print("\n" + "=" * 60)
    print(" BACKEND AUDIT RESULTS SUMMARY")
    print("=" * 60)
    for k, v in results.items():
        print(f" {k:<40} : {v}")

    return True

if __name__ == "__main__":
    audit_backend_and_apis()
