# ============================================================
# CONSUMER BEHAVIOR SHIFT & LOCAL BRANDS ANALYTICS DASHBOARD
# Senior FMCG Data Analyst | MENA Region
# Single-Cell Google Colab Script — Run & Download
# ============================================================

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from IPython.display import display, HTML

# ─────────────────────────────────────────────
# STEP 1: GENERATE REALISTIC MARKET SHIFT DATA
# ─────────────────────────────────────────────
np.random.seed(42)

START_DATE = "2023-01-01"
END_DATE   = "2025-12-31"
N_ROWS     = 15_000
SHIFT_DATE = pd.Timestamp("2023-10-01")

CATEGORIES = ["Carbonated Drinks", "Coffee", "Snacks", "Detergents"]

# Revenue & units benchmarks per category (Global baseline)
CAT_CONFIG = {
    "Carbonated Drinks": {"rev_mean": 420,  "rev_std": 80,  "units_mean": 55,  "units_std": 12},
    "Coffee":            {"rev_mean": 560,  "rev_std": 110, "units_mean": 35,  "units_std": 8},
    "Snacks":            {"rev_mean": 310,  "rev_std": 70,  "units_mean": 80,  "units_std": 18},
    "Detergents":        {"rev_mean": 380,  "rev_std": 90,  "units_mean": 45,  "units_std": 10},
}

all_dates = pd.date_range(START_DATE, END_DATE, freq="D")

rows = []
for _ in range(N_ROWS):
    txn_date = pd.Timestamp(np.random.choice(all_dates))
    category = np.random.choice(CATEGORIES)
    cfg      = CAT_CONFIG[category]

    pre_shift = txn_date < SHIFT_DATE

    # ── Brand selection probability ──
    if pre_shift:
        # Global dominates 80 %
        brand = np.random.choice(
            ["Global Brand", "Local Alternative"],
            p=[0.80, 0.20]
        )
    else:
        # Post-shift: Local spikes, Global collapses
        # Ramp: months after shift affect probability
        months_after = (txn_date.year - SHIFT_DATE.year) * 12 + (txn_date.month - SHIFT_DATE.month)
        local_prob   = min(0.30 + months_after * 0.04, 0.82)   # grows to ~82 % by late 2025
        brand        = np.random.choice(
            ["Global Brand", "Local Alternative"],
            p=[1 - local_prob, local_prob]
        )

    # ── Revenue & units modifiers ──
    if brand == "Global Brand":
        if pre_shift:
            rev_mult   = 1.0
            units_mult = 1.0
        else:
            # Massive drop post-shift (60–70 %)
            rev_mult   = np.random.uniform(0.30, 0.40)
            units_mult = np.random.uniform(0.30, 0.40)
    else:  # Local Alternative
        if pre_shift:
            rev_mult   = np.random.uniform(0.35, 0.55)   # lower price-point
            units_mult = np.random.uniform(0.40, 0.60)
        else:
            # Exponential growth
            months_after = max(
                (txn_date.year - SHIFT_DATE.year) * 12 + (txn_date.month - SHIFT_DATE.month), 0
            )
            rev_mult   = np.random.uniform(1.0, 1.0 + months_after * 0.06)
            units_mult = np.random.uniform(1.0, 1.0 + months_after * 0.07)

    revenue    = max(round(np.random.normal(cfg["rev_mean"], cfg["rev_std"]) * rev_mult, 2), 10.0)
    units_sold = max(int(np.random.normal(cfg["units_mean"], cfg["units_std"]) * units_mult), 1)

    rows.append({
        "Transaction_Date": txn_date,
        "Category":         category,
        "Brand_Origin":     brand,
        "Revenue_EGP":      revenue,
        "Units_Sold":       units_sold,
    })

df = pd.DataFrame(rows)
df["Transaction_Date"] = pd.to_datetime(df["Transaction_Date"])
df["YearMonth"]        = df["Transaction_Date"].dt.to_period("M").dt.to_timestamp()
df["Year"]             = df["Transaction_Date"].dt.year

print(f"✅ Dataset generated: {len(df):,} rows | {df['Transaction_Date'].min().date()} → {df['Transaction_Date'].max().date()}")
print(df.groupby("Brand_Origin")["Revenue_EGP"].sum().apply(lambda x: f"EGP {x:,.0f}"))


