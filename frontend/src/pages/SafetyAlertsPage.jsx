import React, { useState, useEffect } from 'react';
import { 
  AlertTriangle, 
  CheckCircle, 
  Trash2, 
  Eye, 
  RefreshCw, 
  ShieldAlert, 
  HardHat,
  LifeBuoy,
  CheckCircle2,
  X,
  FileCheck
} from 'lucide-react';
import { getAlerts, getAlertsSummary, acknowledgeAlert, resolveAlert, deleteAlert } from '../services/api';

export default function SafetyAlertsPage() {
  const [alerts, setAlerts] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [categoryFilter, setCategoryFilter] = useState('ALL');
  const [severityFilter, setSeverityFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('OPEN');
  const [selectedSnapshot, setSelectedSnapshot] = useState(null);
  
  // Resolution modal state
  const [resolvingAlert, setResolvingAlert] = useState(null);
  const [supervisorName, setSupervisorName] = useState('Safety Supervisor');
  const [resolutionNotes, setResolutionNotes] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const fetchAlertsData = async () => {
    setLoading(true);
    try {
      const params = {};
      if (categoryFilter !== 'ALL') params.alert_type = categoryFilter;
      if (severityFilter) params.severity = severityFilter;
      if (statusFilter !== 'ALL') params.resolution_status = statusFilter;

      const [alertsData, summaryData] = await Promise.all([
        getAlerts(params),
        getAlertsSummary()
      ]);
      setAlerts(alertsData);
      setSummary(summaryData);
    } catch (err) {
      console.error('Failed to load alerts data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlertsData();
  }, [categoryFilter, severityFilter, statusFilter]);

  const handleAcknowledge = async (id) => {
    try {
      await acknowledgeAlert(id);
      fetchAlertsData();
    } catch (err) {
      console.error('Error acknowledging alert:', err);
    }
  };

  const handleResolveSubmit = async () => {
    if (!resolvingAlert) return;
    try {
      setIsSubmitting(true);
      await resolveAlert(resolvingAlert.id, {
        resolved_by: supervisorName,
        notes: resolutionNotes || 'Resolved on site'
      });
      setResolvingAlert(null);
      setResolutionNotes('');
      fetchAlertsData();
    } catch (err) {
      alert('Failed to resolve alert: ' + (err.response?.data?.detail || err.message));
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Permanently delete this alert record?')) return;
    try {
      await deleteAlert(id);
      fetchAlertsData();
    } catch (err) {
      console.error('Error deleting alert:', err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Summary KPI Strip */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
          <div className="p-3 bg-navy-900 border border-navy-800 rounded-xl">
            <span className="text-[10px] font-mono text-slate-400 uppercase">Total Incidents</span>
            <div className="text-xl font-bold text-white mt-1">{summary.total_alerts}</div>
          </div>
          <div className="p-3 bg-navy-900 border border-navy-800 rounded-xl">
            <span className="text-[10px] font-mono text-rose-400 uppercase">Open Alerts</span>
            <div className="text-xl font-bold text-rose-400 mt-1">{summary.open_alerts}</div>
          </div>
          <div className="p-3 bg-navy-900 border border-navy-800 rounded-xl">
            <span className="text-[10px] font-mono text-amber-400 uppercase">Acknowledged</span>
            <div className="text-xl font-bold text-amber-400 mt-1">{summary.acknowledged_alerts}</div>
          </div>
          <div className="p-3 bg-navy-900 border border-navy-800 rounded-xl">
            <span className="text-[10px] font-mono text-emerald-400 uppercase">Resolved</span>
            <div className="text-xl font-bold text-emerald-400 mt-1">{summary.resolved_alerts}</div>
          </div>
          <div className="p-3 bg-navy-900 border border-navy-800 rounded-xl">
            <span className="text-[10px] font-mono text-purple-400 uppercase">Falls</span>
            <div className="text-xl font-bold text-purple-400 mt-1">{summary.by_type?.FALL_INCIDENT || 0}</div>
          </div>
          <div className="p-3 bg-navy-900 border border-navy-800 rounded-xl">
            <span className="text-[10px] font-mono text-cyan-400 uppercase">PPE Violations</span>
            <div className="text-xl font-bold text-cyan-400 mt-1">{summary.by_type?.PPE_VIOLATION || 0}</div>
          </div>
        </div>
      )}

      {/* Filter and Category Controls */}
      <div className="p-4 rounded-xl bg-navy-900 border border-navy-800 space-y-3">
        {/* Category Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-navy-800 pb-3">
          <div className="flex flex-wrap gap-2 text-xs">
            {[
              { id: 'ALL', label: 'All Categories' },
              { id: 'RESTRICTED_ZONE_INTRUSION', label: 'Danger Zones', icon: ShieldAlert },
              { id: 'PPE_VIOLATION', label: 'PPE Violations', icon: HardHat },
              { id: 'FALL_INCIDENT', label: 'Fall Incidents', icon: LifeBuoy }
            ].map((cat) => {
              const Icon = cat.icon;
              return (
                <button
                  key={cat.id}
                  onClick={() => setCategoryFilter(cat.id)}
                  className={`px-3 py-1.5 rounded-lg font-mono flex items-center space-x-1.5 transition ${
                    categoryFilter === cat.id
                      ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 font-bold'
                      : 'text-slate-400 hover:text-slate-200 bg-navy-950 border border-navy-800'
                  }`}
                >
                  {Icon && <Icon className="w-3.5 h-3.5" />}
                  <span>{cat.label}</span>
                </button>
              );
            })}
          </div>

          <button
            onClick={fetchAlertsData}
            className="p-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300"
            title="Refresh Alert Stream"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
          </button>
        </div>

        {/* Severity & Status Secondary Filters */}
        <div className="flex flex-wrap items-center justify-between gap-4 text-xs font-mono pt-1">
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              <span className="text-slate-400">Status:</span>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="bg-navy-950 border border-navy-800 text-slate-200 rounded-lg px-2.5 py-1 focus:border-cyan-500 focus:outline-none"
              >
                <option value="OPEN">Open Incidents</option>
                <option value="ACKNOWLEDGED">Acknowledged</option>
                <option value="RESOLVED">Resolved</option>
                <option value="ALL">All Statuses</option>
              </select>
            </div>

            <div className="flex items-center space-x-2">
              <span className="text-slate-400">Severity:</span>
              <select
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                className="bg-navy-950 border border-navy-800 text-slate-200 rounded-lg px-2.5 py-1 focus:border-cyan-500 focus:outline-none"
              >
                <option value="">All Severities</option>
                <option value="CRITICAL">Critical</option>
                <option value="DANGER">Danger</option>
                <option value="WARNING">Warning</option>
              </select>
            </div>
          </div>

          <span className="text-slate-400">{alerts.length} Incidents Displayed</span>
        </div>
      </div>

      {/* Alerts Stream List */}
      <div className="space-y-3">
        {alerts.length > 0 ? (
          alerts.map((alert) => {
            const isCritical = alert.severity === 'CRITICAL';
            const isDanger = alert.severity === 'DANGER';
            const isResolved = alert.resolution_status === 'RESOLVED';
            const isAcked = alert.resolution_status === 'ACKNOWLEDGED' || alert.is_acknowledged;

            return (
              <div
                key={alert.id}
                className={`p-4 rounded-xl bg-navy-900 border transition flex flex-col md:flex-row items-start md:items-center justify-between gap-4 ${
                  !isResolved && (isCritical || isDanger)
                    ? 'border-rose-500/50 bg-navy-900/95 shadow-lg shadow-rose-950/20'
                    : 'border-navy-800'
                }`}
              >
                <div className="flex items-start space-x-3.5">
                  <div
                    className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 mt-0.5 ${
                      isCritical
                        ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                        : isDanger
                        ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30'
                        : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                    }`}
                  >
                    {alert.alert_type === 'FALL_INCIDENT' ? (
                      <LifeBuoy className="w-5 h-5 text-purple-400" />
                    ) : alert.alert_type === 'PPE_VIOLATION' ? (
                      <HardHat className="w-5 h-5 text-cyan-400" />
                    ) : (
                      <ShieldAlert className="w-5 h-5 text-rose-400" />
                    )}
                  </div>

                  <div className="space-y-1">
                    <div className="flex items-center space-x-2">
                      <span className="text-xs font-bold text-white font-mono">
                        {alert.zone_name}
                      </span>
                      <span
                        className={`text-[9px] font-mono px-1.5 py-0.5 rounded font-bold ${
                          isCritical
                            ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                            : isDanger
                            ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30'
                            : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                        }`}
                      >
                        {alert.severity}
                      </span>
                      <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-navy-950 text-cyan-300 border border-navy-700">
                        {alert.alert_type}
                      </span>
                      {isResolved ? (
                        <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 font-bold">
                          RESOLVED
                        </span>
                      ) : isAcked ? (
                        <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-400 border border-amber-500/30 font-bold">
                          ACKNOWLEDGED
                        </span>
                      ) : (
                        <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-400 border border-rose-500/30 font-bold animate-pulse">
                          ACTION REQUIRED
                        </span>
                      )}
                    </div>

                    <p className="text-xs text-slate-200 font-mono">
                      {alert.description || alert.zone_name}
                    </p>

                    <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-400 font-mono">
                      <span>Worker: {alert.track_id ? `#${alert.track_id}` : 'UNASSIGNED'}</span>
                      <span>•</span>
                      <span>Confidence: {alert.confidence.toFixed(1)}%</span>
                      <span>•</span>
                      <span>{new Date(alert.timestamp).toLocaleString()}</span>
                      {alert.resolved_by && (
                        <>
                          <span>•</span>
                          <span className="text-emerald-400">Resolved by {alert.resolved_by}</span>
                        </>
                      )}
                    </div>
                  </div>
                </div>

                {/* Actions */}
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

                  {!isAcked && !isResolved && (
                    <button
                      onClick={() => handleAcknowledge(alert.id)}
                      className="px-3 py-1.5 rounded-lg bg-amber-600/20 hover:bg-amber-600/30 text-amber-300 border border-amber-500/40 text-xs font-mono font-bold flex items-center space-x-1.5 transition"
                    >
                      <CheckCircle className="w-3.5 h-3.5" />
                      <span>Acknowledge</span>
                    </button>
                  )}

                  {!isResolved && (
                    <button
                      onClick={() => setResolvingAlert(alert)}
                      className="px-3 py-1.5 rounded-lg bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-400 border border-emerald-500/40 text-xs font-mono font-bold flex items-center space-x-1.5 transition"
                    >
                      <FileCheck className="w-3.5 h-3.5" />
                      <span>Resolve</span>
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
            );
          })
        ) : (
          <div className="p-12 text-center rounded-xl bg-navy-900 border border-navy-800 text-slate-500 font-mono text-xs">
            No safety alerts matching current filter criteria.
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
                Safety Incident Evidence Snapshot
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
                src={`/${selectedSnapshot.replace(/\\/g, '/')}`}
                alt="Evidence"
                className="max-h-[600px] w-auto object-contain"
                onError={(e) => { e.target.src = selectedSnapshot; }}
              />
            </div>
          </div>
        </div>
      )}

      {/* Resolve Incident Dialog */}
      {resolvingAlert && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-navy-950/80 backdrop-blur-sm">
          <div className="bg-navy-900 border border-navy-700 rounded-xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-navy-800 pb-3">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <FileCheck className="w-5 h-5 text-emerald-400" />
                Resolve Alert #{resolvingAlert.id}
              </h3>
              <button
                onClick={() => setResolvingAlert(null)}
                className="text-slate-400 hover:text-white font-mono text-sm"
              >
                ✕
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <p className="text-slate-300 font-mono bg-navy-950 p-2.5 rounded border border-navy-800">
                {resolvingAlert.description}
              </p>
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
                <label className="text-slate-300 block mb-1 font-mono text-[11px]">Resolution / Mitigation Notes</label>
                <textarea
                  rows={2}
                  placeholder="e.g. Worker instructed to wear helmet and escorted from danger zone."
                  value={resolutionNotes}
                  onChange={(e) => setResolutionNotes(e.target.value)}
                  className="w-full bg-navy-950 border border-navy-700 rounded px-3 py-1.5 text-white"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  onClick={() => setResolvingAlert(null)}
                  className="px-4 py-2 rounded bg-navy-800 hover:bg-navy-700 text-slate-300"
                >
                  Cancel
                </button>
                <button
                  onClick={handleResolveSubmit}
                  disabled={isSubmitting}
                  className="px-4 py-2 rounded bg-emerald-600 hover:bg-emerald-500 text-white font-bold flex items-center gap-1.5"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  <span>{isSubmitting ? 'Saving...' : 'Confirm Resolution'}</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
