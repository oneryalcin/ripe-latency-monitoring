"""Correlation analysis page - latency spikes vs path changes."""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from utils.queries import get_spike_correlation, get_ping_data, get_traceroute_data

st.title("🔗 Correlation Analysis: Spikes & Path Changes")

st.markdown(
    """
    This page correlates latency spikes with network path changes.
    When latency increases and the traceroute path changes simultaneously,
    it suggests routing instability caused the slowdown.
    """
)

# Sidebar filters
st.sidebar.subheader("Filters")
days_back = st.sidebar.slider("Days to analyze", 1, 30, 7)
threshold_ms = st.sidebar.slider("Spike threshold (ms)", 100, 500, 200, 10)
window_minutes = st.sidebar.slider("Time window (minutes)", 5, 60, 15, 5)

try:
    # Get correlation data
    correlation_df = get_spike_correlation(
        threshold_ms=threshold_ms, window_minutes=window_minutes, days_back=days_back
    )

    if len(correlation_df) == 0:
        st.warning("No spike data available for the selected period")
        st.stop()

    # Convert window to datetime
    correlation_df["window"] = pd.to_datetime(correlation_df["window"])

    # Filter to windows with both spike and path data
    with_path_changes = correlation_df[correlation_df["hop_variations"] > 0]

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        total_spike_windows = len(correlation_df)
        st.metric("Spike Windows", total_spike_windows)

    with col2:
        windows_with_path_change = len(with_path_changes)
        pct = (
            windows_with_path_change / total_spike_windows * 100
            if total_spike_windows > 0
            else 0
        )
        st.metric("With Path Change", f"{windows_with_path_change} ({pct:.1f}%)")

    with col3:
        avg_spike_height = correlation_df["max_rtt"].mean()
        st.metric("Avg Spike Height", f"{avg_spike_height:.2f}ms")

    with col4:
        max_hop_var = correlation_df["hop_variations"].max()
        st.metric("Max Hop Variations", int(max_hop_var))

    # Main correlation visualization
    st.subheader("Spike-Path Correlation Timeline")

    # Create subplot with latency and hop variation
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        subplot_titles=("Latency Spikes", "Hop Count Variations"),
        vertical_spacing=0.15,
    )

    # Add latency trace
    fig.add_trace(
        go.Scatter(
            x=correlation_df["window"],
            y=correlation_df["max_rtt"],
            mode="lines+markers",
            name="Max Latency",
            line=dict(color="red", width=2),
            marker=dict(size=6),
        ),
        row=1,
        col=1,
    )

    # Add threshold line
    fig.add_hline(
        y=threshold_ms,
        line_dash="dash",
        line_color="darkred",
        annotation_text=f"Threshold ({threshold_ms}ms)",
        row=1,
        col=1,
    )

    # Add hop variation trace
    fig.add_trace(
        go.Bar(
            x=correlation_df["window"],
            y=correlation_df["hop_variations"],
            name="Hop Variations",
            marker=dict(
                color=correlation_df["hop_variations"],
                colorscale="Viridis",
                showscale=False,
            ),
        ),
        row=2,
        col=1,
    )

    # Highlight correlated windows (both spike AND path change)
    correlated = correlation_df[
        (correlation_df["max_rtt"] > threshold_ms) & (correlation_df["hop_variations"] > 0)
    ]

    if len(correlated) > 0:
        fig.add_scatter(
            x=correlated["window"],
            y=correlated["max_rtt"],
            mode="markers",
            marker=dict(size=12, color="gold", symbol="star", line=dict(width=2)),
            name="Correlated Event",
            showlegend=True,
            row=1,
            col=1,
        )

    fig.update_xaxes(title_text="Time", row=2, col=1)
    fig.update_yaxes(title_text="Latency (ms)", row=1, col=1)
    fig.update_yaxes(title_text="Hop Variations", row=2, col=1)

    fig.update_layout(
        height=600,
        hovermode="x unified",
        showlegend=True,
    )

    st.plotly_chart(fig, use_container_width=True)

    # Correlated events table
    st.subheader("Correlated Events")

    if len(correlated) > 0:
        correlated_display = correlated.copy()
        correlated_display = correlated_display.sort_values("window", ascending=False)
        correlated_display["window"] = correlated_display["window"].dt.strftime(
            "%Y-%m-%d %H:%M"
        )

        st.dataframe(
            correlated_display[
                [
                    "window",
                    "probe_id",
                    "target",
                    "max_rtt",
                    "avg_rtt",
                    "min_hops",
                    "max_hops",
                    "hop_variations",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

        # Download button
        csv = correlated_display.to_csv(index=False)
        st.download_button(
            label="Download Correlated Events (CSV)",
            data=csv,
            file_name=f"correlation_{days_back}days.csv",
            mime="text/csv",
        )

        st.success(
            f"✅ Found {len(correlated)} events where latency spikes and path changes coincided!"
        )

    else:
        st.info(
            f"No events found where both latency > {threshold_ms}ms AND path changed in same {window_minutes}-min window"
        )

    # Spike events only (no path change)
    spikes_only = correlation_df[
        (correlation_df["max_rtt"] > threshold_ms)
        & (correlation_df["hop_variations"] == 0)
    ]

    if len(spikes_only) > 0:
        st.subheader(f"Latency Spikes Without Path Changes ({len(spikes_only)} events)")

        spikes_only_display = spikes_only.sort_values("window", ascending=False)
        spikes_only_display["window"] = spikes_only_display["window"].dt.strftime(
            "%Y-%m-%d %H:%M"
        )

        with st.expander("Show spike-only events"):
            st.dataframe(
                spikes_only_display[["window", "probe_id", "target", "max_rtt", "avg_rtt"]],
                use_container_width=True,
                hide_index=True,
            )

    # Statistics
    st.subheader("Statistical Summary")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Spikes with Path Changes:**")
        if len(correlation_df) > 0:
            pct_with_path = (
                len(with_path_changes) / len(correlation_df) * 100
                if len(correlation_df) > 0
                else 0
            )
            st.metric(
                "Percentage",
                f"{pct_with_path:.1f}%",
                f"({len(with_path_changes)}/{len(correlation_df)})",
            )

    with col2:
        st.write("**Average Spike Severity:**")
        if len(with_path_changes) > 0:
            avg_severity = with_path_changes["max_rtt"].mean()
            st.metric("Avg RTT During Events", f"{avg_severity:.2f}ms")

except Exception as e:
    st.error(f"Error loading correlation data: {e}")
    import traceback

    st.write(traceback.format_exc())
