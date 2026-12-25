import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Loader2 } from 'lucide-react';
import { api, fmtCompactCurrency, fmtCurrency, fmtInt } from '../api';
import { ChartCard, TOOLTIP_STYLE } from '../components/ChartCard';
import type { BusinessAnalyticsResponse } from '../types';

const STATUS_COLORS: Record<string, string> = {
  Completed: '#10b981',
  Shipped: '#3b82f6',
  Processing: '#f59e0b',
  Cancelled: '#ef4444',
  Returned: '#8b5cf6',
};

export function BusinessAnalyticsPage({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<BusinessAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api.businessAnalytics().then(setData).finally(() => setLoading(false));
  }, [refreshKey]);

  if (loading && !data) {
    return (
      <div className="flex items-center justify-center h-72 gap-2 text-slate-400">
        <Loader2 className="w-5 h-5 animate-spin text-blue-400" />
        <span className="text-sm">Loading business analytics…</span>
      </div>
    );
  }
  if (!data) return null;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <ChartCard title="Top 10 Products" subtitle="Net revenue (local SQLite)">
          <div className="h-[320px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.top_products} layout="vertical" margin={{ left: 10, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" horizontal={false} />
                <XAxis type="number" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} tickFormatter={fmtCompactCurrency} />
                <YAxis type="category" dataKey="product_name" width={160} stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtCurrency(Number(v ?? 0)), 'Revenue']} />
                <Bar dataKey="revenue" fill="#3b82f6" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Payment Method Performance" subtitle="Net revenue by payment channel">
          <div className="h-[320px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.payments}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" vertical={false} />
                <XAxis dataKey="payment_method" stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} tickFormatter={fmtCompactCurrency} />
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtCurrency(Number(v ?? 0)), 'Net Revenue']} />
                <Bar dataKey="revenue" fill="#f59e0b" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <ChartCard title="Monthly New vs Repeat Customers" subtitle="Retention trend across months" className="xl:col-span-2">
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.retention}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" vertical={false} />
                <XAxis dataKey="year_month" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="new_customers" name="New" stackId="a" fill="#3b82f6" />
                <Bar dataKey="repeat_customers" name="Repeat" stackId="a" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Order Status Distribution" subtitle="Count of all orders">
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data.status_dist} dataKey="orders" nameKey="order_status" innerRadius={60} outerRadius={92} paddingAngle={2}>
                  {data.status_dist.map((s) => (
                    <Cell key={s.order_status} fill={STATUS_COLORS[s.order_status] || '#64748b'} />
                  ))}
                </Pie>
                <Tooltip contentStyle={TOOLTIP_STYLE} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <ChartCard title="Top Customers" subtitle="By total net spend">
          <div className="overflow-x-auto max-h-80">
            <table className="w-full text-left text-xs">
              <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800 sticky top-0 bg-[#0d1424]">
                <tr>
                  <th className="py-2 pr-3">Customer</th>
                  <th className="py-2 pr-3">Country</th>
                  <th className="py-2 pr-3 text-right">Orders</th>
                  <th className="py-2 text-right">Spent</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {data.top_customers.map((c) => (
                  <tr key={c.customer_id} className="hover:bg-slate-800/40">
                    <td className="py-2 pr-3 text-slate-100 font-medium">{c.full_name}</td>
                    <td className="py-2 pr-3 text-slate-400">{c.country}</td>
                    <td className="py-2 pr-3 text-right tabular-nums text-slate-300">{fmtInt(c.orders)}</td>
                    <td className="py-2 text-right tabular-nums text-emerald-300">{fmtCurrency(c.total_spent)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ChartCard>

        <ChartCard title="Revenue by Country & City" subtitle="Geographic breakdown">
          <div className="overflow-x-auto max-h-80">
            <table className="w-full text-left text-xs">
              <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800 sticky top-0 bg-[#0d1424]">
                <tr>
                  <th className="py-2 pr-3">Country</th>
                  <th className="py-2 pr-3">City</th>
                  <th className="py-2 pr-3 text-right">Orders</th>
                  <th className="py-2 text-right">Revenue</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {data.geography.map((g, i) => (
                  <tr key={i} className="hover:bg-slate-800/40">
                    <td className="py-2 pr-3 text-slate-100 font-medium">{g.country}</td>
                    <td className="py-2 pr-3 text-slate-400">{g.city}</td>
                    <td className="py-2 pr-3 text-right tabular-nums text-slate-300">{fmtInt(g.orders)}</td>
                    <td className="py-2 text-right tabular-nums text-blue-300">{fmtCurrency(g.revenue)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </ChartCard>
      </div>
    </div>
  );
}
