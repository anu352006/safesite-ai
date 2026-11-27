import React, { useState, useEffect } from 'react';
import { 
  LifeBuoy, 
  AlertTriangle, 
  CheckCircle2, 
  Clock, 
  Activity, 
  RefreshCw, 
  Eye, 
  FileText,
  ShieldAlert,
  Info
} from 'lucide-react';
import { getFallStats, getFallIncidents, resolveFallIncident } from '../services/api';
import StatCard from '../components/StatCard';

export default function FallDetectionPage() {
  const [stats, setStats] = useState({
    total_fall_incidents: 0,
    open_incidents: 0,
    resolved_incidents: 0,
    breakdown: {
      CONFIRMED_FALL_CANDIDATE: 0,
      GROUND_LEVEL_INACTIVITY: 0,
      POTENTIAL_FALL: 0
    }
  });

  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedIncident, setSelectedIncident] = useState(null);
  const [resolveNotes, setResolveNotes] = useState('');
  const [supervisorName, setSupervisorName] = useState('Safety Supervisor');
  const [resolving, setResolving] = useState(false);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [sData, iData] = await Promise.all([
        getFallStats(),
        getFallIncidents({ limit: 40 })
      ]);
      setStats(sData);
      setIncidents(iData);
    } catch (err) {
      console.error("Error fetching fall data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleResolve = async (incidentId) => {
    try {
      setResolving(true);
      await resolveFallIncident(incidentId, {
        resolved_by: supervisorName,
        notes: resolveNotes || 'Verified on-site by supervisor'
      });
      setSelectedIncident(null);
      setResolveNotes('');
      fetchData();
    } catch (err) {
      alert("Failed to resolve incident: " + (err.response?.data?.detail || err.message));
    } finally {
      setResolving(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Banner & AI Verification Disclaimer */}
      <div className="bg-gradient-to-r from-purple-950/70 via-navy-900 to-navy-900 p-5 rounded-xl border border-purple-800/40 shadow-lg">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-start space-x-3.5">
            <div className="p-2.5 rounded-xl bg-purple-500/20 text-purple-400 border border-purple-500/30 shrink-0">
              <LifeBuoy className="w-6 h-6 animate-pulse" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white flex items-center gap-2">
                Worker Fall & Ground Inactivity Monitor
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-purple-500/20 text-purple-300 border border-purple-500/40">
                  YOLO11 POSE
                </span>
              </h2>
              <p className="text-xs text-slate-300 mt-1 max-w-2xl">
                Continuous temporal skeletal posture tracking. Flags horizontal torso angles, slip dynamics, and ground-level immobility while rejecting bending and crouching.
              </p>
            </div>
          </div>
          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300 text-xs font-mono transition-all border border-navy-700"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>REFRESH</span>
          </button>
        </div>

        {/* Advisory banner */}
        <div className="mt-3.5 px-3 py-2 rounded-lg bg-navy-950/80 border border-purple-900/60 flex items-center gap-2 text-[11px] text-purple-200">
          <Info className="w-4 h-4 text-purple-400 shrink-0" />
          <span>
            <strong>Safety Advisory:</strong> AI-generated potential safety incident requiring human verification. Alerts must be assessed by certified site personnel.
          </span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total Fall Incidents"
          value={stats.total_fall_incidents}
          subtitle="All detected events"
          icon={AlertTriangle}
          color="purple"
        />
        <StatCard
          title="Confirmed Fall Candidates"
          value={stats.breakdown?.CONFIRMED_FALL_CANDIDATE || 0}
          subtitle="Persistent horizontal posture"
          icon={LifeBuoy}
          color="rose"
        />
        <StatCard
          title="Ground-Level Inactivity"
          value={stats.breakdown?.GROUND_LEVEL_INACTIVITY || 0}
          subtitle="Immobility alerts after fall"
          icon={Activity}
          color="amber"
        />
        <StatCard
          title="Open Verifications"
          value={stats.open_incidents}
          subtitle="Requires supervisor check"
          icon={Clock}
          color="cyan"
        />
      </div>

      {/* Incident Log Table */}
      <div className="bg-navy-900 border border-navy-800 rounded-xl overflow-hidden shadow-lg">
        <div className="p-4 border-b border-navy-800 flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <ShieldAlert className="w-4 h-4 text-purple-400" />
            <h3 className="font-bold text-white text-sm">Fall & Posture Incident Log</h3>
          </div>
          <span className="text-xs font-mono text-slate-400">
            {incidents.length} Records Logged
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-navy-950 text-slate-400 uppercase font-mono text-[11px] border-b border-navy-800">
              <tr>
                <th className="py-3 px-4">Event ID</th>
                <th className="py-3 px-4">Worker ID</th>
                <th className="py-3 px-4">Posture Category</th>
                <th className="py-3 px-4">Torso Angle</th>
                <th className="py-3 px-4">Severity</th>
                <th className="py-3 px-4">Verification</th>
                <th className="py-3 px-4">Timestamp</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800 text-slate-300">
              {incidents.length === 0 ? (
                <tr>
                  <td colSpan={8} className="text-center py-8 text-slate-500 font-mono">
                    No worker fall incidents recorded on site.
                  </td>
                </tr>
              ) : (
                incidents.map((inc) => (
                  <tr key={inc.id} className="hover:bg-navy-800/40 transition-colors">
                    <td className="py-3 px-4 font-mono text-purple-400">#FALL-{inc.id}</td>
                    <td className="py-3 px-4 font-bold text-white">
                      {inc.track_id ? `ID #${inc.track_id}` : 'UNASSIGNED'}
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-mono text-xs text-purple-300">
                        {inc.incident_category.replace(/_/g, ' ')}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono">
                      <span className="px-2 py-0.5 rounded bg-navy-950 text-slate-200 border border-navy-800">
                        {inc.torso_angle.toFixed(1)}°
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-rose-500/20 text-rose-400 border border-rose-500/40">
                        {inc.severity}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                        inc.resolution_status === 'RESOLVED'
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                          : 'bg-rose-500/20 text-rose-400 border border-rose-500/40 animate-pulse'
                      }`}>
                        {inc.resolution_status}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-400">
                      {new Date(inc.timestamp).toLocaleString()}
                    </td>
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={() => setSelectedIncident(inc)}
                        className="px-2.5 py-1 rounded bg-purple-600/30 hover:bg-purple-600/50 text-purple-300 border border-purple-500/40 font-mono text-[11px] transition-all"
                      >
                        Inspect & Verify
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Verification & Evidence Modal */}
      {selectedIncident && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-navy-950/80 backdrop-blur-sm">
          <div className="bg-navy-900 border border-navy-700 rounded-xl max-w-lg w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-navy-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <LifeBuoy className="w-5 h-5 text-purple-400" />
                Incident Inspection #FALL-{selectedIncident.id}
              </h3>
              <button
                onClick={() => setSelectedIncident(null)}
                className="text-slate-400 hover:text-white font-mono text-sm"
              >
                ✕
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3 bg-navy-950 p-3 rounded-lg border border-navy-800">
                <div>
                  <span className="text-slate-400">Worker ID:</span>
                  <div className="text-sm font-bold text-white">#{selectedIncident.track_id || 'UNASSIGNED'}</div>
                </div>
                <div>
                  <span className="text-slate-400">Posture Category:</span>
                  <div className="text-sm font-bold text-purple-400">{selectedIncident.incident_category}</div>
                </div>
                <div>
                  <span className="text-slate-400">Torso Inclination:</span>
                  <div className="text-sm font-bold text-slate-200">{selectedIncident.torso_angle.toFixed(1)}° from horizontal</div>
                </div>
                <div>
                  <span className="text-slate-400">Status:</span>
                  <div className="text-sm font-bold text-amber-400">{selectedIncident.resolution_status}</div>
                </div>
              </div>

              {selectedIncident.snapshot_path && (
                <div className="bg-navy-950 p-2 rounded-lg border border-navy-800">
                  <span className="text-[11px] font-mono text-slate-400 mb-1 block">EVIDENCE SNAPSHOT</span>
                  <img
                    src={`/${selectedIncident.snapshot_path.replace(/\\/g, '/')}`}
                    alt="Fall evidence"
                    className="max-h-56 w-full object-contain rounded border border-navy-700"
                    onError={(e) => { e.target.style.display = 'none'; }}
                  />
                </div>
              )}

              {selectedIncident.resolution_status !== 'RESOLVED' ? (
                <div className="space-y-3 pt-2">
                  <div>
                    <label className="text-slate-300 block mb-1 font-mono text-[11px]">Supervisor Name</label>
                    <input
                      type="text"
                      value={supervisorName}
                      onChange={(e) => setSupervisorName(e.target.value)}
                      className="w-full bg-navy-950 border border-navy-700 rounded px-3 py-1.5 text-white"
                    />
                  </div>
                  <div>
                    <label className="text-slate-300 block mb-1 font-mono text-[11px]">Verification / Resolution Notes</label>
                    <textarea
                      rows={2}
                      placeholder="e.g. Worker slipped on wet surface, received first-aid, area cleared."
                      value={resolveNotes}
                      onChange={(e) => setResolveNotes(e.target.value)}
                      className="w-full bg-navy-950 border border-navy-700 rounded px-3 py-1.5 text-white"
                    />
                  </div>
                  <div className="flex justify-end gap-2 pt-2">
                    <button
                      onClick={() => setSelectedIncident(null)}
                      className="px-4 py-2 rounded bg-navy-800 hover:bg-navy-700 text-slate-300"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={() => handleResolve(selectedIncident.id)}
                      disabled={resolving}
                      className="px-4 py-2 rounded bg-purple-600 hover:bg-purple-500 text-white font-bold flex items-center gap-1.5"
                    >
                      <CheckCircle2 className="w-4 h-4" />
                      <span>{resolving ? 'Recording...' : 'Verify & Resolve Incident'}</span>
                    </button>
                  </div>
                </div>
              ) : (
                <div className="p-3 rounded bg-emerald-950/30 border border-emerald-800/40 text-emerald-300">
                  ✓ Incident was verified and resolved by <strong>{selectedIncident.resolved_by || 'Supervisor'}</strong> on {new Date(selectedIncident.resolved_at || selectedIncident.timestamp).toLocaleString()}.
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
