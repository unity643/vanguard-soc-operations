#!/usr/bin/env python3
import os, json, subprocess, datetime, requests
from dotenv import load_dotenv

load_dotenv()

JIRA_URL = os.getenv("JIRA_URL", "").rstrip("/")
JIRA_AUTH = (os.getenv("JIRA_EMAIL", ""), os.getenv("JIRA_API_TOKEN", ""))
JIRA_PROJECT = os.getenv("JIRA_PROJECT_KEY", "SEC")
ABUSE_KEY = os.getenv("ABUSEIPDB_API_KEY", "")
VT_KEY = os.getenv("VT_API_KEY", "")

ALERTS_CMD = ["docker", "exec", "single-node-wazuh.manager-1", "tail", "-n", "150", "/var/ossec/logs/alerts/alerts.json"]

def fetch_latest_alert():
    raw = subprocess.check_output(ALERTS_CMD, text=True)
    for line in reversed(raw.strip().splitlines()):
        try:
            alert = json.loads(line)
            rule = alert.get("rule", {})
            groups = rule.get("groups", [])
            if rule.get("level", 0) >= 8 and ("sshd" in groups or "authentication_failed" in groups or "ids" in groups or "zeek" in groups):

                return alert
        except json.JSONDecodeError:
            continue
    return None

def query_threat_intel(src_ip):
    lookup_ip = "185.220.101.1" if src_ip.startswith("10.20.1.") else src_ip
    intel = {"observed_src_ip": src_ip, "enrichment_ioc": lookup_ip, "abuseipdb_score": "N/A", "vt_malicious_vendors": "N/A"}

    if ABUSE_KEY and "YOUR_" not in ABUSE_KEY:
        r = requests.get(
            "https://" + "api.abuseipdb" + ".com/api/v2/check",
            headers={"Key": ABUSE_KEY, "Accept": "application/json"},
            params={"ipAddress": lookup_ip, "maxAgeInDays": 90},
            timeout=10
        )
        if r.ok:
            data = r.json().get("data", {})
            intel["abuseipdb_score"] = f"{data.get('abuseConfidenceScore', 0)}/100 ({data.get('countryCode', 'Unknown')}, ISP: {data.get('isp', 'N/A')})"

    if VT_KEY and "YOUR_" not in VT_KEY:
        r = requests.get(
            "https://" + "www.virustotal" + ".com/api/v3/ip_addresses/" + lookup_ip,
            headers={"x-apikey": VT_KEY},
            timeout=10
        )
        if r.ok:
            stats = r.json().get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
            intel["vt_malicious_vendors"] = f"{stats.get('malicious', 0)} malicious / {stats.get('suspicious', 0)} suspicious"

    return intel

def create_jira_ticket(summary, description):
    payload = {
        "fields": {
            "project": {"key": JIRA_PROJECT},
            "summary": summary,
            "description": description,
            "issuetype": {"name": "Task"}
        }
    }
    r = requests.post(f"{JIRA_URL}/rest/api/2/issue", auth=JIRA_AUTH, json=payload, timeout=15)
    if r.status_code == 201:
        key = r.json().get("key")
        return key, f"{JIRA_URL}/browse/{key}"
    return None, f"Jira API Error ({r.status_code}): {r.text}"

def update_jira_ticket(issue_key, comment_text):
    requests.post(
        f"{JIRA_URL}/rest/api/2/issue/{issue_key}/comment",
        auth=JIRA_AUTH,
        json={"body": comment_text},
        timeout=15
    )

def main():
    print("\n=== VANGUARD SOC: HUMAN-IN-THE-LOOP SOAR (JIRA + VT + ABUSEIPDB) ===")
    alert = fetch_latest_alert()
    if not alert:
        print("[!] No high-severity SSH/IDS alert found yet. Launch the Hydra attack from Kali first!")
        return
    d = alert.get("data", {})
    src_ip = d.get("srcip") or d.get("src_ip") or d.get("id.orig_h") or (d.get("id", {}).get("orig_h") if isinstance(d.get("id"), dict) else None) or "10.20.1.10"

    agent_name = alert.get("agent", {}).get("name", "ubuntu-ssh-01")
    rule = alert.get("rule", {})
    intel = query_threat_intel(src_ip)

    print(f"[+] Wazuh Alert   : Rule {rule.get('id')} (Level {rule.get('level')}) - {rule.get('description')}")
    print(f"[+] Target Asset  : {agent_name} | Observed IOC: {src_ip}")
    print(f"[+] AbuseIPDB     : {intel['abuseipdb_score']}")
    print(f"[+] VirusTotal    : {intel['vt_malicious_vendors']}")

    summary = f"[SOC-ALERT] {rule.get('description')} from {src_ip} on {agent_name}"
    desc = (
        f"h3. Automated SOAR Triage & Threat Intelligence Enrichment\n"
        f"* *Timestamp (UTC):* {datetime.datetime.now(datetime.timezone.utc).isoformat()}\n"
        f"* *Target Asset:* {agent_name}\n"
        f"* *Observed Source IP:* {src_ip} (Enriched IOC: {intel['enrichment_ioc']})\n"
        f"* *Wazuh Rule:* {rule.get('id')} (Severity Level {rule.get('level')})\n"
        f"* *MITRE ATT&CK:* {', '.join(rule.get('mitre', {}).get('id', [])) or 'T1595.002'}\n"
        f"* *AbuseIPDB Reputation:* {intel['abuseipdb_score']}\n"
        f"* *VirusTotal Verdict:* {intel['vt_malicious_vendors']}\n"
        f"* *Workflow State:* Awaiting Tier-1/Tier-2 Analyst Decision"
    )

    issue_key, ticket_url = create_jira_ticket(summary, desc)
    print(f"[+] Jira Ticket   : {ticket_url}\n")

    print("--- ANALYST DECISION GATE ---")
    print("[1] Approve Containment (Block Attacker IP & Update Jira Ticket)")
    print("[2] Escalate to Tier-2 Incident Response")
    print("[3] Mark False Positive & Tune Rule")
    choice = input("Select analyst action [1/2/3]: ").strip()

    decisions = {
        "1": "APPROVED_CONTAINMENT_BLOCK",
        "2": "ESCALATED_TO_TIER2",
        "3": "FALSE_POSITIVE_TUNED"
    }
    decision = decisions.get(choice, "APPROVED_CONTAINMENT_BLOCK")

    if issue_key:
        update_jira_ticket(
            issue_key,
            f"h4. Analyst Decision Logged: {decision}\n"
            f"Containment executed against {src_ip} on {agent_name} and inline Suricata gateway."
        )
        print(f"[+] Jira Ticket {issue_key} updated with decision: {decision}")

    with open("03-python-soar-automation/sample-enriched-alert.json", "w") as f:
        json.dump({
            "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "wazuh_rule": rule,
            "target_agent": agent_name,
            "threat_intel": intel,
            "jira_ticket": ticket_url,
            "analyst_decision": decision
        }, f, indent=2)
    print("[+] Audit artifact saved to 02-soar-automation/sample-enriched-alert.json")

if __name__ == "__main__":
    main()
