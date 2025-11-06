"""DuckDB SQL queries for RIPE Atlas data analysis."""

import duckdb
from pathlib import Path
from datetime import datetime, timedelta, timezone
import pandas as pd

DATA_DIR = Path("data")


def get_all_parquet_path():
    """Get glob pattern for all parquet files."""
    return str(DATA_DIR / "**" / "*.parquet")


def get_ping_data(days_back=7, probe_ids=None, target=None):
    """Get ping measurement data."""
    path = get_all_parquet_path()

    # Build query
    query = f"""
    SELECT
        timestamp,
        datetime,
        probe_id,
        measurement_id,
        target,
        dst_addr,
        data.rtt_min_ms as rtt_min,
        data.rtt_avg_ms as rtt_avg,
        data.rtt_max_ms as rtt_max,
        data.rtt_median_ms as rtt_median,
        data.packets_sent,
        data.packets_received,
        data.packet_loss_pct as packet_loss
    FROM read_parquet('{path}')
    WHERE type = 'ping'
    """

    # Add filters
    if days_back:
        cutoff = int(
            (datetime.now(tz=timezone.utc) - timedelta(days=days_back)).timestamp()
        )
        query += f" AND timestamp >= {cutoff}"

    if probe_ids:
        probe_list = ",".join(map(str, probe_ids))
        query += f" AND probe_id IN ({probe_list})"

    if target:
        query += f" AND target = '{target}'"

    query += " ORDER BY datetime DESC"

    return duckdb.sql(query).df()


def get_traceroute_data(days_back=7, probe_ids=None, target=None):
    """Get traceroute measurement data with enrichment."""
    path = get_all_parquet_path()

    query = f"""
    SELECT
        timestamp,
        datetime,
        probe_id,
        measurement_id,
        target,
        dst_addr,
        data.hop_count as hop_count,
        data.responding_hops as responding_hops,
        data.destination_responded as dest_responded,
        data.unique_ips as unique_ips,
        data.ip_path as ip_path,
        data.enriched_path as enriched_path,
        data.as_path as as_path,
        data.country_path as country_path
    FROM read_parquet('{path}')
    WHERE type = 'traceroute'
    """

    if days_back:
        cutoff = int(
            (datetime.now(tz=timezone.utc) - timedelta(days=days_back)).timestamp()
        )
        query += f" AND timestamp >= {cutoff}"

    if probe_ids:
        probe_list = ",".join(map(str, probe_ids))
        query += f" AND probe_id IN ({probe_list})"

    if target:
        query += f" AND target = '{target}'"

    query += " ORDER BY datetime DESC"

    return duckdb.sql(query).df()


def get_http_data(days_back=7, probe_ids=None):
    """Get HTTP measurement data."""
    path = get_all_parquet_path()

    query = f"""
    SELECT
        timestamp,
        datetime,
        probe_id,
        measurement_id,
        target,
        dst_addr,
        data.response_time_ms as response_time,
        data.status_code as status_code,
        data.response_size_bytes as response_size,
        data.uri as uri
    FROM read_parquet('{path}')
    WHERE type = 'http'
    """

    if days_back:
        cutoff = int(
            (datetime.now(tz=timezone.utc) - timedelta(days=days_back)).timestamp()
        )
        query += f" AND timestamp >= {cutoff}"

    if probe_ids:
        probe_list = ",".join(map(str, probe_ids))
        query += f" AND probe_id IN ({probe_list})"

    query += " ORDER BY datetime DESC"

    return duckdb.sql(query).df()


def get_latency_spikes(threshold_ms=200, days_back=7):
    """Get latency spikes above threshold."""
    path = get_all_parquet_path()

    query = f"""
    SELECT
        timestamp,
        datetime,
        probe_id,
        measurement_id,
        target,
        data.rtt_avg_ms as rtt_avg,
        data.rtt_max_ms as rtt_max,
        data.packet_loss_pct as packet_loss
    FROM read_parquet('{path}')
    WHERE type = 'ping'
        AND data.rtt_avg_ms > {threshold_ms}
    """

    if days_back:
        cutoff = int(
            (datetime.now(tz=timezone.utc) - timedelta(days=days_back)).timestamp()
        )
        query += f" AND timestamp >= {cutoff}"

    query += " ORDER BY datetime DESC"

    return duckdb.sql(query).df()


