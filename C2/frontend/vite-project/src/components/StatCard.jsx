import React from 'react';

function StatCard({ title, value, icon, color, shadow }) {
  const Icon = icon;
  const cardClasses = `
    bg-gray-800/50 backdrop-blur-sm border ${color}/30 rounded-lg p-5
    flex items-center justify-between
    shadow-lg ${shadow} transition-all hover:shadow-xl hover:${shadow.replace('/10', '/20')} hover:border-${color.split('-')[1]}-500/50
  `;
  const iconColor = {
    "border-green-500": "text-green-400", "border-cyan-500": "text-cyan-400",
    "border-yellow-500": "text-yellow-400", "border-red-500": "text-red-500"
  }[color];

  return (
    <div className={cardClasses}>
      <div>
        <p className="text-xs md:text-sm text-gray-400">{title}</p>
        <p className="text-2xl md:text-3xl font-bold text-gray-100">{value}</p>
      </div>
      <Icon className={`h-10 w-10 md:h-12 md:w-12 ${iconColor}`} />
    </div>
  );
}

export default StatCard;