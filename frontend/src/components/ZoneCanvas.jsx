import React, { useState, useRef, useEffect } from 'react';
import { Plus, Trash2, Undo, Check, RotateCcw } from 'lucide-react';

export default function ZoneCanvas({ onSaveZone, defaultColor = '#EF4444' }) {
  const canvasRef = useRef(null);
  const [points, setPoints] = useState([]);
  const [zoneName, setZoneName] = useState('');
  const [zoneType, setZoneType] = useState('danger');
  const [color, setColor] = useState(defaultColor);
  const [isClosed, setIsClosed] = useState(false);

  // Redraw canvas whenever points or color changes
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;

    // Clear
    ctx.clearRect(0, 0, w, h);

    // Draw grid background for industrial engineering feel
    ctx.strokeStyle = '#1e2e4f33';
    ctx.lineWidth = 1;
    const step = 30;
    for (let x = 0; x < w; x += step) {
      ctx.beginPath();
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
      ctx.stroke();
    }
    for (let y = 0; y < h; y += step) {
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }

    if (points.length === 0) {
      ctx.font = '13px monospace';
      ctx.fillStyle = '#64748b';
      ctx.textAlign = 'center';
      ctx.fillText('Click to plot polygon points (minimum 3 vertices required)', w / 2, h / 2);
      return;
    }

    // Convert normalized points to pixels
    const pixelPts = points.map(([nx, ny]) => [nx * w, ny * h]);

    // Fill polygon if closed
    if (pixelPts.length >= 3) {
      ctx.beginPath();
      ctx.moveTo(pixelPts[0][0], pixelPts[0][1]);
      for (let i = 1; i < pixelPts.length; i++) {
        ctx.lineTo(pixelPts[i][0], pixelPts[i][1]);
      }
      if (isClosed) {
        ctx.closePath();
      }
      ctx.fillStyle = `${color}33`; // 20% opacity
      ctx.fill();
    }

    // Draw lines
    ctx.beginPath();
    ctx.moveTo(pixelPts[0][0], pixelPts[0][1]);
    for (let i = 1; i < pixelPts.length; i++) {
      ctx.lineTo(pixelPts[i][0], pixelPts[i][1]);
    }
    if (isClosed && pixelPts.length >= 3) {
      ctx.closePath();
    }
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.5;
    ctx.stroke();

    // Draw vertex handles
    pixelPts.forEach(([px, py], idx) => {
      ctx.beginPath();
      ctx.arc(px, py, 5, 0, Math.PI * 2);
      ctx.fillStyle = idx === 0 ? '#10b981' : color;
      ctx.fill();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Number badge
      ctx.font = '10px monospace';
      ctx.fillStyle = '#ffffff';
      ctx.fillText(`P${idx + 1}`, px + 8, py - 4);
    });
  }, [points, color, isClosed]);

  const handleCanvasClick = (e) => {
    if (isClosed) return;

    const canvas = canvasRef.current;
    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    const y = (e.clientY - rect.top) / rect.height;

    // Check if clicked close to first point to close polygon
    if (points.length >= 3) {
      const [firstX, firstY] = points[0];
      const dist = Math.hypot(x - firstX, y - firstY);
      if (dist < 0.05) {
        setIsClosed(true);
        return;
      }
    }

    setPoints((prev) => [...prev, [Math.round(x * 100) / 100, Math.round(y * 100) / 100]]);
  };

  const handleUndo = () => {
    if (points.length > 0) {
      setPoints((prev) => prev.slice(0, -1));
      setIsClosed(false);
    }
  };

  const handleReset = () => {
    setPoints([]);
    setIsClosed(false);
  };

  const handleSave = () => {
    if (!zoneName.trim()) {
      alert('Please enter a zone name.');
      return;
    }
    if (points.length < 3) {
      alert('A restricted zone polygon requires at least 3 points.');
      return;
    }

    onSaveZone({
      name: zoneName.trim(),
      zone_type: zoneType,
      coordinates: points,
      color: color,
      is_active: true
    });

    // Reset form
    setZoneName('');
    setPoints([]);
    setIsClosed(false);
  };

  return (
    <div className="bg-navy-900 border border-navy-800 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-bold text-white font-mono uppercase tracking-wider">Interactive Polygon Zone Creator</h3>
          <p className="text-xs text-slate-400">Click on the viewport below to define polygon safety boundaries</p>
        </div>
        <div className="flex items-center space-x-2">
          <button
            onClick={handleUndo}
            disabled={points.length === 0}
            className="px-2.5 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300 text-xs flex items-center space-x-1 border border-navy-700 disabled:opacity-40"
          >
            <Undo className="w-3.5 h-3.5" />
            <span>Undo</span>
          </button>
          <button
            onClick={handleReset}
            disabled={points.length === 0}
            className="px-2.5 py-1.5 rounded-lg bg-navy-800 hover:bg-navy-700 text-rose-400 text-xs flex items-center space-x-1 border border-navy-700 disabled:opacity-40"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Clear</span>
          </button>
        </div>
      </div>

      {/* Canvas Viewport */}
      <div className="relative border border-navy-800 rounded-lg overflow-hidden bg-navy-950 flex items-center justify-center">
        <canvas
          ref={canvasRef}
          width={640}
          height={360}
          onClick={handleCanvasClick}
          className="w-full h-auto cursor-crosshair block"
        />
        {points.length > 0 && (
          <div className="absolute bottom-2 left-2 px-2.5 py-1 rounded bg-navy-950/80 border border-navy-800 font-mono text-[11px] text-cyan-400 backdrop-blur-sm">
            Vertices: {points.length} {isClosed ? '(Closed)' : '(Click near start to close)'}
          </div>
        )}
      </div>

      {/* Controls Form */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
        <div className="md:col-span-2">
          <label className="block text-xs font-mono text-slate-400 mb-1">Zone Name</label>
          <input
            type="text"
            value={zoneName}
            onChange={(e) => setZoneName(e.target.value)}
            placeholder="e.g. Scaffolding Hazard Zone"
            className="w-full px-3 py-2 bg-navy-950 border border-navy-800 rounded-lg text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
          />
        </div>

        <div>
          <label className="block text-xs font-mono text-slate-400 mb-1">Zone Type</label>
          <select
            value={zoneType}
            onChange={(e) => setZoneType(e.target.value)}
            className="w-full px-3 py-2 bg-navy-950 border border-navy-800 rounded-lg text-xs text-white focus:outline-none focus:border-cyan-500"
          >
            <option value="danger">Critical Danger</option>
            <option value="warning">Restricted Warning</option>
            <option value="hazard">Hazardous Machinery</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-mono text-slate-400 mb-1">Zone Color</label>
          <div className="flex items-center space-x-2">
            <input
              type="color"
              value={color}
              onChange={(e) => setColor(e.target.value)}
              className="w-8 h-8 rounded border border-navy-800 bg-transparent cursor-pointer p-0.5"
            />
            <span className="text-xs font-mono text-slate-300">{color}</span>
          </div>
        </div>
      </div>

      <div className="flex justify-end pt-2">
        <button
          onClick={handleSave}
          disabled={points.length < 3 || !zoneName.trim()}
          className="px-4 py-2 bg-cyan-600 hover:bg-cyan-500 text-white rounded-lg text-xs font-bold font-mono flex items-center space-x-1.5 transition disabled:opacity-40 shadow-lg shadow-cyan-600/20"
        >
          <Plus className="w-4 h-4" />
          <span>Save Restricted Zone</span>
        </button>
      </div>
    </div>
  );
}
