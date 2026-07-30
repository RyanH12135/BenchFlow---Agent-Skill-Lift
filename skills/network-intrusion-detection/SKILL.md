---
name: network-intrusion-detection
description: >
  Network intrusion detection and security monitoring procedures — PCAP analysis,
  Suricata/Snort rule authoring, DAPT framework usage, Zeek/Bro log parsing, and
  network attack pattern identification (DDoS, port scanning, data exfiltration,
  C2 communication). Use when the task involves network traffic analysis, IDS/IPS
  rule writing, security log investigation, or network forensics.
  Do NOT use for web application security (WAF, SQL injection), host-based
  intrusion detection (HIDS), or malware reverse engineering.
---

# Network Intrusion Detection

## When to use this skill
- Analyzing PCAP files or network traffic captures for security incidents
- Writing or modifying Suricata/Snort detection rules
- Using the DAPT framework for intrusion detection evaluation
- Parsing Zeek/Bro connection logs for anomaly detection
- Identifying network attack patterns: DDoS, port scans, data exfiltration, C2 beacons
- Do NOT use for: web app security (XSS, SQLi), host forensics, malware analysis

## Core Concepts

### The Intrusion Detection Pipeline
```
Packet Capture → Protocol Parsing → Feature Extraction → Detection → Alert/Response
    (PCAP)       (Zeek/Suricata)    (stats/patterns)   (rules/ML)   (log/alert)
```

### Common Network Attack Patterns

| Attack Type | Network Signature | Indicators |
|-------------|-------------------|------------|
| Port Scan | Many SYN packets to different ports from same source | High connection rate, sequential ports |
| DDoS (Volumetric) | Massive traffic from many sources to single target | Spike in packets/sec, uniform packet sizes |
| Data Exfiltration | Large outbound transfers to unusual external IPs | Asymmetric bytes_in/bytes_out ratio |
| C2 Beaconing | Periodic outbound connections at fixed intervals | Regular timing pattern, small payloads |
| DNS Tunneling | Unusually long DNS queries, high TXT record volume | DNS query entropy, query length distribution |
| ARP Spoofing | Duplicate IP-MAC mappings | Gratuitous ARP packets |

### Key Log Fields (Zeek/Bro format)

```
conn.log:  ts, uid, id.orig_h, id.orig_p, id.resp_h, id.resp_p,
           proto, service, duration, orig_bytes, resp_bytes, conn_state
dns.log:   ts, uid, id.orig_h, query, qtype_name, rcode_name, answers
http.log:  ts, uid, id.orig_h, host, uri, user_agent, status_code
```

### Suricata Rule Structure
```
action protocol source_ip source_port direction dest_ip dest_port (msg:"..."; content:"..."; sid:N;)
```

Example — detect HTTP request to a known malicious domain:
```
alert http $HOME_NET any -> $EXTERNAL_NET any (msg:"C2 to known malicious domain";
  content:"evil.example.com"; http_host; sid:1000001; rev:1;)
```

## Procedure

### Step 1: Understand the detection task
1. Identify what type of attack or anomaly you are looking for.
2. Check what log sources are available: PCAP, Zeek logs, Suricata alerts, NetFlow, etc.
3. Understand the network topology: internal subnets (`$HOME_NET`), external (`$EXTERNAL_NET`),
   and any special segments (DMZ, OT network).
4. **Success criteria**: You can state in one sentence what constitutes a detection hit vs. false alarm.

### Step 2: Parse and preprocess network data
1. **For PCAP files**:
   - Use `tshark`, `tcpdump`, or Python `scapy` to extract packet data
   - Group packets into flows: (src_ip, dst_ip, src_port, dst_port, protocol)
   - Calculate per-flow statistics: packet count, byte count, duration, packet size distribution
2. **For Zeek/Bro logs**:
   - Read `conn.log` first — it provides the connection summary
   - Join with `dns.log`, `http.log`, etc. on the `uid` field for context
   - Filter out noise: multicast, broadcast, internal-only traffic (unless task specifies otherwise)
3. **Negative example**: Do NOT analyze encrypted payload contents — you cannot decrypt TLS.
   Focus on metadata (packet sizes, timing, connection patterns) instead.
4. **Success criteria**: You have a clean dataset of flows/connections with at least:
   timestamp, source, destination, protocol, bytes sent, bytes received.

### Step 3: Write detection logic
1. **Rule-based detection** (Suricata/Snort):
   - Write rules targeting specific patterns identified in the task
   - Use `content` with hex strings (`|xx xx|`) for binary protocol fields
   - Set appropriate `classtype` and `priority` for each rule
   - Test rules against the provided PCAP: `suricata -r capture.pcap -S rules.rules`
   - **Success criteria**: Rule fires on the attack traffic AND does NOT fire on benign traffic
     in the same capture.
2. **Statistical detection** (Python):
   - Calculate baseline statistics from benign traffic periods
   - Identify anomalies: values > 3 standard deviations from baseline
   - Common features: packets/sec, bytes/sec, unique destination IPs, connection duration
   - **Success criteria**: Anomaly score clearly separates attack from normal traffic.

### Step 4: Evaluate detection performance
1. If ground truth labels are provided:
   - True Positive (TP): attack correctly flagged
   - False Positive (FP): benign traffic incorrectly flagged
   - False Negative (FN): attack missed
   - Precision = TP / (TP + FP), Recall = TP / (TP + FN)
2. **Negative example**: A rule that alerts on ALL traffic achieves 100% recall but 0% precision.
   That is useless. Balance both metrics.
3. **Success criteria**: Precision and recall are both above 0.5 unless the task specifies
   a specific trade-off preference.

### Step 5: Document findings
1. For each detection, report: what was detected, when (timestamps), which hosts involved,
   what evidence supports the finding, and confidence level.
2. Format output as specified by the task (JSON report, annotated CSV, alert file, etc.).
3. **Success criteria**: Another analyst could reproduce your findings from your documentation.

## Worked Example

### Input
Task: "Analyze capture.pcap for signs of data exfiltration and report any suspicious flows."

### Analysis
1. Parse PCAP: extract all TCP/UDP flows with byte counts
2. Calculate bytes_out/bytes_in ratio per internal host
3. Normal profile: ratio ≈ 0.3-0.5 (more data received than sent for typical browsing)
4. Flagged host 192.168.1.105: ratio = 15.7, 2.3 GB outbound to 203.0.113.42:443
5. Check timing: sustained transfer over 45 minutes at consistent 6-8 Mbps
6. Check DNS: host 192.168.1.105 queried "backup.example.net" 5 minutes before transfer
7. Conclusion: High-confidence data exfiltration — unusual destination, extreme byte asymmetry,
   sustained transfer pattern, DNS lookup immediately preceding transfer

### Output
```json
{
  "finding": "Data exfiltration via HTTPS",
  "source_host": "192.168.1.105",
  "destination": "203.0.113.42:443",
  "bytes_exfiltrated": 2415919104,
  "duration_seconds": 2700,
  "confidence": "high",
  "evidence": [
    "bytes_out/in ratio of 15.7 vs baseline 0.3-0.5",
    "sustained 6-8 Mbps transfer for 45 minutes",
    "non-standard destination not in known service list",
    "DNS lookup for backup.example.net 5 minutes prior"
  ]
}
```

## References

- Suricata Rules Documentation: https://docs.suricata.io/en/latest/rules/
- Zeek Log Format Reference: https://docs.zeek.org/en/master/logs/
- DAPT Framework: https://github.com/dapt-labs/dapt
- For task-specific detection logic, always read the provided task inputs first —
  the network topology, attack scenario, and detection goals determine the approach
