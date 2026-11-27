import React from 'react';

export default function StatCard({ title, value, icon: Icon, change, trend = 'neutral', color = 'cyan', subtext }) {
  const colorMap = {
    cyan: {
      border: 'border-cyan-500/20 hover:border-cyan-500/40',
      badge: 'bg-cyan-500/10 text-cyan-400 border-cyan-500/20',
      text: 'text-cyan-400',
      glow: 'shadow-cyan-500/5',
    },
    emerald: {
      border: 'border-emerald-500/20 hover:border-emerald-500/40',
      badge: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      text: 'text-emerald-400',
      glow: 'shadow-emerald-500/5',
    },
    rose: {
      border: 'border-rose-500/20 hover:border-rose-500/40',
      badge: 'bg-rose-500/10 text-rose-400 border-rose-500/20',
      text: 'text-rose-400',
      glow: 'shadow-rose-500/5',
    },
    amber: {
      border: 'border-amber-500/20 hover:border-amber-500/40',
      badge: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
      text: 'text-amber-400',
      glow: 'shadow-amber-500/5',
    },
  };

  const c = colorMap[color] || colorMap.cyan;

  return (
    <div className={`p-5 rounded-xl bg-navy-900 border ${c.border} shadow-lg ${c.glow} transition-all duration-200 flex flex-col justify-between`}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-400 font-mono">{title}</span>
        <div className={`w-9 h-9 rounded-lg border flex items-center justify-center ${c.badge}`}>
          <Icon className="w-5 h-5" />
        </div>
      </div>

      <div className="mt-3">
        <div className="text-3xl font-extrabold text-white font-mono tracking-tight">{value}</div>
        {(subtext || change) && (
          <div className="mt-2 flex items-center space-x-2 text-xs">
            {change && (
              <span className={`font-semibold ${c.text}`}>
                {change}
              </span>
            )}
            {subtext && <span className="text-slate-400">{subtext}</span>}
          </div>
        )}
      </div>
    </div>
  );
}
