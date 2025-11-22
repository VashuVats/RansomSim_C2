import React, { useState } from 'react';
import { Download, Eye } from 'lucide-react';
import { apiPost, apiDownloadAuth } from '../api.js';

// Mock data (fallback)
const victimsData = [
  { id: 1, machineId: 'ae9a85cd-5b3e-4df6-b3d2-83ca81733f37', encryptionKey: 'dG6YjHRm1XNFsNVl+i1Nl22TtxEapDpRj7CQfU+8=', receivedDate: '2024-06-23 19:35:45', status: 'Paid' },
  { id: 2, machineId: 'cec23a7d-7c1a-4321-a5d3-bb68ac770f24', encryptionKey: 'GCtzrFQb5A5/MErGzUWuVTfmIR26miBKKx6wkDdrs=', receivedDate: '2024-06-23 19:26:51', status: 'Paid' },
  { id: 3, machineId: 'f44abc01-9d99-462f-8b83-a7d0c3f1e9a1', encryptionKey: 'kPqRzW9/2yS+v8sB3M8uT7GfA6VnL4cE1xI0oD1jF9s=', receivedDate: '2024-06-24 08:12:03', status: 'Unpaid' },
  { id: 4, machineId: '12a0f8b2-4c22-4a7b-8f3a-9e6b5c1d4a0e', encryptionKey: 'aB3cE5gH8iJ1kL3mO6pS9uV/xZ+2bE4gH6jI8kO0nQ=', receivedDate: '2024-06-24 11:45:22', status: 'Unpaid' },
];

function VictimsTable({ victims, loading, error, onRefresh, onExportCsv }) {
  const [busyId, setBusyId] = useState(null);

  // Show mock data if loading, no victims, or database is empty
  const rows = (victims && victims.length > 0) ? victims : victimsData;

  const confirmAndStop = async (machineId) => {
    if (!window.confirm('Send stop signal to this machine?')) return;
    try {
      setBusyId(machineId);
      await apiPost('/api/dashboard/set-stop-signal', { machine_id: machineId });
      if (typeof onRefresh === 'function') onRefresh();
    } catch (e) {
      alert(e.message || 'Failed to send stop signal');
    } finally {
      setBusyId(null);
    }
  };

  const markAsPaid = async (keyId) => {
    try {
      setBusyId(keyId);
      await apiPost('/api/dashboard/mark-paid', { key_id: keyId });
      if (typeof onRefresh === 'function') onRefresh();
    } catch (e) {
      alert(e.message || 'Failed to mark as paid');
    } finally {
      setBusyId(null);
    }
  };

  const downloadPayload = async (zipFilename) => {
    if (!zipFilename) {
      alert('No payload has been staged for this machine yet.');
      return;
    }
    try {
      await apiDownloadAuth(`/api/dashboard/download/${encodeURIComponent(zipFilename)}`, zipFilename);
    } catch (e) {
      alert(e.message || 'Failed to download payload');
    }
  };

  return (
    <div className="bg-gray-800/50 backdrop-blur-sm border border-cyan-500/30 rounded-lg shadow-lg shadow-cyan-500/10 overflow-hidden">
      <div className="flex flex-col md:flex-row justify-between items-center p-4 border-b border-cyan-500/20 gap-3">
        <h2 className="text-lg md:text-xl text-cyan-400">Victim Machines</h2>
        <button onClick={onExportCsv} className="w-full md:w-auto bg-cyan-600/80 hover:bg-cyan-500 text-white font-bold py-2 px-3 rounded-md text-xs
                         shadow-md shadow-cyan-500/20 hover:shadow-cyan-500/40 transition-all flex items-center justify-center">
          <Download className="h-4 w-4 inline-block mr-1.5" />
          Export to CSV
        </button>
      </div>

      <div>
        {/* This div handles the horizontal scrolling on small screens */}
        <div className="overflow-x-auto">
          {/* We give the table a minimum width to prevent ugly squishing */}
          <table className="w-full min-w-[900px] table-fixed divide-y divide-gray-700">
            <thead className="bg-gray-800/60">
              <tr>
                <th className="w-[5%] px-4 py-3 text-left text-xs font-medium text-cyan-300 uppercase tracking-wider">S.N</th>
                <th className="w-[25%] px-4 py-3 text-left text-xs font-medium text-cyan-300 uppercase tracking-wider">Machine ID</th>
                <th className="w-[25%] px-4 py-3 text-left text-xs font-medium text-cyan-300 uppercase tracking-wider">Encryption Key</th>
                <th className="w-[15%] px-4 py-3 text-left text-xs font-medium text-cyan-300 uppercase tracking-wider">Received Date</th>
                <th className="w-[10%] px-4 py-3 text-left text-xs font-medium text-cyan-300 uppercase tracking-wider">Status</th>
                <th className="w-[10%] px-4 py-3 text-left text-xs font-medium text-cyan-300 uppercase tracking-wider">Actions</th>
                <th className="w-[10%] px-4 py-3 text-left text-xs font-medium text-cyan-300 uppercase tracking-wider">View Data</th>
                <th className="w-[10%] px-4 py-3 text-left text-xs font-medium text-cyan-300 uppercase tracking-wider">Mark Paid</th>
              </tr>
            </thead>
            <tbody className="bg-gray-900/50 divide-y divide-gray-800">
              {rows.map((victim, index) => (
                <tr key={victim.key_id || victim.id} className="hover:bg-gray-800/70 transition-colors">
                  <td className="px-4 py-3 text-sm text-gray-400">{index + 1}</td>
                  <td className="px-4 py-3 text-sm truncate">{victim.machine_id || victim.machineId}</td>
                  <td className="px-4 py-3 text-xs font-mono whitespace-pre-wrap break-all">
                    {victim.encryption_key || victim.encryptionKey}
                  </td>
                  <td className="px-4 py-3 text-sm">{victim.received_date || victim.receivedDate}</td>
                  <td className="px-4 py-3 text-sm">
                    <span className={`font-bold py-1 px-3 rounded-full text-xs
                                    ${(victim.status || '').toLowerCase() === 'paid' ? 'bg-green-500/20 text-green-300' : 'bg-red-500/20 text-red-300'}`}>
                      {victim.status || 'Unpaid'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-sm">
                    <button onClick={() => confirmAndStop(victim.machine_id || victim.machineId)} disabled={busyId === (victim.machine_id || victim.machineId)}
                            className="bg-red-600/80 hover:bg-red-500 disabled:bg-gray-700 text-white font-bold py-1 px-3 rounded-md text-xs
                                     shadow-md shadow-red-500/20 hover:shadow-red-500/40 transition-all">
                      Self-Destruct
                    </button>
                  </td>
                  <td className="px-4 py-3 text-sm">
                    <button
                      onClick={() => downloadPayload(victim.zip_filename)}
                      className="bg-cyan-600/80 hover:bg-cyan-500 text-white font-bold py-1 px-3 rounded-md text-xs flex items-center shadow-md shadow-cyan-500/20 hover:shadow-cyan-500/40 transition-all"
                    >
                      <Eye className="h-4 w-4 inline-block mr-1" />
                      View Files
                    </button>
                  </td>
                  <td className="px-4 py-3 text-sm">
                    <button onClick={() => markAsPaid(victim.key_id || victim.id)} disabled={busyId === (victim.key_id || victim.id)}
                            className="bg-green-600/80 hover:bg-green-500 disabled:bg-gray-700 text-white font-bold py-1 px-3 rounded-md text-xs
                                     shadow-md shadow-green-500/20 hover:shadow-green-500/40 transition-all">
                      Mark as Paid
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default VictimsTable;

