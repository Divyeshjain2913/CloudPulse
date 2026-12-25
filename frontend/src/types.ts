export type PageId =
  | 'executive-bi'
  | 'overview'
  | 'business-analytics'
  | 'data-explorer'
  | 'data-quality'
  | 'etl-monitoring'
  | 'pipeline-controls';

export interface HealthResponse {
  status: string;
  project_id: string;
  location: string;
  bigquery_dataset: string;
  analytics_dataset: string;
  data_mode: string;
  storage_mode: string;
  sandbox_mode: boolean;
  warehouse_exists: boolean;
}

export interface PipelineRun {
  run_id: string;
  started_at: string;
  finished_at: string;
  duration_seconds: number;
  status: string;
  storage_mode: string;
  data_mode: string;
  records_extracted: number;
  records_valid: number;
  records_rejected: number;
  records_duplicates: number;
  records_missing_values: number;
  records_invalid_fks: number;
  records_inserted: number;
  records_updated: number;
  error_message: string;
  notes?: string;
}

export interface OverviewResponse {
  has_data: boolean;
  source?: string;
  kpis: {
    total_revenue: number;
    total_orders: number;
    revenue_orders: number;
    avg_order_value: number;
    total_customers: number;
    total_products: number;
    latest_pipeline_status: string;
  } | null;
  monthly: { year_month: string; orders: number; revenue: number }[];
  categories: { category: string; units_sold: number; revenue: number }[];
  recent_runs: PipelineRun[];
}

export interface ExecutiveBIResponse {
  source: string;
  location: string;
  sandbox_mode: boolean;
  cached_at: number;
  filters: {
    min_date: string;
    max_date: string;
    countries: string[];
    statuses: string[];
    categories: string[];
  };
  kpis: {
    total_revenue: number;
    total_orders: number;
    revenue_orders: number;
    avg_order_value: number;
    total_customers: number;
  };
  monthly: { year_month: string; revenue: number; orders: number }[];
  by_status: { order_status: string; orders: number }[];
  by_category: { category: string; revenue: number; units: number }[];
  top_products: { product_name: string; revenue: number; units: number }[];
  by_country: { country: string; revenue: number; orders: number }[];
  segments: { customer_segment: string; customers: number }[];
  top_customers: {
    customer_name: string;
    country: string;
    city: string;
    customer_segment: string;
    total_orders: number;
    revenue_orders: number;
    lifetime_revenue: number;
    avg_order_value: number;
  }[];
}

export interface BusinessAnalyticsResponse {
  source: string;
  monthly: { year_month: string; orders: number; revenue: number }[];
  status_dist: { order_status: string; orders: number; order_value: number }[];
  top_products: { product_name: string; category: string; units: number; revenue: number }[];
  categories: { category: string; units: number; revenue: number }[];
  geography: { country: string; city: string; customers: number; orders: number; revenue: number }[];
  payments: { payment_method: string; orders: number; revenue: number }[];
  retention: { year_month: string; new_customers: number; repeat_customers: number }[];
  top_customers: {
    customer_id: string;
    full_name: string;
    country: string;
    city: string;
    orders: number;
    total_spent: number;
    avg_order_spend: number;
  }[];
}

export interface DataQualityResponse {
  has_report: boolean;
  report?: {
    run_id: string;
    generated_at: string;
    summary: {
      total_input: number;
      valid_records: number;
      rejected_records: number;
      duplicate_records: number;
      missing_values: number;
      invalid_foreign_keys: number;
      validity_rate_pct: number;
    };
    datasets: Record<
      string,
      {
        total_input: number;
        valid_records: number;
        rejected_records: number;
        duplicate_records: number;
        missing_values: number;
        invalid_foreign_keys: number;
        invalid_values: number;
        rejection_reasons: Record<string, number>;
      }
    >;
  };
  rejected?: Record<string, Record<string, unknown>[]>;
}

export interface ExplorerResponse {
  columns: string[];
  rows: Record<string, unknown>[];
  total: number;
  page?: number;
  page_size?: number;
  filter_col: string | null;
  filter_options: string[];
}
