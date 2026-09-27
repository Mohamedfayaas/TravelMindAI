import { useEffect, useState } from 'react';
import { useAuth } from '@/context/AuthContext';
import { api, adminAPI } from '@/services/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import StatCard from '@/components/admin/StatCard';
import ErrorLogList from '@/components/admin/ErrorLogList';
import type { AdminOverview, ErrorLog } from '@/types';
import Sparkline from '@/components/admin/Sparkline';

export default function AdminDashboardPage() {
  const { user } = useAuth();
  const [costItems, setCostItems] = useState<{ date: string; total_cost: number }[]>([]);
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [errorLogs, setErrorLogs] = useState<ErrorLog[] | null>(null);
  const [errorOffset, setErrorOffset] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const [costResp, ov] = await Promise.all([
          api.get('/admin/cost-dashboard'),
          adminAPI.getOverview(),
        ]);
        setCostItems(costResp.data.items ?? []);
        setOverview(ov);
          setErrorLogs(ov.recent_errors ?? []);
          setErrorOffset((ov.recent_errors ?? []).length || 0);
      } catch (error) {
        console.error('Unable to load admin dashboard', error);
      } finally {
        setLoading(false);
      }
    };

    load();
  }, []);

  if (user?.role !== 'admin') {
    return (
      <div className="mx-auto max-w-5xl px-6 py-16">
        <Card>
          <CardHeader>
            <CardTitle>Access denied</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-slate-600">You need admin access to view this dashboard.</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-6 py-10 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium uppercase tracking-[0.2em] text-teal-600">Admin</p>
          <h1 className="text-3xl font-semibold text-slate-900">Platform analytics</h1>
        </div>
        <Button variant="outline" onClick={() => window.location.reload()}>
          Refresh
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <StatCard label="Active users" value={loading ? '…' : overview?.active_users ?? 0} />
        <StatCard label="Total trips" value={loading ? '…' : overview?.total_trips ?? 0} />
        <StatCard label="AI requests" value={loading ? '…' : overview?.ai_requests ?? 0} />
        <StatCard label="AI cost (USD)" value={loading ? '…' : `$${overview?.ai_cost_total.toFixed(2) ?? '0.00'}`} />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="col-span-2">
          <CardHeader>
            <CardTitle>Daily AI spend</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <p className="text-sm text-slate-500">Loading cost data…</p>
            ) : costItems.length === 0 ? (
              <p className="text-sm text-slate-500">No cost data yet.</p>
            ) : (
              <div className="space-y-3">
                {costItems.map((item) => (
                  <div key={item.date} className="flex items-center justify-between rounded-lg border px-4 py-3">
                    <span className="font-medium text-slate-700">{item.date}</span>
                    <span className="text-sm text-slate-600">${item.total_cost.toFixed(4)}</span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Popular destinations</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <p className="text-sm text-slate-500">Loading…</p>
            ) : overview?.popular_destinations.length ? (
              <ol className="space-y-2">
                {overview.popular_destinations.map((d) => (
                  <li key={d.destination} className="flex items-center justify-between rounded-lg border px-3 py-2">
                    <span className="text-sm text-slate-700">{d.destination}</span>
                    <span className="text-sm text-slate-500">{d.count}</span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="text-sm text-slate-500">No destinations yet.</p>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Monthly metrics (recent)</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <p className="text-sm text-slate-500">Loading…</p>
            ) : overview?.monthly_metrics.length ? (
              <div className="space-y-2">
                {overview.monthly_metrics.map((m) => (
                  <div key={m.period} className="flex items-center justify-between rounded-lg border px-4 py-3">
                    <div>
                      <div className="font-medium text-slate-800">{m.period}</div>
                      <div className="text-sm text-slate-500">{m.trips_count} trips • {m.ai_requests} AI requests</div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="text-sm text-slate-700">${m.ai_cost.toFixed(2)}</div>
                      <div className="hidden md:block">
                        <Sparkline values={overview.monthly_metrics.map((x) => x.ai_cost)} width={100} height={30} />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-slate-500">No monthly metrics available.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent errors</CardTitle>
          </CardHeader>
          <CardContent>
            {loading ? (
              <p className="text-sm text-slate-500">Loading…</p>
            ) : (
              <div>
                <ErrorLogList items={errorLogs ?? []} />
                <div className="mt-3 flex justify-center">
                  <Button
                    variant="ghost"
                    onClick={async () => {
                      try {
                        const next = await adminAPI.getErrorLogs(20, errorOffset);
                        setErrorLogs((prev) => (prev ? [...prev, ...next] : next));
                        setErrorOffset((o) => o + (next?.length || 0));
                      } catch (e) {
                        console.error('Failed to load more errors', e);
                      }
                    }}
                  >
                    Load more
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