# ─────────────────────────────────────────────
# STEP 2: CALCULATE KPIs
# ─────────────────────────────────────────────

# KPI 1 — Total Revenue
total_revenue = df["Revenue_EGP"].sum()

# KPI 2 — Local Brand Market Share % (Oct 2023 → Dec 2025)
post_shift_df    = df[df["Transaction_Date"] >= SHIFT_DATE]
post_total_rev   = post_shift_df["Revenue_EGP"].sum()
post_local_rev   = post_shift_df[post_shift_df["Brand_Origin"] == "Local Alternative"]["Revenue_EGP"].sum()
local_mkt_share  = (post_local_rev / post_total_rev * 100) if post_total_rev > 0 else 0

# KPI 3 — Local Brands Revenue Growth % (2023 vs 2024)
local_df         = df[df["Brand_Origin"] == "Local Alternative"]
local_rev_2023   = local_df[local_df["Year"] == 2023]["Revenue_EGP"].sum()
local_rev_2024   = local_df[local_df["Year"] == 2024]["Revenue_EGP"].sum()
local_rev_growth = ((local_rev_2024 - local_rev_2023) / local_rev_2023 * 100) if local_rev_2023 > 0 else 0

print(f"\n📊 KPI Summary")
print(f"  Total Revenue          : EGP {total_revenue:,.0f}")
print(f"  Local Mkt Share (Post) : {local_mkt_share:.1f}%")
print(f"  Local Revenue Growth   : {local_rev_growth:.1f}% (2023→2024)")


# ─────────────────────────────────────────────
# STEP 3: CREATE 3 INDEPENDENT PLOTLY FIGURES
# ─────────────────────────────────────────────

EMERALD   = "#10b981"   # Local Alternative
SLATE     = "#64748b"   # Global Brand
BG_PAPER  = "#ffffff"
BG_PLOT   = "#f8fafc"
FONT_CLR  = "#1e293b"
GRID_CLR  = "#e2e8f0"

BASE_LAYOUT = dict(
    paper_bgcolor = BG_PAPER,
    plot_bgcolor  = BG_PLOT,
    font          = dict(family="Inter, Segoe UI, sans-serif", color=FONT_CLR, size=13),
    margin        = dict(l=50, r=30, t=60, b=50),
    legend        = dict(bgcolor="rgba(0,0,0,0)", borderwidth=0),
)

# ── Figure 1: Monthly Revenue Trend ──────────────────────────
monthly = (
    df.groupby(["YearMonth", "Brand_Origin"])["Revenue_EGP"]
    .sum()
    .reset_index()
    .sort_values("YearMonth")
)

fig_trend = go.Figure()

for brand, color, dash in [
    ("Global Brand",      SLATE,   "dot"),
    ("Local Alternative", EMERALD, "solid"),
]:
    subset = monthly[monthly["Brand_Origin"] == brand]
    fig_trend.add_trace(go.Scatter(
        x    = subset["YearMonth"],
        y    = subset["Revenue_EGP"],
        name = brand,
        mode = "lines+markers",
        line = dict(color=color, width=2.5, dash=dash),
        marker= dict(size=5),
        hovertemplate="<b>%{x|%b %Y}</b><br>Revenue: EGP %{y:,.0f}<extra>" + brand + "</extra>",
    ))

# Shift annotation
fig_trend.add_vline(
    x           = SHIFT_DATE.timestamp() * 1000,
    line_width  = 2,
    line_dash   = "dash",
    line_color  = "#ef4444",
    annotation_text      = "⚡ The Shift — Oct 2023",
    annotation_position  = "top right",
    annotation_font_color= "#ef4444",
    annotation_font_size = 11,
)

fig_trend.update_layout(
    **BASE_LAYOUT,
    title = dict(text="Monthly Revenue Shift: Global vs. Local Brands", font=dict(size=16, color=FONT_CLR)),
    xaxis = dict(title="Month", showgrid=True, gridcolor=GRID_CLR, zeroline=False),
    yaxis = dict(title="Revenue (EGP)", showgrid=True, gridcolor=GRID_CLR, zeroline=False,
                 tickformat=",.0f"),
    hovermode="x unified",
)

# ── Figure 2: Post-Shift Market Share Donut ───────────────────
share_data = (
    post_shift_df.groupby("Brand_Origin")["Revenue_EGP"]
    .sum()
    .reset_index()
)

