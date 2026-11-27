import React, { useState, useEffect } from 'react';
import { 
  ShieldAlert, 
  Trash2, 
  CheckCircle2, 
  XCircle, 
  RefreshCw, 
  Layers,
  History,
  Clock,
  AlertTriangle,
  Radio
} from 'lucide-react';
import ZoneCanvas from '../components/ZoneCanvas';
import { 
  getZones, 
  createZone, 
  deleteZone, 
  updateZone,
  getZoneEvents
} from '../services/api';

export default function RestrictedZonesPage() {
  const [zones, setZones] = useState([]);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('zones'); // 'zones' or 'events'

  const fetchZonesAndEvents = async () => {
    setLoading(true);
    try {
      const [zData, eData] = await Promise.all([
        getZones(),
        getZoneEvents({ limit: 40 })
      ]);
      setZones(zData);
      setEvents(eData);
    } catch (err) {
      console.error('Failed to load zones & events:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchZonesAndEvents();
  }, []);

  const handleCreateZone = async (zoneData) => {
    try {
      await createZone(zoneData);
      fetchZonesAndEvents();
    } catch (err) {
      console.error('Error creating zone:', err);
      alert('Failed to create zone: ' + (err.response?.data?.detail || err.message));
    }
  };

  const handleToggleActive = async (zone) => {
    try {
      await updateZone(zone.id, {
        name: zone.name,
        zone_type: zone.zone_type,
        severity: zone.severity || 'HIGH',
        coordinates: zone.coordinates,
        color: zone.color,
        cooldown_seconds: zone.cooldown_seconds || 12,
        is_active: !zone.is_active
      });
      fetchZonesAndEvents();
    } catch (err) {
      console.error('Error updating zone:', err);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Are you sure you want to delete this danger zone?')) return;
    try {
      await deleteZone(id);
      fetchZonesAndEvents();
    } catch (err) {
      console.error('Error deleting zone:', err);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Controls & Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-navy-900/60 p-4 rounded-xl border border-navy-800">
        <div>
          <h2 className="text-lg font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
            <ShieldAlert className="w-5 h-5 text-cyan-400" />
            <span>Configurable Danger & Hazard Zones</span>
          </h2>
          <p className="text-xs text-slate-400">
            Polygon geofencing with worker footpoint tracking, lifecycle transitions (ENTRY &rarr; INSIDE &rarr; EXIT), and cooldown debouncing.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <div className="flex bg-navy-950 p-1 rounded-lg border border-navy-800 text-xs font-mono">
            <button
              onClick={() => setActiveTab('zones')}
              className={`px-3 py-1 rounded-md transition ${
                activeTab === 'zones'
                  ? 'bg-cyan-500/20 text-cyan-400 font-bold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Zone Editor
            </button>
            <button
              onClick={() => setActiveTab('events')}
              className={`px-3 py-1 rounded-md transition flex items-center gap-1 ${
                activeTab === 'events'
                  ? 'bg-cyan-500/20 text-cyan-400 font-bold'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              <History className="w-3.5 h-3.5" />
              <span>Intrusion Events ({events.length})</span>
            </button>
          </div>

          <button
            onClick={fetchZonesAndEvents}
            className="p-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300"
            title="Refresh"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
          </button>
        </div>
      </div>

      {activeTab === 'zones' ? (
        <>
          {/* Interactive Creator */}
          <ZoneCanvas onSaveZone={handleCreateZone} />

          {/* Active Zones Grid */}
          <div className="p-6 rounded-xl bg-navy-900 border border-navy-800 space-y-4">
            <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
              <Layers className="w-4 h-4 text-cyan-400" />
              <span>Configured Danger Zones ({zones.length})</span>
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {zones.length > 0 ? (
                zones.map((zone) => (
                  <div
                    key={zone.id}
                    className="p-4 rounded-xl bg-navy-950 border border-navy-800 space-y-3 flex flex-col justify-between"
                  >
                    <div>
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <span
                            className="w-3.5 h-3.5 rounded-full border border-white/20"
                            style={{ backgroundColor: zone.color }}
                          ></span>
                          <h4 className="text-xs font-bold text-white font-mono">
                            {zone.name}
                          </h4>
                        </div>
                        <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded font-bold ${
                          zone.severity === 'CRITICAL' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                          zone.severity === 'HIGH' ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30' :
                          'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                        }`}>
                          {zone.severity || 'HIGH'}
                        </span>
                      </div>

                      <div className="mt-3 text-[11px] font-mono text-slate-400 space-y-1">
                        <p>Type: <strong className="text-slate-200 capitalize">{zone.zone_type} Zone</strong></p>
                        <p>Vertices: {zone.coordinates?.length || 0} polygon vertices</p>
                        <p>Cooldown: {zone.cooldown_seconds || 12}s duplicate suppression</p>
                      </div>
                    </div>

                    <div className="flex items-center justify-between pt-3 border-t border-navy-800/80">
                      <button
                        onClick={() => handleToggleActive(zone)}
                        className="flex items-center space-x-1.5 text-xs font-mono"
                      >
                        {zone.is_active ? (
                          <>
                            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                            <span className="text-emerald-400 font-bold">Active</span>
                          </>
                        ) : (
                          <>
                            <XCircle className="w-4 h-4 text-slate-500" />
                            <span className="text-slate-500">Disabled</span>
                          </>
                        )}
                      </button>

                      <button
                        onClick={() => handleDelete(zone.id)}
                        className="p-1.5 rounded-lg bg-navy-900 hover:bg-navy-800 text-rose-400 hover:text-rose-300 transition"
                        title="Delete Zone"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))
              ) : (
                <div className="col-span-full py-8 text-center text-slate-500 font-mono text-xs">
                  No danger zones defined. Use the polygon creator above to define a boundary.
                </div>
              )}
            </div>
          </div>
        </>
      ) : (
        /* Lifecycle Intrusion Events Tab */
        <div className="bg-navy-900 border border-navy-800 rounded-xl overflow-hidden shadow-lg">
          <div className="p-4 border-b border-navy-800 flex items-center justify-between">
            <h3 className="font-bold text-white text-sm flex items-center gap-2">
              <History className="w-4 h-4 text-cyan-400" />
              <span>Zone Intrusion Lifecycle Telemetry (ENTRY &bull; INSIDE &bull; EXIT)</span>
            </h3>
            <span className="text-xs font-mono text-slate-400">
              {events.length} Historical Transitions
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-navy-950 text-slate-400 uppercase font-mono text-[11px] border-b border-navy-800">
                <tr>
                  <th className="py-3 px-4">Event ID</th>
                  <th className="py-3 px-4">Worker ID</th>
                  <th className="py-3 px-4">Zone Name</th>
                  <th className="py-3 px-4">Zone Type</th>
                  <th className="py-3 px-4">Lifecycle State</th>
                  <th className="py-3 px-4">Dwell Duration</th>
                  <th className="py-3 px-4">Severity</th>
                  <th className="py-3 px-4">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-800 text-slate-300">
                {events.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="text-center py-8 text-slate-500 font-mono">
                      No zone intrusion events recorded yet.
                    </td>
                  </tr>
                ) : (
                  events.map((ev) => (
                    <tr key={ev.id} className="hover:bg-navy-800/40 transition-colors font-mono">
                      <td className="py-3 px-4 text-cyan-400">#ZE-{ev.id}</td>
                      <td className="py-3 px-4 font-bold text-white">
                        {ev.track_id ? `ID #${ev.track_id}` : 'UNASSIGNED'}
                      </td>
                      <td className="py-3 px-4 text-slate-200">{ev.zone_name}</td>
                      <td className="py-3 px-4 uppercase text-slate-400">{ev.zone_type}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          ev.event_type === 'ENTRY' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30 animate-pulse' :
                          ev.event_type === 'INSIDE' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                          'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                        }`}>
                          {ev.event_type}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        {ev.duration_seconds > 0 ? `${ev.duration_seconds.toFixed(1)}s` : 'Entry Point'}
                      </td>
                      <td className="py-3 px-4">
                        <span className="text-[10px] text-slate-400">{ev.severity}</span>
                      </td>
                      <td className="py-3 px-4 text-slate-400">
                        {new Date(ev.timestamp).toLocaleString()}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
