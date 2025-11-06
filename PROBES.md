# RIPE Atlas Probes Configuration

## Active Probes Used

### Probe #61581
- **Location**: Kosovo (XK)
- **ISP/ASN**: IPKO (AS21246)
- **IP Address**: 46.99.219.99
- **Coverage**: Direct - Pristina call center
- **Call Center Target**: 46.99.212.83 (IPKO Telecommunications LLC)
- **Status**: Reporting ✔

### Probe #62906
- **Location**: Macedonia (MK)
- **ISP/ASN**: Makedonski Telekom (AS6821)
- **IP Address**: 79.125.170.130
- **Coverage**: Direct - Diber call center
- **Call Center Target**: 62.162.126.10 (Makedonski Telekom AD-Skopje)
- **Status**: Reporting ✔

### Probe #27588
- **Location**: Albania (AL)
- **ISP/ASN**: ONE Albania (AS42313)
- **IP Address**: 79.106.228.82
- **Coverage**: Proxy for TelKos (Pristina)
- **Call Center Target**: 185.191.167.236 (TelKos L.L.C, AS206262)
- **Purpose**: TelKos BGP upstream provider route
- **Status**: Reporting ✔

## ISP Coverage Analysis

| ISP | Location | Probe | Coverage Type | Status |
|-----|----------|-------|---------------|--------|
| IPKO | Pristina | 61581 | Direct match | ✅ Covered |
| Makedonski Telekom | Diber | 62906 | Direct match | ✅ Covered |
| TelKos | Pristina | 27588 | Proxy (upstream) | 🔄 Proxy Coverage |
| Akton | Diber | - | None | ❌ No Coverage |

## Call Center Infrastructure

### Pristina (Kosovo)
```
TelKos L.L.C
├─ IP: 185.191.167.236
├─ ASN: AS206262
├─ BGP Upstreams: AS34772 (Neotel), AS174 (Cogent), AS202441 (Telekom Srbija), AS1299 (Telia), AS42313 (ONE Albania)
└─ Monitoring Probe: #27588 (ONE Albania/AS42313)

IPKO Telecommunications LLC
├─ IP: 46.99.212.83
├─ ASN: AS21246
└─ Monitoring Probe: #61581 (direct)
```

### Diber (North Macedonia)
```
Makedonski Telekom AD-Skopje
├─ IP: 62.162.126.10
├─ ASN: AS6821
└─ Monitoring Probe: #62906 (direct)

Akton d.o.o.
├─ IP: 82.214.85.253
├─ ASN: AS25467
├─ Only has Croatian probes
└─ Monitoring: Not feasible
```

## Probe Commands

### Check Probe Status
```bash
ripe-atlas probe-info 61581
ripe-atlas probe-info 62906
ripe-atlas probe-info 27588
```

### Alternative Probes (if primary fails)
- **Kosovo**: Serbian probes (if political situation allows)
- **Macedonia**: Bulgarian probes (neighboring)
- **Albania**: Probe 21750 (backup, same AS42313)

### Search for Probes
```bash
# By country
ripe-atlas probe-search --country xk
ripe-atlas probe-search --country mk

# By ASN
ripe-atlas probe-search --asn 21246
ripe-atlas probe-search --asn 42313
```

## Baseline Performance (Daytime)

### From Kosovo (IPKO - Probe #61581)
- Ping to US-East-1: ~132ms
- TCP trace completion: ~133ms
- HTTP to Leesburg: ~257ms

### From Macedonia (Makedonski - Probe #62906)
- Ping to US-East-1: ~127-147ms
- TCP trace completion: ~145ms
- HTTP to Leesburg: ~260ms

### From Albania (ONE/TelKos proxy - Probe #27588)
- Ping to US-East-1: ~122ms
- TCP trace completion: ~125ms
- HTTP to Leesburg: ~250ms
- *Note: Currently showing ~340ms in recent tests (may indicate higher congestion)*
