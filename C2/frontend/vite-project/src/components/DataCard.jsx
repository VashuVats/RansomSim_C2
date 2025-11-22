import React, { useState, useEffect } from 'react';
import { Download, HardDrive, Clock } from 'lucide-react';
import { apiDownloadAuth } from '../api.js';

function DataCard({ data }) {
  // Countdown duration (5 minutes)
  const POC_COUNTDOWN_MS = 5 * 60 * 1000;

  const [timeLeft, setTimeLeft] = useState(null);
  const [isComplete, setIsComplete] = useState(false);
  const [targetTime, setTargetTime] = useState(null);
  
  // Check if victim has paid
  const isPaid = data.status && data.status.toLowerCase() === 'paid';

  useEffect(() => {
    let interval = null;

    // Calculate the target time: receivedTime + 10 minutes
    const received = new Date(data.receivedTime);
    const target = new Date(received.getTime() + POC_COUNTDOWN_MS);
    setTargetTime(target); // Store target time for display

    const updateTimer = () => {
      const now = new Date();
      const difference = target - now;

      if (difference <= 0) {
        setIsComplete(true);
        setTimeLeft(null);
        if (interval) {
          clearInterval(interval);
        }
      } else {
        // Format the time left
        const d = Math.floor(difference / (1000 * 60 * 60 * 24));
        const h = Math.floor((difference / (1000 * 60 * 60)) % 24);
        const m = Math.floor((difference / 1000 / 60) % 60);
        const s = Math.floor((difference / 1000) % 60);

        // Format as 00:00:00
        const f_h = String(h + d * 24).padStart(2, '0'); // Add days to hours
        const f_m = String(m).padStart(2, '0');
        const f_s = String(s).padStart(2, '0');
        setTimeLeft(`${f_h}:${f_m}:${f_s}`);
      }
    };

    updateTimer();
    interval = setInterval(updateTimer, 1000);

    return () => {
      if(interval) {
        clearInterval(interval);
      }
    };
  }, [data.receivedTime, isPaid]); // Re-run effect if data changes or payment status changes

  return (
    <div className="bg-gray-800/50 backdrop-blur-sm border border-gray-700 rounded-lg shadow-lg overflow-hidden flex flex-col h-full">
      {/* --- Card Header --- */}
      <div className={`p-3 font-bold text-center text-lg
        ${isPaid
          ? 'bg-green-600/80 text-green-100' // Green when paid
          : isComplete
          ? 'bg-red-600/80 text-red-100' // Red when published
          : 'bg-red-600/80 text-red-100' // Red while counting down
        }`}
      >
        <div className="flex items-center justify-between">
          <span className="truncate">{data.alias}</span>
          {isPaid ? (
            <span className="text-sm font-medium">PAID ✓</span>
          ) : isComplete ? (
            <span className="text-sm font-medium">PUBLISHED</span>
          ) : (
            // Show the 10-min countdown
            <span className="text-sm font-medium">{timeLeft}</span>
          )}
        </div>
      </div>

      {/* --- Card Body --- */}
      <div className="p-4 flex-1">
        <div className="flex items-center text-cyan-400 mb-2">
          <HardDrive className="w-4 h-4 mr-2" />
          <span className="text-sm uppercase tracking-wider">Machine ID</span>
        </div>
        <p className="text-xs text-gray-300 truncate mb-4">{data.machineId}</p>

        <div className="flex items-center text-cyan-400 mb-2">
          <Clock className="w-4 h-4 mr-2" />
          <span className="text-sm uppercase tracking-wider">Target Time</span>
        </div>
        {/* Show the calculated target time */}
        <p className="text-xs text-gray-400">
          {targetTime ? targetTime.toLocaleString() : 'Calculating...'}
        </p>
      </div>

      {/* --- Card Footer / Download Button --- */}
      <div className="p-4 bg-gray-900/50 border-t border-gray-700">
        <button
          onClick={async () => {
            if (data.zipFilename) {
              try {
                await apiDownloadAuth(`/api/dashboard/download/${encodeURIComponent(data.zipFilename)}`, data.zipFilename);
              } catch (e) {
                alert(e.message || 'Failed to download payload');
              }
            }
          }}
          disabled={!isComplete || !data.zipFilename || isPaid}
          className={`w-full flex items-center justify-center py-2 px-4 rounded-md font-bold transition-all
            ${!isPaid && isComplete && data.zipFilename
              ? 'bg-cyan-600/80 hover:bg-cyan-500 text-white shadow-md shadow-cyan-500/20'
              : 'bg-gray-700 text-gray-500 cursor-not-allowed'
            }`}
        >
          <Download className="w-5 h-5 mr-2" />
          {isPaid
            ? 'Paid - Locked'
            : isComplete
              ? `Download (${data.zipSize || 'N/A'})`
              : 'Awaiting Payload'}
        </button>
      </div>
    </div>
  );
}

export default DataCard;

