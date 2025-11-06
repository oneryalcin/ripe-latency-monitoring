"""Overview page showing measurement status and key metrics."""

import streamlit as st
from utils.queries import get_measurement_info, get_ping_data, get_latency_spikes
from datetime import datetime, timezone
import pandas as pd

st.title("📊 Measurement Overview")

# Get measurement info
st.subheader("Active Measurements")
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
        total_records = msm_info["record_count"].sum()
        st.metric("Total Records", f"{int(total_records):,}")

    # Detailed measurement table
    st.subheader("Measurement Details")
    display_df = msm_info.copy()
    display_df["latest_timestamp"] = pd.to_datetime(
        display_df["latest_timestamp"], unit="s"
    )
    display_df = display_df.rename(
        columns={
            "type": "Type",
            "measurement_id": "ID",
            "target": "Target",
            "record_count": "Records",
            "latest_timestamp": "Latest Data",
            "probe_count": "Probes",
            "days_of_data": "Days",
        }
    )

    st.dataframe(
        display_df[["Type", "ID", "Target", "Records", "Latest Data", "Probes", "Days"]],
        use_container_width=True,
        hide_index=True,
    )

except Exception as e:
    st.error(f"Failed to load measurement info: {e}")

# Key metrics
st.subheader("📈 Key Metrics (Last 7 Days)")

try:
    ping_data = get_ping_data(days_back=7)
    spikes = get_latency_spikes(threshold_ms=200, days_back=7)

    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        avg_latency = ping_data["rtt_avg"].mean()
        st.metric("Avg Latency", f"{avg_latency:.2f}ms")

    with col2:
        max_latency = ping_data["rtt_avg"].max()
        st.metric("Max Latency", f"{max_latency:.2f}ms")

    with col3:
        spike_count = len(spikes)
        st.metric("Spikes (>200ms)", spike_count)

    with col4:
        avg_loss = ping_data["packet_loss"].mean()
        st.metric("Avg Packet Loss", f"{avg_loss:.2f}%")

    with col5:
        total_measurements = len(ping_data)
        st.metric("Ping Measurements", f"{total_measurements:,}")

    # Spike distribution
    if len(spikes) > 0:
        st.subheader("Recent Latency Spikes")
        spikes_display = spikes.head(10).copy()
        spikes_display["datetime"] = pd.to_datetime(spikes_display["datetime"])
        st.dataframe(
            spikes_display[
                ["datetime", "probe_id", "target", "rtt_avg", "rtt_max", "packet_loss"]
            ],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("✅ No latency spikes detected in the last 7 days")

except Exception as e:
    st.error(f"Failed to load metrics: {e}")

# Information about the dashboard
st.divider()
st.subheader("ℹ️ About This Dashboard")

st.markdown(
    """
    This dashboard monitors RIPE Atlas measurements from probes in Kosovo, Macedonia, and Albania,
    tracking latency to AWS US regions and analyzing network path changes.

    **Features:**
    - 📈 **Latency Spikes**: Real-time detection of latency anomalies
    - 🌐 **Network Topology**: Visualize traceroute paths and hop sequences
    - 🔗 **Correlation Analysis**: Find when path changes correlate with latency increases
    - 📊 **Historical Trends**: Track latency patterns over time

    **Data:**
    - Updates via `fetch_data.py` (typically hourly)
    - Stored as Parquet files for efficient analysis
    - Measurements refresh automatically when new data arrives

    **Thresholds:**
    - ⚠️ Alert threshold: >200ms latency
    - 📍 Network spike: Path changes during high latency
    """
)
