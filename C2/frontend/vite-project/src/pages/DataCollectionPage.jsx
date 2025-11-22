import React, { useEffect, useState } from 'react';
// FIX: Added the .jsx extension to the import path
import DataCard from '../components/DataCard.jsx'; 
import { apiGet } from '../api.js';

// MOCK DATA for Data Collection Page (fallback)
const now = new Date();
const dataCollectionData = [
  {
    id: 'dc-1',
    alias: 'corp-biso.at',
    machineId: 'ae9a85cd-5b3e-4df6-b3d2-83ca81733f37',
    receivedTime: new Date(now.getTime() - 1 * 60 * 1000).toISOString(),
    zipSize: '2.5 GB',
    status: 'paid'
  },
  {
    id: 'dc-2',
    alias: 'gov-millwgs.com',
    machineId: 'cec23a7d-7c1a-4321-a5d3-bb68ac770f24',
    receivedTime: new Date(now.getTime() - 30 * 1000).toISOString(),
    zipSize: '15.2 GB',
    status: 'unpaid'
  },
  {
    id: 'dc-3',
    alias: 'edu-greensboro.edu',
    machineId: '12a0f8b2-4c22-4a7b-8f3a-9e6b5c1d4a0e',
    receivedTime: new Date(now.getTime() - 15 * 60 * 1000).toISOString(),
    zipSize: '880 MB',
    status: 'unpaid'
  },
  {
    id: 'dc-4',
    alias: 'fin-skystar.it',
    machineId: 'f44abc01-9d99-462f-8b83-a7d0c3f1e9a1',
    receivedTime: new Date(now.getTime() - 5 * 60 * 1000).toISOString(),
    zipSize: '1.1 GB',
    status: 'paid'
  },
];


function DataCollectionPage() {
  const [payloads, setPayloads] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const run = async () => {
      try {
        setLoading(true);
        setError(null);
        const res = await apiGet('/api/dashboard/payloads');
        setPayloads(res);
      } catch (e) {
        setError(e.message || 'Failed to load payloads');
      } finally {
        setLoading(false);
      }
    };
    run();
  }, []);

  // Show mock data if loading, no payloads, or database is empty
  const rows = (payloads && payloads.length > 0) ? payloads : dataCollectionData;

  return (
    <div>
      <h2 className="text-2xl text-cyan-400 mb-6">Staged Data Payloads</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {rows.map((data) => (
          <DataCard key={data.id} data={data} />
        ))}
      </div>
    </div>
  );
}

export default DataCollectionPage;
