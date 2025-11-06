# RIPE Atlas Libraries - Exploration Findings

## Overview
Comprehensive exploration of `ripe.atlas.cousteau` (API client) and `ripe.atlas.sagan` (result parser) libraries for fetching and parsing RIPE Atlas measurement data.

---

## 1. API Access: AtlasResultsRequest

### Basic Usage
```python
from ripe.atlas.cousteau import AtlasResultsRequest

req = AtlasResultsRequest(msm_id=135679657)
status, results = req.get()
```

**Key behaviors:**
- `status=True` on success, `status=False` on error
- `results` is a Python list of dicts on success, dict with error details on failure
- Returns all available results by default (API-side limitation, not library)

### Parameters Tested
| Parameter | Behavior | Notes |
|-----------|----------|-------|
| `msm_id` | **Required** | Measurement ID (string or int) |
| `start` | Unix timestamp | Filters results >= start time |
| `stop` | Unix timestamp | Filters results <= stop time |
| `limit` | **Ignored** | Parameter accepted but doesn't restrict response size |
| `offset` | **Ignored** | Pagination doesn't work via offset |
| `address_family` | Works | 4=IPv4, 6=IPv6 |

**Pagination Strategy:**
- Use `start`/`stop` timestamps to fetch data in chunks
- Time range controls response size (~12 results per 1000 seconds for ping measurements)
- For continuous ingestion, partition by time windows (e.g., 1-hour chunks)

### Error Handling
**Invalid measurement:**
```python
status, results = req.get()
# Returns: status=False, results={'error': {'detail': 'Not found.', 'status': 404, ...}}
```

**Empty result set (future timestamp):**
- Returns: `status=False, results={}` or `status=False, results={'error': ...}`

**Missing msm_id parameter:**
- Raises: `KeyError`

**Query Execution:**
```python
# Parameters stored in request object
req.http_method_args['params']  # Contains {'start': 1700000000, 'stop': 1700100000, ...}
```

---

## 2. Result Data Structure

### Ping Results
**Sample fields in raw result dict:**
```
af, avg, dst_addr, dst_name, dup, from, fw, group_id, lts, max, min,
msm_id, msm_name, mver, prb_id, proto, rcvd, result, sent, size,
src_addr, step, stored_timestamp, timestamp, ttl, type
```