fig_share = go.Figure(go.Pie(
    labels    = share_data["Brand_Origin"],
    values    = share_data["Revenue_EGP"],
    hole      = 0.5,
    marker    = dict(colors=[SLATE if b == "Global Brand" else EMERALD
                              for b in share_data["Brand_Origin"]],
                     line=dict(color="#ffffff", width=2)),
    textinfo  = "label+percent",
    textfont  = dict(size=12),
    hovertemplate="<b>%{label}</b><br>Revenue: EGP %{value:,.0f}<br>Share: %{percent}<extra></extra>",
))

fig_share.update_layout(
    **BASE_LAYOUT,
    title = dict(text="Post-Shift Market Share (Oct 2023 – Dec 2025)", font=dict(size=15, color=FONT_CLR)),
    showlegend=True,
    annotations=[dict(
        text      = f"<b>{local_mkt_share:.0f}%</b><br>Local",
        x=0.5, y=0.5,
        font_size = 18,
        font_color= EMERALD,
        showarrow = False,
    )],
)

# ── Figure 3: Local Revenue by Category ──────────────────────
cat_data = (
    df[df["Brand_Origin"] == "Local Alternative"]
    .groupby("Category")["Revenue_EGP"]
    .sum()
    .reset_index()
    .sort_values("Revenue_EGP", ascending=True)
)

fig_category = go.Figure(go.Bar(
    x           = cat_data["Revenue_EGP"],
    y           = cat_data["Category"],
    orientation = "h",
    marker      = dict(
        color      = cat_data["Revenue_EGP"],
        colorscale = [[0, "#6ee7b7"], [1, "#059669"]],
        line       = dict(width=0),
    ),
    text        = cat_data["Revenue_EGP"].apply(lambda v: f"EGP {v:,.0f}"),
    textposition= "outside",
    hovertemplate="<b>%{y}</b><br>Revenue: EGP %{x:,.0f}<extra></extra>",
))

_cat_layout = {**BASE_LAYOUT, "margin": dict(l=30, r=120, t=60, b=50)}
fig_category.update_layout(
    **_cat_layout,
    title  = dict(text="Local Brands Revenue by Category", font=dict(size=15, color=FONT_CLR)),
    xaxis  = dict(title="Total Revenue (EGP)", showgrid=True, gridcolor=GRID_CLR, zeroline=False,
                  tickformat=",.0f"),
    yaxis  = dict(title="", showgrid=False),
)

print("✅ All 3 Plotly figures created successfully.")


# ─────────────────────────────────────────────
# STEP 4: BUILD PURE HTML/CSS DASHBOARD
# ─────────────────────────────────────────────

trend_html    = fig_trend.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True})
share_html    = fig_share.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True})
category_html = fig_category.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True})

# Format KPI values
total_rev_fmt   = f"EGP {total_revenue:,.0f}"
mkt_share_fmt   = f"{local_mkt_share:.1f}%"
rev_growth_fmt  = f"+{local_rev_growth:.1f}%"

