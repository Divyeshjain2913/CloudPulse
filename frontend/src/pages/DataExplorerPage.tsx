import { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, Loader2, Search } from 'lucide-react';
import { api, fmtInt } from '../api';
import type { ExplorerResponse } from '../types';

const DATASETS = [
  { id: 'customers', label: 'Customers' },
  { id: 'products', label: 'Products' },
  { id: 'orders', label: 'Orders' },
  { id: 'order_items', label: 'Order Items' },
];

export function DataExplorerPage({ refreshKey }: { refreshKey: number }) {
  const [dataset, setDataset] = useState('orders');
  const [search, setSearch] = useState('');
  const [filterValue, setFilterValue] = useState('All');
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [data, setData] = useState<ExplorerResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .explorer(dataset, search, filterValue, page, pageSize)
      .then(setData)
      .finally(() => setLoading(false));
  }, [dataset, search, filterValue, page, pageSize, refreshKey]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / pageSize)) : 1;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-xl p-1 bg-slate-900/90 border border-slate-800">
          {DATASETS.map((d) => (
            <button
              key={d.id}
              onClick={() => {
                setDataset(d.id);
                setFilterValue('All');
                setPage(1);
              }}
              className={`px-3.5 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                dataset === d.id
                  ? 'bg-blue-500/20 text-blue-300 border border-blue-500/30'
                  : 'text-slate-400 hover:text-slate-200 border border-transparent'
              }`}
            >
              {d.label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search records..."
              className="bg-slate-900 border border-slate-700/70 rounded-lg pl-8 pr-3 py-1.5 text-xs text-slate-100 outline-none focus:border-blue-500 w-56"
            />
          </div>
          {data?.filter_col && (
            <select
              value={filterValue}
              onChange={(e) => {
                setFilterValue(e.target.value);
                setPage(1);
              }}
              className="bg-slate-900 border border-slate-700/70 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 outline-none focus:border-blue-500"
            >
              <option value="All">All {data.filter_col}</option>
              {data.filter_options.map((o) => (
                <option key={o} value={o}>{o}</option>
              ))}
            </select>
          )}
          <select
            value={pageSize}
            onChange={(e) => {
              setPageSize(Number(e.target.value));
              setPage(1);
            }}
            className="bg-slate-900 border border-slate-700/70 rounded-lg px-2.5 py-1.5 text-xs text-slate-200 outline-none focus:border-blue-500"
          >
            {[25, 50, 100].map((s) => (
              <option key={s} value={s}>{s} / page</option>
            ))}
          </select>
        </div>
      </div>

      <div className="saas-card overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between text-xs text-slate-400">
          <span className="flex items-center gap-2">
            {loading && <Loader2 className="w-3.5 h-3.5 animate-spin text-blue-400" />}
            {data ? `${fmtInt(data.total)} matching records` : 'Loading…'}
          </span>
          <span>
            Page {page} of {totalPages}
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900/70 text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
              <tr>
                {data?.columns.map((c) => (
                  <th key={c} className="py-2.5 px-3 whitespace-nowrap">{c}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {data?.rows.map((row, i) => (
                <tr key={i} className="hover:bg-slate-800/35 transition-colors">
                  {data.columns.map((c) => (
                    <td key={c} className="py-2 px-3 whitespace-nowrap text-slate-300 font-mono text-[11px]">
                      {String(row[c] ?? '')}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="px-4 py-3 border-t border-slate-800 flex items-center justify-end gap-2">
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs bg-slate-900 border border-slate-700/70 text-slate-300 disabled:opacity-40 hover:bg-slate-800"
          >
            <ChevronLeft className="w-3.5 h-3.5" /> Prev
          </button>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs bg-slate-900 border border-slate-700/70 text-slate-300 disabled:opacity-40 hover:bg-slate-800"
          >
            Next <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
