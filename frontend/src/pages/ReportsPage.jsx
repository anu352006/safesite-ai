import React, { useState, useEffect } from 'react';
import { 
  FileText, 
  Download, 
  CheckCircle, 
  AlertTriangle, 
  ShieldAlert, 
  HardHat, 
  Calendar,
  Printer,
  RefreshCw 
} from 'lucide-react';
import { getReportSummary, getCsvExportUrl } from '../services/api';

export default function ReportsPage() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchSummary = async () => {
    setLoading(true);
    try {
      const data = await getReportSummary();
      setSummary(data);
    } catch (err) {
      console.error('Failed to load report summary:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSummary();
  }, []);

  const handlePrint = () => {
    window.print();
  };

  return (
    <div className="space-y-6">
      {/* Header and Actions */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
            <FileText className="w-5 h-5 text-cyan-400" />
            <span>Site Safety & Compliance Reports</span>
          </h2>
          <p className="text-xs text-slate-400">
            Export comprehensive telemetry and safety compliance audit logs for industrial OSHA records
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={handlePrint}
            className="px-3.5 py-2 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300 border border-navy-700 text-xs font-mono flex items-center space-x-1.5 transition"
          >
            <Printer className="w-4 h-4" />
            <span>Print Report</span>
          </button>

          <a
            href={getCsvExportUrl()}
            download
            className="px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-mono font-bold flex items-center space-x-2 shadow-lg shadow-cyan-600/20 transition"
          >
            <Download className="w-4 h-4" />
            <span>Export CSV Audit Log</span>
          </a>
        </div>
      </div>

      {/* Official Safety Audit Summary Card */}
      <div className="p-8 rounded-xl bg-navy-900 border border-navy-800 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-navy-800 pb-5">
          <div className="flex items-center space-x-3">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-cyan-600 to-blue-500 flex items-center justify-center shadow-lg shadow-cyan-500/20">
              <HardHat className="w-7 h-7 text-white" />
            </div>
            <div>
              <h3 className="text-base font-extrabold text-white font-mono tracking-tight">
                CONSTRUCTION SITE SAFETY AUDIT REPORT
              </h3>
              <p className="text-xs text-slate-400 font-mono">
                AI Human Detection & Restricted-Zone Monitoring (YOLOv11 + ByteTrack)
              </p>
            </div>
          </div>

          <div className="text-right text-xs font-mono text-slate-400">
            <p>Generated: <span className="text-slate-200">{summary?.generated_at ? new Date(summary.generated_at).toLocaleString() : new Date().toLocaleString()}</span></p>
            <p>Compliance Standard: <span className="text-cyan-400">ISO 45001 / OSHA Protocol</span></p>
          </div>
        </div>

        {/* Metrics Grid */}
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          <div className="p-4 rounded-lg bg-navy-950 border border-navy-800">
            <span className="text-[10px] font-mono text-slate-400 uppercase">CCTV Footage</span>
            <div className="text-xl font-bold font-mono text-white mt-1">
              {summary?.total_videos_uploaded ?? 0}
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Processed</span>
          </div>

          <div className="p-4 rounded-lg bg-navy-950 border border-navy-800">
            <span className="text-[10px] font-mono text-slate-400 uppercase">Workers Tracked</span>
            <div className="text-xl font-bold font-mono text-cyan-400 mt-1">
              {summary?.total_workers_tracked ?? 0}
            </div>
            <span className="text-[10px] text-slate-500 font-mono">ByteTrack IDs</span>
          </div>

          <div className="p-4 rounded-lg bg-navy-950 border border-navy-800">
            <span className="text-[10px] font-mono text-slate-400 uppercase">Detection Events</span>
            <div className="text-xl font-bold font-mono text-white mt-1">
              {summary?.total_detection_events ?? 0}
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Telemetry frames</span>
          </div>

          <div className="p-4 rounded-lg bg-navy-950 border border-navy-800">
            <span className="text-[10px] font-mono text-slate-400 uppercase">Zone Violations</span>
            <div className="text-xl font-bold font-mono text-rose-400 mt-1">
              {summary?.total_safety_alerts ?? 0}
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Intrusions</span>
          </div>

          <div className="p-4 rounded-lg bg-navy-950 border border-navy-800">
            <span className="text-[10px] font-mono text-slate-400 uppercase">Unacknowledged</span>
            <div className="text-xl font-bold font-mono text-amber-400 mt-1">
              {summary?.unacknowledged_alerts ?? 0}
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Pending review</span>
          </div>

          <div className="p-4 rounded-lg bg-navy-950 border border-navy-800">
            <span className="text-[10px] font-mono text-slate-400 uppercase">Safety Zones</span>
            <div className="text-xl font-bold font-mono text-emerald-400 mt-1">
              {summary?.active_restricted_zones ?? 0}
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Active Geo-fences</span>
          </div>
        </div>

        {/* Most Violated Zones Breakdown */}
        <div className="space-y-3">
          <h4 className="text-xs font-bold text-white font-mono uppercase tracking-wider">
            Restricted Zones Incident Ranking
          </h4>
          <div className="space-y-2">
            {summary?.most_violated_zones?.length > 0 ? (
              summary.most_violated_zones.map((item, idx) => (
                <div
                  key={idx}
                  className="p-3 rounded-lg bg-navy-950 border border-navy-800 flex items-center justify-between text-xs font-mono"
                >
                  <div className="flex items-center space-x-3">
                    <span className="w-5 h-5 rounded-full bg-navy-900 border border-navy-800 flex items-center justify-center text-[10px] font-bold text-slate-400">
                      {idx + 1}
                    </span>
                    <span className="text-slate-200 font-medium">{item.zone}</span>
                  </div>
                  <span className="text-rose-400 font-bold bg-rose-500/10 px-2 py-0.5 rounded border border-rose-500/20">
                    {item.violations} Violations
                  </span>
                </div>
              ))
            ) : (
              <div className="p-4 text-center text-slate-500 font-mono text-xs bg-navy-950 rounded-lg">
                No safety boundary violations logged.
              </div>
            )}
          </div>
        </div>

        {/* Notice statement */}
        <div className="p-4 rounded-lg bg-navy-950/70 border border-navy-800 text-xs font-mono text-slate-400 space-y-1">
          <p className="font-bold text-slate-300">
            Safety Monitoring System Disclosure:
          </p>
          <p className="text-[11px] text-slate-400">
            Human presence detection, continuous ByteTrack ID assignment, and polygon restricted-zone intrusion alerts are verified via YOLOv11. Per technical specification, PPE compliance (helmet/vest) detection is not claimed unless a dedicated PPE classification model is added.
          </p>
        </div>
      </div>
    </div>
  );
}
