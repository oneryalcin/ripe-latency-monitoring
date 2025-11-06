# Active Measurements

## Ping Measurements (5 min interval)

### Measurement ID: 135679657
- **Type**: Ping
- **Target**: US-East-1 (54.239.28.168)
- **Target Service**: EC2
- **Purpose**: Latency monitoring
- **Interval**: 300 seconds (5 minutes)
- **Status**: Ongoing ✔
- **Probes**: 61581, 62906, 27588 (3 probes scheduled)
- **Baseline**: 120-150ms
- **Alert Threshold**: >200ms or >1% packet loss
- **URL**: https://atlas.ripe.net/measurements/135679657
- **AWS Region**: us-east-1 (Virginia)

### Measurement ID: 135679682
- **Type**: Ping
- **Target**: US-East-2 (52.95.16.123)
- **Target Service**: ELB (Elastic Load Balancing)
- **Purpose**: Latency monitoring
- **Interval**: 300 seconds (5 minutes)
- **Status**: Ongoing ✔
- **Probes**: 61581, 62906, 27588 (3 probes scheduled)
- **Baseline**: 120-150ms
- **Alert Threshold**: >200ms or >1% packet loss
- **URL**: https://atlas.ripe.net/measurements/135679682
- **AWS Region**: us-east-2 (Ohio)

## TCP Traceroute Measurements (15 min interval)

### Measurement ID: 135679668
- **Type**: TCP Traceroute
- **Target**: US-East-1 (54.239.28.168)
- **Protocol**: TCP port 443 with Paris mode (--paris 16)
- **Purpose**: Path analysis and bottleneck identification
- **Interval**: 900 seconds (15 minutes)
- **Status**: Ongoing ✔
- **Probes**: 61581, 62906, 27588
- **Key hops to monitor**: 62.154.5.254 (transatlantic)
- **URL**: https://atlas.ripe.net/measurements/135679668
- **AWS Region**: us-east-1 (Virginia)

### Measurement ID: 135679666
- **Type**: TCP Traceroute
- **Target**: US-East-2 (52.95.16.123)
- **Protocol**: TCP port 443 with Paris mode (--paris 16)
- **Purpose**: Path analysis and bottleneck identification
- **Interval**: 900 seconds (15 minutes)
- **Status**: Ongoing ✔
- **Probes**: 61581, 62906, 27588
- **Key hops to monitor**: 87.245.233.113 (transatlantic)
- **URL**: https://atlas.ripe.net/measurements/135679666
- **AWS Region**: us-east-2 (Ohio)

## HTTP Measurement (30 min interval)

### Measurement (Pending)
- **Type**: HTTP
- **Target**: us-qas-as14907.anchors.atlas.ripe.net (Wikimedia anchor)
- **Location**: Leesburg, VA (same as AWS US-East-1)
- **IP**: 208.80.155.69
- **Purpose**: Application-layer performance indicator
- **Interval**: 1800 seconds (30 minutes)
- **Baseline**: ~257ms total HTTP transaction
- **Status**: Pending creation

## Summary Table

| ID | Type | Target Region | Interval | Status |
|----|------|---|----------|--------|
| 135679657 | Ping | US-East-1 | 5 min | Ongoing |
| 135679682 | Ping | US-East-2 | 5 min | Ongoing |
| 135679668 | Traceroute | US-East-1 | 15 min | Ongoing |
| 135679666 | Traceroute | US-East-2 | 15 min | Ongoing |
| TBD | HTTP | Leesburg VA | 30 min | Pending |

## Testing Results (as of Nov 5, 2025)

### Measurement 135679657 - Latest Results
```
PING 54.239.28.168
48 bytes from 54.239.28.168 via probe #27588: times=338.236 ms, 342.912 ms, 346.545 ms
48 bytes from 54.239.28.168 via probe #61581: times=133.081 ms, 132.527 ms, 132.751 ms
48 bytes from 54.239.28.168 via probe #62906: times=113.958 ms, 113.407 ms, 114.362 ms

9 packets transmitted, 9 received, 0.0% loss
rtt min/med/avg/max = 113.407/132.751/196.420/346.545 ms
```

All probes reporting successfully.
