"""Latency spikes page with detection and analysis."""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from utils.queries import get_ping_data, get_latency_spikes
import pandas as pd
from datetime import timedelta

st.title("📈 Latency Spikes Analysis")

# Sidebar filters
st.sidebar.subheader("Filters")
days_back = st.sidebar.slider("Days to analyze", 1, 30, 7)
threshold_ms = st.sidebar.slider("Spike threshold (ms)", 100, 500, 200, 10)
targets = st.sidebar.multiselect(
    "Targets",
    ["US-East-1", "US-East-2"],
    default=["US-East-1", "US-East-2"],
)
probes = st.sidebar.multiselect(
    "Probes",
    [27588, 61581, 62906],
    default=[27588, 61581, 62906],
)

# Get data
try:
    ping_data = get_ping_data(days_back=days_back, probe_ids=probes)
    spikes = get_latency_spikes(threshold_ms=threshold_ms, days_back=days_back)

    # Filter by target
    ping_data = ping_data[ping_data["target"].isin(targets)]
    spikes = spikes[spikes["target"].isin(targets)]

    # Convert datetime
    ping_data["datetime"] = pd.to_datetime(ping_data["datetime"])
    spikes["datetime"] = pd.to_datetime(spikes["datetime"])

    # Main chart: Latency over time
    st.subheader(f"Latency Timeline (Threshold: {threshold_ms}ms)")

    fig = px.line(
        ping_data,
        x="datetime",
        y="rtt_avg",
        color="target",
        markers=True,
        labels={"rtt_avg": "Latency (ms)", "datetime": "Time", "target": "Target"},
        title="Ping Latency Over Time",
    )

    # Add threshold line
    fig.add_hline(
        y=threshold_ms,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Spike Threshold ({threshold_ms}ms)",
        annotation_position="right",
    )

    # Highlight spikes
    if len(spikes) > 0:
        fig.add_scatter(
            x=spikes["datetime"],
            y=spikes["rtt_avg"],
            mode="markers",
            marker=dict(
                size=8,
                color="red",
                symbol="diamond",
                line=dict(color="darkred", width=2),
            ),
            name="Spike",
            hovertemplate="<b>SPIKE</b><br>Time: %{x}<br>Latency: %{y:.2f}ms<extra></extra>",
        )

    fig.update_layout(
        hovermode="x unified",
        height=500,
        showlegend=True,
    )

    st.plotly_chart(fig, use_container_width=True)

    # Spike statistics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total_measurements = len(ping_data)
        st.metric("Total Measurements", total_measurements)

    with col2:
        spike_count = len(spikes)
        spike_pct = (spike_count / total_measurements * 100) if total_measurements > 0 else 0
        st.metric("Spikes", f"{spike_count} ({spike_pct:.1f}%)")

    with col3:
        avg_latency = ping_data["rtt_avg"].mean()
        st.metric("Avg Latency", f"{avg_latency:.2f}ms")

    with col4:
        max_latency = ping_data["rtt_avg"].max()
        st.metric("Max Latency", f"{max_latency:.2f}ms")

    # Latency distribution by target
    st.subheader("Latency Distribution by Target")

    fig_dist = px.box(
        ping_data,
        x="target",
        y="rtt_avg",
        color="target",
        labels={"rtt_avg": "Latency (ms)", "target": "Target"},
        title="Latency Distribution",
    )

    fig_dist.add_hline(
        y=threshold_ms, line_dash="dash", line_color="red", annotation_text="Threshold"
    )

    st.plotly_chart(fig_dist, use_container_width=True)

    # Spike table
    st.subheader("Detected Spikes")

    if len(spikes) > 0:
        spikes_display = spikes.copy()
        spikes_display = spikes_display.sort_values("datetime", ascending=False)
        spikes_display["datetime"] = spikes_display["datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")

        st.dataframe(
            spikes_display[["datetime", "probe_id", "target", "rtt_avg", "rtt_max", "packet_loss"]],
            use_container_width=True,
            hide_index=True,
        )

        # Download spike data
        csv = spikes_display.to_csv(index=False)
        st.download_button(
            label="Download Spike Data (CSV)",
            data=csv,
            file_name=f"spikes_{days_back}days.csv",
            mime="text/csv",
        )
    else:
        st.success(f"✅ No spikes detected above {threshold_ms}ms threshold")

    # Latency by probe
    st.subheader("Latency Statistics by Probe")

    probe_stats = (
        ping_data.groupby("probe_id")
        .agg(
            {
                "rtt_avg": ["count", "min", "mean", "max", "std"],
                "packet_loss": "mean",
            }
        )
        .round(2)
    )

    probe_stats.columns = ["Count", "Min", "Avg", "Max", "Std Dev", "Avg Loss %"]

    st.dataframe(probe_stats, use_container_width=True)

except Exception as e:
    st.error(f"Error loading data: {e}")
    st.write(f"Details: {str(e)}")
