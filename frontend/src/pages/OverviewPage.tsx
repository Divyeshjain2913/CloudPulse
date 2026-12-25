import { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { CheckCircle2, DollarSign, Loader2, Package, ShoppingBag, TrendingUp, Users } from 'lucide-react';
import { api, fmtCompactCurrency, fmtCurrency, fmtInt } from '../api';
import { ChartCard, TOOLTIP_STYLE } from '../components/ChartCard';
import { KpiCard } from '../components/KpiCard';
import { StatusBadge } from '../components/StatusBadge';
import type { OverviewResponse } from '../types';

export function OverviewPage({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.overview().then(setData).finally(() => setLoading(false));
  }, [refreshKey]);

  if (loading && !data) {
    return (
      <div className="flex items-center justify-center h-72 gap-2 text-slate-400">
        <Loader2 className="w-5 h-5 animate-spin text-blue-400" />
        <span className="text-sm">Loading local warehouse overview…</span>
      </div>
    );
  }

  if (!data?.has_data || !data.kpis) {
    return (
      <div className="saas-card p-8 text-center text-slate-400 text-sm">
        No local warehouse data found. Open <strong>Pipeline Controls</strong> to generate data and run the ETL pipeline.
      </div>
    );
  }

  const { kpis } = data;
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <KpiCard label="Total Net Revenue" value={fmtCurrency(kpis.total_revenue)} subtitle="Local SQLite mirror" icon={DollarSign} accent="blue" />
        <KpiCard label="Total Orders" value={fmtInt(kpis.total_orders)} subtitle={`${fmtInt(kpis.revenue_orders)} revenue-generating`} icon={ShoppingBag} accent="emerald" />
        <KpiCard label="Average Order Value" value={fmtCurrency(kpis.avg_order_value)} icon={TrendingUp} accent="violet" />
        <KpiCard label="Total Customers" value={fmtInt(kpis.total_customers)} icon={Users} accent="amber" />
        <KpiCard label="Total Products" value={fmtInt(kpis.total_products)} icon={Package} accent="slate" />
        <KpiCard label="Latest Pipeline Status" value={kpis.latest_pipeline_status} icon={CheckCircle2} accent="emerald" />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <ChartCard title="Monthly Net Revenue Trend" subtitle="Local SQLite star schema" className="xl:col-span-2">
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.monthly}>
                <defs>
                  <linearGradient id="ovRevFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.25} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" vertical={false} />
                <XAxis dataKey="year_month" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} tickFormatter={fmtCompactCurrency} />
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtCurrency(Number(v ?? 0)), 'Revenue']} />
                <Area type="monotone" dataKey="revenue" stroke="#3b82f6" strokeWidth={2.2} fill="url(#ovRevFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Revenue by Category" subtitle="Item-level net revenue">
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.categories} layout="vertical" margin={{ left: 10, right: 12 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" horizontal={false} />
                <XAxis type="number" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} tickFormatter={fmtCompactCurrency} />
                <YAxis type="category" dataKey="category" width={120} stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtCurrency(Number(v ?? 0)), 'Revenue']} />
                <Bar dataKey="revenue" fill="#10b981" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <ChartCard title="Recent Pipeline Executions" subtitle="Persisted run history from logs/pipeline_history.jsonl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2.5 pr-4">Run ID</th>
                <th className="py-2.5 pr-4">Started</th>
                <th className="py-2.5 pr-4">Mode</th>
                <th className="py-2.5 pr-4">Status</th>
                <th className="py-2.5 pr-4 text-right">Duration</th>
                <th className="py-2.5 pr-4 text-right">Valid</th>
                <th className="py-2.5 pr-4 text-right">Rejected</th>
                <th className="py-2.5 text-right">Inserted</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {data.recent_runs.map((r) => (
                <tr key={r.run_id} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-2.5 pr-4 font-mono text-slate-200">{r.run_id}</td>
                  <td className="py-2.5 pr-4 text-slate-400">{r.started_at}</td>
                  <td className="py-2.5 pr-4 uppercase text-slate-300">{r.data_mode}</td>
                  <td className="py-2.5 pr-4"><StatusBadge status={r.status} /></td>
                  <td className="py-2.5 pr-4 text-right tabular-nums text-slate-300">{r.duration_seconds.toFixed(2)}s</td>
                  <td className="py-2.5 pr-4 text-right tabular-nums text-emerald-300">{fmtInt(r.records_valid)}</td>
                  <td className="py-2.5 pr-4 text-right tabular-nums text-amber-300">{fmtInt(r.records_rejected)}</td>
                  <td className="py-2.5 text-right tabular-nums text-slate-200">{fmtInt(r.records_inserted)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </ChartCard>
    </div>
  );
}
