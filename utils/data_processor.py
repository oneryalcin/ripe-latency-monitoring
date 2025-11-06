"""
RIPE Atlas measurement data processor.
Extracts RT (round trip time) from raw RIPE Atlas JSON measurements.
"""
import json
import polars as pl
from pathlib import Path


def process_ripe_json_to_parquet(
    input_json_path: str,
    output_parquet_path: str,
    probe_metadata: dict = None
) -> pl.DataFrame:
    """
    Process RIPE Atlas JSON measurement file to parquet.

    Args:
        input_json_path: Path to JSONL file with RIPE measurements
        output_parquet_path: Path for output parquet file
        probe_metadata: Optional dict mapping probe_id -> {'country': str, 'asn': int}

    Returns:
        Processed polars DataFrame
    """
    data = []

    with open(input_json_path, 'r') as f:
        for line in f:
            record = json.loads(line)
            probe_id = record['prb_id']
            timestamp = record['timestamp']

            # RT is inside result array (first element)
            if record.get('result') and len(record['result']) > 0:
                rt = record['result'][0].get('rt')
                data.append({
                    'probe_id': probe_id,
                    'timestamp': timestamp,
                    'rt': rt
                })

    df = pl.DataFrame(data)

    # Add metadata if provided
    if probe_metadata:
        metadata_df = pl.DataFrame([
            {'probe_id': pid, 'country': meta['country'], 'asn': meta['asn']}
            for pid, meta in probe_metadata.items()
        ])
        df = df.join(metadata_df, on='probe_id', how='left')
        df = df.select(['probe_id', 'asn', 'country', 'timestamp', 'rt'])

    # Save to parquet
    df.write_parquet(output_parquet_path)

    return df


def load_and_enrich_data(parquet_path: str) -> pl.DataFrame:
    """Load parquet and add datetime column for plotting."""
    df = pl.read_parquet(parquet_path)

    # Add datetime column if not present
    if 'datetime' not in df.columns:
        df = df.with_columns(
            pl.from_epoch('timestamp', time_unit='s').alias('datetime')
        )

    # Filter nulls
    df = df.filter(pl.col('rt').is_not_null())

    return df


def get_summary_stats(df: pl.DataFrame) -> pl.DataFrame:
    """Get summary statistics by country/probe."""
    if 'country' in df.columns:
        group_col = 'country'
    else:
        group_col = 'probe_id'

    summary = df.group_by(group_col).agg([
        pl.col('rt').count().alias('measurements'),
        pl.col('rt').mean().alias('avg_rt_ms'),
        pl.col('rt').min().alias('min_rt_ms'),
        pl.col('rt').max().alias('max_rt_ms'),
        pl.col('rt').std().alias('std_rt_ms')
    ]).sort(group_col)

    return summary
