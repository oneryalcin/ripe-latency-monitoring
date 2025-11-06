#!/usr/bin/env python3
"""
RIPE Atlas data fetcher - Downloads measurement data and saves to Parquet.
Parquet format allows correlation analysis of latency spikes with path changes.
Uses parallel fetching for performance.
"""

import concurrent.futures
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import pandas as pd
from ripe.atlas.cousteau import AtlasResultsRequest
from ripe.atlas.sagan import PingResult, TracerouteResult, HttpResult
from utils.ip_enricher import IPEnricher


# Measurement IDs and their details
MEASUREMENTS = {
    "135679657": {"type": "ping", "target": "US-East-1", "dst_addr": "54.239.28.168"},
    "135679662": {"type": "ping", "target": "US-East-2", "dst_addr": "52.95.16.123"},
    "135679668": {"type": "traceroute", "target": "US-East-1", "dst_addr": "54.239.28.168"},
    "135679669": {"type": "traceroute", "target": "US-East-2", "dst_addr": "52.95.16.123"},
    "135684053": {"type": "http", "target": "Leesburg VA", "dst_addr": "208.80.155.69"},
}

DATA_DIR = Path("data")


def ensure_data_dir(date_str: str) -> Path:
    """Create data directory structure: data/YYYY-MM-DD/"""
    day_dir = DATA_DIR / date_str
    day_dir.mkdir(parents=True, exist_ok=True)
    return day_dir


def fetch_measurement(msm_id: str, start: int, stop: int) -> tuple:
    """Fetch results for a single measurement."""
    meta = MEASUREMENTS[msm_id]
    try:
        req = AtlasResultsRequest(msm_id=msm_id, start=start, stop=stop)
        status, results = req.get()

        if status and isinstance(results, list):
            return msm_id, meta, status, results
        else:
            print(f"  {msm_id}: No data (status={status})")
            return msm_id, meta, False, []
    except Exception as e:
        print(f"  {msm_id}: Error - {e}")
        return msm_id, meta, False, []


def parse_ping_result(result: dict) -> dict:
    """Parse a single ping result into CSV-ready format."""
    ping = PingResult(result)
    packets_sent = ping.packets_sent
    packets_received = ping.packets_received
    loss_pct = 100 * (packets_sent - packets_received) / packets_sent if packets_sent > 0 else 0

    return {
        "timestamp": ping.created_timestamp,
        "datetime": datetime.fromtimestamp(ping.created_timestamp, tz=timezone.utc).isoformat(),
        "probe_id": ping.probe_id,
        "measurement_id": ping.measurement_id,
        "type": ping.type,
        "target": MEASUREMENTS[str(ping.measurement_id)].get("target"),
        "dst_addr": ping.destination_address,
        "src_addr": result.get("from"),
        "rtt_min_ms": round(ping.rtt_min, 3) if ping.rtt_min else None,
        "rtt_avg_ms": round(ping.rtt_average, 3) if ping.rtt_average else None,
        "rtt_max_ms": round(ping.rtt_max, 3) if ping.rtt_max else None,
        "rtt_median_ms": round(ping.rtt_median, 3) if ping.rtt_median else None,
        "packets_sent": packets_sent,
        "packets_received": packets_received,
        "packet_loss_pct": round(loss_pct, 2),
    }


