import { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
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
import { AlertCircle, DollarSign, Filter, Loader2, ShoppingBag, TrendingUp, Users } from 'lucide-react';
import { api, fmtCompactCurrency, fmtCurrency, fmtInt } from '../api';
import { ChartCard, TOOLTIP_STYLE } from '../components/ChartCard';
import { KpiCard } from '../components/KpiCard';
import { StatusBadge } from '../components/StatusBadge';
import type { ExecutiveBIResponse } from '../types';

const STATUS_COLORS: Record<string, string> = {
  Completed: '#10b981',
  Shipped: '#3b82f6',
  Processing: '#f59e0b',
  Cancelled: '#ef4444',
  Returned: '#8b5cf6',
};

const SEGMENT_COLORS: Record<string, string> = {
  Repeat: '#10b981',
  'One-Time': '#3b82f6',
  'No Revenue Orders': '#64748b',
};

export function ExecutiveBIPage({ refreshKey }: { refreshKey: number }) {
  const [data, setData] = useState<ExecutiveBIResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [country, setCountry] = useState('All');
  const [status, setStatus] = useState('All');
  const [category, setCategory] = useState('All');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .executiveBI({
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        countries: country !== 'All' ? [country] : undefined,
        statuses: status !== 'All' ? [status] : undefined,
        categories: category !== 'All' ? [category] : undefined,
        refresh: refreshKey > 0,
      })
      .then((res) => {
        if (!active) return;
        setData(res);
        if (!startDate) setStartDate(res.filters.min_date);
        if (!endDate) setEndDate(res.filters.max_date);
      })
      .catch((err) => active && setError(err.message))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [startDate, endDate, country, status, category, refreshKey]);

  if (error) {
    return (
      <div className="saas-card p-6 border-rose-500/30 bg-rose-500/5 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
        <div>
          <h3 className="text-sm font-semibold text-rose-200">BigQuery Connection Error</h3>
          <p className="text-xs text-rose-300/90 mt-1 font-mono">{error}</p>
        </div>
      </div>
    );
  }

  if (loading && !data) {
    return (
      <div className="flex flex-col items-center justify-center h-80 gap-3 text-slate-400">
        <Loader2 className="w-6 h-6 animate-spin text-blue-400" />
        <p className="text-sm">Querying live BigQuery BI views…</p>
      </div>
    );
  }

  if (!data) return null;

  return (
    <div className="space-y-6">
      {/* Filter Toolbar */}
      <div className="saas-card p-4 flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2 text-xs font-medium text-slate-400 pr-2">
          <Filter className="w-3.5 h-3.5 text-blue-400" />
          <span>Filters</span>
        </div>
        <input
          type="date"
          value={startDate}
          min={data.filters.min_date}
          max={data.filters.max_date}
          onChange={(e) => setStartDate(e.target.value)}
          className="bg-slate-900 border border-slate-700/70 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 outline-none focus:border-blue-500"
        />
        <span className="text-xs text-slate-500">to</span>
        <input
          type="date"
          value={endDate}
          min={data.filters.min_date}
          max={data.filters.max_date}
          onChange={(e) => setEndDate(e.target.value)}
          className="bg-slate-900 border border-slate-700/70 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 outline-none focus:border-blue-500"
        />
        <select
          value={country}
          onChange={(e) => setCountry(e.target.value)}
          className="bg-slate-900 border border-slate-700/70 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 outline-none focus:border-blue-500"
        >
          <option value="All">All countries</option>
          {data.filters.countries.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="bg-slate-900 border border-slate-700/70 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 outline-none focus:border-blue-500"
        >
          <option value="All">All order statuses</option>
          {data.filters.statuses.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="bg-slate-900 border border-slate-700/70 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 outline-none focus:border-blue-500"
        >
          <option value="All">All categories (item charts)</option>
          {data.filters.categories.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <div className="ml-auto flex items-center gap-2 text-[11px] text-slate-400">
          {loading && <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-400" />}
          <span className="font-mono">{data.source}</span>
          <StatusBadge status="Live" />
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KpiCard
          label="Total Net Revenue"
          value={fmtCurrency(data.kpis.total_revenue)}
          subtitle="Excludes Cancelled & Returned"
          icon={DollarSign}
          accent="blue"
        />
        <KpiCard
          label="Total Orders"
          value={fmtInt(data.kpis.total_orders)}
          subtitle={`${fmtInt(data.kpis.revenue_orders)} revenue-generating`}
          icon={ShoppingBag}
          accent="emerald"
        />
        <KpiCard
          label="Average Order Value"
          value={fmtCurrency(data.kpis.avg_order_value)}
          subtitle="Net revenue ÷ revenue orders"
          icon={TrendingUp}
          accent="violet"
        />
        <KpiCard
          label="Total Customers"
          value={fmtInt(data.kpis.total_customers)}
          subtitle="vw_looker_customer_summary_bi"
          icon={Users}
          accent="amber"
        />
      </div>

      {/* Row 2: Monthly Revenue & Order Status */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <ChartCard
          title="Monthly Revenue Trend"
          subtitle="Net revenue across selected date range"
          className="xl:col-span-2"
        >
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.monthly}>
                <defs>
                  <linearGradient id="bqRevFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" vertical={false} />
                <XAxis dataKey="year_month" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} tickFormatter={fmtCompactCurrency} />
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtCurrency(Number(v ?? 0)), 'Net Revenue']} />
                <Area type="monotone" dataKey="revenue" stroke="#3b82f6" strokeWidth={2.2} fill="url(#bqRevFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Orders by Status" subtitle="Order count breakdown">
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data.by_status} dataKey="orders" nameKey="order_status" innerRadius={62} outerRadius={96} paddingAngle={2}>
                  {data.by_status.map((entry) => (
                    <Cell key={entry.order_status} fill={STATUS_COLORS[entry.order_status] || '#64748b'} />
                  ))}
                </Pie>
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtInt(Number(v ?? 0)), 'Orders']} />
                <Legend wrapperStyle={{ fontSize: '12px', color: '#cbd5e1' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      {/* Row 3: Top 10 Products & Revenue by Category */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <ChartCard title="Top 10 Products" subtitle="Net item revenue (vw_looker_sales_items_bi)">
          <div className="h-[330px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.top_products} layout="vertical" margin={{ left: 10, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" horizontal={false} />
                <XAxis type="number" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} tickFormatter={fmtCompactCurrency} />
                <YAxis type="category" dataKey="product_name" width={165} stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtCurrency(Number(v ?? 0)), 'Item Revenue']} />
                <Bar dataKey="revenue" fill="#3b82f6" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Revenue by Product Category" subtitle="Net item revenue across categories">
          <div className="h-[330px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.by_category}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" vertical={false} />
                <XAxis dataKey="category" stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} tickFormatter={fmtCompactCurrency} />
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtCurrency(Number(v ?? 0)), 'Category Revenue']} />
                <Bar dataKey="revenue" fill="#10b981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      {/* Row 4: Revenue by Country & Customer Segments */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <ChartCard title="Revenue by Country" subtitle="Geographic net revenue" className="xl:col-span-2">
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.by_country} layout="vertical" margin={{ left: 10, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" horizontal={false} />
                <XAxis type="number" stroke="#64748b" fontSize={11} tickLine={false} axisLine={false} tickFormatter={fmtCompactCurrency} />
                <YAxis type="category" dataKey="country" width={110} stroke="#94a3b8" fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtCurrency(Number(v ?? 0)), 'Net Revenue']} />
                <Bar dataKey="revenue" fill="#8b5cf6" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>

        <ChartCard title="Customer Segments" subtitle="Repeat vs One-Time buyers">
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data.segments} dataKey="customers" nameKey="customer_segment" innerRadius={62} outerRadius={96} paddingAngle={2}>
                  {data.segments.map((entry) => (
                    <Cell key={entry.customer_segment} fill={SEGMENT_COLORS[entry.customer_segment] || '#64748b'} />
                  ))}
                </Pie>
                <Tooltip contentStyle={TOOLTIP_STYLE} formatter={(v) => [fmtInt(Number(v ?? 0)), 'Customers']} />
                <Legend wrapperStyle={{ fontSize: '12px', color: '#cbd5e1' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </ChartCard>
      </div>

      {/* Top Customers Table */}
      <ChartCard title="Top 10 Customers by Lifetime Revenue" subtitle="Sourced directly from vw_looker_customer_summary_bi">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2.5 pr-4">Customer</th>
                <th className="py-2.5 pr-4">Country</th>
                <th className="py-2.5 pr-4">City</th>
                <th className="py-2.5 pr-4">Segment</th>
                <th className="py-2.5 pr-4 text-right">Orders</th>
                <th className="py-2.5 pr-4 text-right">Lifetime Revenue</th>
                <th className="py-2.5 text-right">AOV</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {data.top_customers.map((c, idx) => (
                <tr key={idx} className="hover:bg-slate-800/40 transition-colors">
                  <td className="py-2.5 pr-4 font-medium text-slate-100">{c.customer_name}</td>
                  <td className="py-2.5 pr-4 text-slate-300">{c.country}</td>
                  <td className="py-2.5 pr-4 text-slate-400">{c.city}</td>
                  <td className="py-2.5 pr-4"><StatusBadge status={c.customer_segment} /></td>
                  <td className="py-2.5 pr-4 text-right tabular-nums text-slate-300">{fmtInt(c.total_orders)}</td>
                  <td className="py-2.5 pr-4 text-right tabular-nums font-medium text-emerald-300">{fmtCurrency(c.lifetime_revenue)}</td>
                  <td className="py-2.5 text-right tabular-nums text-slate-300">{fmtCurrency(c.avg_order_value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </ChartCard>
    </div>
  );
}
