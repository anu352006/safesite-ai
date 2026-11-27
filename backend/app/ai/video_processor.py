import cv2
import numpy as np
import os
import subprocess
import json
import gc
import torch
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import imageio_ffmpeg

from app.config import (
    PROCESSED_DIR,
    SNAPSHOTS_DIR,
    DEFAULT_CONFIDENCE_THRESHOLD,
    PPE_CONFIDENCE_THRESHOLD,
    FALL_CONFIDENCE_THRESHOLD,
    INFERENCE_IMAGE_SIZE,
    INFERENCE_STRIDE,
    ENABLE_SELECTIVE_INFERENCE,
    CPU_NUM_THREADS
)
from app.ai.detector import YOLOv11Detector
from app.ai.ppe_detector import PPEDetector
from app.ai.fall_detector import FallDetector
from app.ai.safety_monitor import SafetyMonitor
from app.ai.alert_engine import AlertEngine
from app.models import (
    VideoRecord,
    DetectionEvent,
    TrackedPerson,
    PPEDetection,
    PPEViolation,
    FallIncident,
    ZoneEvent,
    WorkerSafetyProfile,
    SafetyAlert
)
from app.database import SessionLocal

# Optimize PyTorch CPU execution threads
if hasattr(torch, "set_num_threads"):
    try:
        torch.set_num_threads(CPU_NUM_THREADS)
    except Exception:
        pass


