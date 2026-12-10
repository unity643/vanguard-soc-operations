# Incident Report — Case 04: Inline Suricata IDS-to-IPS Web Exploit Detection & Prevention

| Incident Field | Details |
| :--- | :--- |
| **Incident / Ticket ID** | `KAN-5` (Jira Cloud SOC Queue) |
| **Incident Classification** | Initial Access — HTTP Directory Traversal Exploit (`T1190`) |
| **MITRE ATT&CK Mapping** | `TA0001` (Initial Access) / `T1190` (Exploit Public-Facing Application) |
| **Custom Detection Rules** | Suricata `SID 9000001` (`local.rules`) -> Wazuh Custom Rule `100101` (Level `11`) |
| **Attacker Source (IOC)** | `10.20.1.10` (`Kali-RedTeam` — Subnet A `10.20.1.0/24`) |
| **Inline Security Gateway** | `suricata-gw-01` (`10.20.1.254` <-> `10.20.2.254` / Tailscale `100.75.191.5`) |
| **Protected Target Server** | `ubuntu-ssh-01` (`10.20.2.20:8080` — Subnet B `10.20.2.0/24`) |
| **Threat Intel Verdict** | **Malicious** — AbuseIPDB `100/100` (`DE`, `Artikel10 e.V.`) \| VirusTotal `14 malicious / 4 suspicious` |
| **Phase 1 Disposition** | **True Positive** — `APPROVED_CONTAINMENT_BLOCK` (Escalating IDS -> Inline IPS) |

---

## 1. Executive Summary
During active red-team web application testing against Subnet B (`10.20.2.20:8080`), attacker node `10.20.1.10` transmitted an unnormalized HTTP directory-traversal payload (`GET /../../../../etc/passwd`) across inline gateway `suricata-gw-01`.

In **Phase 1 (Passive IDS Mode)**, custom Suricata signature **`SID 9000001`** detected the traversal sequence on interface `enp0s8` (`"action": "allowed"`) and forwarded the structured `eve.json` telemetry to the Cloud Wazuh SIEM Manager, triggering custom correlation **Rule `100101` (Severity Level `11`)**. Python SOAR (`03-python-soar-automation/alert_enricher.py`) enriched the IOC via **AbuseIPDB** and **VirusTotal** and provisioned Jira incident ticket **`KAN-5`**, where the analyst approved active inline IPS containment.

---

## 2. Phase 1: Custom Detection Engineering & IDS Triage
* **Adversary Exploit Request (`Kali-RedTeam`):**
  ```bash
  curl -v --path-as-is "http://10.20.2"
  ```
* **Custom Suricata Signature (`02-detection-rules/suricata-ips-rules/local.rules`):**
  ```text
  alert tcp 10.20.1.0/24 any -> 10.20.2.0/24 8080 (msg:"VANGUARD-IDS HTTP Directory Traversal Exploit Attempt"; flow:established,to_server; content:"../"; sid:9000001; rev:1;)
  ```
* **Custom Wazuh Correlation Rule (`02-detection-rules/wazuh-custom-rules/local_rules.xml`):** Chained off Suricata JSON decoder (`if_sid: 86601`), matching `VANGUARD-IDS` to elevate severity to **Level `11`** with MITRE **`T1190`** attribution.

---

## 3. Phase 1 Verification Evidence (IDS Detection & Jira SOAR `KAN-5`)

### A. Red-Team HTTP Directory Traversal Request (`Kali-RedTeam`)
![Kali Directory Traversal Request](../assets/screenshots/10a-case4-kali-traversal-ids.png)

### B. Suricata `eve.json` Passive IDS Alert (`SID 9000001` — `"action": "allowed"`)
![Suricata IDS Alert](../assets/screenshots/10b-case4-suricata-ids-alert.png)

### C. Python SOAR Enrichment & Analyst Decision Gate
![Python SOAR Terminal](../assets/screenshots/11a-case4-soar-hitl-terminal.png)

### D. Jira Cloud Incident Ticket (`KAN-5`) — Automated Triage & Analyst Decision
![Jira Ticket Top](../assets/screenshots/11b-case4-jira-ticket-top.png)
![Jira Ticket Comment](../assets/screenshots/11c-case4-jira-ticket-comment.png)

---

## 4. Phase 2: Inline `NFQUEUE` IPS Upgrade & Real-Time Exploit Prevention

### IPS Enforcement Engineering (`suricata-gw-01`)
1. **Signature Action Escalation:** Modified `SID 9000001` in `/var/lib/suricata/rules/suricata.rules` from passive `alert` to active inline **`drop`**.
2. **Kernel `NFQUEUE` Interception:** Inserted `sudo iptables -I FORWARD -j NFQUEUE --queue-num 0` so all traffic traversing `10.20.1.0/24` <-> `10.20.2.0/24` passes through user-space Queue `0` before forwarding.
3. **Inline Daemon Activation:** Launched `suricata -c /etc/suricata/suricata.yaml -q 0 -D`, binding `RX-NFQ#0` directly to kernel Queue `0`.

### Phase 2 Verification Evidence (Inline IPS Drop)

#### A. Kali Exploit Dropped Mid-Flight (`GET /../../../../etc/passwd` Hung After TCP Handshake)
![Suricata IPS Blocked Request](../assets/screenshots/12a-case4-suricata-ips-blocked.png)

#### B. Suricata `eve.json` Inline IPS Verdict (`SID 9000001` — `"action": "blocked"`)
![Suricata IPS Blocked JSON](../assets/screenshots/12b-case4-suricata-eve-blocked.png)