def parse_traceroute_result(result: dict, enricher: IPEnricher = None) -> dict:
    """Parse a single traceroute result and enrich with ASN/org/country.

    Args:
        result: Raw traceroute result from RIPE Atlas
        enricher: IPEnricher instance for batch lookup

    Returns:
        Dict with traceroute data and enriched IP information
    """
    tr = TracerouteResult(result)

    # Extract unique IPs from path
    unique_ips = set()
    for hop in tr.ip_path:
        for ip in hop:
            if ip:
                unique_ips.add(ip)

    # Enrich IPs if enricher provided
    ip_enrichment = {}
    if enricher and unique_ips:
        ip_enrichment = enricher.enrich_ips(list(unique_ips))

    # Build enriched path structure
    enriched_path = []
    as_path = []
    country_path = []

    for hop_ips in tr.ip_path:
        enriched_hop = []
        for ip in hop_ips:
            if ip:
                enrichment = ip_enrichment.get(ip, {})
                enriched_hop.append({
                    'ip': ip,
                    'asn': enrichment.get('asn'),
                    'as_name': enrichment.get('as_name'),
                    'country': enrichment.get('country'),
                    'registry': enrichment.get('registry'),
                })
                # Track AS path (skip duplicates and private IPs)
                asn = enrichment.get('asn')
                if asn and (not as_path or as_path[-1] != asn):
                    as_path.append(asn)
                # Track country path
                country = enrichment.get('country')
                if country and (not country_path or country_path[-1] != country):
                    country_path.append(country)
        if enriched_hop:
            enriched_path.append(enriched_hop)

    # Get hop counts and RTT values
    hops_with_response = [h for h in tr.ip_path if any(ip for ip in h)]

    return {
        "timestamp": tr.created_timestamp,
        "datetime": datetime.fromtimestamp(tr.created_timestamp, tz=timezone.utc).isoformat(),
        "probe_id": tr.probe_id,
        "measurement_id": tr.measurement_id,
        "type": tr.type,
        "target": MEASUREMENTS[str(tr.measurement_id)].get("target"),
        "dst_addr": result.get("dst_addr"),
        "src_addr": result.get("from"),
        "hop_count": len(tr.ip_path),
        "responding_hops": len(hops_with_response),
        "destination_responded": tr.destination_ip_responded,
        "ip_path_json": json.dumps(tr.ip_path),  # Keep original for backward compat
        "unique_ips": ",".join(sorted(unique_ips)),
        "endtime": result.get("endtime"),
        # New enriched fields
        "enriched_path": enriched_path,
        "as_path": as_path,
        "country_path": country_path,
    }


def parse_http_result(result: dict) -> dict:
    """Parse a single HTTP result into CSV-ready format."""
    http = HttpResult(result)

    # Extract response times if available
    response_times = []
    response_sizes = []
    status_codes = []

    if hasattr(http, 'responses') and http.responses:
        for resp in http.responses:
            if hasattr(resp, 'response_time') and resp.response_time:
                response_times.append(resp.response_time)
            if hasattr(resp, 'body_size') and resp.body_size:
                response_sizes.append(resp.body_size)
            if hasattr(resp, 'status_code'):
                status_codes.append(resp.status_code)

    avg_response_time = sum(response_times) / len(response_times) if response_times else None
    max_response_size = max(response_sizes) if response_sizes else None
    primary_status = status_codes[0] if status_codes else None

    return {
        "timestamp": http.created_timestamp,
        "datetime": datetime.fromtimestamp(http.created_timestamp, tz=timezone.utc).isoformat(),
        "probe_id": http.probe_id,
        "measurement_id": http.measurement_id,
        "type": http.type,
        "target": MEASUREMENTS[str(http.measurement_id)].get("target"),
        "dst_addr": result.get("dst_addr"),
        "src_addr": result.get("from"),
        "uri": result.get("uri"),
        "response_time_ms": round(avg_response_time, 2) if avg_response_time else None,
        "response_size_bytes": max_response_size,
        "status_code": primary_status,
        "response_count": len(http.responses) if hasattr(http, 'responses') else 0,
    }


