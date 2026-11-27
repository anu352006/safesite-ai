import cv2
import os
import subprocess
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import imageio_ffmpeg

from app.config import PROCESSED_DIR, SNAPSHOTS_DIR, DEFAULT_CONFIDENCE_THRESHOLD
from app.ai.detector import YOLOv11Detector
from app.ai.safety_monitor import SafetyMonitor
from app.models import VideoRecord, DetectionEvent, TrackedPerson, SafetyAlert
from app.database import SessionLocal

class VideoProcessor:
    def __init__(self, detector: Optional[YOLOv11Detector] = None):
        self.detector = detector or YOLOv11Detector()

    def process_video_file(
        self,
        video_id: str,
        input_path: str,
        zones_data: Optional[List[Dict[str, Any]]] = None,
        conf_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD
    ):
        """
        Background task to process an uploaded video file.
        Tracks people, identifies restricted zone violations, logs events,
        saves alert snapshots, and produces an H.264 web-compatible video.
        """
        db = SessionLocal()
        record = db.query(VideoRecord).filter(VideoRecord.id == video_id).first()
        if not record:
            db.close()
            return

        cap = None
        writer = None
        temp_output_path = None
        try:
            record.status = "processing"
            record.progress = 0
            db.commit()

            cap = cv2.VideoCapture(input_path)
            if not cap.isOpened():
                raise RuntimeError(f"Failed to open video file: {input_path}")

            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = float(cap.get(cv2.CAP_PROP_FPS)) or 25.0
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            if total_frames <= 0 or width <= 0 or height <= 0:
                raise RuntimeError(f"Invalid video file: corrupted stream or 0 frames detected ({total_frames} frames, {width}x{height})")

            duration = total_frames / fps if fps > 0 else 0.0

            record.total_frames = total_frames
            record.fps = round(fps, 2)
            record.width = width
            record.height = height
            record.duration = round(duration, 2)
            db.commit()

            # Prepare safety monitor
            safety_monitor = SafetyMonitor(zones=zones_data or [])

            # Temporary raw output path
            temp_output_path = str(PROCESSED_DIR / f"temp_{video_id}.mp4")
            final_output_path = str(PROCESSED_DIR / f"processed_{video_id}.mp4")

            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            writer = cv2.VideoWriter(temp_output_path, fourcc, fps, (width, height))

            frame_idx = 0
            unique_tracks = {}  # track_id -> {first_seen, last_seen, max_conf, violations}
            total_violations = 0
            peak_people = 0
            active_alert_ids = set()  # To prevent flooding alert records for same person continuous violation

            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                frame_idx += 1
                current_time = datetime.utcnow()

                # Process frame with YOLOv11 tracker
                annotated_frame, frame_data = self.detector.track_frame(
                    frame=frame,
                    safety_monitor=safety_monitor,
                    conf_threshold=conf_threshold,
                    persist=True
                )

                writer.write(annotated_frame)

                person_count = frame_data["person_count"]
                violations = frame_data["violations"]
                if person_count > peak_people:
                    peak_people = person_count

                current_track_ids = []
                for det in frame_data["detections"]:
                    tid = det["track_id"]
                    conf = det["confidence"]
                    is_viol = det["in_restricted_zone"]
                    zone_name = det.get("zone_name")

                    if tid is not None:
                        current_track_ids.append(tid)
                        if tid not in unique_tracks:
                            unique_tracks[tid] = {
                                "first_seen": current_time,
                                "last_seen": current_time,
                                "max_conf": conf,
                                "violations": 0
                            }
                        else:
                            unique_tracks[tid]["last_seen"] = current_time
                            if conf > unique_tracks[tid]["max_conf"]:
                                unique_tracks[tid]["max_conf"] = conf

                        if is_viol:
                            unique_tracks[tid]["violations"] += 1

                    # Trigger alert record if newly entered violation
                    alert_key = f"{tid}_{zone_name}" if tid is not None else f"anon_{frame_idx}"
                    if is_viol:
                        total_violations += 1
                        if alert_key not in active_alert_ids:
                            active_alert_ids.add(alert_key)
                            # Save snapshot
                            snap_filename = f"alert_{video_id}_{tid or 'anon'}_f{frame_idx}.jpg"
                            snap_path = SNAPSHOTS_DIR / snap_filename
                            cv2.imwrite(str(snap_path), annotated_frame)

                            alert_record = SafetyAlert(
                                source_id=video_id,
                                source_type="video",
                                timestamp=current_time,
                                alert_type="RESTRICTED_ZONE_INTRUSION",
                                zone_name=zone_name or "Restricted Area",
                                track_id=tid,
                                confidence=conf,
                                severity="CRITICAL",
                                snapshot_path=f"/snapshots/{snap_filename}",
                                description=f"Human #{tid or 'Unknown'} detected inside restricted zone '{zone_name}' (Frame {frame_idx})"
                            )
                            db.add(alert_record)
                    else:
                        # Clear active alert state when exited zone
                        if alert_key in active_alert_ids:
                            active_alert_ids.remove(alert_key)

                # Log detection event every 10 frames or if violation occurs
                if frame_idx % 10 == 0 or violations > 0:
                    det_event = DetectionEvent(
                        source_type="video",
                        source_id=video_id,
                        timestamp=current_time,
                        frame_number=frame_idx,
                        person_count=person_count,
                        active_track_ids=json.dumps(current_track_ids),
                        violation_count=violations
                    )
                    db.add(det_event)

                # Update progress every 20 frames
                if frame_idx % 20 == 0 or frame_idx == total_frames:
                    pct = int((frame_idx / max(1, total_frames)) * 95)
                    record.progress = pct
                    record.processed_frames = frame_idx
                    db.commit()

            cap.release()
            writer.release()

            # Transcode temporary MP4 to H.264 using bundled ffmpeg for full web browser playback
            self._convert_to_web_h264(temp_output_path, final_output_path)
            
            # Remove temp video file
            if os.path.exists(temp_output_path):
                try:
                    os.remove(temp_output_path)
                except Exception:
                    pass

            # Save tracked persons summary
            for tid, tinfo in unique_tracks.items():
                dur = (tinfo["last_seen"] - tinfo["first_seen"]).total_seconds()
                t_record = TrackedPerson(
                    source_id=video_id,
                    track_id=tid,
                    first_seen=tinfo["first_seen"],
                    last_seen=tinfo["last_seen"],
                    duration_seconds=dur,
                    max_confidence=tinfo["max_conf"],
                    violation_count=tinfo["violations"]
                )
                db.add(t_record)

            record.status = "completed"
            record.progress = 100
            record.processed_frames = frame_idx
            record.processed_filepath = f"/processed/processed_{video_id}.mp4"
            record.total_unique_people = len(unique_tracks)
            record.peak_people_count = peak_people
            record.total_violations = total_violations
            record.completed_at = datetime.utcnow()
            db.commit()

        except Exception as e:
            if record:
                record.status = "failed"
                record.error_message = str(e)
                db.commit()
            print(f"Error processing video {video_id}: {e}")
            if temp_output_path and os.path.exists(temp_output_path):
                try:
                    os.remove(temp_output_path)
                except Exception:
                    pass
        finally:
            if cap is not None and hasattr(cap, "isOpened") and cap.isOpened():
                try:
                    cap.release()
                except Exception:
                    pass
            if writer is not None and hasattr(writer, "release"):
                try:
                    writer.release()
                except Exception:
                    pass
            db.close()

    def _convert_to_web_h264(self, src_path: str, dst_path: str):
        """
        Converts video to standard H.264 (yuv420p) mp4 so that HTML5 video players can play it.
        """
        try:
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            cmd = [
                ffmpeg_exe,
                "-y",
                "-i", src_path,
                "-vcodec", "libx264",
                "-pix_fmt", "yuv420p",
                "-preset", "fast",
                "-movflags", "+faststart",
                dst_path
            ]
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        except Exception as e:
            print(f"FFmpeg conversion failed, falling back to original: {e}")
            if os.path.exists(src_path):
                import shutil
                shutil.copy2(src_path, dst_path)