def get_spike_correlation(threshold_ms=200, window_minutes=15, days_back=7):
    """Correlate latency spikes with path changes.

    Returns time windows where both spike and path variation occurred.
    """
    path = get_all_parquet_path()

    query = f"""
    WITH spike_windows AS (
        SELECT
            date_trunc('minute', to_timestamp(timestamp)) as window,
            probe_id,
            target,
            max(data.rtt_avg_ms) as max_rtt,
            avg(data.rtt_avg_ms) as avg_rtt,
            count(*) as spike_count
        FROM read_parquet('{path}')
        WHERE type = 'ping' AND data.rtt_avg_ms > {threshold_ms}
        GROUP BY window, probe_id, target
    ),
    path_windows AS (
        SELECT
            date_trunc('minute', to_timestamp(timestamp)) as window,
            probe_id,
            target,
            count(DISTINCT data.hop_count) as hop_variations,
            min(data.hop_count) as min_hops,
            max(data.hop_count) as max_hops
        FROM read_parquet('{path}')
        WHERE type = 'traceroute'
        GROUP BY window, probe_id, target
    )
    SELECT
        s.window,
        s.probe_id,
        s.target,
        s.max_rtt,
        s.avg_rtt,
        COALESCE(p.min_hops, -1) as min_hops,
        COALESCE(p.max_hops, -1) as max_hops,
        COALESCE(p.hop_variations, 0) as hop_variations
    FROM spike_windows s
    LEFT JOIN path_windows p
        ON s.window = p.window AND s.probe_id = p.probe_id AND s.target = p.target
    """

    if days_back:
        cutoff = int(
            (datetime.now(tz=timezone.utc) - timedelta(days=days_back)).timestamp()
        )
        query += f" WHERE s.window >= timestamp '{datetime.fromtimestamp(cutoff, tz=timezone.utc).isoformat()}'"

    query += " ORDER BY s.window DESC"

    return duckdb.sql(query).df()


def get_measurement_info():
    """Get summary info about available measurements."""
    path = get_all_parquet_path()

    query = f"""
    SELECT
        type,
        measurement_id,
        target,
        count(*) as record_count,
        max(timestamp) as latest_timestamp,
        count(DISTINCT probe_id) as probe_count,
        count(DISTINCT date_trunc('day', to_timestamp(timestamp))) as days_of_data
    FROM read_parquet('{path}')
    GROUP BY type, measurement_id, target
    ORDER BY type, measurement_id
    """

    return duckdb.sql(query).df()


def get_time_window_stats(interval_minutes=60, days_back=7):
    """Get latency statistics in time windows (for trends)."""
    path = get_all_parquet_path()

    query = f"""
    SELECT
        date_trunc('minute', to_timestamp(timestamp), {interval_minutes}) as time_window,
        target,
        probe_id,
        count(*) as measurements,
        min(data.rtt_avg_ms) as min_latency,
        avg(data.rtt_avg_ms) as avg_latency,
        max(data.rtt_avg_ms) as max_latency,
        percentile_cont(0.95) within group (order by data.rtt_avg_ms) as p95_latency,
        avg(data.packet_loss_pct) as avg_loss
    FROM read_parquet('{path}')
    WHERE type = 'ping'
    """

    if days_back:
        cutoff = int(
            (datetime.now(tz=timezone.utc) - timedelta(days=days_back)).timestamp()
        )
        query += f" AND timestamp >= {cutoff}"

    query += " GROUP BY time_window, target, probe_id ORDER BY time_window DESC"

    return duckdb.sql(query).df()
