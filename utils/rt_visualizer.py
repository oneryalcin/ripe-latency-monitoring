"""
Round trip time visualizer for RIPE Atlas measurements.
"""
import polars as pl
import matplotlib.pyplot as plt
from pathlib import Path


def plot_rt_timeseries(
    df: pl.DataFrame,
    output_path: str = None,
    figsize: tuple = (12, 6)
) -> None:
    """
    Plot RT time series by probe/country.

    Args:
        df: DataFrame with columns: probe_id, timestamp/datetime, rt
            Optional: country, asn
        output_path: Path to save figure (if None, displays)
        figsize: Figure size tuple
    """
    fig, ax = plt.subplots(figsize=figsize)

    # Ensure datetime column exists
    if 'datetime' not in df.columns:
        df = df.with_columns(
            pl.from_epoch('timestamp', time_unit='s').alias('datetime')
        )

    has_country = 'country' in df.columns
    has_asn = 'asn' in df.columns

    # Plot each probe
    for probe_id in df['probe_id'].unique().sort().to_list():
        probe_data = df.filter(pl.col('probe_id') == probe_id)

        # Build label
        label = f'Probe {probe_id}'
        if has_country:
            country = probe_data['country'][0]
            label = f'{country} (Probe {probe_id}'
            if has_asn:
                asn = probe_data['asn'][0]
                label += f', AS{asn}'
            label += ')'

        ax.plot(
            probe_data['datetime'].to_list(),
            probe_data['rt'].to_list(),
            marker='o',
            label=label,
            alpha=0.7
        )

    ax.set_xlabel('Time')
    ax.set_ylabel('Round Trip Time (ms)')
    ax.set_title('RIPE Atlas HTTP GET Round Trip Time by Probe')
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f'Saved to {output_path}')
    else:
        plt.show()

    plt.close()


def plot_rt_distribution(
    df: pl.DataFrame,
    output_path: str = None,
    figsize: tuple = (12, 6),
    bins: int = 20
) -> None:
    """
    Plot RT distribution histogram by country/probe.

    Args:
        df: DataFrame with rt and optionally country column
        output_path: Path to save figure
        figsize: Figure size
        bins: Number of histogram bins
    """
    fig, ax = plt.subplots(figsize=figsize)

    has_country = 'country' in df.columns
    group_col = 'country' if has_country else 'probe_id'

    colors = ['#e74c3c', '#3498db', '#f39c12', '#9b59b6', '#1abc9c']

    for idx, group_val in enumerate(df[group_col].unique().sort().to_list()):
        group_data = df.filter(pl.col(group_col) == group_val)
        color = colors[idx % len(colors)]

        ax.hist(
            group_data['rt'].to_list(),
            alpha=0.6,
            label=str(group_val),
            bins=bins,
            color=color
        )

    ax.set_xlabel('Round Trip Time (ms)')
    ax.set_ylabel('Frequency')
    ax.set_title('RT Distribution by ' + ('Country' if has_country else 'Probe'))
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        print(f'Saved to {output_path}')
    else:
        plt.show()

    plt.close()


def create_rt_dashboard(
    df: pl.DataFrame,
    output_path: str,
    figsize: tuple = (12, 10)
) -> None:
    """
    Create combined dashboard with timeseries and distribution.

    Args:
        df: DataFrame with rt measurements
        output_path: Path to save figure
        figsize: Figure size
    """
    fig, axes = plt.subplots(2, 1, figsize=figsize)

    # Ensure datetime
    if 'datetime' not in df.columns:
        df = df.with_columns(
            pl.from_epoch('timestamp', time_unit='s').alias('datetime')
        )

    has_country = 'country' in df.columns
    has_asn = 'asn' in df.columns

    # Plot 1: Time series
    ax1 = axes[0]
    for probe_id in df['probe_id'].unique().sort().to_list():
        probe_data = df.filter(pl.col('probe_id') == probe_id)

        label = f'Probe {probe_id}'
        if has_country:
            country = probe_data['country'][0]
            label = f'{country} (Probe {probe_id}'
            if has_asn:
                asn = probe_data['asn'][0]
                label += f', AS{asn}'
            label += ')'

        ax1.plot(
            probe_data['datetime'].to_list(),
            probe_data['rt'].to_list(),
            marker='o',
            label=label,
            alpha=0.7
        )

    ax1.set_xlabel('Time')
    ax1.set_ylabel('Round Trip Time (ms)')
    ax1.set_title('RIPE Atlas HTTP GET Round Trip Time by Probe')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45, ha='right')

    # Plot 2: Distribution
    ax2 = axes[1]
    group_col = 'country' if has_country else 'probe_id'
    colors = ['#e74c3c', '#3498db', '#f39c12', '#9b59b6', '#1abc9c']

    for idx, group_val in enumerate(df[group_col].unique().sort().to_list()):
        group_data = df.filter(pl.col(group_col) == group_val)
        color = colors[idx % len(colors)]

        ax2.hist(
            group_data['rt'].to_list(),
            alpha=0.6,
            label=str(group_val),
            bins=20,
            color=color
        )

    ax2.set_xlabel('Round Trip Time (ms)')
    ax2.set_ylabel('Frequency')
    ax2.set_title('RT Distribution by ' + ('Country' if has_country else 'Probe'))
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f'Saved dashboard to {output_path}')
    plt.close()
