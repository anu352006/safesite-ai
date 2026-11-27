import React, { useState, useEffect } from 'react';
import { 
  Users, 
  UserCheck, 
  ShieldAlert, 
  Activity, 
  Video, 
  UploadCloud, 
  FileText,
  AlertTriangle,
  CheckCircle,
  ExternalLink,
  Clock,
  Eye
} from 'lucide-react';
import { 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer,
  CartesianGrid 
} from 'recharts';
import StatCard from '../components/StatCard';
import { getDashboardStats, getAnalyticsData, acknowledgeAlert } from '../services/api';

export default function DashboardPage({ setActivePage }) {
  const [stats, setStats] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadData = async () => {
    try {
      const [sData, aData] = await Promise.all([
        getDashboardStats(),
        getAnalyticsData()
      ]);
      setStats(sData);
      setAnalytics(aData);
      setError(null);
    } catch (err) {
      console.error('Failed to load dashboard data:', err);
      setError('Failed to connect to backend server. Ensure FastAPI backend is running on port 8000.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 5000); // Polling every 5 seconds for live dashboard updates
    return () => clearInterval(interval);
  }, []);

  const handleAcknowledge = async (id) => {
    try {
      await acknowledgeAlert(id);
      loadData();
    } catch (err) {
      console.error('Failed to acknowledge alert:', err);
    }
  };

  if (loading && !stats) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center space-y-3">
          <div className="w-10 h-10 border-2 border-cyan-500 border-t-transparent rounded-full animate-spin mx-auto"></div>
          <p className="text-sm font-mono text-slate-400">Loading Construction Site Monitoring Data...</p>
        </div>
      </div>
    );
  }

  if (error && !stats) {
    return (
      <div className="p-6 bg-rose-500/10 border border-rose-500/30 rounded-xl text-rose-400 font-mono text-sm">
        <p className="font-bold flex items-center space-x-2">
          <AlertTriangle className="w-5 h-5" />
          <span>Backend Connection Error</span>
        </p>
        <p className="mt-2 text-xs text-rose-300">{error}</p>
        <button
          onClick={loadData}
          className="mt-4 px-4 py-2 bg-rose-600 hover:bg-rose-500 text-white rounded-lg text-xs font-bold transition"
        >
          Retry Connection
        </button>
      </div>
    );
  }

  const chartData = analytics?.activity_timeline?.length > 0
    ? analytics.activity_timeline.slice(-25)
    : [
        { timestamp: '00:00', people_count: 0, violations: 0 },
        { timestamp: '06:00', people_count: 2, violations: 0 },
        { timestamp: '12:00', people_count: 5, violations: 1 },
        { timestamp: '18:00', people_count: 3, violations: 0 },
      ];

  return (
    <div className="space-y-6">
      {/* 4 KPI Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Total People Detected"
          value={stats?.total_people_detected ?? 0}
          icon={Users}
          color="cyan"
          subtext="Unique human IDs (Footage & Still Images)"
        />
        <StatCard
          title="Current Active People"
          value={stats?.current_active_people ?? 0}
          icon={UserCheck}
          color="emerald"
          subtext="Active in live CCTV frame"
        />
        <StatCard
          title="Total Detection Events"
          value={stats?.total_detection_events ?? 0}
          icon={Activity}
          color="amber"
          subtext="Logged frame detections"
        />
        <StatCard
          title="Restricted Violations"
          value={stats?.total_restricted_violations ?? 0}
          icon={ShieldAlert}
          color="rose"
          subtext="Unauthorized zone entries"
        />
      </div>

      {/* Quick Action Navigation Bar */}
      <div className="p-4 rounded-xl bg-navy-900 border border-navy-800 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center space-x-3">
          <div className="w-2.5 h-2.5 rounded-full bg-cyan-400 animate-ping"></div>
          <span className="text-xs font-mono font-medium text-slate-300">
            System Status: YOLOv11 Engine Active & Tracking Personnel with ByteTrack
          </span>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={() => setActivePage('live')}
            className="px-3.5 py-1.5 rounded-lg bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 text-xs font-mono font-bold flex items-center space-x-1.5 transition"
          >
            <Video className="w-3.5 h-3.5" />
            <span>Launch Live Stream</span>
          </button>
          <button
            onClick={() => setActivePage('upload')}
            className="px-3.5 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-200 border border-navy-700 text-xs font-mono flex items-center space-x-1.5 transition"
          >
            <UploadCloud className="w-3.5 h-3.5" />
            <span>Upload CCTV Footage</span>
          </button>
        </div>
      </div>

      {/* Main Grid: Detection Activity Chart & Latest Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Detection Activity Chart (2 Cols) */}
        <div className="lg:col-span-2 p-5 rounded-xl bg-navy-900 border border-navy-800 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-white font-mono uppercase tracking-wider">
                Real-Time Detection Activity
              </h2>
              <p className="text-xs text-slate-400">Temporal worker presence & safety zone violations</p>
            </div>
            <div className="flex items-center space-x-4 text-xs font-mono">
              <span className="flex items-center space-x-1 text-cyan-400">
                <span className="w-2 h-2 rounded-full bg-cyan-400"></span>
                <span>Humans</span>
              </span>
              <span className="flex items-center space-x-1 text-rose-400">
                <span className="w-2 h-2 rounded-full bg-rose-400"></span>
                <span>Violations</span>
              </span>
            </div>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="cyanGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="roseGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#ef4444" stopOpacity={0.5} />
                    <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f33" vertical={false} />
                <XAxis 
                  dataKey="timestamp" 
                  stroke="#64748b" 
                  fontSize={11} 
                  tickLine={false} 
                />
                <YAxis 
                  stroke="#64748b" 
                  fontSize={11} 
                  tickLine={false} 
                  allowDecimals={false} 
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0b1120',
                    borderColor: '#1e2e4f',
                    borderRadius: '8px',
                    fontSize: '12px',
                    fontFamily: 'monospace'
                  }}
                />
                <Area 
                  type="monotone" 
                  dataKey="people_count" 
                  stroke="#06b6d4" 
                  strokeWidth={2} 
                  fillOpacity={1} 
                  fill="url(#cyanGradient)" 
                  name="People"
                />
                <Area 
                  type="monotone" 
                  dataKey="violations" 
                  stroke="#ef4444" 
                  strokeWidth={2} 
                  fillOpacity={1} 
                  fill="url(#roseGradient)" 
                  name="Violations"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Recent Alerts Feed (1 Col) */}
        <div className="p-5 rounded-xl bg-navy-900 border border-navy-800 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-sm font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4 text-rose-400" />
                <span>Safety Alerts</span>
              </h2>
              <p className="text-xs text-slate-400">Active zone intrusions</p>
            </div>
            <button
              onClick={() => setActivePage('alerts')}
              className="text-xs text-cyan-400 hover:underline font-mono"
            >
              View All
            </button>
          </div>

          <div className="space-y-2.5 overflow-y-auto max-h-72 pr-1">
            {stats?.latest_alerts?.length > 0 ? (
              stats.latest_alerts.map((alert) => (
                <div
                  key={alert.id}
                  className="p-3 rounded-lg bg-navy-950/80 border border-navy-800 hover:border-rose-500/40 transition space-y-1.5"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-400 border border-rose-500/30 font-bold">
                      {alert.severity}
                    </span>
                    <span className="text-[11px] font-mono text-slate-500">
                      {new Date(alert.timestamp).toLocaleTimeString()}
                    </span>
                  </div>

                  <p className="text-xs font-semibold text-slate-200">
                    {alert.zone_name}
                  </p>

                  <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
                    <span>Track ID: {alert.track_id ? `#${alert.track_id}` : 'Unassigned'}</span>
                    {!alert.is_acknowledged ? (
                      <button
                        onClick={() => handleAcknowledge(alert.id)}
                        className="px-2 py-0.5 rounded bg-navy-800 hover:bg-emerald-600/30 text-emerald-400 border border-emerald-500/30 transition text-[10px]"
                      >
                        Acknowledge
                      </button>
                    ) : (
                      <span className="text-emerald-400 flex items-center space-x-1">
                        <CheckCircle className="w-3 h-3" />
                        <span>Resolved</span>
                      </span>
                    )}
                  </div>
                </div>
              ))
            ) : (
              <div className="py-12 text-center text-slate-500 font-mono text-xs">
                No active safety intrusions recorded. Site is secure.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Activity Log Table */}
      <div className="p-5 rounded-xl bg-navy-900 border border-navy-800">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-sm font-bold text-white font-mono uppercase tracking-wider">
              Recent Detection Events Log
            </h2>
            <p className="text-xs text-slate-400">Actual telemetry recorded by YOLOv11 & ByteTrack</p>
          </div>
          <button
            onClick={() => setActivePage('analytics')}
            className="text-xs text-cyan-400 hover:underline font-mono"
          >
            Full Analytics &rarr;
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-navy-950 text-slate-400 border-b border-navy-800">
              <tr>
                <th className="p-3">Event ID</th>
                <th className="p-3">Timestamp</th>
                <th className="p-3">Source</th>
                <th className="p-3">Humans Detected</th>
                <th className="p-3">Violations</th>
                <th className="p-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800/60">
              {stats?.recent_activity?.length > 0 ? (
                stats.recent_activity.map((ev) => (
                  <tr key={ev.id} className="hover:bg-navy-850/50 transition">
                    <td className="p-3 text-cyan-400">EVT-{ev.id}</td>
                    <td className="p-3 text-slate-300">{new Date(ev.timestamp).toLocaleString()}</td>
                    <td className="p-3 uppercase text-slate-400">{ev.source_type}</td>
                    <td className="p-3 font-bold text-white">{ev.person_count}</td>
                    <td className="p-3">
                      {ev.violation_count > 0 ? (
                        <span className="text-rose-400 font-bold bg-rose-500/10 px-2 py-0.5 rounded border border-rose-500/20">
                          {ev.violation_count} Alert(s)
                        </span>
                      ) : (
                        <span className="text-emerald-400">0 Safe</span>
                      )}
                    </td>
                    <td className="p-3 text-slate-400">
                      <span className="flex items-center space-x-1.5 text-emerald-400">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400"></span>
                        <span>Logged</span>
                      </span>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="6" className="p-6 text-center text-slate-500">
                    No detection events logged yet. Upload a video or start the live camera to begin monitoring.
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