def save_parquet(ping_data: list, traceroute_data: list, http_data: list, filepath: Path):
    """Save all results to single Parquet file.

    Parquet advantages:
    - Stores complex types (lists, nested dicts) naturally
    - 3-4x smaller than CSV
    - Fast to read and query with pandas
    - Good for correlation analysis
    """
    if not ping_data and not traceroute_data and not http_data:
        return

    records = []

    # Add ping records with minimal data dict
    for row in ping_data:
        records.append({
            'timestamp': row['timestamp'],
            'datetime': row['datetime'],
            'probe_id': row['probe_id'],
            'measurement_id': row['measurement_id'],
            'type': 'ping',
            'target': row['target'],
            'dst_addr': row['dst_addr'],
            'src_addr': row['src_addr'],
            'data': {
                'rtt_min_ms': row['rtt_min_ms'],
                'rtt_avg_ms': row['rtt_avg_ms'],
                'rtt_max_ms': row['rtt_max_ms'],
                'rtt_median_ms': row['rtt_median_ms'],
                'packets_sent': row['packets_sent'],
                'packets_received': row['packets_received'],
                'packet_loss_pct': row['packet_loss_pct'],
            }
        })

    # Add traceroute records with hop path data and enrichment
    for row in traceroute_data:
        records.append({
            'timestamp': row['timestamp'],
            'datetime': row['datetime'],
            'probe_id': row['probe_id'],
            'measurement_id': row['measurement_id'],
            'type': 'traceroute',
            'target': row['target'],
            'dst_addr': row['dst_addr'],
            'src_addr': row['src_addr'],
            'data': {
                'ip_path': json.loads(row['ip_path_json']) if isinstance(row['ip_path_json'], str) else row['ip_path_json'],
                'hop_count': row['hop_count'],
                'responding_hops': row['responding_hops'],
                'destination_responded': row['destination_responded'],
                'unique_ips': row['unique_ips'].split(',') if isinstance(row['unique_ips'], str) else row['unique_ips'],
                'endtime': row['endtime'],
                # Enriched network intelligence
                'enriched_path': row.get('enriched_path', []),
                'as_path': row.get('as_path', []),
                'country_path': row.get('country_path', []),
            }
        })

    # Add HTTP records
    for row in http_data:
        records.append({
            'timestamp': row['timestamp'],
            'datetime': row['datetime'],
            'probe_id': row['probe_id'],
            'measurement_id': row['measurement_id'],
            'type': 'http',
            'target': row['target'],
            'dst_addr': row['dst_addr'],
            'src_addr': row['src_addr'],
            'data': {
                'uri': row['uri'],
                'response_time_ms': row['response_time_ms'],
                'response_size_bytes': row['response_size_bytes'],
                'status_code': row['status_code'],
                'response_count': row['response_count'],
            }
        })

    # Create dataframe and save as parquet
    df = pd.DataFrame(records)
    df.to_parquet(filepath, index=False, compression='snappy')

    total = len(ping_data) + len(traceroute_data) + len(http_data)
    file_size_kb = filepath.stat().st_size / 1024
    print(f"  Saved {total} records to {filepath}")
    print(f"    Ping: {len(ping_data)}, Traceroute: {len(traceroute_data)}, HTTP: {len(http_data)}")
    print(f"    File size: {file_size_kb:.1f} KB (snappy compressed)")


def fetch_and_save(hours: int = 24, date_str: str = None):
    """
    Fetch measurement data for past N hours and save to CSV.

    Args:
        hours: Number of hours to fetch (default 24)
        date_str: Date string YYYY-MM-DD (default today)
    """
    if date_str is None:
        date_str = datetime.now(tz=timezone.utc).strftime("%Y-%m-%d")

    now = int(datetime.now(tz=timezone.utc).timestamp())
    start = int((datetime.now(tz=timezone.utc) - timedelta(hours=hours)).timestamp())

    print(f"\nFetching data for {hours} hours (start={start}, stop={now})")
    print(f"Time range: {datetime.fromtimestamp(start, tz=timezone.utc).isoformat()} to {datetime.fromtimestamp(now, tz=timezone.utc).isoformat()}")

    # Parallel fetch all measurements
    print("\nFetching measurements (parallel)...")
    data_by_type = {"ping": [], "traceroute": [], "http": []}

    # Create IP enricher for traceroute data
    enricher = IPEnricher()
    print("IP enricher initialized with cache")

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = {
            executor.submit(fetch_measurement, msm_id, start, now): msm_id
            for msm_id in MEASUREMENTS.keys()
        }

        for future in concurrent.futures.as_completed(futures):
            msm_id, meta, status, results = future.result()
            mtype = meta["type"]

            if status:
                print(f"  {msm_id} ({mtype}): {len(results)} results")

                # Parse results
                if mtype == "ping":
                    parsed = [parse_ping_result(r) for r in results]
                    data_by_type["ping"].extend(parsed)
                elif mtype == "traceroute":
                    # Enrich traceroute data with ASN/org/country
                    parsed = [parse_traceroute_result(r, enricher) for r in results]
                    data_by_type["traceroute"].extend(parsed)
                elif mtype == "http":
                    parsed = [parse_http_result(r) for r in results]
                    data_by_type["http"].extend(parsed)

    # Print enrichment stats
    stats = enricher.get_cache_stats()
    print(f"\nIP Enrichment Stats: {stats['valid_entries']} cached IPs")
    enricher.close()

    # Save to Parquet
    print("\nSaving to Parquet...")
    day_dir = ensure_data_dir(date_str)
    parquet_file = day_dir / f"{date_str}_measurements.parquet"
    save_parquet(data_by_type["ping"], data_by_type["traceroute"], data_by_type["http"], parquet_file)

    print(f"\nDone! Data saved to {day_dir}/")


if __name__ == "__main__":
    fetch_and_save(hours=24)
