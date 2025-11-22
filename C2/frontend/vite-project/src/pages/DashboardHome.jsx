import React, { useEffect, useState } from 'react';
import StatsGrid from '../components/StatsGrid.jsx';
import ChartsSection from '../components/ChartsSection.jsx';
import VictimsTable from '../components/VictimsTable.jsx';
import { apiGet, apiPost, apiDownloadAuth } from '../api.js';

function DashboardHome() {
  const [stats, setStats] = useState(null);
  const [victims, setVictims] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchData = async () => {
    try {
      setLoading(true);
      setError(null);
      const [statsRes, victimsRes] = await Promise.all([
        apiGet('/api/dashboard/stats'),
        apiGet('/api/dashboard/victims'),
      ]);
      setStats(statsRes);
      setVictims(victimsRes);
    } catch (e) {
      setError(e.message || 'Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleExportCsv = async () => {
    try {
      await apiDownloadAuth('/api/dashboard/export-csv', 'machine_keys_export.csv');
    } catch (e) {
      alert(e.message || 'Failed to export CSV');
    }
  };

  return (
    <>
      <StatsGrid stats={stats} loading={loading} error={error} />
      <ChartsSection />
      <VictimsTable victims={victims} loading={loading} error={error} onRefresh={fetchData} onExportCsv={handleExportCsv} />
    </>
  );
}

export default DashboardHome;
