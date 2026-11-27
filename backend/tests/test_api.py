import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

import cv2
import numpy as np
from fastapi.testclient import TestClient
from app.main import app

def test_api_endpoints():
    print("=== Testing FastAPI Endpoints ===")
    with TestClient(app) as client:
        # 1. Health check
        print("\n[1] Testing /api/health...")
        res = client.get("/api/health")
        assert res.status_code == 200, f"Health check failed: {res.text}"
        print("-> Health check:", res.json())

        # 2. Zones
        print("\n[2] Testing /api/zones...")
        res = client.get("/api/zones")
        assert res.status_code == 200, f"Zones fetch failed: {res.text}"
        zones = res.json()
        print(f"-> Found {len(zones)} active restricted zones.")
        for z in zones:
            print(f"   Zone: {z['name']} ({z['zone_type']}) - Color: {z['color']}")

        # 3. Test image detection endpoint
        print("\n[3] Testing /api/detection/image...")
        import ultralytics
        asset_dir = Path(ultralytics.__file__).parent / "assets"
        bus_img = asset_dir / "bus.jpg"
        
        with open(bus_img, "rb") as f:
            files = {"file": ("bus.jpg", f, "image/jpeg")}
            data = {"confidence": "0.35"}
            res = client.post("/api/detection/image", files=files, data=data)
            
        assert res.status_code == 200, f"Image detection failed: {res.text}"
        det_res = res.json()
        print(f"-> People detected: {det_res['person_count']}")
        print(f"-> Violations: {det_res['violations']}")
        print(f"-> Annotated URL: {det_res['annotated_image_url']}")

        # 4. Test dashboard stats
        print("\n[4] Testing /api/stats/dashboard...")
        res = client.get("/api/stats/dashboard")
        assert res.status_code == 200
        stats = res.json()
        print(f"-> Total people detected: {stats['total_people_detected']}")
        print(f"-> Total detection events: {stats['total_detection_events']}")
        print(f"-> Total restricted violations: {stats['total_restricted_violations']}")

        # 5. Test reports summary
        print("\n[5] Testing /api/reports/summary...")
        res = client.get("/api/reports/summary")
        assert res.status_code == 200
        rep = res.json()
        print(f"-> Report summary: {rep}")

        # 6. Test CSV report export
        print("\n[6] Testing /api/reports/export/csv...")
        res = client.get("/api/reports/export/csv")
        assert res.status_code == 200
        assert "CONSTRUCTION SITE SAFETY MONITORING REPORT" in res.text
        print("-> CSV report exported successfully!")

    print("\n=== All FastAPI Backend Tests Passed! ===")
    return True

if __name__ == "__main__":
    test_api_endpoints()
