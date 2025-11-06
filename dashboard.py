#!/usr/bin/env python3
"""
RIPE Atlas Network Monitoring Dashboard
Analytics for call center latency spikes and network path changes
"""

import streamlit as st
from pathlib import Path
from utils.queries import get_measurement_info

# Page config
st.set_page_config(
    page_title="RIPE Atlas Monitoring",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Sidebar info
st.sidebar.title("📊 RIPE Atlas Monitoring")
st.sidebar.info(
    """
    ### Network Monitoring Dashboard
    Latency spike detection and path change correlation.

    **Measurements:**
    - 2 Ping (US-East-1, US-East-2)
    - 2 Traceroute (US-East-1, US-East-2)
    - 1 HTTP (Leesburg VA)

    **Data Source:** Parquet files in `data/` directory
    """
)

# Check if data exists
data_dir = Path("data")
data_files = list(data_dir.glob("**/*.parquet")) if data_dir.exists() else []

if not data_files:
    st.error("❌ No data found!")
    st.write("Run this to fetch measurements:")
    st.code("uv run fetch_data.py")
    st.stop()

# Main content
st.title("🌐 RIPE Atlas Monitoring Dashboard")

st.markdown("""
This dashboard provides real-time analysis of network measurements from RIPE Atlas probes
monitoring call centers in Kosovo, Macedonia, and Albania connecting to AWS US regions.

**Key Features:**
- 📈 **Latency Spike Detection** - Automatic alerts for latency > 200ms
- 🌐 **Network Topology** - Visualize traceroute paths and hop sequences
- 🔗 **Correlation Analysis** - Find when spikes correlate with path changes
- 📊 **Historical Trends** - Track performance patterns over time

**Navigate using the sidebar pages:**
""")

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.info("📈 [Latency](./Latency_Spikes) Analyze spike patterns")

with col2:
    st.info("🌐 [Topology](./Network_Topology) View network paths")

with col3:
    st.info("🔗 [Correlation](./Correlation_Analysis) Spike-path links")

with col4:
    st.info("📊 [Trends](./Historical_Trends) Performance over time")

with col5:
    st.info("ℹ️ [Details](#about)")

# Quick stats
st.divider()
st.subheader("📊 Dashboard Status")

try:
    msm_info = get_measurement_info()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        ping_count = len(msm_info[msm_info["type"] == "ping"])
        st.metric("Ping Measurements", ping_count)

    with col2:
        tr_count = len(msm_info[msm_info["type"] == "traceroute"])
        st.metric("Traceroute Measurements", tr_count)

    with col3:
        http_count = len(msm_info[msm_info["type"] == "http"])
        st.metric("HTTP Measurements", http_count)

    with col4:
        total_records = int(msm_info["record_count"].sum())
        st.metric("Total Records", f"{total_records:,}")

except Exception as e:
    st.warning(f"Could not load status: {e}")

st.divider()
st.markdown("""
### ℹ️ About This Dashboard

This is a multi-page Streamlit application for analyzing RIPE Atlas network measurements.

**Use the sidebar to navigate to different analysis pages:**
- **Overview**: See all active measurements and key metrics
- **Latency Spikes**: Detect and analyze latency anomalies
- **Network Topology**: Visualize traceroute paths and changes
- **Correlation**: Understand when spikes coincide with path changes
- **Trends**: Track historical patterns and anomalies

**Data is stored in Parquet format** for efficient analysis and can be updated with:
```bash
uv run fetch_data.py
```
""")
