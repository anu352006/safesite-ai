import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import DashboardPage from './pages/DashboardPage';
import LiveMonitoringPage from './pages/LiveMonitoringPage';
import VideoUploadPage from './pages/VideoUploadPage';
import PPEMonitoringPage from './pages/PPEMonitoringPage';
import FallDetectionPage from './pages/FallDetectionPage';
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
      const data = await getAlerts({ resolution_status: 'OPEN' });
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
    dashboard: { title: 'Monitoring Dashboard', subtitle: 'Real-time construction site overview & multi-task safety metrics' },
    live: { title: 'Live CCTV Stream', subtitle: 'Real-time human detection, ByteTrack tracking & zone intrusion monitoring' },
    upload: { title: 'CCTV Video Ingestion', subtitle: 'Process recorded surveillance footage with full safety annotation' },
    ppe: { title: 'PPE Compliance Engine', subtitle: 'Automated safety helmet and reflective vest spatial association' },
    falls: { title: 'Worker Fall Detection', subtitle: 'Skeletal pose estimation, torso inclination & ground immobility tracking' },
    zones: { title: 'Danger & Hazard Zones', subtitle: 'Configurable polygon geofencing with entry/inside/exit lifecycle tracking' },
    alerts: { title: 'Unified Alert Center', subtitle: 'Multi-category safety incident feed with supervisor verification workflows' },
    analytics: { title: 'Safety Analytics & Trends', subtitle: 'Activity charts, peak hours & worker safety profile risk registry' },
    reports: { title: 'Compliance Reports & Audits', subtitle: 'Comprehensive site inspection summaries and CSV audit exports' },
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
          {activePage === 'ppe' && <PPEMonitoringPage />}
          {activePage === 'falls' && <FallDetectionPage />}
          {activePage === 'zones' && <RestrictedZonesPage />}
          {activePage === 'alerts' && <SafetyAlertsPage />}
          {activePage === 'analytics' && <AnalyticsPage />}
          {activePage === 'reports' && <ReportsPage />}
        </main>
      </div>
    </div>
  );
}
