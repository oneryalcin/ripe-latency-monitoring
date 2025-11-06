# RIPE Atlas Call Center Monitoring

## Project Overview
Monitoring setup to detect evening latency spikes affecting call centers in Pristina (Kosovo) and Diber (North Macedonia) connecting to AWS US-East-1 (Virginia) and US-East-2 (Ohio) regions.

## References
- **Original Documentation**: https://gist.github.com/oneryalcin/ede43173b5b989555e9464f027f8a776
- **Gist ID**: ede43173b5b989555e9464f027f8a776

## Key Files in This Project
- `MEASUREMENTS.md` - Active measurement IDs and configurations
- `PROBES.md` - Probe details and coverage analysis
- `SETUP.md` - Setup instructions and API configuration
- `ANALYSIS.md` - Baseline metrics and performance indicators

## Quick Start
```bash
# View a measurement's info
ripe-atlas measurement-info 135679657

# Get latest results
ripe-atlas report 135679657

# Stream live results
ripe-atlas stream 135679657
```

## Setup Status
✅ uv package manager: v0.9.7 (updated from 0.6.4)
✅ ripe-atlas-tools: v3.2.0 installed
✅ API key: Configured
✅ Initial test: Successful (measurement 135679657 returning results)
