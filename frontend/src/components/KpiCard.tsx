import type { LucideIcon } from 'lucide-react';

interface KpiCardProps {
  label: string;
  value: string;
  subtitle?: string;
  icon: LucideIcon;
  accent?: 'blue' | 'emerald' | 'amber' | 'violet' | 'rose' | 'slate';
}

const ACCENT_MAP: Record<NonNullable<KpiCardProps['accent']>, string> = {
  blue: 'bg-blue-500/12 text-blue-400 border-blue-500/20',
  emerald: 'bg-emerald-500/12 text-emerald-400 border-emerald-500/20',
  amber: 'bg-amber-500/12 text-amber-400 border-amber-500/20',
  violet: 'bg-violet-500/12 text-violet-400 border-violet-500/20',
  rose: 'bg-rose-500/12 text-rose-400 border-rose-500/20',
  slate: 'bg-slate-500/12 text-slate-300 border-slate-500/20',
};

export function KpiCard({ label, value, subtitle, icon: Icon, accent = 'blue' }: KpiCardProps) {
  return (
    <div className="saas-card p-5 flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</span>
        <div className={`w-8 h-8 rounded-lg border flex items-center justify-center ${ACCENT_MAP[accent]}`}>
          <Icon className="w-4 h-4" />
        </div>
      </div>
      <div className="text-2xl font-semibold tracking-tight text-slate-50 tabular-nums">{value}</div>
      {subtitle && <span className="text-xs text-slate-400">{subtitle}</span>}
    </div>
  );
}
