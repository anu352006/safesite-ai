import React, { useState, useEffect } from 'react';
import { 
  AlertTriangle, 
  CheckCircle, 
  Trash2, 
  Filter, 
  Eye, 
  RefreshCw, 
  ShieldAlert, 
  X 
} from 'lucide-react';
import { getAlerts, acknowledgeAlert, deleteAlert } from '../services/api';

export default function SafetyAlertsPage() {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [severityFilter, setSeverityFilter] = useState('');
  const [ackFilter, setAckFilter] = useState('');
  const [selectedSnapshot, setSelectedSnapshot] = useState(null);

  const fetchAlerts = async () => {
    setLoading(true);
    try {
      const params = {};
      if (severityFilter) params.severity = severityFilter;
      if (ackFilter !== '') params.is_acknowledged = ackFilter === 'true';

      const data = await getAlerts(params);
      setAlerts(data);
    } catch (err) {
      console.error('Failed to load alerts:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
  }, [severityFilter, ackFilter]);

  const handleAcknowledge = async (id) => {
    try {
      await acknowledgeAlert(id);
      fetchAlerts();
    } catch (err) {
      console.error('Error acknowledging alert:', err);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Delete this alert record?')) return;
    try {
      await deleteAlert(id);
      fetchAlerts();
    } catch (err) {
      console.error('Error deleting alert:', err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Filters Header */}
      <div className="p-4 rounded-xl bg-navy-900 border border-navy-800 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-sm font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
            <ShieldAlert className="w-4 h-4 text-rose-400" />
            <span>Restricted-Zone Safety Alerts</span>
          </h2>
          <p className="text-xs text-slate-400">Intrusion events logged by YOLOv11 boundary monitoring</p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center space-x-2 text-xs font-mono">
            <span className="text-slate-400">Severity:</span>
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="bg-navy-950 border border-navy-800 text-slate-200 rounded-lg px-2.5 py-1.5 focus:border-cyan-500 focus:outline-none"
            >
              <option value="">All Severities</option>
              <option value="CRITICAL">Critical</option>
              <option value="WARNING">Warning</option>
            </select>
          </div>

          <div className="flex items-center space-x-2 text-xs font-mono">
            <span className="text-slate-400">Status:</span>
            <select
              value={ackFilter}
              onChange={(e) => setAckFilter(e.target.value)}
              className="bg-navy-950 border border-navy-800 text-slate-200 rounded-lg px-2.5 py-1.5 focus:border-cyan-500 focus:outline-none"
            >
              <option value="">All Status</option>
              <option value="false">Unacknowledged</option>
              <option value="true">Acknowledged</option>
            </select>
          </div>

          <button
            onClick={fetchAlerts}
            className="p-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300"
            title="Refresh"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
          </button>
        </div>
      </div>

      {/* Alerts Grid / Table */}
      <div className="space-y-3">
        {alerts.length > 0 ? (
          alerts.map((alert) => (
            <div
              key={alert.id}
              className={`p-4 rounded-xl bg-navy-900 border transition flex flex-col md:flex-row items-start md:items-center justify-between gap-4 ${
                !alert.is_acknowledged
                  ? 'border-rose-500/40 bg-navy-900/90 shadow-lg shadow-rose-950/20'
                  : 'border-navy-800 opacity-80'
              }`}
            >
              <div className="flex items-start space-x-3.5">
                <div
                  className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 mt-0.5 ${
                    alert.severity === 'CRITICAL'
                      ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                      : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                  }`}
                >
                  <AlertTriangle className="w-5 h-5" />
                </div>

                <div className="space-y-1">
                  <div className="flex items-center space-x-2">
                    <span className="text-xs font-bold text-white font-mono">
                      {alert.zone_name}
                    </span>
                    <span
                      className={`text-[9px] font-mono px-1.5 py-0.5 rounded font-bold ${
                        alert.severity === 'CRITICAL'
                          ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                          : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                      }`}
                    >
                      {alert.severity}
                    </span>
                    {alert.is_acknowledged && (
                      <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 font-bold">
                        ACKNOWLEDGED
                      </span>
                    )}
                  </div>

                  <p className="text-xs text-slate-300 font-mono">
                    {alert.description || 'Restricted zone intrusion detected'}
                  </p>

                  <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-400 font-mono">
                    <span>Track ID: {alert.track_id ? `#${alert.track_id}` : 'Unassigned'}</span>
                    <span>•</span>
                    <span>Confidence: {alert.confidence}%</span>
                    <span>•</span>
                    <span>Source: {alert.source_type.toUpperCase()}</span>
                    <span>•</span>
                    <span>{new Date(alert.timestamp).toLocaleString()}</span>
                  </div>
                </div>
              </div>

              {/* Action buttons and snapshot thumbnail */}
              <div className="flex items-center space-x-2 self-end md:self-center shrink-0">
                {alert.snapshot_path && (
                  <button
                    onClick={() => setSelectedSnapshot(alert.snapshot_path)}
                    className="px-3 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-cyan-400 border border-navy-700 text-xs font-mono flex items-center space-x-1.5 transition"
                    title="View Snapshot"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>Evidence</span>
                  </button>
                )}

                {!alert.is_acknowledged && (
                  <button
                    onClick={() => handleAcknowledge(alert.id)}
                    className="px-3 py-1.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-400 border border-emerald-500/40 text-xs font-mono font-bold flex items-center space-x-1.5 transition"
                  >
                    <CheckCircle className="w-3.5 h-3.5" />
                    <span>Acknowledge</span>
                  </button>
                )}

                <button
                  onClick={() => handleDelete(alert.id)}
                  className="p-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-rose-400 border border-navy-700"
                  title="Delete Alert"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          ))
        ) : (
          <div className="p-12 text-center rounded-xl bg-navy-900 border border-navy-800 text-slate-500 font-mono text-xs">
            No safety intrusion alerts matching current criteria.
          </div>
        )}
      </div>

      {/* Snapshot Preview Modal */}
      {selectedSnapshot && (
        <div 
          onClick={() => setSelectedSnapshot(null)}
          className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div 
            onClick={(e) => e.stopPropagation()} 
            className="max-w-3xl w-full bg-navy-900 border border-navy-700 rounded-xl overflow-hidden p-4 space-y-3"
          >
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider">
                Intrusion Evidence Snapshot
              </h3>
              <button
                onClick={() => setSelectedSnapshot(null)}
                className="p-1 text-slate-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="rounded-lg overflow-hidden border border-navy-800 bg-navy-950 flex justify-center">
              <img
                src={selectedSnapshot}
                alt="Intrusion evidence snapshot"
                className="max-h-[600px] w-auto object-contain"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
