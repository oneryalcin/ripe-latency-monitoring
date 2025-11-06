"""Historical trends and comparative analysis page."""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from utils.queries import get_time_window_stats, get_http_data

st.title("📊 Historical Trends")

# Sidebar filters
st.sidebar.subheader("Filters")
days_back = st.sidebar.slider("Days to analyze", 1, 30, 7)
interval = st.sidebar.select_slider(
    "Aggregation interval",
    options=[5, 15, 30, 60, 240, 1440],
    value=60,
    format_func=lambda x: f"{x} min" if x < 1440 else "1 day",
)
targets = st.sidebar.multiselect(
    "Targets",
    ["US-East-1", "US-East-2"],
    default=["US-East-1", "US-East-2"],
)

try:
    # Get time window statistics
    stats_df = get_time_window_stats(interval_minutes=interval, days_back=days_back)

    if len(stats_df) == 0:
        st.warning("No data available for the selected period")
        st.stop()

    # Convert time_window to datetime
    stats_df["time_window"] = pd.to_datetime(stats_df["time_window"])

    # Filter by target
    stats_df = stats_df[stats_df["target"].isin(targets)]

    st.subheader(f"Latency Trends ({interval}-minute intervals)")

    # Main trend chart with percentiles
    fig = go.Figure()

    for target in targets:
        target_stats = stats_df[stats_df["target"] == target].sort_values("time_window")

        # Add average line
        fig.add_trace(
            go.Scatter(
                x=target_stats["time_window"],
                y=target_stats["avg_latency"],
                mode="lines",
                name=f"{target} (Avg)",
                line=dict(width=2),
            )
        )

        # Add confidence band (min/max)
        fig.add_trace(
            go.Scatter(
                x=target_stats["time_window"],
                y=target_stats["max_latency"],
                fill=None,
                mode="lines",
                line_color="rgba(0,0,0,0)",
                showlegend=False,
                hoverinfo="skip",
            )
        )

        fig.add_trace(
            go.Scatter(
                x=target_stats["time_window"],
                y=target_stats["min_latency"],
                fill="tonexty",
                mode="lines",
                line_color="rgba(0,0,0,0)",
                name=f"{target} (Range)",
                fillcolor=f"rgba({100 if target == 'US-East-1' else 0},100,200,0.2)",
                hoverinfo="skip",
            )
        )

    fig.update_layout(
        title="Latency Trend with Min/Max Range",
        xaxis_title="Time",
        yaxis_title="Latency (ms)",
        hovermode="x unified",
        height=500,
    )

    st.plotly_chart(fig, use_container_width=True)

    # P95 latency trend
    st.subheader("95th Percentile Latency")

    fig_p95 = px.line(
        stats_df,
        x="time_window",
        y="p95_latency",
        color="target",
        markers=True,
        labels={"p95_latency": "P95 Latency (ms)", "time_window": "Time"},
        title="P95 Latency Over Time",
    )

    fig_p95.update_layout(hovermode="x unified", height=400)

    st.plotly_chart(fig_p95, use_container_width=True)

    # Packet loss trend
    st.subheader("Packet Loss Trend")

    fig_loss = px.line(
        stats_df,
        x="time_window",
        y="avg_loss",
        color="target",
        markers=True,
        labels={"avg_loss": "Packet Loss (%)", "time_window": "Time"},
        title="Average Packet Loss Over Time",
    )

    fig_loss.update_layout(hovermode="x unified", height=400)

    st.plotly_chart(fig_loss, use_container_width=True)

    # Statistics by target
    st.subheader("Summary Statistics")

    summary_stats = (
        stats_df.groupby("target")
        .agg(
            {
                "avg_latency": ["mean", "min", "max", "std"],
                "p95_latency": "mean",
                "avg_loss": "mean",
                "measurements": "sum",
            }
        )
        .round(2)
    )

    summary_stats.columns = [
        "Avg Latency",
        "Min Latency",
        "Max Latency",
        "Std Dev",
        "P95 Latency",
        "Avg Loss %",
        "Total Measurements",
    ]

    st.dataframe(summary_stats, use_container_width=True)

    # HTTP response time trend (if available)
    try:
        http_data = get_http_data(days_back=days_back)

        if len(http_data) > 0:
            st.subheader("HTTP Response Time Trend")

            http_data["datetime"] = pd.to_datetime(http_data["datetime"])

            # Aggregate HTTP by 1-hour windows
            http_data["hour"] = http_data["datetime"].dt.floor("h")
            http_agg = (
                http_data.groupby("hour")
                .agg({"response_time": ["mean", "min", "max"]})
                .reset_index()
            )
            http_agg.columns = ["hour", "avg_response", "min_response", "max_response"]

            fig_http = px.line(
                http_agg,
                x="hour",
                y="avg_response",
                markers=True,
                labels={"avg_response": "Response Time (ms)", "hour": "Time"},
                title="HTTP Response Time Trend",
            )

            fig_http.update_layout(hovermode="x unified", height=400)

            st.plotly_chart(fig_http, use_container_width=True)

            # HTTP stats
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Avg Response Time", f"{http_data['response_time'].mean():.2f}ms")

            with col2:
                st.metric("Max Response Time", f"{http_data['response_time'].max():.2f}ms")

            with col3:
                st.metric("Total HTTP Measurements", len(http_data))

    except Exception as e:
        st.warning(f"HTTP data not available: {e}")

    # Time-of-day analysis
    st.subheader("Time-of-Day Pattern")

    stats_df["hour"] = stats_df["time_window"].dt.hour
    hourly_pattern = stats_df.groupby(["hour", "target"])["avg_latency"].mean().reset_index()

    fig_hourly = px.line(
        hourly_pattern,
        x="hour",
        y="avg_latency",
        color="target",
        markers=True,
        labels={"avg_latency": "Avg Latency (ms)", "hour": "Hour of Day"},
        title="Average Latency by Hour of Day",
    )

    fig_hourly.update_layout(
        xaxis=dict(tickmode="linear", tick0=0, dtick=1),
        hovermode="x unified",
        height=400,
    )

    st.plotly_chart(fig_hourly, use_container_width=True)

except Exception as e:
    st.error(f"Error loading trend data: {e}")
    import traceback

    st.write(traceback.format_exc())
