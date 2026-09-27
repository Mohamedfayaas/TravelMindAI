import React from 'react';

interface StatCardProps {
  label: string;
  value: React.ReactNode;
  help?: string;
}

export function StatCard({ label, value, help }: StatCardProps) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="text-xs font-medium uppercase text-slate-500">{label}</div>
      <div className="mt-2 text-2xl font-semibold text-slate-900">{value}</div>
      {help ? <div className="mt-2 text-sm text-slate-500">{help}</div> : null}
    </div>
  );
}

export default StatCard;
