import cv2
import threading
import time
import base64
import numpy as np
from datetime import datetime
from typing import Optional, List, Dict, Any, Generator

from app.ai.detector import YOLOv11Detector
from app.ai.safety_monitor import SafetyMonitor
from app.models import DetectionEvent, SafetyAlert
from app.database import SessionLocal
from app.config import SNAPSHOTS_DIR

class WebcamStreamManager:
    def __init__(self, detector: YOLOv11Detector):
        self.detector = detector
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_running = False
        self.camera_index = 0
        self.lock = threading.Lock()
        self.current_frame = None
        self.current_stats = {
            "person_count": 0,
            "violations": 0,
            "active_tracks": [],
            "fps": 0.0,
            "is_active": False
        }
        self.worker_thread: Optional[threading.Thread] = None
        self.safety_monitor = SafetyMonitor()
        self.active_alert_ids = set()

    def update_zones(self, zones: List[Dict[str, Any]]):
        self.safety_monitor.set_zones(zones)

    def start(self, camera_index: int = 0) -> bool:
        with self.lock:
            if self.is_running:
                return True

            self.camera_index = camera_index
            self.cap = cv2.VideoCapture(self.camera_index)
            if not self.cap.isOpened():
                print(f"Failed to open camera index {camera_index}")
                self.cap = None
                return False

            self.is_running = True
            self.current_stats["is_active"] = True
            self.worker_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.worker_thread.start()
            print(f"Webcam stream started on camera index {camera_index}")
            return True

    def stop(self):
        with self.lock:
            self.is_running = False
            self.current_stats["is_active"] = False
            if self.cap:
                self.cap.release()
                self.cap = None
            print("Webcam stream stopped.")

    def _capture_loop(self):
        prev_time = time.time()
        frame_counter = 0

        while self.is_running and self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.05)
                continue

            frame_counter += 1
            now = time.time()
            fps = 1.0 / (now - prev_time) if (now - prev_time) > 0 else 30.0
            prev_time = now

            # Run detection & ByteTrack tracking
            annotated_frame, frame_data = self.detector.track_frame(
                frame=frame,
                safety_monitor=self.safety_monitor,
                persist=True
            )

            person_count = frame_data["person_count"]
            violations = frame_data["violations"]

            current_tracks = [d["track_id"] for d in frame_data["detections"] if d["track_id"] is not None]

            with self.lock:
                self.current_frame = annotated_frame
                self.current_stats = {
                    "person_count": person_count,
                    "violations": violations,
                    "active_tracks": current_tracks,
                    "fps": round(fps, 1),
                    "is_active": True,
                    "timestamp": datetime.utcnow().isoformat()
                }

            # Handle alerts
            if violations > 0 and frame_counter % 15 == 0:
                self._record_webcam_alert(annotated_frame, frame_data["zone_alerts"])

            time.sleep(0.01)

    def _record_webcam_alert(self, frame: np.ndarray, alerts: List[Dict[str, Any]]):
        db = SessionLocal()
        try:
            for alert in alerts:
                zone_name = alert.get("zone_name", "Restricted Area")
                tid = alert.get("track_id")
                snap_filename = f"webcam_alert_{tid or 'anon'}_{int(time.time())}.jpg"
                snap_path = SNAPSHOTS_DIR / snap_filename
                cv2.imwrite(str(snap_path), frame)

                alert_record = SafetyAlert(
                    source_id="webcam_live",
                    source_type="webcam",
                    timestamp=datetime.utcnow(),
                    alert_type="RESTRICTED_ZONE_INTRUSION",
                    zone_name=zone_name,
                    track_id=tid,
                    confidence=alert.get("confidence", 0.0),
                    severity="CRITICAL",
                    snapshot_path=f"/snapshots/{snap_filename}",
                    description=f"Live alert: Human #{tid or 'Unknown'} inside restricted zone '{zone_name}'"
                )
                db.add(alert_record)
            db.commit()
        except Exception as e:
            print(f"Error logging webcam alert: {e}")
        finally:
            db.close()

    def generate_mjpeg_frames(self) -> Generator[bytes, None, None]:
        """
        MJPEG generator for live HTTP streaming
        """
        while self.is_running:
            with self.lock:
                if self.current_frame is None:
                    blank = np.zeros((480, 640, 3), dtype=np.uint8)
                    cv2.putText(blank, "Initializing Camera Stream...", (100, 240),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2)
                    _, encoded_img = cv2.imencode('.jpg', blank)
                else:
                    _, encoded_img = cv2.imencode('.jpg', self.current_frame)

            frame_bytes = encoded_img.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            time.sleep(0.033)  # ~30 FPS

    def process_client_frame(
        self,
        frame_bytes: bytes,
        zones_data: Optional[List[Dict[str, Any]]] = None,
        conf_threshold: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Process a single frame uploaded in real-time from client browser webcam.
        """
        nparr = np.frombuffer(frame_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError("Invalid image bytes")

        monitor = SafetyMonitor(zones=zones_data or [])
        annotated_frame, frame_data = self.detector.track_frame(
            frame=frame,
            safety_monitor=monitor,
            conf_threshold=conf_threshold,
            persist=True
        )

        # Log alerts if violations occur
        if frame_data["violations"] > 0:
            self._record_webcam_alert(annotated_frame, frame_data["zone_alerts"])

        # Encode annotated frame back to JPEG base64
        _, buffer = cv2.imencode('.jpg', annotated_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        jpg_as_text = base64.b64encode(buffer).decode('utf-8')

        return {
            "person_count": frame_data["person_count"],
            "violations": frame_data["violations"],
            "detections": frame_data["detections"],
            "zone_alerts": frame_data["zone_alerts"],
            "annotated_frame_base64": f"data:image/jpeg;base64,{jpg_as_text}",
            "timestamp": datetime.utcnow().isoformat()
        }