dashboard_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Consumer Behavior Shift Dashboard — MENA FMCG</title>
  <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

    body {{
      font-family: "Inter", "Segoe UI", sans-serif;
      background: #f1f5f9;
      color: #1e293b;
      min-height: 100vh;
      padding: 32px 24px;
    }}

    /* ── Header ── */
    .header {{
      text-align: center;
      margin-bottom: 32px;
    }}
    .header h1 {{
      font-size: 1.75rem;
      font-weight: 700;
      color: #0f172a;
      letter-spacing: -0.5px;
    }}
    .header p {{
      margin-top: 6px;
      font-size: 0.9rem;
      color: #64748b;
    }}
    .badge {{
      display: inline-block;
      background: #ecfdf5;
      color: #059669;
      border: 1px solid #6ee7b7;
      border-radius: 99px;
      padding: 3px 12px;
      font-size: 0.78rem;
      font-weight: 600;
      margin-top: 10px;
    }}

    /* ── KPI Cards ── */
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 20px;
      margin-bottom: 24px;
    }}
    .kpi-card {{
      background: #ffffff;
      border-radius: 14px;
      padding: 24px 28px;
      box-shadow: 0 1px 3px rgba(0,0,0,.06), 0 4px 16px rgba(0,0,0,.04);
      display: flex;
      flex-direction: column;
      gap: 8px;
      border-top: 4px solid #e2e8f0;
      transition: transform .15s ease;
    }}
    .kpi-card:hover {{ transform: translateY(-2px); }}
    .kpi-card.green {{ border-top-color: #10b981; }}
    .kpi-card.blue  {{ border-top-color: #3b82f6; }}

    .kpi-label {{
      font-size: 0.78rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: .7px;
      color: #94a3b8;
    }}
    .kpi-value {{
      font-size: 1.9rem;
      font-weight: 700;
      color: #0f172a;
      line-height: 1.1;
    }}
    .kpi-value.highlight-green {{ color: #059669; }}
    .kpi-sub {{
      font-size: 0.8rem;
      color: #64748b;
    }}

    /* ── Chart Cards ── */
    .chart-card {{
      background: #ffffff;
      border-radius: 14px;
      padding: 20px;
      box-shadow: 0 1px 3px rgba(0,0,0,.06), 0 4px 16px rgba(0,0,0,.04);
    }}

    /* ── Layout rows ── */
    .row-full   {{ margin-bottom: 24px; }}
    .row-half   {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 20px;
      margin-bottom: 24px;
    }}

    /* ── Footer ── */
    .footer {{
      text-align: center;
      font-size: 0.78rem;
      color: #94a3b8;
      margin-top: 12px;
    }}

    @media (max-width: 900px) {{
      .kpi-grid  {{ grid-template-columns: 1fr; }}
      .row-half  {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>

  <!-- Header -->
  <div class="header">
    <h1>🛒 Consumer Behavior Shift &amp; Local Brands Analytics</h1>
    <p>MENA Region · Supermarket Chain · Jan 2023 – Dec 2025</p>
    <span class="badge">⚡ Market Shift Detected: October 2023</span>
  </div>

  <!-- KPI Cards -->
  <div class="kpi-grid">
    <div class="kpi-card blue">
      <div class="kpi-label">Total Revenue (3 Years)</div>
      <div class="kpi-value">{total_rev_fmt}</div>
      <div class="kpi-sub">All categories · All brands</div>
    </div>
    <div class="kpi-card green">
      <div class="kpi-label">Local Brands Market Share</div>
      <div class="kpi-value highlight-green">{mkt_share_fmt}</div>
      <div class="kpi-sub">Oct 2023 → Dec 2025 post-shift period</div>
    </div>
    <div class="kpi-card green">
      <div class="kpi-label">Local Revenue Growth</div>
      <div class="kpi-value highlight-green">{rev_growth_fmt}</div>
      <div class="kpi-sub">2023 baseline vs. 2024 performance</div>
    </div>
  </div>

  <!-- Trend Chart (full width) -->
  <div class="row-full">
    <div class="chart-card">
      {trend_html}
    </div>
  </div>

  <!-- Donut + Bar (side by side) -->
  <div class="row-half">
    <div class="chart-card">
      {share_html}
    </div>
    <div class="chart-card">
      {category_html}
    </div>
  </div>

  <div class="footer">
    Generated by Senior FMCG Data Analyst · MENA Region · Powered by Python &amp; Plotly
  </div>

</body>
</html>"""

print("✅ HTML dashboard template built.")


# ─────────────────────────────────────────────
# STEP 5: EXPORT & AUTO-DOWNLOAD
# ─────────────────────────────────────────────

OUTPUT_FILE = "Local_Brands_Shift_Dashboard.html"

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write(dashboard_html)

print(f"✅ Dashboard saved to: {OUTPUT_FILE}")
print("⬇️  Triggering download…")

# Auto-download in Google Colab
try:
    from google.colab import files
    files.download(OUTPUT_FILE)
    print("✅ Download triggered successfully.")
except ImportError:
    print("ℹ️  Not running in Colab — file saved locally as:", OUTPUT_FILE)

# ── Optional: render inline in Colab notebook ──
display(HTML(f"""
<div style="
  background:#ecfdf5;border:1px solid #6ee7b7;border-radius:10px;
  padding:16px 20px;font-family:Inter,sans-serif;color:#065f46;margin-top:12px;">
  <b>🎉 Dashboard Ready!</b><br>
  File <code>{OUTPUT_FILE}</code> has been saved and download triggered.<br>
  Open the downloaded file in any browser for the full interactive experience.
</div>
"""))
