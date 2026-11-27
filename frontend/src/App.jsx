import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import DashboardPage from './pages/DashboardPage';
import LiveMonitoringPage from './pages/LiveMonitoringPage';
import VideoUploadPage from './pages/VideoUploadPage';
import AnalyticsPage from './pages/AnalyticsPage';
import SafetyAlertsPage from './pages/SafetyAlertsPage';
import RestrictedZonesPage from './pages/RestrictedZonesPage';
import ReportsPage from './pages/ReportsPage';
import { getAlerts } from './services/api';

export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [unackAlertCount, setUnackAlertCount] = useState(0);

  const checkAlerts = async () => {
    try {
      const data = await getAlerts({ is_acknowledged: false });
      setUnackAlertCount(data.length);
    } catch (err) {
      // Backend may be starting
    }
  };

  useEffect(() => {
    checkAlerts();
    const interval = setInterval(checkAlerts, 10000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }, [activePage]);

  const pageTitles = {
    dashboard: { title: 'Monitoring Dashboard', subtitle: 'Real-time construction site overview & KPI metrics' },
    live: { title: 'Live Video Monitoring', subtitle: 'Real-time human detection & ByteTrack tracking' },
    upload: { title: 'CCTV Video & Image Ingestion', subtitle: 'Run YOLOv11 analysis on recorded footage' },
    analytics: { title: 'Detection Analytics', subtitle: 'Activity charts, peak hours & worker presence registry' },
    alerts: { title: 'Restricted-Zone Safety Alerts', subtitle: 'Intrusion audit log with snapshot evidence' },
    zones: { title: 'Restricted Safety Zones', subtitle: 'Interactive polygon geo-fence boundary editor' },
    reports: { title: 'Safety Compliance Reports', subtitle: 'Site inspection summaries and CSV audit exports' },
  };

  const currentInfo = pageTitles[activePage] || pageTitles.dashboard;

  return (
    <div className="flex min-h-screen bg-navy-950 text-slate-100">
      {/* Sidebar navigation */}
      <Sidebar
        activePage={activePage}
        setActivePage={setActivePage}
        alertCount={unackAlertCount}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Header
          title={currentInfo.title}
          subtitle={currentInfo.subtitle}
          onRefresh={checkAlerts}
        />

        <main className="flex-1 p-6 max-w-7xl w-full mx-auto">
          {activePage === 'dashboard' && <DashboardPage setActivePage={setActivePage} />}
          {activePage === 'live' && <LiveMonitoringPage />}
          {activePage === 'upload' && <VideoUploadPage />}
          {activePage === 'analytics' && <AnalyticsPage />}
          {activePage === 'alerts' && <SafetyAlertsPage />}
          {activePage === 'zones' && <RestrictedZonesPage />}
          {activePage === 'reports' && <ReportsPage />}
        </main>
      </div>
    </div>
  );
}
