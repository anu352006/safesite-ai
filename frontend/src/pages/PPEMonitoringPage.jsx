import React, { useState, useEffect } from 'react';
import { 
  ShieldCheck, 
  AlertTriangle, 
  HardHat, 
  Shirt, 
  Upload, 
  CheckCircle2, 
  XCircle, 
  HelpCircle,
  RefreshCw,
  Camera,
  Search
} from 'lucide-react';
import { getPPEComplianceStats, getPPEViolations, detectPPEImage, getMediaUrl } from '../services/api';
import StatCard from '../components/StatCard';

export default function PPEMonitoringPage() {
  const [stats, setStats] = useState({
    total_ppe_checks: 0,
    compliant_count: 0,
    compliance_rate: 100,
    total_violations: 0,
    open_violations: 0,
    missing_helmets: 0,
    missing_vests: 0
  });

  const [violations, setViolations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [inspectLoading, setInspectLoading] = useState(false);
  const [inspectionResult, setInspectionResult] = useState(null);
  const [filter, setFilter] = useState('ALL');

  const fetchData = async () => {
    try {
      setLoading(true);
      const [sData, vData] = await Promise.all([
        getPPEComplianceStats(),
        getPPEViolations({ limit: 30 })
      ]);
      setStats(sData);
      setViolations(vData);
    } catch (err) {
      console.error("Error fetching PPE data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 12000);
    return () => clearInterval(interval);
  }, []);

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      setInspectLoading(true);
      const formData = new FormData();
      formData.append('file', file);
      const result = await detectPPEImage(formData);
      setInspectionResult(result);
      fetchData(); // Refresh overall stats
    } catch (err) {
      alert("Failed to analyze image for PPE: " + (err.response?.data?.detail || err.message));
    } finally {
      setInspectLoading(false);
    }
  };

  const filteredViolations = violations.filter(v => {
    if (filter === 'ALL') return true;
    if (filter === 'OPEN') return v.resolution_status === 'OPEN';
    if (filter === 'HELMET') return v.violation_type?.toLowerCase().includes('helmet');
    if (filter === 'VEST') return v.violation_type?.toLowerCase().includes('vest');
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Top Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-navy-900/60 p-4 rounded-xl border border-navy-800">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <HardHat className="w-5 h-5 text-cyan-400" />
            AI PPE Compliance & Enforcement Engine
          </h2>
          <p className="text-xs text-slate-400">
            Automated detection and ByteTrack association for Safety Helmets and High-Visibility Vests.
          </p>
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

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="PPE Compliance Rate"
          value={`${stats.compliance_rate}%`}
          subtitle="Real-time site adherence"
          icon={ShieldCheck}
          color="emerald"
        />
        <StatCard
          title="Missing Helmets"
          value={stats.missing_helmets}
          subtitle="Non-compliant headwear events"
          icon={HardHat}
          color="rose"
        />
        <StatCard
          title="Missing Safety Vests"
          value={stats.missing_vests}
          subtitle="Hi-vis vest infractions"
          icon={Shirt}
          color="amber"
        />
        <StatCard
          title="Active Open Violations"
          value={stats.open_violations}
          subtitle="Awaiting supervisor action"
          icon={AlertTriangle}
          color="cyan"
        />
      </div>

      {/* Interactive Photo Inspector Section */}
      <div className="bg-navy-900 border border-navy-800 rounded-xl p-5 shadow-lg">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Camera className="w-4 h-4 text-cyan-400" />
              Instant PPE Inspection Tool
            </h3>
            <p className="text-xs text-slate-400">
              Upload a CCTV snapshot or on-site photo to run human + helmet + vest spatial inference.
            </p>
          </div>
          <label className="cursor-pointer flex items-center space-x-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg text-xs font-medium transition-all shadow-md shadow-cyan-600/20">
            <Upload className="w-3.5 h-3.5" />
            <span>{inspectLoading ? 'Analyzing Model...' : 'Upload Inspection Photo'}</span>
            <input
              type="file"
              accept="image/*"
              className="hidden"
              onChange={handleFileUpload}
              disabled={inspectLoading}
            />
          </label>
        </div>

        {inspectionResult && (
          <div className="mt-4 pt-4 border-t border-navy-800 grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 bg-navy-950 rounded-lg p-2 border border-navy-800 flex flex-col items-center justify-center">
              <span className="text-[11px] font-mono text-slate-400 mb-2 self-start px-2">ANNOTATED DETECTION EVIDENCE</span>
              <img
                src={getMediaUrl(inspectionResult.annotated_image_url)}
                alt="PPE Inspection Output"
                className="max-h-[380px] w-auto rounded object-contain border border-navy-700"
              />
            </div>
            <div className="lg:col-span-5 space-y-4">
              <div className="bg-navy-950/80 p-4 rounded-lg border border-navy-800 space-y-2">
                <span className="text-xs font-mono text-cyan-400 font-bold uppercase">Inspection Summary</span>
                <div className="grid grid-cols-3 gap-2 text-center pt-2">
                  <div className="bg-navy-900 p-2 rounded border border-navy-800">
                    <div className="text-base font-bold text-white">{inspectionResult.person_count}</div>
                    <div className="text-[10px] text-slate-400">Workers</div>
                  </div>
                  <div className="bg-navy-900 p-2 rounded border border-navy-800">
                    <div className="text-base font-bold text-emerald-400">{inspectionResult.compliant_count}</div>
                    <div className="text-[10px] text-slate-400">Compliant</div>
                  </div>
                  <div className="bg-navy-900 p-2 rounded border border-navy-800">
                    <div className="text-base font-bold text-rose-400">{inspectionResult.violation_count}</div>
                    <div className="text-[10px] text-slate-400">Violations</div>
                  </div>
                </div>
              </div>

              {/* Workers Detail List */}
              <div className="space-y-2 max-h-[260px] overflow-y-auto pr-1">
                {inspectionResult.workers?.map((w, idx) => (
                  <div
                    key={idx}
                    className={`p-3 rounded-lg border flex items-center justify-between text-xs ${
                      w.is_compliant
                        ? 'bg-emerald-950/20 border-emerald-800/40 text-emerald-300'
                        : w.is_violation
                        ? 'bg-rose-950/20 border-rose-800/40 text-rose-300'
                        : 'bg-amber-950/20 border-amber-800/40 text-amber-300'
                    }`}
                  >
                    <div>
                      <div className="font-bold flex items-center gap-1.5">
                        <span>Worker #{w.track_id ?? (idx + 1)}</span>
                        <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-navy-900 border border-slate-700">
                          {w.overall_status.replace('PPE_', '')}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-400 mt-1 flex items-center gap-3">
                        <span>Helmet: <strong className="text-slate-200">{w.helmet_status.replace('HELMET_', '')}</strong></span>
                        <span>Vest: <strong className="text-slate-200">{w.vest_status.replace('VEST_', '')}</strong></span>
                      </div>
                    </div>
                    {w.is_compliant ? (
                      <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                    ) : (
                      <XCircle className="w-5 h-5 text-rose-400" />
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Historical Violations Table */}
      <div className="bg-navy-900 border border-navy-800 rounded-xl overflow-hidden shadow-lg">
        <div className="p-4 border-b border-navy-800 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center space-x-2">
            <AlertTriangle className="w-4 h-4 text-rose-400" />
            <h3 className="font-bold text-white text-sm">PPE Safety Infraction Log</h3>
          </div>
          <div className="flex items-center space-x-1.5 text-xs">
            {['ALL', 'OPEN', 'HELMET', 'VEST'].map(tab => (
              <button
                key={tab}
                onClick={() => setFilter(tab)}
                className={`px-3 py-1 rounded-md font-mono transition-all ${
                  filter === tab
                    ? 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/40 font-bold'
                    : 'text-slate-400 hover:text-slate-200 bg-navy-800/50'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-navy-950 text-slate-400 uppercase font-mono text-[11px] border-b border-navy-800">
              <tr>
                <th className="py-3 px-4">Infraction ID</th>
                <th className="py-3 px-4">Worker ID</th>
                <th className="py-3 px-4">Violation Details</th>
                <th className="py-3 px-4">Severity</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800 text-slate-300">
              {filteredViolations.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-slate-500 font-mono">
                    No PPE violations matching filter criteria.
                  </td>
                </tr>
              ) : (
                filteredViolations.map((v) => (
                  <tr key={v.id} className="hover:bg-navy-800/40 transition-colors">
                    <td className="py-3 px-4 font-mono text-cyan-400">#PPE-{v.id}</td>
                    <td className="py-3 px-4 font-bold text-white">
                      {v.track_id ? `ID #${v.track_id}` : 'UNASSIGNED'}
                    </td>
                    <td className="py-3 px-4">
                      <span className="font-medium text-slate-200">{v.violation_type}</span>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                        v.severity === 'CRITICAL' || v.severity === 'DANGER'
                          ? 'bg-rose-500/20 text-rose-400 border border-rose-500/40'
                          : 'bg-amber-500/20 text-amber-400 border border-amber-500/40'
                      }`}>
                        {v.severity}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold ${
                        v.resolution_status === 'RESOLVED'
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                          : 'bg-rose-500/20 text-rose-400 border border-rose-500/40 animate-pulse'
                      }`}>
                        {v.resolution_status}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-400">
                      {new Date(v.timestamp).toLocaleString()}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
