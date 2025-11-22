import React from 'react';
// FIX: Added .jsx extension
import StatCard from './StatCard.jsx'; 
import { Users, ShieldCheck, DollarSign, XCircle } from 'lucide-react';

// Default mock data (kept for fallback)
const statsDataMock = [
  { title: "Active Warriors", value: 42, icon: Users, color: "border-green-500", shadow: "shadow-green-500/10" },
  { title: "Total Encrypted", value: "7,812", icon: ShieldCheck, color: "border-cyan-500", shadow: "shadow-cyan-500/10" },
  { title: "Machine Paid", value: 8, icon: DollarSign, color: "border-yellow-500", shadow: "shadow-yellow-500/10" },
  { title: "Machine Terminated", value: 2, icon: XCircle, color: "border-red-500", shadow: "shadow-red-500/10" }
];

function StatsGrid({ stats, loading, error }) {
  const cards = (() => {
    // Show mock data if loading, no stats, or database is empty
    if (loading || !stats || stats.totalEncrypted === 0) return statsDataMock;
    const { activeWarriors, totalEncrypted, machinePaid, machineTerminated } = stats;
    return [
      { title: 'Active Warriors', value: activeWarriors, icon: Users, color: 'border-green-500', shadow: 'shadow-green-500/10' },
      { title: 'Total Encrypted', value: totalEncrypted, icon: ShieldCheck, color: 'border-cyan-500', shadow: 'shadow-cyan-500/10' },
      { title: 'Machine Paid', value: machinePaid, icon: DollarSign, color: 'border-yellow-500', shadow: 'shadow-yellow-500/10' },
      { title: 'Machine Terminated', value: machineTerminated, icon: XCircle, color: 'border-red-500', shadow: 'shadow-red-500/10' }
    ];
  })();

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-6">
      {cards.map((stat) => (
        <StatCard
          key={stat.title}
          title={stat.title}
          value={stat.value}
          icon={stat.icon}
          color={stat.color}
          shadow={stat.shadow}
        />
      ))}
    </div>
  );
}

export default StatsGrid;