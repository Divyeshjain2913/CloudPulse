import type {
  BusinessAnalyticsResponse,
  DataQualityResponse,
  ExecutiveBIResponse,
  ExplorerResponse,
  HealthResponse,
  OverviewResponse,
  PipelineRun,
} from './types';

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthResponse>('/api/health'),
  overview: () => request<OverviewResponse>('/api/overview'),
  executiveBI: (params?: {
    start_date?: string;
    end_date?: string;
    countries?: string[];
    statuses?: string[];
    categories?: string[];
    refresh?: boolean;
  }) => {
    const q = new URLSearchParams();
    if (params?.start_date) q.set('start_date', params.start_date);
    if (params?.end_date) q.set('end_date', params.end_date);
    params?.countries?.forEach((c) => q.append('countries', c));
    params?.statuses?.forEach((s) => q.append('statuses', s));
    params?.categories?.forEach((c) => q.append('categories', c));
    if (params?.refresh) q.set('refresh', 'true');
    const qs = q.toString();
    return request<ExecutiveBIResponse>(`/api/executive-bi${qs ? `?${qs}` : ''}`);
  },
  businessAnalytics: () => request<BusinessAnalyticsResponse>('/api/business-analytics'),
  dataQuality: () => request<DataQualityResponse>('/api/data-quality'),
  etlHistory: (limit = 50) =>
    request<{ total_runs: number; successful_runs: number; runs: PipelineRun[] }>(
      `/api/etl-history?limit=${limit}`
    ),
  explorer: (dataset: string, search: string, filterValue: string, page: number, pageSize: number) => {
    const q = new URLSearchParams({
      search,
      filter_value: filterValue,
      page: String(page),
      page_size: String(pageSize),
    });
    return request<ExplorerResponse>(`/api/explorer/${dataset}?${q.toString()}`);
  },
  generateData: (payload: {
    customers: number;
    products: number;
    orders: number;
    seed: number;
    error_rate: number;
  }) =>
    request<{
      status: string;
      customers: number;
      products: number;
      orders: number;
      order_items: number;
      injected_issues: number;
    }>('/api/controls/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  validateOnly: () =>
    request<{
      status: string;
      datasets: {
        dataset: string;
        total_input: number;
        valid_records: number;
        rejected_records: number;
        duplicate_records: number;
        missing_values: number;
        invalid_foreign_keys: number;
      }[];
    }>('/api/controls/validate', { method: 'POST' }),
  runLocalEtl: () =>
    request<{ status: string; run: PipelineRun }>('/api/controls/run-etl', { method: 'POST' }),
  testBigQuery: () =>
    request<{
      connected: boolean;
      project_id: string;
      dataset_count?: number;
      datasets?: string[];
      sandbox_mode?: boolean;
      error?: string;
    }>('/api/controls/test-bigquery'),
  refreshCache: () =>
    request<{ status: string; message: string }>('/api/controls/refresh-cache', { method: 'POST' }),
};

export const fmtCurrency = (v: number) =>
  new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(v || 0);

export const fmtCompactCurrency = (v: number) =>
  new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(v || 0);

export const fmtInt = (v: number) => new Intl.NumberFormat('en-US').format(v || 0);