class VideoProcessor:
    """
    Comprehensive multi-task video processing pipeline with performance optimizations:
    1. Reusable model singletons
    2. Configurable inference resolution (imgsz)
    3. Adaptive keyframe scheduling & track propagation
    4. Selective PPE/Pose inference when workers are absent
    5. torch.inference_mode() execution
    6. Efficient memory & resource management
    """

    def __init__(
        self,
        detector: Optional[YOLOv11Detector] = None,
        ppe_detector: Optional[PPEDetector] = None,
        fall_detector: Optional[FallDetector] = None,
        alert_engine: Optional[AlertEngine] = None,
        imgsz: Optional[int] = None,
        stride: Optional[int] = None
    ):
        self.detector = detector or YOLOv11Detector()
        self.ppe_detector = ppe_detector or PPEDetector()
        self.fall_detector = fall_detector or FallDetector()
        self.alert_engine = alert_engine or AlertEngine()
        self.inference_imgsz = imgsz or INFERENCE_IMAGE_SIZE
        self.inference_stride = stride or INFERENCE_STRIDE
        self.selective_inference = ENABLE_SELECTIVE_INFERENCE

    def process_video_file(
        self,
        video_id: str,
        input_path: str,
        zones_data: Optional[List[Dict[str, Any]]] = None,
        conf_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
        inference_stride: Optional[int] = None,
        imgsz: Optional[int] = None
    ):
        """
        Processes video footage running the complete 5-layer AI safety pipeline:
        1. Human Detection & ByteTrack tracking
        2. Danger Zone Intrusion & Lifecycle tracking
        3. PPE Detection & Spatial Association
        4. Pose Estimation & Fall Detection
        5. Unified Alert Engine & Database Record Ingestion
        """
        target_stride = inference_stride or self.inference_stride
        target_imgsz = imgsz or self.inference_imgsz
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
                raise RuntimeError(
                    f"Invalid video file: corrupted stream or 0 frames detected ({total_frames} frames, {width}x{height})"
                )

            duration = total_frames / fps if fps > 0 else 0.0

            record.total_frames = total_frames
            record.fps = round(fps, 2)
            record.width = width
            record.height = height
            record.duration = round(duration, 2)
            db.commit()

            # Initialize danger zones monitor
            safety_monitor = SafetyMonitor(zones=zones_data or [])

            # Temporary output path
            temp_output_path = str(PROCESSED_DIR / f"temp_{video_id}.mp4")
            final_output_path = str(PROCESSED_DIR / f"processed_{video_id}.mp4")

            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            writer = cv2.VideoWriter(temp_output_path, fourcc, fps, (width, height))

            frame_idx = 0
            unique_tracks = {}
            total_violations = 0
            total_ppe_violations_count = 0
            total_falls_count = 0
            peak_people = 0

            # State cache for frame skipping / track propagation
            last_tracked_workers: List[Dict[str, Any]] = []
            last_ppe_summary: Dict[str, Any] = {"workers": [], "ppe_alerts": [], "compliant_count": 0, "violation_count": 0}
            last_fall_summary: Dict[str, Any] = {"workers": [], "fall_alerts": [], "fall_incidents_count": 0}

            with torch.inference_mode():
                while True:
                    ret, frame = cap.read()
                    if not ret:
                        break

                    frame_idx += 1
                    current_time = datetime.utcnow()
                    is_keyframe = (frame_idx % target_stride == 1) or (target_stride <= 1)

                    # Draw zone overlays as background
                    annotated_frame = safety_monitor.draw_zones(frame)

                    if is_keyframe:
                        # --- STEP 1: Human Tracking with ByteTrack (Optimized Resolution) ---
                        track_results = self.detector.model.track(
                            source=frame,
                            conf=conf_threshold,
                            persist=True,
                            tracker="bytetrack.yaml",
                            classes=[0],
                            imgsz=target_imgsz,
                            verbose=False
                        )

                        tracked_workers = []
                        if track_results and len(track_results) > 0 and track_results[0].boxes is not None:
                            boxes = track_results[0].boxes
                            for box in boxes:
                                xyxy = box.xyxy[0].cpu().numpy()
                                bx1, by1, bx2, by2 = float(xyxy[0]), float(xyxy[1]), float(xyxy[2]), float(xyxy[3])
                                bconf = float(box.conf[0].cpu().numpy())
                                btid = int(box.id[0].cpu().numpy()) if box.id is not None else None

                                tracked_workers.append({
                                    "x1": bx1,
                                    "y1": by1,
                                    "x2": bx2,
                                    "y2": by2,
                                    "foot_x": (bx1 + bx2) / 2.0,
                                    "foot_y": by2,
                                    "confidence": round(bconf * 100, 1),
                                    "track_id": btid
                                })

                        last_tracked_workers = tracked_workers

                        # --- STEP 3: PPE Detection & Spatial Association (Selective Inference) ---
                        if len(tracked_workers) > 0 or not self.selective_inference:
                            annotated_frame, ppe_summary = self.ppe_detector.process_frame(
                                frame=annotated_frame,
                                tracked_workers=tracked_workers,
                                imgsz=target_imgsz
                            )
                            last_ppe_summary = ppe_summary
                        else:
                            ppe_summary = {"workers": [], "ppe_alerts": [], "compliant_count": 0, "violation_count": 0}
                            last_ppe_summary = ppe_summary

                        # --- STEP 4: Pose Estimation & Fall Detection (Selective Inference) ---
                        if len(tracked_workers) > 0 or not self.selective_inference:
                            annotated_frame, fall_summary = self.fall_detector.process_frame(
                                frame=annotated_frame,
                                tracked_workers=tracked_workers,
                                imgsz=target_imgsz
                            )
                            last_fall_summary = fall_summary
                        else:
                            fall_summary = {"workers": [], "fall_alerts": [], "fall_incidents_count": 0}
                            last_fall_summary = fall_summary

                    else:
                        # --- INTERMEDIATE FRAME: Propagate Tracks & Annotations Smoothly ---
                        tracked_workers = last_tracked_workers
                        ppe_summary = last_ppe_summary
                        fall_summary = last_fall_summary

                        # Draw cached detection boxes and badges for seamless visual playback
                        for w in tracked_workers:
                            self.detector._draw_detection_box(
                                annotated_frame,
                                {
                                    "x1": w["x1"], "y1": w["y1"], "x2": w["x2"], "y2": w["y2"],
                                    "confidence": w["confidence"], "track_id": w["track_id"],
                                    "in_restricted_zone": False, "zone_name": None
                                },
                                w["foot_x"], w["foot_y"]
                            )

                    # --- STEP 2: Danger Zone Lifecycle Events (Runs on EVERY Frame) ---
                    zone_events = safety_monitor.update_worker_zones(
                        tracked_workers=tracked_workers,
                        frame_w=width,
                        frame_h=height
                    )

                    if zone_events:
                        self.alert_engine.ingest_zone_events(
                            db=db,
                            zone_events=zone_events,
                            source_id=video_id,
                            source_type="video"
                        )

                    # Record PPE violations and alerts
                    if is_keyframe and ppe_summary.get("ppe_alerts"):
                        self.alert_engine.ingest_ppe_violations(
                            db=db,
                            ppe_summary=ppe_summary,
                            source_id=video_id,
                            source_type="video"
                        )
                        total_ppe_violations_count += len(ppe_summary["ppe_alerts"])

                    # Log PPEDetection records every 10 frames
                    if frame_idx % 10 == 0:
                        for pw in ppe_summary.get("workers", []):
                            db.add(PPEDetection(
                                source_id=video_id,
                                source_type="video",
                                frame_number=frame_idx,
                                track_id=pw.get("track_id"),
                                helmet_status=pw.get("helmet_status"),
                                helmet_confidence=pw.get("helmet_conf", 0.0),
                                vest_status=pw.get("vest_status"),
                                vest_confidence=pw.get("vest_conf", 0.0),
                                overall_status=pw.get("overall_status"),
                                timestamp=current_time
                            ))

                    if is_keyframe and fall_summary.get("fall_alerts"):
                        self.alert_engine.ingest_fall_incidents(
                            db=db,
                            fall_summary=fall_summary,
                            source_id=video_id,
                            source_type="video"
                        )
                        total_falls_count += len(fall_summary["fall_alerts"])

                    # --- STEP 5: Draw 5-Color Unified HUD Banner ---
                    person_count = len(tracked_workers)
                    if person_count > peak_people:
                        peak_people = person_count

                    frame_zone_violations = sum(1 for e in zone_events if e["event_type"] in ["ENTRY", "INSIDE"])
                    total_violations += frame_zone_violations

                    # Draw top industrial multi-task HUD
                    annotated_frame = self._draw_multitask_hud(
                        frame=annotated_frame,
                        worker_count=person_count,
                        compliant_count=ppe_summary.get("compliant_count", 0),
                        zone_viols=frame_zone_violations,
                        ppe_viols=ppe_summary.get("violation_count", 0),
                        fall_events=fall_summary.get("fall_incidents_count", 0)
                    )

                    writer.write(annotated_frame)

                    # Track unique worker profiles
                    current_track_ids = []
                    for w in tracked_workers:
                        tid = w["track_id"]
                        if tid is not None:
                            current_track_ids.append(tid)
                            if tid not in unique_tracks:
                                unique_tracks[tid] = {
                                    "first_seen": current_time,
                                    "last_seen": current_time,
                                    "max_conf": w["confidence"],
                                    "violations": 0
                                }
                            else:
                                unique_tracks[tid]["last_seen"] = current_time
                                if w["confidence"] > unique_tracks[tid]["max_conf"]:
                                    unique_tracks[tid]["max_conf"] = w["confidence"]

                    # Log periodic DetectionEvent
                    if frame_idx % 10 == 0 or frame_zone_violations > 0:
                        det_event = DetectionEvent(
                            source_type="video",
                            source_id=video_id,
                            timestamp=current_time,
                            frame_number=frame_idx,
                            person_count=person_count,
                            active_track_ids=json.dumps(current_track_ids),
                            violation_count=frame_zone_violations + ppe_summary.get("violation_count", 0)
                        )
                        db.add(det_event)

                    # Update progress
                    if frame_idx % 15 == 0 or frame_idx == total_frames:
                        pct = int((frame_idx / max(1, total_frames)) * 95)
                        record.progress = pct
                        record.processed_frames = frame_idx
                        db.commit()

            cap.release()
            writer.release()

            # Transcode temporary MP4 to standard H.264 for instant HTML5 web playback
            self._convert_to_web_h264(temp_output_path, final_output_path)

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
            gc.collect()

    def _draw_multitask_hud(
        self,
        frame: np.ndarray,
        worker_count: int,
        compliant_count: int,
        zone_viols: int,
        ppe_viols: int,
        fall_events: int
    ) -> np.ndarray:
        """
        Draws sleek industrial 5-color HUD banner across top of video frame.
        """
        h, w = frame.shape[:2]
        hud_h = 38
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, hud_h), (10, 14, 22), -1)
        cv2.addWeighted(overlay, 0.80, frame, 0.20, 0, frame)
        cv2.line(frame, (0, hud_h), (w, hud_h), (50, 65, 85), 1)

        font = cv2.FONT_HERSHEY_SIMPLEX

        # Brand Title
        cv2.putText(frame, "SAFESITE AI CCTV", (12, 25), font, 0.52, (220, 230, 245), 1, cv2.LINE_AA)

        # 1. Workers Count (Cyan)
        w_str = f"WORKERS: {worker_count}"
        cv2.rectangle(frame, (185, 6), (295, 32), (20, 30, 40), -1)
        cv2.rectangle(frame, (185, 6), (295, 32), (0, 215, 255), 1)
        cv2.putText(frame, w_str, (193, 24), font, 0.44, (0, 215, 255), 1, cv2.LINE_AA)

        # 2. Compliant Count (Emerald Green)
        c_str = f"PPE OK: {compliant_count}"
        cv2.rectangle(frame, (305, 6), (410, 32), (18, 35, 22), -1)
        cv2.rectangle(frame, (305, 6), (410, 32), (50, 205, 50), 1)
        cv2.putText(frame, c_str, (313, 24), font, 0.44, (50, 205, 50), 1, cv2.LINE_AA)

        # 3. PPE Violations (Amber Yellow)
        p_bg = (30, 40, 20) if ppe_viols > 0 else (20, 25, 30)
        p_col = (30, 215, 255) if ppe_viols > 0 else (120, 130, 140)
        p_str = f"PPE NO: {ppe_viols}"
        cv2.rectangle(frame, (420, 6), (525, 32), p_bg, -1)
        cv2.rectangle(frame, (420, 6), (525, 32), p_col, 1)
        cv2.putText(frame, p_str, (428, 24), font, 0.44, p_col, 1, cv2.LINE_AA)

        # 4. Danger Zone Breaches (Orange-Red)
        z_bg = (20, 20, 60) if zone_viols > 0 else (20, 25, 30)
        z_col = (30, 30, 240) if zone_viols > 0 else (120, 130, 140)
        z_str = f"ZONE: {zone_viols}"
        cv2.rectangle(frame, (535, 6), (630, 32), z_bg, -1)
        cv2.rectangle(frame, (535, 6), (630, 32), z_col, 1)
        cv2.putText(frame, z_str, (543, 24), font, 0.44, z_col, 1, cv2.LINE_AA)

        # 5. Fall Incidents (Vivid Purple)
        if fall_events > 0:
            f_str = f"! FALL: {fall_events} !"
            cv2.rectangle(frame, (640, 6), (750, 32), (60, 15, 55), -1)
            cv2.rectangle(frame, (640, 6), (750, 32), (220, 30, 180), 1)
            cv2.putText(frame, f_str, (648, 24), font, 0.44, (220, 30, 180), 1, cv2.LINE_AA)

        # Timestamp
        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        (tw, _), _ = cv2.getTextSize(time_str, font, 0.42, 1)
        cv2.putText(frame, time_str, (w - tw - 12, 24), font, 0.42, (135, 150, 165), 1, cv2.LINE_AA)

        return frame

    def _convert_to_web_h264(self, src_path: str, dst_path: str):
        """Converts video to standard H.264 mp4 via ffmpeg."""
        try:
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            cmd = [
                ffmpeg_exe,
                "-y",
                "-i", src_path,
                "-vcodec", "libx264",
                "-pix_fmt", "yuv420p",
                "-preset", "ultrafast",
                "-movflags", "+faststart",
                dst_path
            ]
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        except Exception as e:
            print(f"FFmpeg conversion failed, falling back to copy: {e}")
            if os.path.exists(src_path):
                import shutil
                shutil.copy2(src_path, dst_path)
