import React, { useState, useEffect } from 'react';
import { 
  BarChart, 
  Bar, 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  Tooltip, 
  ResponsiveContainer, 
  CartesianGrid, 
  Cell 
} from 'recharts';
import { 
  TrendingUp, 
  Users, 
  ShieldAlert, 
  Clock, 
  HardHat, 
  RefreshCw 
} from 'lucide-react';
import { getAnalyticsData } from '../services/api';

export default function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchAnalytics = async () => {
    setLoading(true);
    try {
      const res = await getAnalyticsData();
      setData(res);
    } catch (err) {
      console.error('Failed to load analytics:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const zoneData = data?.zone_violation_distribution
    ? Object.entries(data.zone_violation_distribution).map(([zone, count]) => ({
        zone,
        count
      }))
    : [];

  const hourlyData = data?.hourly_distribution
    ? Object.entries(data.hourly_distribution).map(([hour, count]) => ({
        hour,
        count
      }))
    : [];

  const timelineData = data?.activity_timeline?.length > 0
    ? data.activity_timeline.slice(-30)
    : [];

  return (
    <div className="space-y-6">
      {/* Header bar */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-white font-mono uppercase tracking-wider">
            Site Telemetry & Workforce Analytics
          </h2>
          <p className="text-xs text-slate-400">
            Temporal patterns, restricted zone incident breakdowns, and worker presence logs
          </p>
        </div>
        <button
          onClick={fetchAnalytics}
          className="p-2 rounded-lg bg-navy-900 hover:bg-navy-800 text-slate-300 border border-navy-800"
          title="Refresh analytics"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
        </button>
      </div>

      {/* Main Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Detection Activity Timeline */}
        <div className="p-5 rounded-xl bg-navy-900 border border-navy-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
              <TrendingUp className="w-4 h-4 text-cyan-400" />
              <span>Human Detection Timeline</span>
            </h3>
            <span className="text-[11px] font-mono text-slate-400">Time-series (Frames/Events)</span>
          </div>

          <div className="h-64 w-full">
            {timelineData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={timelineData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <defs>
                    <linearGradient id="areaCyan" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f33" vertical={false} />
                  <XAxis dataKey="timestamp" stroke="#64748b" fontSize={11} tickLine={false} />
                  <YAxis stroke="#64748b" fontSize={11} tickLine={false} allowDecimals={false} />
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
                    fill="url(#areaCyan)"
                    name="Humans Active"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs font-mono text-slate-500">
                No activity records available yet.
              </div>
            )}
          </div>
        </div>

        {/* Violations by Zone Bar Chart */}
        <div className="p-5 rounded-xl bg-navy-900 border border-navy-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
              <ShieldAlert className="w-4 h-4 text-rose-400" />
              <span>Incidents by Restricted Zone</span>
            </h3>
            <span className="text-[11px] font-mono text-slate-400">Safety Violations</span>
          </div>

          <div className="h-64 w-full">
            {zoneData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={zoneData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e2e4f33" vertical={false} />
                  <XAxis dataKey="zone" stroke="#64748b" fontSize={11} tickLine={false} />
                  <YAxis stroke="#64748b" fontSize={11} tickLine={false} allowDecimals={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#0b1120',
                      borderColor: '#1e2e4f',
                      borderRadius: '8px',
                      fontSize: '12px',
                      fontFamily: 'monospace'
                    }}
                  />
                  <Bar dataKey="count" fill="#ef4444" radius={[4, 4, 0, 0]} name="Violations">
                    {zoneData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={index % 2 === 0 ? '#ef4444' : '#f59e0b'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs font-mono text-slate-500">
                No restricted zone violations recorded.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Tracked Personnel Presence Table */}
      <div className="p-6 rounded-xl bg-navy-900 border border-navy-800 space-y-4">
        <div>
          <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
            <HardHat className="w-4 h-4 text-cyan-400" />
            <span>Worker Presence & Tracking Registry (ByteTrack)</span>
          </h3>
          <p className="text-xs text-slate-400">
            Temporal tracking profile, duration on site, and safety compliance records per unique person
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-navy-950 text-slate-400 border-b border-navy-800">
              <tr>
                <th className="p-3">Track ID</th>
                <th className="p-3">Source Footage</th>
                <th className="p-3">Max Confidence</th>
                <th className="p-3">Duration On Site</th>
                <th className="p-3">Zone Violations</th>
                <th className="p-3">Compliance Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-navy-800/60">
              {data?.tracked_workers_summary?.length > 0 ? (
                data.tracked_workers_summary.map((worker) => (
                  <tr key={`${worker.source_id}_${worker.track_id}`} className="hover:bg-navy-850/50 transition">
                    <td className="p-3 text-cyan-400 font-bold">
                      Person #{worker.track_id}
                    </td>
                    <td className="p-3 text-slate-300 truncate max-w-[150px]">
                      {worker.source_id}
                    </td>
                    <td className="p-3 text-slate-300">
                      {worker.max_confidence}%
                    </td>
                    <td className="p-3 text-slate-300">
                      {worker.duration_seconds} seconds
                    </td>
                    <td className="p-3 font-bold">
                      {worker.violation_count > 0 ? (
                        <span className="text-rose-400 bg-rose-500/10 px-2 py-0.5 rounded border border-rose-500/20">
                          {worker.violation_count} Incident(s)
                        </span>
                      ) : (
                        <span className="text-emerald-400">0 Safe</span>
                      )}
                    </td>
                    <td className="p-3">
                      {worker.violation_count > 0 ? (
                        <span className="text-rose-400 font-bold">NON-COMPLIANT</span>
                      ) : (
                        <span className="text-emerald-400 font-bold">AUTHORIZED</span>
                      )}
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="6" className="p-6 text-center text-slate-500">
                    No individual tracked worker records available yet.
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
