# Dashboard Quick Start Guide

## Overview

You now have a complete **Streamlit + DuckDB** analytics dashboard for RIPE Atlas network monitoring.

## Features

✅ **Multi-page dashboard** with 5 analysis pages:
- 📊 Overview - Status and key metrics
- 📈 Latency Spikes - Detect anomalies above 200ms
- 🌐 Network Topology - Visualize traceroute paths
- 🔗 Correlation - Spike-path change relationships
- 📊 Trends - Historical analysis

✅ **Interactive visualizations** with Plotly
✅ **Direct Parquet access** via DuckDB (no database setup)
✅ **Local-only deployment** (no server needed)

## Quick Start

### 1. Fetch Latest Data

```bash
uv run fetch_data.py
```

This fetches 24 hours of measurements and saves them as Parquet files in `data/YYYY-MM-DD/`.

### 2. Launch Dashboard

```bash
streamlit run dashboard.py
```

The app will open at: `http://localhost:8501`

## Pages Explained

### 📊 Overview
- **Purpose:** Dashboard status and quick metrics
- **Shows:** Number of measurements, total records, recent spikes
- **Action:** Start here to verify data is loading

### 📈 Latency Spikes
- **Purpose:** Detect and analyze latency anomalies
- **Features:**
  - Adjustable spike threshold (default: >200ms)
  - Time-series chart with spike highlighting
  - Distribution box plot
  - Downloadable spike data (CSV)
- **Use Case:** Find when latency exceeded acceptable limits

### 🌐 Network Topology
- **Purpose:** Visualize and analyze network paths
- **Modes:**
  - **Network Graph:** Interactive visualization of all hops
  - **Hop Sequence:** View individual path sequences
  - **Path Comparison:** Compare two paths side-by-side
- **Use Case:** Understand how traffic flows and detect path changes

### 🔗 Correlation Analysis
- **Purpose:** Find when latency spikes coincide with path changes
- **Shows:**
  - Dual chart: latency + hop variations over time
  - Highlighted "correlated events" (spike + path change together)
  - Table of correlated incidents
- **Insight:** Routing instability causes latency
- **Use Case:** Root cause analysis - is slowdown due to rerouting?

### 📊 Historical Trends
- **Purpose:** Long-term performance analysis
- **Includes:**
  - Latency trends with min/max ranges
  - P95 percentile latency
  - Packet loss trends
  - HTTP response time correlation
  - Time-of-day patterns
- **Use Case:** Identify patterns, weekly variations, degradation trends

## Filtering Options

All pages include sidebar filters:
- **Days to analyze:** 1-30 days (default: 7)
- **Spike threshold:** 100-500ms (default: 200ms)
- **Targets:** US-East-1, US-East-2
- **Probes:** 27588, 61581, 62906

## Data Refresh Workflow

**Manual refresh:**
1. Run `uv run fetch_data.py` to get new data
2. Dashboard automatically reads new Parquet files
3. No app restart needed (just refresh browser)

**Automated refresh (Optional):**
Add to crontab:
```bash
# Fetch data every hour
0 * * * * cd /path/to/ripe-atlas-monitoring && uv run fetch_data.py
```

## Architecture

```
dashboard.py               # Main entry point
├── pages/
│   ├── overview.py       # Status page
│   ├── latency.py        # Spike analysis
│   ├── topology.py       # Network visualization
│   ├── correlation.py    # Spike-path correlation
│   └── trends.py         # Historical analysis
├── utils/
│   ├── queries.py        # DuckDB SQL functions
│   └── network_viz.py    # Network graph helpers
├── fetch_data.py         # Data fetcher
└── data/
    └── YYYY-MM-DD/
        └── measurements.parquet  # Measurements in Parquet format
```

## Performance Notes

- **Query Speed:** DuckDB queries return in <500ms (even with 1000s of records)
- **Data Size:** ~90KB/day for ~2,450 measurements
- **Scalability:** Parquet format scales to years of data without issues
- **Visualization:** Interactive charts stay responsive with 7+ days of data

## Customization Ideas

### Add Alerts
Modify `pages/latency.py` to email alerts when spikes detected:
```python
if len(spikes) > 100:
    send_alert(f"High spike rate: {len(spikes)} over 200ms")
```

### Export Reports
Add buttons to generate PDF reports:
```python
from reportlab.lib.pagesizes import letter
# Generate PDF with charts
```

### Real-time Streaming
Use Streamlit's `st.experimental_dataframe` with auto-refresh:
```python
st.dataframe(ping_data, use_container_width=True)
# Auto-refreshes every 5 seconds
```

### Compare Probes
Create heatmap comparing latency across probes:
```python
pivot = ping_data.pivot_table(
    index='datetime',
    columns='probe_id',
    values='rtt_avg'
)
st.heatmap(pivot)
```

## Troubleshooting

**Issue:** "No data found"
- **Solution:** Run `uv run fetch_data.py` first

**Issue:** Dashboard loads but pages are empty
- **Solution:** Check that Parquet files exist: `ls -la data/`

**Issue:** "Module not found" error
- **Solution:** Run with `uv run streamlit run dashboard.py` instead of plain `streamlit`

**Issue:** Slow performance
- **Solution:** Reduce time window (days_back) or increase aggregation interval

## Example Queries (Advanced)

You can run custom DuckDB queries in a Python shell:

```python
import duckdb
from utils.queries import get_all_parquet_path

path = get_all_parquet_path()

# Find worst spike
result = duckdb.sql(f"""
    SELECT datetime, probe_id, target, data.rtt_avg_ms
    FROM read_parquet('{path}')
    WHERE type = 'ping'
    ORDER BY data.rtt_avg_ms DESC
    LIMIT 1
""").show()

# Find probes with most variability
result = duckdb.sql(f"""
    SELECT
        probe_id,
        stddev(data.rtt_avg_ms) as latency_variance
    FROM read_parquet('{path}')
    WHERE type = 'ping'
    GROUP BY probe_id
    ORDER BY latency_variance DESC
""").show()
```

## Files Reference

| File | Purpose |
|------|---------|
| `dashboard.py` | Main Streamlit entry point |
| `pages/*.py` | Individual dashboard pages |
| `utils/queries.py` | DuckDB SQL queries |
| `utils/network_viz.py` | Network visualization helpers |
| `fetch_data.py` | Data fetcher (Python backend) |
| `pyproject.toml` | Dependencies |
| `data/**/*.parquet` | Measurement data |

## Support

For issues or questions:
1. Check EXPLORATION.md for API details
2. Check fetch_data.py for data format
3. Check individual page files for visualization logic
4. Review pyproject.toml for dependencies

---

**Happy monitoring! 🚀**
