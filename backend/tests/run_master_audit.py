import subprocess
import sys
import time

test_files = [
    ("1. Core YOLOv11 & ByteTrack Base Test", "backend/tests/test_yolo_detection.py"),
    ("2. Backend API & Real SQLite Calculations", "backend/tests/audit_backend_and_apis.py"),
    ("3. Image Detection, Counting & Diverse Zones", "backend/tests/audit_detection_and_zones.py"),
    ("4. Video Upload, Tracking & Playback Integrity", "backend/tests/audit_video_tracking_and_playback.py"),
    ("5. Webcam, Resilience & Edge Cases Audit", "backend/tests/audit_webcam_and_edge_cases.py")
]

print("=" * 70)
print(" SAFESITE AI: MASTER QUALITY AUDIT SUITE EXECUTION")
print("=" * 70)

overall_status = {}
start_total = time.time()

for name, script in test_files:
    print(f"\n>>> RUNNING: {name} ({script})...")
    start = time.time()
    res = subprocess.run([sys.executable, script], capture_output=True, text=True)
    dur = time.time() - start
    if res.returncode == 0:
        print(f"    RESULT: PASS ({dur:.2f}s)")
        overall_status[name] = ("PASS", dur)
    else:
        print(f"    RESULT: FAIL ({dur:.2f}s)")
        print("STDERR:\n", res.stderr)
        print("STDOUT:\n", res.stdout)
        overall_status[name] = ("FAIL", dur)

total_dur = time.time() - start_total
print("\n" + "=" * 70)
print(f" MASTER AUDIT SUMMARY (Total time: {total_dur:.2f}s)")
print("=" * 70)
all_passed = True
for name, (status, dur) in overall_status.items():
    print(f" {name:<50} : {status} ({dur:.2f}s)")
    if status != "PASS":
        all_passed = False

print("=" * 70)
if all_passed:
    print(" ALL AUDIT TEST SUITES PASSED (100% SUCCESS RATE)")
else:
    print(" SOME AUDIT SUITES FAILED")
print("=" * 70)

sys.exit(0 if all_passed else 1)
