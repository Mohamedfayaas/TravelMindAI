import type { ErrorLog } from '@/types';
import { formatDateTime } from '@/services/date-format';

export function ErrorLogList({ items }: { items: ErrorLog[] }) {
  if (!items || items.length === 0) {
    return <div className="text-sm text-slate-500">No recent errors.</div>;
  }

  return (
    <div className="space-y-2">
      {items.map((e) => (
        <div key={e.id} className="rounded-lg border p-3 bg-white">
          <div className="flex items-center justify-between">
            <div className="font-medium text-slate-800">{e.level}</div>
            <div className="text-sm text-slate-500">{formatDateTime(e.created_at)}</div>
          </div>
          <div className="mt-1 text-sm text-slate-700">{e.message}</div>
          {e.metadata ? (
            <div className="mt-2 text-xs text-slate-500">{e.metadata}</div>
          ) : null}
        </div>
      ))}
    </div>
  );
}

export default ErrorLogList;
