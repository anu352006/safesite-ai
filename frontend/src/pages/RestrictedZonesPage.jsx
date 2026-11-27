import React, { useState, useEffect } from 'react';
import { 
  ShieldAlert, 
  Plus, 
  Trash2, 
  CheckCircle2, 
  XCircle, 
  RefreshCw, 
  Database,
  Layers
} from 'lucide-react';
import ZoneCanvas from '../components/ZoneCanvas';
import { 
  getZones, 
  createZone, 
  deleteZone, 
  updateZone, 
  seedDefaultZones 
} from '../services/api';

export default function RestrictedZonesPage() {
  const [zones, setZones] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchZones = async () => {
    setLoading(true);
    try {
      const data = await getZones();
      setZones(data);
    } catch (err) {
      console.error('Failed to load zones:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchZones();
  }, []);

  const handleCreateZone = async (zoneData) => {
    try {
      await createZone(zoneData);
      fetchZones();
    } catch (err) {
      console.error('Error creating zone:', err);
      alert('Failed to create zone.');
    }
  };

  const handleToggleActive = async (zone) => {
    try {
      await updateZone(zone.id, {
        name: zone.name,
        zone_type: zone.zone_type,
        coordinates: zone.coordinates,
        color: zone.color,
        is_active: !zone.is_active
      });
      fetchZones();
    } catch (err) {
      console.error('Error updating zone:', err);
    }
  };

  const handleDelete = async (id) => {
    if (!confirm('Are you sure you want to delete this restricted zone?')) return;
    try {
      await deleteZone(id);
      fetchZones();
    } catch (err) {
      console.error('Error deleting zone:', err);
    }
  };

  const handleSeed = async () => {
    try {
      await seedDefaultZones();
      fetchZones();
    } catch (err) {
      console.error('Failed to seed zones:', err);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
            <ShieldAlert className="w-5 h-5 text-cyan-400" />
            <span>Configurable Restricted Safety Zones</span>
          </h2>
          <p className="text-xs text-slate-400">
            Define polygon geo-fences. When a tracked person's foot-point enters a polygon, an alert is triggered.
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={handleSeed}
            className="px-3.5 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300 border border-navy-700 text-xs font-mono flex items-center space-x-1.5 transition"
          >
            <Database className="w-3.5 h-3.5" />
            <span>Seed Standard Zones</span>
          </button>
          <button
            onClick={fetchZones}
            className="p-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300"
            title="Refresh"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-cyan-400' : ''}`} />
          </button>
        </div>
      </div>

      {/* Interactive Creator */}
      <ZoneCanvas onSaveZone={handleCreateZone} />

      {/* Active Zones List */}
      <div className="p-6 rounded-xl bg-navy-900 border border-navy-800 space-y-4">
        <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider flex items-center space-x-2">
          <Layers className="w-4 h-4 text-cyan-400" />
          <span>Configured Zone Boundaries ({zones.length})</span>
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
                    <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-navy-900 text-slate-400 uppercase border border-navy-800">
                      {zone.zone_type}
                    </span>
                  </div>

                  <div className="mt-3 text-[11px] font-mono text-slate-400 space-y-1">
                    <p>Vertices: {zone.coordinates?.length || 0} polygon points</p>
                    <p>Color: {zone.color}</p>
                    <p className="truncate">
                      Coords: {JSON.stringify(zone.coordinates?.slice(0, 3))}...
                    </p>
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
              No restricted zones defined. Use the polygon creator above to draw a boundary.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
