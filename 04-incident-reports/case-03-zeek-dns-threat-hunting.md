# Incident Report — Case 03: Zeek Network Security Monitoring (NSM), DNS Tunneling & Scanner Threat Hunting

| Incident Field | Details |
| :--- | :--- |
| **Incident / Ticket ID** | `KAN-6` (Jira Cloud SOC Queue) |
| **Incident Classification** | Command & Control / Reconnaissance — DNS Tunneling (`T1071.004`) & Automated Vulnerability Scanning (`T1595.002`) |
| **MITRE ATT&CK Mapping** | `TA0011` (Command & Control: `T1071.004`) / `TA0043` (Reconnaissance: `T1595.002`) / `T1205` |
| **Custom Detection Rules** | Zeek JSON (`conn.log`, `dns.log`, `http.log`, `ssl.log`, `weird.log`) -> Wazuh Custom Rules `100200`–`100203` (Levels `8`–`10`) |
| **Attacker Source (IOC)** | `10.20.1.10` (`Kali-RedTeam` — Subnet A `10.20.1.0/24`) |
| **Inline NSM Sensor** | `suricata-gw-01` (`10.20.1.254` <-> `10.20.2.254` / Tailscale `100.75.191.5`) |
| **Protected Target Server** | `ubuntu-ssh-01` (`10.20.2.20` — Subnet B `10.20.2.0/24`) |
| **Threat Intel Verdict** | **Malicious** — AbuseIPDB `100/100` (`DE`, `Artikel10 e.V.`) \| VirusTotal `12 malicious / 5 suspicious` |
| **Analyst Disposition** | **True Positive** — `APPROVED_CONTAINMENT_BLOCK` |

---

## 1. Executive Summary
To complement signature-based IDS/IPS enforcement on `suricata-gw-01`, **Zeek Network Security Monitoring (NSM)** was upgraded from tab-separated `conn.log` syslog output to structured **JSON protocol telemetry** across `conn.log`, `dns.log`, `http.log`, `ssl.log`, and `weird.log`.

During simulated adversary activity from `Kali-RedTeam` (`10.20.1.10`) targeting Subnet B (`10.20.2.20`), Zeek captured both an automated **Nikto vulnerability scanner** HTTP probe (`User-Agent: Nikto/2.1.6`) and a **50-character high-entropy DNS subdomain query** (`a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5.vanguard.local`) indicative of covert DNS tunneling/exfiltration. Custom Wazuh rules **`100201`** and **`100202`** escalated both events to **Severity Level 10**, triggering `03-python-soar-automation/alert_enricher.py` to enrich the source IOC via **AbuseIPDB** and **VirusTotal** and provision Jira incident ticket **`KAN-6`**.

---

## 2. NSM Sensor Engineering & Custom Detection Rules
1. **Zeek JSON Serialization (`suricata-gw-01`):** Appended `@load policy/tuning/json-logs.zeek` to `/opt/zeek/share/zeek/site/local.zeek` and deployed via `zeekctl deploy`.
2. **Wazuh Agent Multi-Protocol Ingestion (`/var/ossec/etc/ossec.conf`):** Configured `<log_format>json</log_format>` collectors for `conn.log`, `dns.log`, `http.log`, `ssl.log`, and `weird.log`.
3. **Custom Wazuh Correlation Rules (`02-detection-rules/wazuh-custom-rules/local_rules.xml`):**
   * **Rule `100200` (Level `3`):** Base Zeek JSON decoder rule matching `id.orig_h`.
   * **Rule `100201` (Level `10` — `T1595.002`):** Detects automated web vulnerability scanners (`Nikto`, `Nmap`, `SQLmap`, `Gobuster`, `Masscan`) via `user_agent` inspection in `http.log`.
   * **Rule `100202` (Level `10` — `T1071.004`):** Flags anomalously long subdomain queries (`>= 45` characters) in `dns.log` indicative of DNS tunneling or C2 exfiltration.
   * **Rule `100203` (Level `8` — `T1205`):** Alerts on malformed packets and protocol violations logged in Zeek `weird.log`.

---

## 3. Red-Team Attack Simulations (`Kali-RedTeam` -> Subnet B)
* **Automated Scanner Probe (`Rule 100201`):**
  ```bash
  curl -I -A "Nikto/2.1.6" "http://10.20.2.20:8080/"
  ```
* **Covert DNS Tunneling Query (`Rule 100202`):**
  ```bash
  dig @10.20.2.20 a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0u1v2w3x4y5.vanguard.local +tries=1 +time=1
  ```
* **Malformed HTTP Protocol Probe (`Rule 100203`):**
  ```bash
  printf "GET / HTTP\(/1.1\r\nHost:\) 10.20.2.20\(\r\nBad Header Without Colon\r\n\r\\)n" | nc -w 2 10.20.2.20 8080
  ```

---

## 4. Verification Evidence & Jira SOAR Escalation (`KAN-6`)

### A. Zeek Structured JSON Telemetry & Wazuh Agent Ingestion (`suricata-gw-01`)
![Zeek JSON Telemetry](../assets/screenshots/13a-case3-zeek-json-agent-telemetry.png)

### B. Custom Wazuh Zeek Detection Rules (`100200`–`100203`)
![Wazuh Zeek Custom Rules](../assets/screenshots/13b-case3-wazuh-zeek-custom-rules.png)

### C. Red-Team Scanner & DNS Tunneling Execution (`Kali-RedTeam`)
![Kali Zeek Simulations](../assets/screenshots/14a-case3-kali-zeek-dns-http-attacks.png)

### D. Wazuh Alert Triage & Human-in-the-Loop Python SOAR Execution
![Wazuh Alerts and SOAR](../assets/screenshots/14b-case3-wazuh-alerts-and-soar-jira.png)

### E. Jira Cloud Incident Ticket (`KAN-6`) — Automated Enrichment & Analyst Containment Decision
![Jira Ticket Top](../assets/screenshots/14c-case3-jira-ticket-top.png)
![Jira Ticket Decision](../assets/screenshots/14d-case3-jira-ticket-decision.png)
