import React, { useState, useEffect, useRef } from 'react';
import { 
  UploadCloud, 
  FileVideo, 
  Image, 
  Play, 
  Download, 
  Trash2, 
  CheckCircle, 
  AlertCircle, 
  Clock, 
  Users, 
  ShieldAlert, 
  RefreshCw,
  Eye
} from 'lucide-react';
import { 
  uploadVideo, 
  getVideos, 
  getVideo, 
  deleteVideo, 
  detectImage,
  getMediaUrl,
  getVideoDownloadUrl
} from '../services/api';

export default function VideoUploadPage() {
  const [activeTab, setActiveTab] = useState('video'); // 'video' or 'image'
  const [selectedFile, setSelectedFile] = useState(null);
  const [confidence, setConfidence] = useState(0.35);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [currentVideoId, setCurrentVideoId] = useState(null);
  const [activeVideoRecord, setActiveVideoRecord] = useState(null);
  const [videoList, setVideoList] = useState([]);
  const [loadingList, setLoadingList] = useState(false);

  // Single Image State
  const [imageResult, setImageResult] = useState(null);
  const [isProcessingImage, setIsProcessingImage] = useState(false);

  const fileInputRef = useRef(null);

  const fetchVideos = async () => {
    setLoadingList(true);
    try {
      const data = await getVideos();
      setVideoList(data);
    } catch (err) {
      console.error('Failed to fetch videos:', err);
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    fetchVideos();
  }, []);

  // Poll active video progress
  useEffect(() => {
    if (!currentVideoId) return;

    const interval = setInterval(async () => {
      try {
        const vid = await getVideo(currentVideoId);
        setActiveVideoRecord(vid);

        if (vid.status === 'completed' || vid.status === 'failed') {
          clearInterval(interval);
          fetchVideos();
        }
      } catch (err) {
        console.error('Failed to poll video:', err);
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [currentVideoId]);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleUploadVideo = async () => {
    if (!selectedFile) return;

    setIsUploading(true);
    setUploadProgress(0);

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('confidence', confidence.toString());

    try {
      const record = await uploadVideo(formData, (progressEvent) => {
        const pct = Math.round((progressEvent.loaded * 100) / progressEvent.total);
        setUploadProgress(pct);
      });

      setCurrentVideoId(record.id);
      setActiveVideoRecord(record);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
    } catch (err) {
      console.error('Upload error:', err);
      alert('Failed to upload video. Please ensure format is MP4/AVI/MOV.');
    } finally {
      setIsUploading(false);
    }
  };

  const handleProcessImage = async () => {
    if (!selectedFile) return;

    setIsProcessingImage(true);
    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('confidence', confidence.toString());

    try {
      const res = await detectImage(formData);
      setImageResult(res);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
    } catch (err) {
      console.error('Image detection error:', err);
      alert('Failed to process image.');
    } finally {
      setIsProcessingImage(false);
    }
  };

  const handleDeleteVideo = async (id) => {
    if (!confirm('Are you sure you want to delete this video record?')) return;
    try {
      await deleteVideo(id);
      if (currentVideoId === id) {
        setCurrentVideoId(null);
        setActiveVideoRecord(null);
      }
      fetchVideos();
    } catch (err) {
      console.error('Failed to delete video:', err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Upload Box Card */}
      <div className="p-6 rounded-xl bg-navy-900 border border-navy-800 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-navy-800 pb-4">
          <div>
            <h2 className="text-sm font-bold text-white font-mono uppercase tracking-wider">
              CCTV Media Ingestion & Processing
            </h2>
            <p className="text-xs text-slate-400">
              Upload footage to run YOLOv11 human detection, ByteTrack tracking, and safety zone audits
            </p>
          </div>

          <div className="flex rounded-lg bg-navy-950 p-1 border border-navy-800">
            <button
              onClick={() => {
                setActiveTab('video');
                setSelectedFile(null);
              }}
              className={`px-3 py-1.5 rounded-md text-xs font-mono font-medium transition ${
                activeTab === 'video' ? 'bg-cyan-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              CCTV Video
            </button>
            <button
              onClick={() => {
                setActiveTab('image');
                setSelectedFile(null);
              }}
              className={`px-3 py-1.5 rounded-md text-xs font-mono font-medium transition ${
                activeTab === 'image' ? 'bg-cyan-600 text-white' : 'text-slate-400 hover:text-white'
              }`}
            >
              Still Image
            </button>
          </div>
        </div>

        {/* Dropzone Area */}
        <div 
          onClick={() => fileInputRef.current?.click()}
          className="border-2 border-dashed border-navy-700 hover:border-cyan-500 rounded-xl p-8 text-center cursor-pointer bg-navy-950/60 hover:bg-navy-950 transition group space-y-3"
        >
          <input
            ref={fileInputRef}
            type="file"
            accept={activeTab === 'video' ? 'video/mp4,video/avi,video/quicktime,video/x-matroska' : 'image/*'}
            onChange={handleFileChange}
            className="hidden"
          />

          <div className="w-12 h-12 rounded-full bg-navy-900 border border-navy-800 group-hover:border-cyan-500/40 flex items-center justify-center mx-auto text-slate-400 group-hover:text-cyan-400 transition">
            {activeTab === 'video' ? <FileVideo className="w-6 h-6" /> : <Image className="w-6 h-6" />}
          </div>

          <div>
            <p className="text-xs font-bold text-slate-200 font-mono">
              {selectedFile ? selectedFile.name : `Click to select ${activeTab === 'video' ? 'CCTV Video (MP4, AVI, MOV)' : 'Construction Site Image'}`}
            </p>
            <p className="text-[11px] text-slate-500 mt-1 font-mono">
              {selectedFile 
                ? `Size: ${(selectedFile.size / (1024 * 1024)).toFixed(2)} MB` 
                : activeTab === 'video' ? 'Supports CCTV files up to 500 MB' : 'Supports JPG, PNG, WEBP images up to 50 MB'}
            </p>
          </div>
        </div>

        {/* Upload Controls & Settings */}
        <div className="flex flex-wrap items-center justify-between gap-4 pt-2">
          <div className="flex items-center space-x-3 text-xs font-mono text-slate-400">
            <span>Detection Confidence:</span>
            <input
              type="range"
              min="0.2"
              max="0.8"
              step="0.05"
              value={confidence}
              onChange={(e) => setConfidence(parseFloat(e.target.value))}
              className="w-28 accent-cyan-500 cursor-pointer"
            />
            <span className="text-cyan-400 font-bold">{Math.round(confidence * 100)}%</span>
          </div>

          <div>
            {activeTab === 'video' ? (
              <button
                onClick={handleUploadVideo}
                disabled={!selectedFile || isUploading}
                className="px-5 py-2.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-mono font-bold flex items-center space-x-2 transition disabled:opacity-40 shadow-lg shadow-cyan-600/20"
              >
                {isUploading ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    <span>Uploading ({uploadProgress}%)</span>
                  </>
                ) : (
                  <>
                    <UploadCloud className="w-4 h-4" />
                    <span>Start Video Analysis</span>
                  </>
                )}
              </button>
            ) : (
              <button
                onClick={handleProcessImage}
                disabled={!selectedFile || isProcessingImage}
                className="px-5 py-2.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-mono font-bold flex items-center space-x-2 transition disabled:opacity-40 shadow-lg shadow-cyan-600/20"
              >
                {isProcessingImage ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    <span>Processing Image...</span>
                  </>
                ) : (
                  <>
                    <Eye className="w-4 h-4" />
                    <span>Detect Humans</span>
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Single Image Detection Result */}
      {imageResult && (
        <div className="p-6 rounded-xl bg-navy-900 border border-navy-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider">
              YOLOv11 Image Detection Result
            </h3>
            <div className="flex items-center space-x-3 text-xs font-mono">
              <span className="px-2.5 py-1 rounded bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
                People Count: {imageResult.person_count}
              </span>
              <span className={`px-2.5 py-1 rounded border ${imageResult.violations > 0 ? 'bg-rose-500/10 text-rose-400 border-rose-500/30' : 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'}`}>
                Violations: {imageResult.violations}
              </span>
            </div>
          </div>

          <div className="rounded-lg overflow-hidden border border-navy-800 bg-navy-950 flex justify-center">
            <img
              src={imageResult.annotated_image_url}
              alt="Annotated detection"
              className="max-h-[500px] w-auto object-contain"
            />
          </div>
        </div>
      )}

      {/* Active Processing / Completed Video Player Viewport */}
      {activeVideoRecord && (
        <div className="p-6 rounded-xl bg-navy-900 border border-navy-800 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
                <span>{activeVideoRecord.filename}</span>
              </h3>
              <p className="text-xs text-slate-400">
                Status: <span className="uppercase text-cyan-400 font-mono font-bold">{activeVideoRecord.status}</span>
              </p>
            </div>

            {activeVideoRecord.status === 'completed' && (
              <a
                href={`/api/videos/${activeVideoRecord.id}/download`}
                download
                className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-mono font-bold flex items-center space-x-2 transition shadow-lg shadow-emerald-600/20"
              >
                <Download className="w-4 h-4" />
                <span>Download Processed Video</span>
              </a>
            )}
          </div>

          {/* Progress bar if processing */}
          {activeVideoRecord.status === 'processing' && (
            <div className="space-y-2 py-4">
              <div className="flex items-center justify-between text-xs font-mono">
                <span className="text-slate-400">Running YOLOv11 Detection & ByteTrack...</span>
                <span className="text-cyan-400 font-bold">{activeVideoRecord.progress}%</span>
              </div>
              <div className="w-full h-2.5 rounded-full bg-navy-950 overflow-hidden border border-navy-800">
                <div
                  className="h-full bg-gradient-to-r from-cyan-500 to-blue-500 transition-all duration-300"
                  style={{ width: `${activeVideoRecord.progress}%` }}
                ></div>
              </div>
            </div>
          )}

          {/* Video Player */}
          {activeVideoRecord.status === 'completed' && activeVideoRecord.processed_filepath && (
            <div className="space-y-4">
              <div className="aspect-video bg-navy-950 rounded-lg overflow-hidden border border-navy-800">
                <video
                  controls
                  className="w-full h-full object-contain"
                  src={getMediaUrl(activeVideoRecord.processed_filepath)}
                >
                  Your browser does not support HTML5 video tag.
                </video>
              </div>

              {/* Video Telemetry Summary Cards */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <div className="p-3 rounded-lg bg-navy-950 border border-navy-800">
                  <span className="text-[10px] font-mono text-slate-400 uppercase">Unique People</span>
                  <div className="text-lg font-bold font-mono text-cyan-400">
                    {activeVideoRecord.total_unique_people}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-navy-950 border border-navy-800">
                  <span className="text-[10px] font-mono text-slate-400 uppercase">Peak Humans</span>
                  <div className="text-lg font-bold font-mono text-white">
                    {activeVideoRecord.peak_people_count}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-navy-950 border border-navy-800">
                  <span className="text-[10px] font-mono text-slate-400 uppercase">Violations</span>
                  <div className="text-lg font-bold font-mono text-rose-400">
                    {activeVideoRecord.total_violations}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-navy-950 border border-navy-800">
                  <span className="text-[10px] font-mono text-slate-400 uppercase">Duration</span>
                  <div className="text-lg font-bold font-mono text-slate-300">
                    {activeVideoRecord.duration}s
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Uploaded Videos History Table */}
      <div className="p-6 rounded-xl bg-navy-900 border border-navy-800 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider">
              Processed CCTV Library
            </h3>
            <p className="text-xs text-slate-400">Archive of uploaded CCTV streams and detection logs</p>
          </div>
          <button
            onClick={fetchVideos}
            disabled={loadingList}
            className="p-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300"
            title="Refresh list"
          >
            <RefreshCw className={`w-4 h-4 ${loadingList ? 'animate-spin text-cyan-400' : ''}`} />
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-navy-950 text-slate-400 border-b border-navy-800">
              <tr>
                <th className="p-3">Filename</th>
                <th className="p-3">Status</th>
                <th className="p-3">Frames</th>
                <th className="p-3">People Tracked</th>
                <th className="p-3">Violations</th>
                <th className="p-3">Date</th>
                <th className="p-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800/60">
              {videoList.length > 0 ? (
                videoList.map((vid) => (
                  <tr key={vid.id} className="hover:bg-navy-850/50 transition">
                    <td className="p-3 font-medium text-slate-200 flex items-center space-x-2">
                      <FileVideo className="w-4 h-4 text-cyan-400 shrink-0" />
                      <span className="truncate max-w-[180px]">{vid.filename}</span>
                    </td>
                    <td className="p-3">
                      {vid.status === 'completed' && (
                        <span className="px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 text-[10px]">
                          Completed
                        </span>
                      )}
                      {vid.status === 'processing' && (
                        <span className="px-2 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20 text-[10px] animate-pulse">
                          Processing ({vid.progress}%)
                        </span>
                      )}
                      {vid.status === 'uploaded' && (
                        <span className="px-2 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20 text-[10px]">
                          Queued
                        </span>
                      )}
                      {vid.status === 'failed' && (
                        <span className="px-2 py-0.5 rounded bg-rose-500/10 text-rose-400 border border-rose-500/20 text-[10px]">
                          Failed
                        </span>
                      )}
                    </td>
                    <td className="p-3 text-slate-300">{vid.total_frames || '-'}</td>
                    <td className="p-3 text-cyan-400 font-bold">{vid.total_unique_people}</td>
                    <td className="p-3">
                      {vid.total_violations > 0 ? (
                        <span className="text-rose-400 font-bold">{vid.total_violations}</span>
                      ) : (
                        <span className="text-emerald-400">0</span>
                      )}
                    </td>
                    <td className="p-3 text-slate-400">{new Date(vid.created_at).toLocaleDateString()}</td>
                    <td className="p-3 text-right">
                      <div className="flex items-center justify-end space-x-2">
                        {vid.status === 'completed' && (
                          <>
                            <button
                              onClick={() => {
                                setCurrentVideoId(vid.id);
                                setActiveVideoRecord(vid);
                              }}
                              className="p-1 rounded bg-navy-800 hover:bg-navy-700 text-cyan-400"
                              title="Play Video"
                            >
                              <Play className="w-3.5 h-3.5" />
                            </button>
                            <a
                              href={getVideoDownloadUrl(vid.id)}
                              download
                              className="p-1 rounded bg-navy-800 hover:bg-navy-700 text-emerald-400"
                              title="Download Video"
                            >
                              <Download className="w-3.5 h-3.5" />
                            </a>
                          </>
                        )}
                        <button
                          onClick={() => handleDeleteVideo(vid.id)}
                          className="p-1 rounded bg-navy-800 hover:bg-navy-700 text-rose-400"
                          title="Delete Record"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7" className="p-6 text-center text-slate-500">
                    No CCTV video records found. Upload a video above to test detection.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
