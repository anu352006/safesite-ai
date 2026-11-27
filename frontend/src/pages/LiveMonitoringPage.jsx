import React, { useState, useRef, useEffect } from 'react';
import { 
  Video, 
  VideoOff, 
  Radio, 
  AlertTriangle, 
  ShieldCheck, 
  Users, 
  Activity, 
  Sliders, 
  Camera, 
  RefreshCw,
  Maximize2
} from 'lucide-react';
import { 
  startServerWebcam, 
  stopServerWebcam, 
  getServerWebcamStatus, 
  detectFrame,
  getZones 
} from '../services/api';

export default function LiveMonitoringPage() {
  const [streamMode, setStreamMode] = useState('browser'); // 'browser' or 'server'
  const [isStreaming, setIsStreaming] = useState(false);
  const [confidence, setConfidence] = useState(0.35);
  const [liveStats, setLiveStats] = useState({
    person_count: 0,
    violations: 0,
    active_tracks: [],
    fps: 0,
    timestamp: null
  });
  const [ticker, setTicker] = useState([]);
  const [error, setError] = useState(null);

  // Browser webcam refs
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const outputImgRef = useRef(null);
  const streamRef = useRef(null);
  const processingRef = useRef(false);
  const loopTimeoutRef = useRef(null);

  // Stop stream on unmount
  useEffect(() => {
    return () => {
      stopStreaming();
    };
  }, []);

  const startStreaming = async () => {
    setError(null);
    if (streamMode === 'browser') {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 } }
        });
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }
        setIsStreaming(true);
        startBrowserDetectionLoop();
      } catch (err) {
        console.error('Camera access error:', err);
        setError('Could not access browser webcam. Please grant camera permissions or switch to Server CCTV mode.');
      }
    } else {
      // Server-side camera stream
      try {
        await startServerWebcam(0);
        setIsStreaming(true);
        startServerStatusPoll();
      } catch (err) {
        console.error('Server camera start error:', err);
        setError('Failed to start server camera stream. Ensure a camera is attached to the host machine.');
      }
    }
  };

  const stopStreaming = async () => {
    setIsStreaming(false);

    // Stop browser webcam
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (loopTimeoutRef.current) {
      clearTimeout(loopTimeoutRef.current);
    }
    processingRef.current = false;

    // Stop server webcam
    if (streamMode === 'server') {
      try {
        await stopServerWebcam();
      } catch (e) {
        console.error(e);
      }
    }

    setLiveStats({
      person_count: 0,
      violations: 0,
      active_tracks: [],
      fps: 0,
      timestamp: null
    });
  };

  // Browser client frame processing loop
  const startBrowserDetectionLoop = () => {
    const processLoop = async () => {
      if (!streamRef.current || !videoRef.current || !canvasRef.current) return;

      const video = videoRef.current;
      const canvas = canvasRef.current;

      if (video.readyState === video.HAVE_ENOUGH_DATA && !processingRef.current) {
        processingRef.current = true;
        const startTime = performance.now();

        canvas.width = video.videoWidth || 640;
        canvas.height = video.videoHeight || 480;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

        canvas.toBlob(async (blob) => {
          if (!blob) {
            processingRef.current = false;
            return;
          }

          try {
            const formData = new FormData();
            formData.append('file', blob, 'frame.jpg');
            formData.append('confidence', confidence.toString());

            const res = await detectFrame(formData);
            const duration = performance.now() - startTime;
            const currentFps = Math.round(1000 / Math.max(1, duration));

            if (outputImgRef.current && res.annotated_frame_base64) {
              outputImgRef.current.src = res.annotated_frame_base64;
            }

            const activeTids = res.detections
              .map((d) => d.track_id)
              .filter((id) => id !== null);

            setLiveStats({
              person_count: res.person_count,
              violations: res.violations,
              active_tracks: activeTids,
              fps: currentFps,
              timestamp: new Date().toLocaleTimeString()
            });

            // If violation occurred, push to ticker
            if (res.violations > 0 && res.zone_alerts?.length > 0) {
              const newEntry = {
                id: Date.now(),
                time: new Date().toLocaleTimeString(),
                zone: res.zone_alerts[0].zone_name,
                trackId: res.zone_alerts[0].track_id
              };
              setTicker((prev) => [newEntry, ...prev.slice(0, 15)]);
            }
          } catch (err) {
            console.error('Frame detection error:', err);
          } finally {
            processingRef.current = false;
          }
        }, 'image/jpeg', 0.8);
      }

      // Schedule next frame (~15 FPS for real-time responsiveness)
      loopTimeoutRef.current = setTimeout(processLoop, 65);
    };

    processLoop();
  };

  // Poll status when in server-side mode
  const startServerStatusPoll = () => {
    const pollInterval = setInterval(async () => {
      if (!isStreaming) {
        clearInterval(pollInterval);
        return;
      }
      try {
        const status = await getServerWebcamStatus();
        setLiveStats(status);
        if (status.violations > 0) {
          setTicker((prev) => [
            {
              id: Date.now(),
              time: new Date().toLocaleTimeString(),
              zone: 'Restricted Area',
              trackId: status.active_tracks?.[0] || 'Unknown'
            },
            ...prev.slice(0, 15)
          ]);
        }
      } catch (err) {
        console.error(err);
      }
    }, 1000);
  };

  return (
    <div className="space-y-6">
      {/* Top Controls Header */}
      <div className="p-4 rounded-xl bg-navy-900 border border-navy-800 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center space-x-3">
          <div className="flex rounded-lg bg-navy-950 p-1 border border-navy-800">
            <button
              onClick={() => {
                if (isStreaming) stopStreaming();
                setStreamMode('browser');
              }}
              className={`px-3 py-1.5 rounded-md text-xs font-mono font-medium transition ${
                streamMode === 'browser'
                  ? 'bg-cyan-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Browser Camera (Live AI)
            </button>
            <button
              onClick={() => {
                if (isStreaming) stopStreaming();
                setStreamMode('server');
              }}
              className={`px-3 py-1.5 rounded-md text-xs font-mono font-medium transition ${
                streamMode === 'server'
                  ? 'bg-cyan-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Server CCTV Stream (MJPEG)
            </button>
          </div>

          <div className="hidden sm:flex items-center space-x-2 text-xs font-mono text-slate-400 pl-2">
            <span>Confidence:</span>
            <input
              type="range"
              min="0.15"
              max="0.85"
              step="0.05"
              value={confidence}
              onChange={(e) => setConfidence(parseFloat(e.target.value))}
              className="w-24 accent-cyan-500 cursor-pointer"
            />
            <span className="text-cyan-400 font-bold">{Math.round(confidence * 100)}%</span>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          {!isStreaming ? (
            <button
              onClick={startStreaming}
              className="px-5 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-mono font-bold flex items-center space-x-2 shadow-lg shadow-cyan-600/20 transition"
            >
              <Video className="w-4 h-4" />
              <span>START MONITORING</span>
            </button>
          ) : (
            <button
              onClick={stopStreaming}
              className="px-5 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-mono font-bold flex items-center space-x-2 shadow-lg shadow-rose-600/20 transition animate-pulse"
            >
              <VideoOff className="w-4 h-4" />
              <span>STOP STREAM</span>
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-mono flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="underline">Dismiss</button>
        </div>
      )}

      {/* Main Viewport Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* CCTV Viewport (3 Cols) */}
        <div className="lg:col-span-3 space-y-3">
          <div className="relative aspect-video bg-navy-950 rounded-xl border border-navy-800 overflow-hidden shadow-2xl flex items-center justify-center">
            {/* Hidden capture elements for browser mode */}
            <video ref={videoRef} className="hidden" playsInline muted />
            <canvas ref={canvasRef} className="hidden" />

            {/* Display Viewport */}
            {isStreaming ? (
              streamMode === 'browser' ? (
                <img
                  ref={outputImgRef}
                  alt="Live YOLOv11 Monitored Stream"
                  className="w-full h-full object-contain"
                />
              ) : (
                <img
                  src="/api/webcam/stream"
                  alt="Server MJPEG Stream"
                  className="w-full h-full object-contain"
                />
              )
            ) : (
              <div className="text-center p-8 space-y-3">
                <div className="w-16 h-16 rounded-full bg-navy-900 border border-navy-800 flex items-center justify-center mx-auto text-slate-500">
                  <Camera className="w-8 h-8" />
                </div>
                <h3 className="text-sm font-bold text-slate-300 font-mono">
                  CAMERA MONITOR STANDBY
                </h3>
                <p className="text-xs text-slate-500 max-w-sm font-mono">
                  Click 'Start Monitoring' above to initialize YOLOv11 human detection & ByteTrack on live camera feed.
                </p>
              </div>
            )}

            {/* HUD Status Bar at Top of Video */}
            {isStreaming && (
              <div className="absolute top-3 left-3 right-3 flex items-center justify-between pointer-events-none">
                <div className="flex items-center space-x-2">
                  <span className="px-2.5 py-1 rounded-md bg-navy-950/90 border border-navy-700 text-rose-400 text-[11px] font-mono font-bold flex items-center space-x-1.5 backdrop-blur-sm">
                    <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping"></span>
                    <span>LIVE CCTV</span>
                  </span>
                  <span className="px-2.5 py-1 rounded-md bg-navy-950/90 border border-navy-700 text-cyan-400 text-[11px] font-mono backdrop-blur-sm">
                    FPS: {liveStats.fps || 25}
                  </span>
                </div>

                {liveStats.violations > 0 && (
                  <div className="px-3 py-1 rounded-md bg-rose-600/90 text-white font-mono text-xs font-bold flex items-center space-x-1.5 shadow-lg shadow-rose-600/50 animate-bounce">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    <span>RESTRICTED ZONE INTRUSION DETECTED</span>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Quick HUD Metrics Bar Underneath */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="p-3 rounded-lg bg-navy-900 border border-navy-800">
              <span className="text-[10px] font-mono text-slate-400 uppercase">Humans Active</span>
              <div className="text-xl font-bold font-mono text-white mt-0.5">
                {liveStats.person_count}
              </div>
            </div>
            <div className="p-3 rounded-lg bg-navy-900 border border-navy-800">
              <span className="text-[10px] font-mono text-slate-400 uppercase">Violations</span>
              <div className={`text-xl font-bold font-mono mt-0.5 ${liveStats.violations > 0 ? 'text-rose-400' : 'text-emerald-400'}`}>
                {liveStats.violations}
              </div>
            </div>
            <div className="p-3 rounded-lg bg-navy-900 border border-navy-800">
              <span className="text-[10px] font-mono text-slate-400 uppercase">Active Track IDs</span>
              <div className="text-xs font-bold font-mono text-cyan-400 mt-1 truncate">
                {liveStats.active_tracks?.length > 0
                  ? liveStats.active_tracks.map((id) => `#${id}`).join(', ')
                  : 'None'}
              </div>
            </div>
            <div className="p-3 rounded-lg bg-navy-900 border border-navy-800">
              <span className="text-[10px] font-mono text-slate-400 uppercase">Status</span>
              <div className="text-xs font-bold font-mono text-emerald-400 mt-1">
                {isStreaming ? 'MONITORING' : 'IDLE'}
              </div>
            </div>
          </div>
        </div>

        {/* Live Intrusion Alert Ticker (1 Col) */}
        <div className="p-5 rounded-xl bg-navy-900 border border-navy-800 flex flex-col justify-between h-[520px]">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-navy-800">
              <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4 text-amber-400" />
                <span>Live Event Feed</span>
              </h3>
              <span className="text-[10px] font-mono text-cyan-400">REALTIME</span>
            </div>

            <div className="mt-3 space-y-2 overflow-y-auto max-h-[420px] pr-1">
              {ticker.length > 0 ? (
                ticker.map((item) => (
                  <div
                    key={item.id}
                    className="p-2.5 rounded-lg bg-navy-950 border border-rose-500/30 text-xs font-mono space-y-1 animate-fadeIn"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] text-rose-400 font-bold">ZONE INTRUSION</span>
                      <span className="text-[10px] text-slate-500">{item.time}</span>
                    </div>
                    <p className="text-slate-200 text-xs font-medium">{item.zone}</p>
                    <p className="text-[11px] text-slate-400">Track ID: #{item.trackId}</p>
                  </div>
                ))
              ) : (
                <div className="text-center py-24 text-slate-500 font-mono text-xs">
                  Awaiting live events. Intrusion alerts will appear here in real-time.
                </div>
              )}
            </div>
          </div>

          <div className="pt-3 border-t border-navy-800 text-[11px] font-mono text-slate-400 flex items-center justify-between">
            <span>YOLOv11 ByteTrack Engine</span>
            <span className="text-emerald-400">Online</span>
          </div>
        </div>
      </div>
    </div>
  );
}
