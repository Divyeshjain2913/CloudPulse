export function StatusBadge({ status }: { status: string }) {
  const s = status.toUpperCase();
  let cls = 'bg-slate-500/15 text-slate-300 border-slate-500/25';
  if (s === 'SUCCESS' || s === 'LIVE' || s === 'OK' || s === 'COMPLETED') {
    cls = 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30';
  } else if (s === 'FAILED' || s === 'ERROR' || s === 'CANCELLED') {
    cls = 'bg-rose-500/15 text-rose-300 border-rose-500/30';
  } else if (s === 'SANDBOX' || s === 'PROCESSING' || s === 'PARTIAL') {
    cls = 'bg-amber-500/15 text-amber-300 border-amber-500/30';
  } else if (s === 'SHIPPED' || s === 'BIGQUERY') {
    cls = 'bg-blue-500/15 text-blue-300 border-blue-500/30';
  }
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-medium border ${cls}`}>
      {status}
    </span>
  );
}
