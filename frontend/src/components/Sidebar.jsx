import React from 'react';
import { 
  LayoutDashboard, 
  Video, 
  UploadCloud, 
  BarChart3, 
  AlertTriangle, 
  ShieldAlert, 
  FileText,
  Activity,
  HardHat,
  Cpu,
  UserCheck,
  LifeBuoy
} from 'lucide-react';

export default function Sidebar({ activePage, setActivePage, alertCount = 0 }) {
  const navItems = [
    { id: 'dashboard', label: 'Dashboard Overview', icon: LayoutDashboard },
    { id: 'live', label: 'Live CCTV Stream', icon: Video, badge: 'LIVE' },
    { id: 'upload', label: 'CCTV Video Ingestion', icon: UploadCloud },
    { id: 'ppe', label: 'PPE Compliance Engine', icon: HardHat, badge: 'YOLO11' },
    { id: 'falls', label: 'Worker Fall Detection', icon: LifeBuoy, badge: 'POSE' },
    { id: 'zones', label: 'Danger & Hazard Zones', icon: ShieldAlert },
    { 
      id: 'alerts', 
      label: 'Unified Alert Center', 
      icon: AlertTriangle, 
      count: alertCount 
    },
    { id: 'analytics', label: 'Safety Analytics & Trends', icon: BarChart3 },
    { id: 'reports', label: 'Reports & Export', icon: FileText },
  ];

  return (
    <aside className="w-64 bg-navy-900 border-r border-navy-800 flex flex-col justify-between shrink-0 h-screen sticky top-0 z-30 select-none">
      <div className="overflow-y-auto">
        {/* Brand Header */}
        <div className="p-5 border-b border-navy-800">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-600 to-blue-500 flex items-center justify-center shadow-lg shadow-cyan-500/20">
              <HardHat className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="flex items-center space-x-1.5">
                <span className="font-extrabold tracking-tight text-white text-lg">SafeSite</span>
                <span className="px-1.5 py-0.5 text-[10px] font-mono font-bold bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 rounded">AI</span>
              </div>
              <p className="text-[11px] text-slate-400 font-mono tracking-wider">INDUSTRIAL SAFETY</p>
            </div>
          </div>

          {/* Engine Status Tag */}
          <div className="mt-4 px-2.5 py-1.5 rounded-lg bg-navy-950/70 border border-navy-800 flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
              <span className="text-[11px] font-mono text-slate-300">YOLOv11 + Pose</span>
            </div>
            <span className="text-[10px] font-mono text-cyan-400 bg-cyan-950/60 px-1.5 py-0.5 rounded border border-cyan-800">ONLINE</span>
          </div>
        </div>

        {/* Navigation items */}
        <nav className="p-3 space-y-1 mt-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActivePage(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30 shadow-sm shadow-cyan-500/10'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-navy-800/60 border border-transparent'
                }`}
              >
                <div className="flex items-center space-x-3">
                  <Icon className={`w-4 h-4 ${isActive ? 'text-cyan-400' : 'text-slate-400'}`} />
                  <span className="truncate">{item.label}</span>
                </div>
                {item.badge && (
                  <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/30 font-bold">
                    {item.badge}
                  </span>
                )}
                {item.count > 0 && (
                  <span className="text-[10px] font-mono font-bold px-1.5 py-0.5 rounded-full bg-rose-500 text-white animate-pulse">
                    {item.count}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Footer System Specs */}
      <div className="p-4 border-t border-navy-800 bg-navy-950/50 shrink-0">
        <div className="space-y-1.5 text-[11px] font-mono text-slate-400">
          <div className="flex items-center justify-between">
            <span className="flex items-center space-x-1.5">
              <Cpu className="w-3.5 h-3.5 text-slate-500" />
              <span>PPE & Pose</span>
            </span>
            <span className="text-slate-300">YOLOv11 Dual</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="flex items-center space-x-1.5">
              <Activity className="w-3.5 h-3.5 text-slate-500" />
              <span>Alert Engine</span>
            </span>
            <span className="text-emerald-400">Active</span>
          </div>
        </div>
      </div>
    </aside>
  );
}
