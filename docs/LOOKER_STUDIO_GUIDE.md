# Looker Studio Executive BI Dashboard Guide

This guide gives exact step-by-step instructions to build a dark navy/blue executive **Google Looker Studio** dashboard on top of your BigQuery Sandbox dataset:

- **Project ID:** `project-b20eba83-ab88-4e8b-b8e`
- **Dataset:** `ecommerce_dw_analytics` (`asia-south1`)
- **SQL Views Script:** [sql/analytics/looker_studio_views.sql](../sql/analytics/looker_studio_views.sql)

## BigQuery Data Sources (3 Views)

| View Name | Grain | Use For |
|---|---|---|
| `vw_looker_orders_bi` | 1 row per order | KPI Scorecards, Monthly Revenue Trend, Order Status Pie Chart, Geographic Revenue |
| `vw_looker_sales_items_bi` | 1 row per order item | Top 10 Products, Category Performance, Product & Category Filters |
| `vw_looker_customer_summary_bi` | 1 row per customer | Top Customers table, Customer Segment Donut (`Repeat` vs `One-Time`) |

---

## Step 1: Connect BigQuery to Looker Studio

1. Open [https://lookerstudio.google.com](https://lookerstudio.google.com) and sign in with `<your-google-account>`.
2. Click **Create → Report**.
3. Choose the **BigQuery** connector.
4. Select:
   - **Project:** `project-b20eba83-ab88-4e8b-b8e`
   - **Dataset:** `ecommerce_dw_analytics`
   - **Table / View:** `vw_looker_orders_bi`
5. Click **Add → Add to Report**.
6. Click **Resource → Manage added data sources → Add a data source** and repeat for:
   - `vw_looker_sales_items_bi`
   - `vw_looker_customer_summary_bi`

---

## Step 2: Apply the Dark Navy / Blue Theme

Open **Theme and layout → Theme → Customize**:

| Setting | Hex Code |
|---|---|
| Report Background | `#0B1120` |
| Component / Card Background | `#111827` |
| Component Border | `#1F2937` (1px solid, 8px radius) |
| Primary Accent (Blue) | `#3B82F6` |
| Secondary Accent (Emerald) | `#10B981` |
| Tertiary Accent (Amber) | `#F59E0B` |
| Alert / Cancelled Accent | `#EF4444` |
| Primary Text | `#E5E7EB` |
| Secondary / Axis Text | `#94A3B8` |
| Grid Lines | `#1E293B` |

Set page canvas size to **16:9 Widescreen (`1280 × 720` or `1440 × 900`)**.

---

## Step 3: Add Global Filters (Top Bar)

Place a compact filter row directly beneath the report header:

1. **Date Range Control** — Default: `Auto` (reads `order_date` automatically on order-grain and item-grain views).
2. **Drop-down List** — Data source: `vw_looker_orders_bi`, Control field: `order_status`.
3. **Drop-down List** — Data source: `vw_looker_sales_items_bi`, Control field: `category`.
4. **Drop-down List** — Data source: `vw_looker_sales_items_bi`, Control field: `product_name`.

> **Cross-view filter note:** `category` and `product_name` filters apply directly to charts using `vw_looker_sales_items_bi`. They do **not** automatically filter order-grain KPIs (`vw_looker_orders_bi`) or customer-grain KPIs (`vw_looker_customer_summary_bi`) unless you create a Looker Studio Blend on `order_id`.

---

## Step 4: Build KPI Scorecards (Row 1)

| Scorecard Title | Data Source | Metric Formula / Field | Format |
|---|---|---|---|
| **Total Revenue** | `vw_looker_orders_bi` | `SUM(net_revenue)` | Currency (USD) |
| **Total Orders** | `vw_looker_orders_bi` | `COUNT_DISTINCT(order_id)` | Number |
| **Average Order Value (AOV)** | `vw_looker_orders_bi` | Calculated field: `SUM(net_revenue) / COUNT_DISTINCT(IF(is_revenue_order = 1, order_id, NULL))` | Currency (USD) |
| **Total Customers** | `vw_looker_customer_summary_bi` | `COUNT_DISTINCT(customer_id)` *(expected: `497`)* | Number |

---

## Step 5: Add Charts (Rows 2–3)

### Row 2
1. **Monthly Revenue Trend** *(Time Series / Combo Line Chart)*
   - Data source: `vw_looker_orders_bi`
   - Dimension: `order_date` (click edit pencil → **Data type → Year Month**)
   - Metric: `SUM(net_revenue)` (Primary line, `#3B82F6`)
   - Optional secondary bar: `COUNT_DISTINCT(order_id)` on right axis (`#10B981`)
2. **Order Status Distribution** *(Donut / Pie Chart)*
   - Data source: `vw_looker_orders_bi`
   - Dimension: `order_status`
   - Metric: `COUNT_DISTINCT(order_id)`
   - Colors: `Completed` `#10B981`, `Shipped` `#3B82F6`, `Processing` `#F59E0B`, `Cancelled` `#EF4444`, `Returned` `#8B5CF6`

### Row 3
3. **Top 10 Products by Revenue** *(Horizontal Bar Chart)*
   - Data source: `vw_looker_sales_items_bi`
   - Dimension: `product_name`
   - Metric: `SUM(net_item_revenue)`
   - Sort: Descending by `SUM(net_item_revenue)`
   - Style → **Bars:** `10`
4. **Revenue by Category** *(Vertical Bar Chart)*
   - Data source: `vw_looker_sales_items_bi`
   - Dimension: `category`
   - Metric: `SUM(net_item_revenue)`

### Row 4 (Customer Analytics)
5. **Customer Segment Breakdown** *(Donut Chart)*
   - Data source: `vw_looker_customer_summary_bi`
   - Dimension: `customer_segment` (`Repeat` vs `One-Time`)
   - Metric: `COUNT_DISTINCT(customer_id)`
6. **Top Customers by Lifetime Revenue** *(Table with Heatbar)*
   - Data source: `vw_looker_customer_summary_bi`
   - Dimensions: `customer_name`, `country`, `city`
   - Metrics: `total_orders`, `lifetime_revenue`, `avg_order_value`
   - Sort: Descending by `lifetime_revenue`, Rows per page: `10`

---

## Status Note

- The SQL script for all 3 BigQuery views (`vw_looker_orders_bi`, `vw_looker_sales_items_bi`, `vw_looker_customer_summary_bi`) is prepared locally in [sql/analytics/looker_studio_views.sql](../sql/analytics/looker_studio_views.sql) and has **not** yet been deployed to BigQuery.
- Browser automation is unavailable because Chrome remote debugging (`DevToolsActivePort`) is not enabled on this machine, so the visual Looker Studio report canvas itself needs to be created manually in the Looker Studio UI using the steps above.