**Key fields for CSV export:**
- `timestamp` - Unix timestamp of measurement
- `prb_id` - Probe ID (61581, 62906, 27588)
- `msm_id` - Measurement ID
- `type` - "ping"
- `from` - Source IP (probe's IP)
- `dst_addr` - Target IP address
- `min`, `max`, `avg` - RTT values in milliseconds
- `sent`, `rcvd` - Packet counts (usually 3 ping packets)
- `dup` - Duplicate packets

**Sagan PingResult parsing:**
```python
from ripe.atlas.sagan import PingResult

ping = PingResult(raw_result_dict)
ping.probe_id              # int
ping.type                  # str "ping"
ping.rtt_min              # float ms
ping.rtt_average          # float ms
ping.rtt_max              # float ms
ping.rtt_median           # float ms
ping.packets_sent         # int
ping.packets_received     # int
ping.destination_address  # str IP
ping.created_timestamp    # int unix timestamp
```

### Traceroute Results
**Sample fields:**
```
af, destination_ip_responded, dst_addr, dst_name, endtime, from, fw,
group_id, lts, msm_id, msm_name, mver, paris_id, prb_id, proto, result,
size, src_addr, stored_timestamp, timestamp, type
```

**Key fields:**
- `timestamp` - Unix timestamp
- `prb_id` - Probe ID
- `type` - "traceroute"
- `result` - **List of lists**: each element is a hop with up to 3 probe attempts
  ```python
  [
    ['10.10.254.1', '10.10.254.1', '10.10.254.1'],  # Hop 1
    ['79.106.228.81', None, None],                   # Hop 2 (only 1 response)
    [None, '10.1.8.37', None],                       # Hop 3 (only probe 2 responded)
    ...
    ['54.239.28.168', '54.239.28.168', '54.239.28.168']  # Final destination
  ]
  ```
- `endtime` - Unix timestamp when traceroute completed
- `destination_ip_responded` - Boolean

**Sagan TracerouteResult parsing:**
```python
from ripe.atlas.sagan import TracerouteResult

tr = TracerouteResult(raw_result_dict)
tr.probe_id                 # int
tr.type                     # str "traceroute"
tr.target_responded         # bool (deprecated, use destination_ip_responded)
tr.ip_path                  # list of lists (same format as raw result)
tr.last_rtt                 # float ms (deprecated, use last_median_rtt)
tr.created_timestamp        # int unix timestamp
tr.destination_ip_responded # bool
tr.last_median_rtt          # (if available)
```

**Traceroute IP path parsing:**
```python
# To extract unique IPs from path (ignoring None values)
unique_ips = set()
for hop in tr.ip_path:
    for ip in hop:
        if ip:  # Skip None values
            unique_ips.add(ip)
```

---

## 3. Sagan Parsers

### Available Parsers
- `PingResult` - Ping measurements ✓ tested
- `TracerouteResult` - Traceroute measurements ✓ tested
- `HttpResult` - HTTP measurements (not yet tested)
- `DnsResult` - DNS measurements (not yet tested)

### HttpResult (Not Tested)
```python
from ripe.atlas.sagan import HttpResult

http = HttpResult(raw_result_dict)
# Methods: METHODS, METHOD_GET, METHOD_POST, METHOD_PUT, METHOD_DELETE, METHOD_HEAD
# Attributes: build_responses, calculate_median, clean_protocol, created_timestamp, ...
```

### DnsResult (Not Tested)
```python
from ripe.atlas.sagan import DnsResult

dns = DnsResult(raw_result_dict)
# Methods: build_responses, calculate_median, ...
```

### Deprecation Warnings
- `target_responded` is deprecated → use `destination_ip_responded`
- `last_rtt` is deprecated → use `last_median_rtt` (when available)

---

## 4. Streaming: AtlasStream

### Class Info
```python
from ripe.atlas.cousteau import AtlasStream

stream_methods = [
    'EVENT_NAME_ERROR', 'EVENT_NAME_METADATA', 'EVENT_NAME_PROBESTATUS',
    'EVENT_NAME_RESULTS', 'EVENT_NAME_SUBSCRIBE', 'EVENT_NAME_SUBSCRIBED',
    'EVENT_NAME_UNSUBSCRIBE', 'EVENT_NAME_UNSUBSCRIBED',
    'STREAM_TYPE_METADATA', 'STREAM_TYPE_PROBESTATUS'
]

# Init signature
AtlasStream(base_url, path, headers, proxies, transport)
```

**Status:** Not tested in detail yet. Appears to support WebSocket streaming for real-time results.

---

## 5. Measurement Status

### Active Measurements (Nov 5, 2025)

| ID | Type | Target | Actual Data Type | Status | Latest Probe |
|----|------|--------|------------------|--------|--------------|
| 135679657 | Ping | US-East-1 | ping | ✓ Data available | 27588 |
| 135679682 | Ping | US-East-2 | unknown | ✗ No results | — |
| 135679668 | Traceroute | US-East-1 | traceroute | ✓ Data available | 27588 |
| 135679666 | Traceroute | US-East-2 | ping | ✓ Data available | 1000963 |

**Note:** Measurement 135679666 is returning ping-type results (not traceroute).

---

## 6. Data Volume & Performance

### Result Counts by Time Range (Ping measurement)
- **1000 seconds (~16 min):** ~12 results
- **10000 seconds (~2.8 hours):** ~84 results
- **400000 seconds (~4.6 days):** ~1020 results (API max limit)

### Timestamp Intervals
Measurement interval is documented as 300 seconds (5 min), but actual timestamps show variance (1-300 seconds observed), likely due to probe scheduling and delays.

### API Response Time
- Single measurement query: ~1-2 seconds
- Default (no time filter): Returns up to 1020 results
- Narrow time range: Faster responses, more predictable pagination

---

## 7. Recommendations for Stage 2: Data Fetcher

### CSV Export Fields

**For Ping Measurements:**
```
timestamp, probe_id, measurement_id, type, source_ip, target_ip,
rtt_min_ms, rtt_avg_ms, rtt_max_ms, rtt_median_ms,
packets_sent, packets_received, packet_loss_pct
```

**For Traceroute Measurements:**
```
timestamp, probe_id, measurement_id, type, source_ip, target_ip,
hop_count, destination_responded, ip_path, endtime
```

### Pagination Strategy
1. Define time windows (e.g., 1-hour chunks)
2. Fetch data using `start` and `stop` parameters
3. For continuous monitoring:
   - Query past 24 hours periodically
   - Deduplicate by timestamp + probe_id + measurement_id
   - Store in CSV with date-based partitioning (e.g., `data/2025-11-05/*.csv`)

### Error Handling Patterns
```python
if not status:
    if 'error' in results:
        error_code = results['error'].get('code')
        if error_code == 104:  # Not found
            # Handle invalid measurement
        else:
            # Handle other API errors
    else:
        # Empty result set (normal for future timestamps or no data)
else:
    # Process results list
```

### Rate Limiting
- No rate limits observed in testing
- API responds quickly (~1-2 sec per query)
- Safe to fetch hourly data for multiple measurements

---

## 8. Known Issues & Limitations

1. **No real pagination via limit/offset**
   - Must use time-based pagination (start/stop)
   - Default returns all available results (~1020 max observed)

2. **Measurement type inconsistency**
   - Measurement 135679666 documented as "Traceroute" but returns ping-type results
   - Need to check actual measurement configuration on RIPE website

3. **Timestamp variance**
   - Documented interval (300s) vs actual delivery has jitter
   - Recommend deduplication by (timestamp, probe_id, msm_id) tuple

4. **Missing results**
   - Measurement 135679682 currently returns no data (may be paused or no probe results)

5. **Sagan deprecations**
   - Multiple fields deprecated, may break in future versions
   - Use new names: `destination_ip_responded`, `last_median_rtt`

---

## 9. Concurrent Fetching Performance

**Results:** Parallel fetching with ThreadPoolExecutor provides **2.8x speedup** vs sequential:
- Sequential (3 measurements): 1.15 seconds
- Parallel (3 measurements): 0.41 seconds

**Implementation:**
```python
import concurrent.futures
from ripe.atlas.cousteau import AtlasResultsRequest

measurements = {'135679657': 'Ping US-East-1', '135679668': 'Traceroute US-East-1'}

def fetch(msm_id):
    req = AtlasResultsRequest(msm_id=msm_id, start=start, stop=stop)
    status, results = req.get()
    return msm_id, status, len(results) if isinstance(results, list) else 0

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
    futures = [executor.submit(fetch, msm_id) for msm_id in measurements.keys()]
    for future in concurrent.futures.as_completed(futures):
        msm_id, status, count = future.result()
        # Process results
```

**Recommendation:** Use ThreadPoolExecutor with max_workers=3-4 for multi-measurement dashboards.

---

## 10. Traceroute Raw Data Structure

**Important:** Raw traceroute data has different structure than Sagan's simplified `ip_path`:

```python
# Raw result['result'] structure
{
    'hop': 1,
    'result': [
        {'from': '10.10.254.1', 'ttl': 255, 'size': 88, 'rtt': 0.52},
        {'from': '10.10.254.1', 'ttl': 255, 'size': 88, 'rtt': 0.445},
        {'from': '10.10.254.1', 'ttl': 255, 'size': 88, 'rtt': 0.427}
    ]
}

# Sagan converts to ip_path
[['10.10.254.1', '10.10.254.1', '10.10.254.1'], ...]  # list of lists

# For detailed hop analysis, access raw data
for hop in raw['result']:
    hop_num = hop.get('hop')
    responses = hop.get('result', [])
    rtt_values = [r.get('rtt') for r in responses]
    ips = [r.get('from') for r in responses]
```

**Key fields in each hop response:**
- `from` - IP address of the hop
- `rtt` - Round-trip time in milliseconds
- `ttl` - Time-to-live field value
- `size` - Response packet size
- `dup` - Duplicate indicator (if present)
- `x` - Error code for timeout/unreachable hops

---

## 9. Code Examples

### Fetch and Parse Ping Data
```python
from ripe.atlas.cousteau import AtlasResultsRequest
from ripe.atlas.sagan import PingResult
from datetime import datetime, timedelta

# Calculate time range
now = datetime.utcnow()
start_time = int((now - timedelta(hours=1)).timestamp())
stop_time = int(now.timestamp())

# Fetch results
req = AtlasResultsRequest(
    msm_id=135679657,
    start=start_time,
    stop=stop_time
)

status, results = req.get()

if status:
    for result in results:
        ping = PingResult(result)
        print(f"Probe {ping.probe_id}: {ping.rtt_average:.2f}ms")
else:
    print(f"Error: {results.get('error', {}).get('detail')}")
```

### Fetch and Parse Traceroute Data
```python
from ripe.atlas.cousteau import AtlasResultsRequest
from ripe.atlas.sagan import TracerouteResult

req = AtlasResultsRequest(
    msm_id=135679668,
    start=int((now - timedelta(hours=1)).timestamp()),
    stop=int(now.timestamp())
)

status, results = req.get()

if status:
    for result in results:
        tr = TracerouteResult(result)
        unique_ips = set()
        for hop in tr.ip_path:
            for ip in hop:
                if ip:
                    unique_ips.add(ip)
        print(f"Probe {tr.probe_id}: {len(tr.ip_path)} hops, IPs: {unique_ips}")
```

