---
name: network-intrusion-detection
description: >
  Network traffic analysis and intrusion detection toolkit. Use when the task involves
  PCAP analysis with scapy, Suricata IDS rule execution against packet captures, HTTP
  traffic summarization from PCAP, network metric computation (protocol stats, port/IP
  entropy, packets-per-minute), or anomaly detection from traffic metadata.
  Provides executable Python and shell scripts.
  Do NOT use for web application security, host forensics, or malware analysis.
---

# Network Traffic Analysis & Intrusion Detection

Provides scripts for PCAP analysis, Suricata IDS rule execution, and network traffic metrics.

## Scripts

### `pcap_utils.py` — PCAP statistical analysis

Compute comprehensive network metrics from a packet capture:
```python
from scripts.pcap_utils import analyze_pcap

results = analyze_pcap("capture.pcap")
# Returns dict with: total_packets, protocol_tcp/udp/icmp/arp counts,
# total_bytes, avg/min/max packet size, duration_seconds,
# packets_per_minute (avg/max/min), dst/src port entropy,
# unique dst/src ports, src/dst IP entropy, top talkers
```

Or use as a standalone module to import and extend for custom metrics.

### `run_suricata_offline.sh` — Suricata offline analysis

Run Suricata IDS rules against a PCAP file:
```bash
bash scripts/run_suricata_offline.sh <pcap_file> <rules_file> <output_dir>
```
Outputs: `eve.json` (Suricata alerts in JSON), `fast.log` (human-readable alerts), `stats.log`.

### `summarize_http_requests.sh` — HTTP traffic triage

Extract and summarize HTTP requests from a PCAP:
```bash
bash scripts/summarize_http_requests.sh <pcap_file>
```
Outputs: list of HTTP hosts, URIs, and user agents observed in the traffic.

## Procedure

### Step 1: Determine analysis type
- **Statistical analysis only**: use `pcap_utils.py` directly
- **Rule-based IDS detection**: use `run_suricata_offline.sh` with a rules file
- **HTTP investigation**: use `summarize_http_requests.sh` first, then drill down

### Step 2: Load the PCAP
```python
from scapy.all import rdpcap
packets = rdpcap("capture.pcap")
```

### Step 3: Run the appropriate script
```bash
# For stats
python3 -c "from scripts.pcap_utils import analyze_pcap; import json; json.dump(analyze_pcap('capture.pcap'), open('stats.json','w'), indent=2)"

# For Suricata
bash scripts/run_suricata_offline.sh capture.pcap rules.rules output/
```

### Step 4: Extract and format results
Read the script output (JSON, CSV, or eve.json) and extract the specific metrics or alerts the task requires.

## Key Concepts

### Shannon Entropy for Anomaly Detection
- High entropy (>6.0): diverse ports/IPs — normal traffic
- Low entropy (<3.0): concentrated — possible scan, DDoS, or exfiltration
- Sudden entropy drops: indicate traffic pattern change

### Suricata Rule Quick Reference
```
alert http $HOME_NET any -> $EXTERNAL_NET any (msg:"alert message";
  content:"pattern"; http_host; sid:1000001; rev:1;)
```

## Negative Examples
- Do NOT try to parse PCAP manually — use scapy via pcap_utils.py
- Do NOT run Suricata without a rules file — it produces no alerts
- Do NOT inspect encrypted payloads — focus on metadata (sizes, timing, ports)
- Do NOT forget ARP packets are separate from IP packets
