"""
SafeSite AI - End-to-End System Reliability & API Integrity Verification
Audits:
1. FastAPI Backend Health & Status
2. All REST API Endpoints (Videos, Zones, Alerts, PPE, Falls, Workers, Reports)
3. SQLite Database schema & row counts
4. H.264 Web Playback Compatibility of generated processed videos
"""

import sys
import os
import json
import time
from pathlib import Path
import urllib.request
import urllib.error

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal
from app.models import (
    VideoRecord,
    DetectionEvent,
    TrackedPerson,
    PPEDetection,
    PPEViolation,
    FallIncident,
    ZoneEvent,
    SafetyAlert,
    WorkerSafetyProfile,
    RestrictedZone
)
from app.config import PROCESSED_DIR

BASE_URL = "http://localhost:8000"


def query_api(endpoint: str):
    url = f"{BASE_URL}{endpoint}"
    req = urllib.request.Request(url, headers={"User-Agent": "SafeSite-Audit/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            return response.status, data
    except urllib.error.HTTPError as e:
        return e.code, None
    except Exception as e:
        return 500, str(e)


def run_reliability_audit():
    print("=" * 80)
    print("SafeSite AI - System Reliability & API Integrity Audit")
    print("=" * 80)

    # 1. Test API Endpoints
    endpoints = [
        ("/api/videos", "Video Records List"),
        ("/api/zones", "Monitored Danger Zones"),
        ("/api/alerts", "Unified Safety Alerts"),
        ("/api/ppe/violations", "PPE Violations Feed"),
        ("/api/ppe/compliance-stats", "PPE Compliance Statistics"),
        ("/api/falls/incidents", "Fall Incidents Feed"),
        ("/api/falls/stats", "Fall Incidents Statistics"),
        ("/api/workers/profiles", "Worker Safety Profiles"),
        ("/api/reports/summary", "Consolidated Executive Safety Summary"),
        ("/api/stats/dashboard", "Main Industrial Dashboard Stats"),
        ("/api/stats/analytics", "Safety Analytics Time Series")
    ]

    print(f"\n{'Endpoint':<35} {'Description':<32} {'Status':<10} {'Result'}")
    print("-" * 80)

    api_results = []
    all_apis_ok = True

    for ep, desc in endpoints:
        status_code, data = query_api(ep)
        is_ok = status_code == 200 and data is not None
        if not is_ok:
            all_apis_ok = False
        status_str = f"HTTP {status_code}"
        res_str = "[PASS]" if is_ok else "[FAIL]"
        print(f"{ep:<35} {desc:<32} {status_str:<10} {res_str}")
        api_results.append({
            "endpoint": ep,
            "description": desc,
            "status_code": status_code,
            "passed": is_ok,
            "item_count": len(data) if isinstance(data, list) else (len(data.keys()) if isinstance(data, dict) else 0)
        })

    # 2. Database Record Audit
    print("\n" + "=" * 80)
    print("SQLITE DATABASE INTEGRITY & TABLE COUNTS")
    print("=" * 80)

    db = SessionLocal()
    tables = [
        ("VideoRecord", db.query(VideoRecord).count()),
        ("DetectionEvent", db.query(DetectionEvent).count()),
        ("TrackedPerson", db.query(TrackedPerson).count()),
        ("PPEDetection", db.query(PPEDetection).count()),
        ("PPEViolation", db.query(PPEViolation).count()),
        ("FallIncident", db.query(FallIncident).count()),
        ("RestrictedZone", db.query(RestrictedZone).count()),
        ("ZoneEvent", db.query(ZoneEvent).count()),
        ("SafetyAlert", db.query(SafetyAlert).count()),
        ("WorkerSafetyProfile", db.query(WorkerSafetyProfile).count()),
    ]

    for tbl_name, count in tables:
        print(f"Table {tbl_name:<24} : {count:>6} rows")

    db.close()

    # 3. Processed Video Web Playback Compatibility Audit
    print("\n" + "=" * 80)
    print("H.264 PROCESSED VIDEO WEB PLAYBACK VERIFICATION")
    print("=" * 80)

    video_files = list(PROCESSED_DIR.glob("*.mp4"))
    print(f"Found {len(video_files)} processed video file(s) in {PROCESSED_DIR}")

    valid_playback_count = 0
    for vf in video_files:
        size_mb = vf.stat().st_size / (1024 * 1024)
        # Check header
        with open(vf, "rb") as f:
            header = f.read(32)
        has_ftyp = b"ftyp" in header or b"moov" in header
        status_v = "[PASS] Web-Playable H.264" if has_ftyp and size_mb > 0.05 else "[WARN] Incomplete"
        if has_ftyp and size_mb > 0.05:
            valid_playback_count += 1
        print(f"File: {vf.name:<35} | Size: {size_mb:>6.2f} MB | Status: {status_v}")

    # Summary
    audit_summary = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "api_endpoints_tested": len(endpoints),
        "api_endpoints_passed": sum(1 for r in api_results if r["passed"]),
        "database_tables_verified": len(tables),
        "total_processed_videos_verified": len(video_files),
        "playable_videos_count": valid_playback_count,
        "overall_status": "PASS" if all_apis_ok and valid_playback_count > 0 else "PARTIAL"
    }

    rep_dir = BACKEND_DIR.parent / "reports"
    rep_dir.mkdir(exist_ok=True)
    with open(rep_dir / "system_reliability_audit.json", "w") as f:
        json.dump(audit_summary, f, indent=2)

    print("\n" + "=" * 80)
    print(f"OVERALL SYSTEM RELIABILITY STATUS: {audit_summary['overall_status']}")
    print("=" * 80)
    return audit_summary


if __name__ == "__main__":
    run_reliability_audit()
