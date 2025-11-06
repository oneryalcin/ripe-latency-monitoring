# Quick Reference: RIPE Atlas API Usage

For detailed information, see `EXPLORATION.md`. This is a cheat sheet for common operations.

## Setup

```bash
uv sync                    # Install dependencies
uv run fetch_data.py       # Fetch latest 24 hours of data
```

## Common Operations

### Fetch Ping Results (Last Hour)
```python
from ripe.atlas.cousteau import AtlasResultsRequest
from ripe.atlas.sagan import PingResult
from datetime import datetime, timedelta, timezone

now = int(datetime.now(tz=timezone.utc).timestamp())
start = int((datetime.now(tz=timezone.utc) - timedelta(hours=1)).timestamp())

req = AtlasResultsRequest(msm_id=135679657, start=start, stop=now)
status, results = req.get()

for result in results:
    ping = PingResult(result)
    print(f"Probe {ping.probe_id}: {ping.rtt_average:.2f}ms")
```

### Fetch Traceroute Results
```python
from ripe.atlas.sagan import TracerouteResult

req = AtlasResultsRequest(msm_id=135679668, start=start, stop=now)
status, results = req.get()

for result in results:
    tr = TracerouteResult(result)
    print(f"Probe {tr.probe_id}: {len(tr.ip_path)} hops to {result['dst_addr']}")
    for i, hop in enumerate(tr.ip_path, 1):
        ips = [ip for ip in hop if ip]
        if ips:
            print(f"  Hop {i}: {ips}")
```

### Load Data with Pandas
```python
import pandas as pd

df = pd.read_csv('data/2025-11-05/2025-11-05_ping.csv')
print(df.shape)  # (rows, columns)
print(df.groupby('probe_id')['rtt_avg_ms'].mean())  # Avg RTT per probe
```

### Fetch Multiple Measurements in Parallel
```python
import concurrent.futures

measurements = {
    '135679657': 'Ping US-East-1',
    '135679668': 'Traceroute US-East-1',
}

def fetch(msm_id):
    req = AtlasResultsRequest(msm_id=msm_id, start=start, stop=now)
    return msm_id, req.get()

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
    futures = [executor.submit(fetch, msm_id) for msm_id in measurements]
    for future in concurrent.futures.as_completed(futures):
        msm_id, (status, results) = future.result()
        print(f"{msm_id}: {len(results)} results")
```

### Handle API Errors
```python
req = AtlasResultsRequest(msm_id=999999999)  # Invalid ID
status, results = req.get()

if not status:
    if 'error' in results:
        error = results['error']
        print(f"Error {error['code']}: {error['detail']}")
    else:
        print("No data available")
else:
    print(f"Got {len(results)} results")
```

### Calculate Packet Loss
```python
ping = PingResult(result)
loss_pct = 100 * (ping.packets_sent - ping.packets_received) / ping.packets_sent
print(f"Packet loss: {loss_pct:.1f}%")
```

### Extract Hop IPs from Traceroute
```python
tr = TracerouteResult(result)
unique_ips = set()
for hop in tr.ip_path:
    for ip in hop:
        if ip:  # Skip None/unreached hops
            unique_ips.add(ip)

print(f"Path traverses {len(unique_ips)} unique IPs")
for ip in sorted(unique_ips):
    print(f"  {ip}")
```

## API Reference

| Class | Purpose | Key Methods |
|-------|---------|------------|
| `AtlasResultsRequest` | Fetch measurement results | `.get()` |
| `AtlasLatestRequest` | Get most recent results | `.get()` |
| `ProbeRequest` | Query probe metadata | `.get_total_count()`, `.build_url()` |
| `PingResult` | Parse ping data | `.probe_id`, `.rtt_average`, `.packets_sent`, `.packets_received` |
| `TracerouteResult` | Parse traceroute data | `.probe_id`, `.ip_path`, `.destination_ip_responded` |

## Measurement IDs

| ID | Type | Target | Status |
|----|------|--------|--------|
| 135679657 | Ping | US-East-1 | ✅ Active |
| 135679682 | Ping | US-East-2 | ⚠️ No data |
| 135679668 | Traceroute | US-East-1 | ✅ Active |
| 135679666 | Ping | US-East-2 | ✅ Active (not traceroute) |

## File Structure

```
.
├── README.md                      # Project overview
├── MEASUREMENTS.md                # Measurement IDs & configs
├── PROBES.md                      # Probe locations & IPs
├── EXPLORATION.md                 # Complete API reference
├── STAGE1_SUMMARY.md             # What was tested
├── QUICK_REFERENCE.md            # This file
├── pyproject.toml                # Python dependencies
├── fetch_data.py                 # Data fetcher script
└── data/
    └── 2025-11-05/
        ├── 2025-11-05_ping.csv
        └── 2025-11-05_traceroute.csv
```

## Useful One-Liners

```bash
# Check latest ping data
uv run python -c "
from ripe.atlas.cousteau import AtlasLatestRequest
from ripe.atlas.sagan import PingResult
req = AtlasLatestRequest(msm_id=135679657)
status, results = req.get()
for r in results[:3]:
    p = PingResult(r)
    print(f'Probe {p.probe_id}: {p.rtt_average:.2f}ms')
"

# Count results by probe
uv run python -c "
import pandas as pd
df = pd.read_csv('data/2025-11-05/2025-11-05_ping.csv')
print(df.groupby('probe_id').size())
"

# Find highest latency spike
uv run python -c "
import pandas as pd
df = pd.read_csv('data/2025-11-05/2025-11-05_ping.csv')
spike = df.loc[df['rtt_avg_ms'].idxmax()]
print(f'Peak: Probe {spike[\"probe_id\"]}: {spike[\"rtt_avg_ms\"]:.2f}ms at {spike[\"datetime\"]}')
"
```

## Dashboard Ideas (for Stage 2)

1. **Latency Trends** - Line chart of RTT over time, per probe
2. **Probe Comparison** - Bar chart of avg RTT per probe
3. **Packet Loss Indicator** - Heatmap showing loss % by probe & time
4. **Traceroute Topology** - Network diagram showing common path hops
5. **Alert Status** - Red/yellow/green indicators for thresholds
6. **Last Update** - Timestamp of latest measurement

## Performance Notes

- Single API query: ~300-400ms
- 4 measurements parallel: ~400-500ms
- Fetching 24h data: ~0.5-1s
- Safe to fetch hourly with no rate limiting observed

## See Also

- `EXPLORATION.md` - Full API documentation
- `fetch_data.py` - Complete data fetcher implementation
- Official docs: https://ripe-atlas-cousteau.readthedocs.io
