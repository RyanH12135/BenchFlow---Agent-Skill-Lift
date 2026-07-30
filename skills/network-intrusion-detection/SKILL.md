---
name: network-intrusion-detection
description: >
  Analyzing network PCAP captures with scapy — protocol statistics, packet size
  distributions, entropy calculations, and time-series traffic patterns. Use when
  the task involves parsing .pcap/.pcapng files, computing network metrics
  (packet counts by protocol, byte distributions, port/IP entropy, packets-per-minute),
  or detecting anomalies from traffic metadata.
  Do NOT use for application-layer analysis (HTTP/DNS content), or when raw packet
  payloads need inspection beyond headers.
---

# Network Packet Analysis with Scapy

## When to use this skill
- Parsing PCAP files to extract statistical network metrics
- Computing protocol breakdowns (TCP/UDP/ICMP/ARP counts)
- Calculating entropy on source/destination ports and IPs
- Time-series analysis of packet rates
- Detecting anomalies from traffic volume and distribution changes
- Do NOT use for: deep packet inspection, payload decryption, or application-layer protocol parsing (HTTP headers, DNS queries)

## Core Concepts

### Shannon Entropy for Network Analysis
Entropy measures the randomness of a distribution. High entropy = uniform/spread out (normal traffic). Low entropy = concentrated (possible attack):

```python
import math
from collections import Counter

def shannon_entropy(counter: Counter) -> float:
    total = sum(counter.values())
    if total == 0:
        return 0.0
    entropy = 0.0
    for count in counter.values():
        if count > 0:
            p = count / total
            entropy -= p * math.log2(p)
    return round(entropy, 4)
```

**Interpretation**:
- dst_port_entropy > 6.0: diverse destination ports (normal browsing)
- dst_port_entropy < 3.0: concentrated on few ports (possible scan or exfil)
- src_ip_entropy suddenly dropping: fewer sources (possible DDoS source consolidation)

## Procedure

### Step 1: Load and filter packets
```python
from scapy.all import IP, TCP, UDP, ICMP, ARP, rdpcap
from collections import Counter, defaultdict
import math

packets = rdpcap("capture.pcap")  # or .pcapng

# Filter by protocol
ip_packets   = [p for p in packets if IP in p]
tcp_packets  = [p for p in packets if TCP in p]
udp_packets  = [p for p in packets if UDP in p]
icmp_packets = [p for p in packets if ICMP in p]
arp_packets  = [p for p in packets if ARP in p]
```

**Success criteria**: You have filtered lists for at least TCP, UDP, ICMP, and ARP.

### Step 2: Compute basic metrics
```python
# Protocol counts
results = {
    "total_packets": len(packets),
    "protocol_tcp": len(tcp_packets),
    "protocol_udp": len(udp_packets),
    "protocol_icmp": len(icmp_packets),
    "protocol_arp": len(arp_packets),
    "protocol_ip_total": len(ip_packets),
}

# Size statistics
sizes = [len(p) for p in packets]
results["total_bytes"] = sum(sizes)
results["avg_packet_size"] = round(sum(sizes) / len(packets), 2)
results["min_packet_size"] = min(sizes)
results["max_packet_size"] = max(sizes)
```

### Step 3: Time-series traffic analysis
```python
timestamps = sorted(float(p.time) for p in packets if hasattr(p, 'time'))
if len(timestamps) > 1:
    start_time = min(timestamps)
    end_time = max(timestamps)
    duration = end_time - start_time
    results["duration_seconds"] = round(duration, 2)

    # Bucket packets by minute
    minute_buckets = defaultdict(int)
    for ts in timestamps:
        minute = int((ts - start_time) / 60)
        minute_buckets[minute] += 1

    ppm = list(minute_buckets.values())
    results["packets_per_minute_avg"] = round(sum(ppm) / len(ppm), 2)
    results["packets_per_minute_max"] = max(ppm)
    results["packets_per_minute_min"] = min(ppm)
```

**Common pitfall**: `p.time` is relative in some formats. Use `float(p.time)` to normalize.

### Step 4: Port and IP entropy
```python
# Port entropy — collect from TCP and UDP
dst_ports = Counter()
src_ports = Counter()
for pkt in tcp_packets:
    dst_ports[pkt[TCP].dport] += 1
    src_ports[pkt[TCP].sport] += 1
for pkt in udp_packets:
    dst_ports[pkt[UDP].dport] += 1
    src_ports[pkt[UDP].sport] += 1

results["dst_port_entropy"] = shannon_entropy(dst_ports)
results["src_port_entropy"] = shannon_entropy(src_ports)
results["unique_dst_ports"] = len(dst_ports)
results["unique_src_ports"] = len(src_ports)

# IP entropy
src_ips = Counter(p[IP].src for p in ip_packets)
dst_ips = Counter(p[IP].dst for p in ip_packets)
results["src_ip_entropy"] = shannon_entropy(src_ips)
results["dst_ip_entropy"] = shannon_entropy(dst_ips)
results["unique_src_ips"] = len(src_ips)
results["unique_dst_ips"] = len(dst_ips)

# Top talkers
results["top_src_ips"] = src_ips.most_common(5)
results["top_dst_ips"] = dst_ips.most_common(5)
results["top_dst_ports"] = dst_ports.most_common(5)
```

### Step 5: Output
Write results to the format specified by the task (CSV or JSON):

```python
# CSV output
import csv
with open("network_stats.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["metric", "value"])
    for key, value in results.items():
        writer.writerow([key, value])

# JSON output
import json
with open("network_stats.json", "w") as f:
    json.dump(results, f, indent=2)
```

## Negative Examples

- **Do NOT** try to inspect encrypted payload contents — TLS/HTTPS payloads are not readable. Focus on metadata.
- **Do NOT** use `len(packets)` for per-protocol counts — always filter by protocol layer first.
- **Do NOT** compute entropy without `round(..., 4)` — floating-point precision differences can cause test failures.
- **Do NOT** forget ARP packets — they are not IP packets (`IP in p` is False for ARP).

## Worked Example

Input: `capture.pcap` with 10000 packets

```python
packets = rdpcap("capture.pcap")
print(f"Loaded {len(packets)} packets")

src_ips = Counter(p[IP].src for p in packets if IP in p)
print(f"Unique source IPs: {len(src_ips)}")
print(f"Top source: {src_ips.most_common(1)[0]}")

dst_ports = Counter()
for p in packets:
    if TCP in p: dst_ports[p[TCP].dport] += 1
    elif UDP in p: dst_ports[p[UDP].dport] += 1
print(f"Port entropy: {shannon_entropy(dst_ports):.4f}")
```
