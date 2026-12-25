import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, CheckCircle2, Copy, Link2Off, Loader2, ShieldAlert, ShieldCheck } from 'lucide-react';
import { api, fmtInt } from '../api';
import { ChartCard, TOOLTIP_STYLE } from '../components/ChartCard';
import { KpiCard } from '../components/KpiCard';
import type { DataQualityResponse } from '../types';

export function DataQualityPage({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<DataQualityResponse | null>(null);
  const [selectedDs, setSelectedDs] = useState('orders');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.dataQuality().then(setData).finally(() => setLoading(false));
  }, [refreshKey]);

  if (loading && !data) {
    return (
      <div className="flex items-center justify-center h-72 gap-2 text-slate-400">
        <Loader2 className="w-5 h-5 animate-spin text-blue-400" />
        <span className="text-sm">Loading data quality report…</span>
      </div>
    );
  }

  if (!data?.has_report || !data.report) {
    return (
      <div className="saas-card p-8 text-center text-slate-400 text-sm">
        No data quality report found yet. Run the ETL pipeline to generate validation metrics.
      </div>
    );
  }

  const { summary, datasets } = data.report;
  const datasetRows = Object.entries(datasets).map(([dataset, d]) => ({ dataset, ...d }));
  const reasonTotals: Record<string, number> = {};
  Object.values(datasets).forEach((d) => {
    Object.entries(d.rejection_reasons || {}).forEach(([k, v]) => {
      reasonTotals[k] = (reasonTotals[k] || 0) + v;
    });
  });
  const reasonRows = Object.entries(reasonTotals)
    .map(([reason, count]) => ({ reason, count }))
    .sort((a, b) => b.count - a.count);

  const rejectedRows = data.rejected?.[selectedDs] || [];
  const rejectedCols = rejectedRows.length ? Object.keys(rejectedRows[0]) : [];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
        <KpiCard label="Total Input" value={fmtInt(summary.total_input)} icon={ShieldCheck} accent="blue" />
        <KpiCard label="Valid" value={fmtInt(summary.valid_records)} subtitle={`${summary.validity_rate_pct}%`} icon={CheckCircle2} accent="emerald" />
        <KpiCard label="Rejected" value={fmtInt(summary.rejected_records)} icon={ShieldAlert} accent="rose" />
        <KpiCard label="Duplicates" value={fmtInt(summary.duplicate_records)} icon={Copy} accent="amber" />
        <KpiCard label="Missing" value={fmtInt(summary.missing_values)} icon={AlertTriangle} accent="amber" />
        <KpiCard label="Invalid FKs" value={fmtInt(summary.invalid_foreign_keys)} icon={Link2Off} accent="violet" />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <ChartCard title="Valid vs Rejected by Dataset" subtitle={`Run ${data.report.run_id}`}>
          <div className="h-[290px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={datasetRows}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" vertical={false} />
                <XAxis dataKey="dataset" stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="valid_records" name="Valid" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="rejected_records" name="Rejected" fill="#ef4444" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Rejection Reasons Breakdown" subtitle="Count of rule failures">
          <div className="h-[290px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={reasonRows} layout="vertical" margin={{ left: 10, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" horizontal={false} />
                <XAxis type="number" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis type="category" dataKey="reason" width={155} stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Bar dataKey="count" fill="#f59e0b" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <ChartCard
        title="Rejected Record Inspector"
        subtitle="Isolated during validation with exact rejection_reason"
        action={
          <div className="inline-flex rounded-lg p-0.5 bg-slate-900 border border-slate-800">
            {['customers', 'products', 'orders', 'order_items'].map((ds) => (
              <button
                key={ds}
                onClick={() => setSelectedDs(ds)}
                className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
                  selectedDs === ds ? 'bg-blue-500/20 text-blue-300' : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                {ds}
              </button>
            ))}
          </div>
        }
      >
        {rejectedRows.length === 0 ? (
          <div className="text-xs text-emerald-300 py-4">Zero rejected records for {selectedDs}.</div>
        ) : (
          <div className="overflow-x-auto max-h-72">
            <table className="w-full text-left text-xs">
              <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800 sticky top-0 bg-[#0d1424]">
                <tr>
                  {rejectedCols.map((c) => (
                    <th key={c} className="py-2 pr-3 whitespace-nowrap">{c}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/50">
                {rejectedRows.map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-800/35">
                    {rejectedCols.map((c) => (
                      <td key={c} className="py-2 pr-3 whitespace-nowrap font-mono text-[11px] text-slate-300">
                        {String(row[c] ?? '')}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </ChartCard>
    </div>
  );
}
