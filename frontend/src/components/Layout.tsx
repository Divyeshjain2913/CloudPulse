import { useState, type ReactNode } from 'react';
import {
  Activity,
  BarChart3,
  ChevronLeft,
  ChevronRight,
  Cloud,
  Database,
  LayoutDashboard,
  Menu,
  RefreshCw,
  ShieldCheck,
  Sliders,
  X,
} from 'lucide-react';
import type { HealthResponse, PageId } from '../types';
import { StatusBadge } from './StatusBadge';

interface LayoutProps {
  activePage: PageId;
  onSelectPage: (page: PageId) => void;
  health: HealthResponse | null;
  onRefresh: () => void;
  refreshing?: boolean;
  children: ReactNode;
}

const NAV_GROUPS: { label: string; items: { id: PageId; title: string; icon: typeof Cloud }[] }[] = [
  {
    label: 'Analytics',
    items: [
      { id: 'executive-bi', title: 'Executive BI', icon: Cloud },
      { id: 'overview', title: 'Overview', icon: LayoutDashboard },
      { id: 'business-analytics', title: 'Business Analytics', icon: BarChart3 },
      { id: 'data-explorer', title: 'Data Explorer', icon: Database },
    ],
  },
  {
    label: 'Operations',
    items: [
      { id: 'data-quality', title: 'Data Quality', icon: ShieldCheck },
      { id: 'etl-monitoring', title: 'ETL Monitoring', icon: Activity },
      { id: 'pipeline-controls', title: 'Pipeline Controls', icon: Sliders },
    ],
  },
];

const PAGE_TITLES: Record<PageId, { title: string; desc: string }> = {
  'executive-bi': {
    title: 'Executive BI',
    desc: 'Live BigQuery analytics powered by ecommerce_dw_analytics views',
  },
  overview: {
    title: 'Warehouse Overview',
    desc: 'Local SQLite star-schema mirror & recent pipeline activity',
  },
  'business-analytics': {
    title: 'Business Analytics',
    desc: 'Deep-dive revenue, retention, geography & payment performance',
  },
  'data-explorer': {
    title: 'Data Explorer',
    desc: 'Search, filter & paginate curated warehouse tables (emails masked)',
  },
  'data-quality': {
    title: 'Data Quality',
    desc: 'Validation metrics, failure reasons & rejected record inspector',
  },
  'etl-monitoring': {
    title: 'ETL Monitoring',
    desc: 'Real pipeline execution history & guarded trigger',
  },
  'pipeline-controls': {
    title: 'Pipeline Controls',
    desc: 'Generate datasets, validate CSVs, run local ETL & check BigQuery ADC',
  },
};

export function Layout({ activePage, onSelectPage, health, onRefresh, refreshing, children }: LayoutProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const meta = PAGE_TITLES[activePage];

  const renderNav = () => (
    <div className="flex flex-col h-full">
      <div className="h-16 px-4 flex items-center justify-between border-b border-slate-800/80">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-lg bg-blue-600/20 border border-blue-500/40 flex items-center justify-center shrink-0">
            <Cloud className="w-4 h-4 text-blue-400" />
          </div>
          {!collapsed && (
            <div className="truncate">
              <div className="text-sm font-semibold text-slate-50 leading-tight">CloudDW</div>
              <div className="text-[11px] text-slate-400 leading-tight">Analytics Platform</div>
            </div>
          )}
        </div>
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="hidden lg:flex w-7 h-7 items-center justify-center rounded-md text-slate-400 hover:text-slate-100 hover:bg-slate-800/70 transition-colors"
          title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          className="lg:hidden w-7 h-7 flex items-center justify-center rounded-md text-slate-400 hover:text-slate-100"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            {!collapsed && (
              <div className="px-2.5 mb-2 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
                {group.label}
              </div>
            )}
            <div className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon;
                const active = activePage === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      onSelectPage(item.id);
                      setMobileOpen(false);
                    }}
                    title={collapsed ? item.title : undefined}
                    className={`w-full flex items-center gap-3 px-2.5 py-2 rounded-lg text-sm font-medium transition-all ${
                      active
                        ? 'bg-blue-500/15 text-blue-300 border border-blue-500/30 shadow-sm'
                        : 'text-slate-400 border border-transparent hover:text-slate-100 hover:bg-slate-800/60'
                    }`}
                  >
                    <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-blue-400' : ''}`} />
                    {!collapsed && <span className="truncate">{item.title}</span>}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {!collapsed && health && (
        <div className="p-4 border-t border-slate-800/80 space-y-2 text-[11px] text-slate-400">
          <div className="flex items-center justify-between">
            <span>Environment</span>
            <StatusBadge status={health.sandbox_mode ? 'Sandbox' : 'Production'} />
          </div>
          <div className="flex items-center justify-between">
            <span>Region</span>
            <span className="font-mono text-slate-300">{health.location}</span>
          </div>
          <div className="truncate font-mono text-[10px] text-slate-500">{health.project_id}</div>
        </div>
      )}
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#080c16] text-slate-100">
      {/* Desktop sidebar */}
      <aside
        className={`hidden lg:block shrink-0 border-r border-slate-800/80 bg-[#0a101f] transition-all duration-200 ${
          collapsed ? 'w-[72px]' : 'w-64'
        }`}
      >
        <div className="sticky top-0 h-screen">{renderNav()}</div>
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-xs" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-64 max-w-[80vw] bg-[#0a101f] border-r border-slate-800 z-10 h-full">
            {renderNav()}
          </aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 px-4 lg:px-8 border-b border-slate-800/80 bg-[#080c16]/85 backdrop-blur-md flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden w-9 h-9 rounded-lg border border-slate-800 flex items-center justify-center text-slate-300"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div className="min-w-0">
              <div className="flex items-center gap-2.5">
                <h1 className="text-base font-semibold text-slate-50 truncate">{meta.title}</h1>
                {activePage === 'executive-bi' && <StatusBadge status="Live" />}
              </div>
              <p className="text-xs text-slate-400 truncate hidden sm:block">{meta.desc}</p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            {health && (
              <span className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-slate-900 border border-slate-800 text-slate-300">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                API Connected
              </span>
            )}
            <button
              onClick={onRefresh}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-900 hover:bg-slate-800 border border-slate-700/70 text-slate-200 transition-colors"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin' : ''}`} />
              <span className="hidden sm:inline">Refresh</span>
            </button>
          </div>
        </header>

        <main className="flex-1 px-4 lg:px-8 py-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
