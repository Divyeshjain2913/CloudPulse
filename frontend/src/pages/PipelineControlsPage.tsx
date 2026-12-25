import { useState } from 'react';
import { Cloud, Database, Loader2, Play, RefreshCw, ShieldCheck } from 'lucide-react';
import { api, fmtInt } from '../api';
import { ChartCard } from '../components/ChartCard';

export function PipelineControlsPage() {
  const [customers, setCustomers] = useState(500);
  const [products, setProducts] = useState(120);
  const [orders, setOrders] = useState(2500);
  const [seed, setSeed] = useState(42);
  const [errorRate, setErrorRate] = useState(0.03);

  const [busy, setBusy] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [valRows, setValRows] = useState<
    {
      dataset: string;
      total_input: number;
      valid_records: number;
      rejected_records: number;
      duplicate_records: number;
      invalid_foreign_keys: number;
    }[]
  >([]);

  const runAction = async (key: string, fn: () => Promise<string>) => {
    setBusy(key);
    setFeedback(null);
    try {
      const msg = await fn();
      setFeedback(msg);
    } catch (err) {
      setFeedback(`Error: ${(err as Error).message}`);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-6">
      {feedback && (
        <div className="saas-card px-4 py-3 text-xs border-blue-500/30 bg-blue-500/10 text-blue-200 font-mono">
          {feedback}
        </div>
      )}

      <ChartCard title="1. Generate Synthetic Datasets" subtitle="Creates reproducible CSV files in data/raw/ with controlled anomalies">
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-4">
          {[
            { label: 'Customers', val: customers, set: setCustomers },
            { label: 'Products', val: products, set: setProducts },
            { label: 'Orders', val: orders, set: setOrders },
            { label: 'Seed', val: seed, set: setSeed },
          ].map((f) => (
            <label key={f.label} className="text-xs text-slate-400 flex flex-col gap-1">
              {f.label}
              <input
                type="number"
                value={f.val}
                onChange={(e) => f.set(Number(e.target.value))}
                className="bg-slate-900 border border-slate-700/70 rounded-lg px-3 py-1.5 text-slate-100 outline-none focus:border-blue-500"
              />
            </label>
          ))}
          <label className="text-xs text-slate-400 flex flex-col gap-1">
            Error Rate ({Math.round(errorRate * 100)}%)
            <input
              type="range"
              min={0}
              max={0.1}
              step={0.01}
              value={errorRate}
              onChange={(e) => setErrorRate(Number(e.target.value))}
              className="mt-2 accent-blue-500"
            />
          </label>
        </div>
        <button
          disabled={!!busy}
          onClick={() =>
            runAction('gen', async () => {
              const r = await api.generateData({ customers, products, orders, seed, error_rate: errorRate });
              return `Generated customers=${r.customers}, products=${r.products}, orders=${r.orders}, items=${r.order_items} (issues=${r.injected_issues}).`;
            })
          }
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium bg-blue-600 hover:bg-blue-500 text-white disabled:opacity-50"
        >
          {busy === 'gen' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Database className="w-3.5 h-3.5" />}
          Generate CSV Datasets
        </button>
      </ChartCard>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <ChartCard title="2. Validate Raw CSVs (Dry Run)" subtitle="Runs schema, null, duplicate, range & FK rules without modifying data">
          <button
            disabled={!!busy}
            onClick={() =>
              runAction('val', async () => {
                const r = await api.validateOnly();
                setValRows(r.datasets);
                return 'Validation dry-run completed successfully.';
              })
            }
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-100 disabled:opacity-50"
          >
            {busy === 'val' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />}
            Validate Raw CSVs
          </button>
          {valRows.length > 0 && (
            <table className="w-full text-left text-xs mt-4">
              <thead className="text-[10px] uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-1.5">Dataset</th>
                  <th className="py-1.5 text-right">Input</th>
                  <th className="py-1.5 text-right">Valid</th>
                  <th className="py-1.5 text-right">Rejected</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/50">
                {valRows.map((d) => (
                  <tr key={d.dataset}>
                    <td className="py-1.5 text-slate-200">{d.dataset}</td>
                    <td className="py-1.5 text-right tabular-nums text-slate-300">{fmtInt(d.total_input)}</td>
                    <td className="py-1.5 text-right tabular-nums text-emerald-300">{fmtInt(d.valid_records)}</td>
                    <td className="py-1.5 text-right tabular-nums text-rose-300">{fmtInt(d.rejected_records)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </ChartCard>

        <ChartCard title="3. Run Local ETL Pipeline" subtitle="Extracts, validates, transforms & upserts local SQLite">
          <button
            disabled={!!busy}
            onClick={() =>
              runAction('etl', async () => {
                const r = await api.runLocalEtl();
                return `Run ${r.run.run_id} finished: ${r.status} (inserted=${r.run.records_inserted}, updated=${r.run.records_updated}).`;
              })
            }
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium bg-blue-600 hover:bg-blue-500 text-white disabled:opacity-50"
          >
            {busy === 'etl' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            Run Local ETL
          </button>
        </ChartCard>

        <ChartCard title="4. Test BigQuery ADC Connection" subtitle="Zero-cost read-only connectivity verification">
          <button
            disabled={!!busy}
            onClick={() =>
              runAction('bq', async () => {
                const r = await api.testBigQuery();
                return r.connected
                  ? `Connected to ${r.project_id} — ${r.dataset_count} dataset(s) found (sandbox=${r.sandbox_mode}).`
                  : `Connection failed: ${r.error}`;
              })
            }
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-100 disabled:opacity-50"
          >
            {busy === 'bq' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Cloud className="w-3.5 h-3.5 text-blue-400" />}
            Test BigQuery Connection
          </button>
        </ChartCard>

        <ChartCard title="5. Clear Backend BigQuery Cache" subtitle="Forces fresh BigQuery reads on Executive BI">
          <button
            disabled={!!busy}
            onClick={() =>
              runAction('cache', async () => {
                const r = await api.refreshCache();
                return r.message;
              })
            }
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-100 disabled:opacity-50"
          >
            {busy === 'cache' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5 text-amber-400" />}
            Refresh BigQuery Cache
          </button>
        </ChartCard>
      </div>
    </div>
  );
}
