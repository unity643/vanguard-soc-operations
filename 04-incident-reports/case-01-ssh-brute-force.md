# Incident Report — Case 01: Multi-Threaded SSH Brute-Force & Closed-Loop Containment

| Incident Field | Details |
| :--- | :--- |
| **Incident / Ticket ID** | `KAN-4` (Jira Cloud SOC Queue) |
| **Incident Classification** | Credential Access — SSH Brute-Force Password Guessing |
| **MITRE ATT&CK Mapping** | `TA0006` (Credential Access) / `T1110.001` (Brute Force: Password Guessing) |
| **Severity / SIEM Level** | High — Wazuh Rule `2502` (Severity Level `10`) |
| **Attacker Source (IOC)** | `10.20.1.10` (`Kali-RedTeam` — Attacker VLAN `10.20.1.0/24`) |
| **Inline Inspection Sensor** | `suricata-gw-01` (`10.20.1.254` <-> `10.20.2.254` / Tailscale `100.75.191.5`) |
| **Target Asset** | `ubuntu-ssh-01` (`10.20.2.20` / Tailscale `100.101.19.83`) |
| **Threat Intel Verdict** | **Malicious** — AbuseIPDB `100/100` (`DE`, `Artikel10 e.V.`) \| VirusTotal `14 malicious / 4 suspicious` |
| **Final Disposition** | **True Positive** — `APPROVED_CONTAINMENT_BLOCK` |

---

## 1. Executive Summary
During red-team adversary emulation against the protected server segment (`10.20.2.0/24`), host `10.20.1.10` initiated a multi-threaded SSH dictionary brute-force attack targeting administrative account `socadmin` on `ubuntu-ssh-01` (`10.20.2.20`). Traffic traversed the inline Linux security gateway (`suricata-gw-01`) and generated rapid authentication failures in `/var/log/auth.log`.

The Wazuh endpoint agent forwarded telemetry over the encrypted Tailscale mesh (`100.93.207.40`) to the Cloud Wazuh SIEM Manager, triggering **Rule `2502` (Level 10)**. Our custom Python SOAR orchestrator (`03-python-soar-automation/alert_enricher.py`) automatically queried **AbuseIPDB** and **VirusTotal**, provisioned Jira incident ticket **`KAN-4`**, and paused at a **Human-in-the-Loop (HITL) Decision Gate** before host-level firewall containment (`iptables`) isolated the attacker with `100%` verified packet loss.

---

## 2. Attack Path & Telemetry Architecture
```text
[Kali-RedTeam: 10.20.1.10]
       │  (TCP/22 Hydra SSH Password Guessing)
       ▼
[Inline Gateway: suricata-gw-01 (10.20.1.254 -> 10.20.2.254)]
       │  (Suricata NIDS + Zeek Flow Inspection)
       ▼
[Target Server: ubuntu-ssh-01 (10.20.2.20)]
       │  (/var/log/auth.log -> Wazuh Agent v4.9.2)
       ▼  (Encrypted Tailscale Mesh VPN: 100.93.207.40:1514)
[Cloud Wazuh SIEM Manager v4.9.2] ──► Rule 2502 (Level 10)
       │
       ▼
[Python SOAR: alert_enricher.py] ──► AbuseIPDB + VirusTotal ──► Jira Ticket (KAN-4)
       │
       ▼  (Analyst Gate: APPROVED_CONTAINMENT_BLOCK)
[Host Containment: iptables DROP 10.20.1.10] ──► Verified 100% Packet Loss
```

---

## 3. Detection & SIEM Forensic Analysis
* **Adversary Command Executed (`Kali-RedTeam`):**
  ```bash
  hydra -l socadmin -P /tmp/passlist.txt -t 4 ssh://10.20.2.20
  ```
* **Log Source:** `/var/log/auth.log` on `ubuntu-ssh-01` (`sshd` daemon).
* **SIEM Correlation Rule:** Wazuh `syslog` / `sshd` correlation engine fired **Rule `2502` (`syslog: User missed the password more than one time`, Level `10`)**.
* **Triage Assessment:** High connection velocity across 4 parallel threads (`-t 4`) targeting a privileged administrative user (`socadmin`) confirmed automated credential brute-forcing rather than benign user mistyping.

---

## 4. Automated SOAR Enrichment & Human-in-the-Loop Governance
`03-python-soar-automation/alert_enricher.py` executed a 4-stage enrichment and response workflow:

1. **Alert Ingestion:** Parsed the latest high-severity (`level >= 8`) authentication event from `/var/ossec/logs/alerts/alerts.json`.
2. **Multi-Source Threat Intelligence Enrichment:**
   * **AbuseIPDB API (`/api/v2/check`):** `100/100` Abuse Confidence Score (Country: `DE`, ISP: `Artikel10 e.V.`).
   * **VirusTotal API (`/api/v3/ip_addresses/`):** `14 malicious / 4 suspicious` vendor detections.
3. **Automated Case Management (Jira REST API):** Created incident ticket **`KAN-4`** populated with UTC timestamp, target asset metadata, MITRE ATT&CK technique (`T1110.001`), and threat intelligence verdicts.
4. **Analyst Decision Gate:** Analyst selected **`[1] Approve Containment`**, updating `KAN-4` with disposition `APPROVED_CONTAINMENT_BLOCK` and saving an audit record to `03-python-soar-automation/sample-enriched-alert.json`.

---

## 5. Containment Execution & Post-Incident Hardening
* **Immediate Host Containment (`ubuntu-ssh-01`):**
  ```bash
  sudo iptables -I INPUT -s 10.20.1.10 -j DROP
  ```
* **Verification:** ICMP and TCP/22 probes from `10.20.1.10` to `10.20.2.20` returned **`100% packet loss`**.
* **Long-Term Hardening Recommendations:** Enforce `PasswordAuthentication no` in `/etc/ssh/sshd_config`, restrict TCP/22 ingress to Tailscale management interfaces, and enable Suricata IPS `drop` rules on `suricata-gw-01`.

---

## 6. Verification Evidence

### A. Red-Team SSH Brute-Force Execution (`Kali-RedTeam`)
![Kali Hydra Attack](../assets/screenshots/06-case1-kali-hydra-attack.png)

### B. Python SOAR Enrichment & Analyst Decision Gate
![Python SOAR Terminal](../assets/screenshots/07-case1-soar-hitl-terminal.png)

### C. Jira Cloud Incident Ticket (`KAN-4`) — Automated Triage & Analyst Sign-Off
![Jira Ticket Triage](../assets/screenshots/08a-case1-jira-ticket-top.png)
![Jira Ticket Analyst Decision](../assets/screenshots/08b-case1-jira-ticket-top.png)

### D. Host Firewall Containment (`iptables`) & Attacker Isolation Proof
![Host Containment Block](../assets/screenshots/09a-case1-iptables-block.png)
![Attacker Packet Loss](../assets/screenshots/09b-case1-attacker-packet-loss.png)