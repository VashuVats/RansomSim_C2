import React from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend
} from 'recharts';

// Data for the Chart
const chartData = [
  { name: 'Day 1', encrypted: 5 }, { name: 'Day 2', encrypted: 12 }, { name: 'Day 3', encrypted: 8 },
  { name: 'Day 4', encrypted: 25 }, { name: 'Day 5', encrypted: 18 }, { name: 'Day 6', encrypted: 32 },
  { name: 'Day 7', encrypted: 45 },
];

function ChartsSection() {
  return (
    <div className="my-6 md:my-8 bg-gray-800/50 backdrop-blur-sm border border-green-500/30 rounded-lg p-4 shadow-lg shadow-green-500/10">
      <h2 className="text-lg md:text-xl text-green-400 mb-4">Encryption Activity [7 Days]</h2>
      <div style={{ width: '100%', height: 300 }}>
        <ResponsiveContainer>
          <AreaChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="colorEncrypt" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#4ade80" stopOpacity={0.8}/>
                <stop offset="95%" stopColor="#4ade80" stopOpacity={0.1}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
            <XAxis dataKey="name" stroke="#9ca3af" fontSize={12} />
            <YAxis stroke="#9ca3af" fontSize={12} />
            <Tooltip
              contentStyle={{ backgroundColor: 'rgba(31, 41, 55, 0.8)', border: '1px solid #374151', color: '#d1d5db' }}
              itemStyle={{ color: '#4ade80' }}
              labelStyle={{ color: '#ffffff' }}
            />
            <Legend />
            <Area type="monotone" dataKey="encrypted" stroke="#4ade80" fillOpacity={1} fill="url(#colorEncrypt)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export default ChartsSection;
