import { useEffect, useState } from 'react';
import { Activity, CheckCircle2, Clock, Layers, Loader2, Play } from 'lucide-react';
import { api, fmtInt } from '../api';
import { ChartCard } from '../components/ChartCard';
import { KpiCard } from '../components/KpiCard';
import { StatusBadge } from '../components/StatusBadge';
import type { PipelineRun } from '../types';

export function EtlMonitoringPage({ refreshKey }: { refreshKey: number }) {
  const [runs, setRuns] = useState<PipelineRun[]>([]);
  const [totalRuns, setTotalRuns] = useState(0);
  const [successRuns, setSuccessRuns] = useState(0);
  const [confirm, setConfirm] = useState(false);
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  const load = () =>
    api.etlHistory(50).then((res) => {
      setRuns(res.runs);
      setTotalRuns(res.total_runs);
      setSuccessRuns(res.successful_runs);
    });

  useEffect(() => {
    load();
  }, [refreshKey]);

  const handleRun = async () => {
    setRunning(true);
    setMessage(null);
    try {
      const res = await api.runLocalEtl();
      setMessage({
        type: 'ok',
        text: `Completed ${res.run.run_id} in ${res.run.duration_seconds.toFixed(2)}s — inserted ${fmtInt(res.run.records_inserted)}, updated ${fmtInt(res.run.records_updated)}.`,
      });
      setConfirm(false);
      await load();
    } catch (err) {
      setMessage({ type: 'err', text: (err as Error).message });
    } finally {
      setRunning(false);
    }
  };

  const latest = runs[0];

  return (
    <div className="space-y-6">
      <div className="saas-card p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">Trigger Local ETL Pipeline</h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Executes extract → validate → transform → incremental UPSERT into local SQLite.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <label className="inline-flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={confirm}
              onChange={(e) => setConfirm(e.target.checked)}
              className="rounded border-slate-700 bg-slate-900 text-blue-500"
            />
            Confirm run
          </label>
          <button
            disabled={!confirm || running}
            onClick={handleRun}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-medium bg-blue-600 hover:bg-blue-500 text-white disabled:opacity-40 transition-colors"
          >
            {running ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            Run ETL Pipeline
          </button>
        </div>
      </div>

      {message && (
        <div
          className={`rounded-xl px-4 py-3 text-xs border ${
            message.type === 'ok'
              ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-200'
              : 'bg-rose-500/10 border-rose-500/30 text-rose-200'
          }`}
        >
          {message.text}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label="Total Logged Runs" value={fmtInt(totalRuns)} icon={Activity} accent="blue" />
        <KpiCard label="Successful Runs" value={fmtInt(successRuns)} icon={CheckCircle2} accent="emerald" />
        <KpiCard label="Last Duration" value={latest ? `${latest.duration_seconds.toFixed(2)}s` : '—'} icon={Clock} accent="violet" />
        <KpiCard
          label="Last Inserted / Updated"
          value={latest ? `${fmtInt(latest.records_inserted)} / ${fmtInt(latest.records_updated)}` : '—'}
          icon={Layers}
          accent="amber"
        />
      </div>

      <ChartCard title="Execution History" subtitle="Live logs from logs/pipeline_history.jsonl">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-[11px] uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2.5 pr-4">Run ID</th>
                <th className="py-2.5 pr-4">Started</th>
                <th className="py-2.5 pr-4">Data Mode</th>
                <th className="py-2.5 pr-4">Status</th>
                <th className="py-2.5 pr-4 text-right">Duration</th>
                <th className="py-2.5 pr-4 text-right">Extracted</th>
                <th className="py-2.5 pr-4 text-right">Valid</th>
                <th className="py-2.5 pr-4 text-right">Rejected</th>
                <th className="py-2.5 text-right">Inserted / Updated</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {runs.map((r) => (
                <tr key={r.run_id} className="hover:bg-slate-800/40">
                  <td className="py-2.5 pr-4 font-mono text-slate-200">{r.run_id}</td>
                  <td className="py-2.5 pr-4 text-slate-400">{r.started_at}</td>
                  <td className="py-2.5 pr-4 uppercase text-slate-300">{r.data_mode}</td>
                  <td className="py-2.5 pr-4"><StatusBadge status={r.status} /></td>
                  <td className="py-2.5 pr-4 text-right tabular-nums text-slate-300">{r.duration_seconds.toFixed(2)}s</td>
                  <td className="py-2.5 pr-4 text-right tabular-nums text-slate-300">{fmtInt(r.records_extracted)}</td>
                  <td className="py-2.5 pr-4 text-right tabular-nums text-emerald-300">{fmtInt(r.records_valid)}</td>
                  <td className="py-2.5 pr-4 text-right tabular-nums text-amber-300">{fmtInt(r.records_rejected)}</td>
                  <td className="py-2.5 text-right tabular-nums text-slate-200">
                    {fmtInt(r.records_inserted)} / {fmtInt(r.records_updated)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </ChartCard>
    </div>
  );
}
