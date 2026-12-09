# Vanguard SOC Operations — Complete Repeatable Build & Operations Manual

## Phase 1: GitHub Student Developer Pack & Cloud Codespace Provisioning
1. **GitHub Education Verification:** Apply at `https://github.com` using an academic email or valid student enrollment documentation to unlock GitHub Pro and increased monthly GitHub Codespaces compute/storage hours.
2. **Repository & Codespace Launch:** Create repository `vanguard-soc-operations`, launch a **4-core / 16 GB RAM** Ubuntu Codespace, and set the Codespace idle timeout to **240 minutes** in GitHub Settings -> Codespaces.

---

## Phase 2: Cloud Wazuh SIEM v4.9.2 Deployment & Disk Lock (Codespace)
1. **Configure OpenSearch Kernel Memory & Deploy Wazuh v4.9.2:**
   ```bash
   sudo sysctl -w vm.max_map_count=262144
   git clone https://github.com -b v4.9.2
   cd wazuh-docker/single-node
   docker compose -f generate-indexer-certs.yml run --rm generator
   docker compose up -d
   ```
2. **Prevent 12 GB Offline CVE Feed Disk Exhaustion (Verified Permanent Lock):**
   ```bash
   sudo python3 -c '
   import re
   p = "/var/lib/docker/volumes/single-node_wazuh_etc/_data/ossec.conf"
   txt = open(p).read()
   txt = re.sub(r"(<vulnerability-detection>.*?<enabled>)yes(</enabled>.*?</vulnerability-detection>)", r"\g<1>no\g<2>", txt, flags=re.S)
   open(p, "w").write(txt)
   '
   sudo rm -rf /var/lib/docker/volumes/single-node_wazuh_queue/_data/vd /var/lib/docker/volumes/single-node_wazuh_queue/_data/vd_updater
   sudo touch /var/lib/docker/volumes/single-node_wazuh_queue/_data/vd /var/lib/docker/volumes/single-node_wazuh_queue/_data/vd_updater
   sudo chmod 000 /var/lib/docker/volumes/single-node_wazuh_queue/_data/vd /var/lib/docker/volumes/single-node_wazuh_queue/_data/vd_updater
   docker restart single-node-wazuh.manager-1
   ```
3. **Connect Cloud Tailscale Mesh (`100.93.207.40`):**
   ```bash
   curl -fsSL https://tailscale.com | sh
   sudo nohup tailscaled >/dev/null 2>&1 & sleep 2 && sudo tailscale up
   ```

---

## Phase 3: VirtualBox Segmented Lab & Inline Gateway (`suricata-gw-01`)
1. **Network Topology:**
   * `Kali-RedTeam`: `10.20.1.10/24` (`intnet-attacker`), static route `10.20.2.0/24 via 10.20.1.254`.
   * `suricata-gw-01`: `enp0s8` = `10.20.1.254/24`, `enp0s9` = `10.20.2.254/24`, kernel forwarding `sudo sysctl -w net.ipv4.ip_forward=1`.
   * `ubuntu-ssh-01`: `enp0s8` = `10.20.2.20/24` (`intnet-protected`), static route `10.20.1.0/24 via 10.20.2.254`.
2. **Install & Configure Suricata + Zeek (`suricata-gw-01`):**
   ```bash
   sudo sed -i 's|HOME_NET: "\[192.168.0.0/16,10.0.0.0/8,172.16.0.0/12\]"|HOME_NET: "[10.20.1.0/24,10.20.2.0/24]"|' /etc/suricata/suricata.yaml
   sudo suricata-update && sudo systemctl enable --now suricata
   sudo sed -i 's/interface=eth0/interface=enp0s8/' /opt/zeek/etc/node.cfg
   sudo /opt/zeek/bin/zeekctl deploy
   ```

---

## Phase 4: Wazuh Agent v4.9.2 Enrollment & Version Pinning (Both VMs)
1. **Install Exact Manager-Matched Agent (`4.9.2-1`) & Hold Version:**
   ```bash
   curl -fsSL https://wazuh.com | gpg --dearmor | sudo tee /usr/share/keyrings/wazuh.gpg > /dev/null
   echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://wazuh.com stable main" | sudo tee /etc/apt/sources.list.d/wazuh.list
   sudo apt-get update && sudo apt-get install -y --allow-downgrades wazuh-agent=4.9.2-1 && sudo apt-mark hold wazuh-agent
   ```
2. **Enroll with Cloud Manager (`100.93.207.40`), Strip Incompatible Tags & Start:**
   ```bash
   sudo rm -f /var/ossec/etc/client.keys && sudo /var/ossec/bin/agent-auth -m 100.93.207.40
   sudo sed -i 's/MANAGER_IP/100.93.207.40/g;/<users>/d;/<groups>/d;/<services>/d;/<browser_extensions>/d' /var/ossec/etc/ossec.conf
   sudo systemctl daemon-reload && sudo systemctl enable --now wazuh-agent && sudo systemctl restart wazuh-agent
   ```
3. **Stream Suricata & Zeek Logs into Wazuh (`suricata-gw-01` only):**
   ```bash
   sudo sed -i 's|</ossec_config>|<localfile><log_format>json</log_format><location>/var/log/suricata/eve.json</location></localfile><localfile><log_format>syslog</log_format><location>/opt/zeek/logs/current/conn.log</location></localfile></ossec_config>|' /var/ossec/etc/ossec.conf && sudo systemctl restart wazuh-agent
   ```

---

## Phase 5: Python SOAR + Threat Intel + Jira Cloud Integration (Codespace)
1. **Install Dependencies & Store Credentials in `.env` (Excluded via `.gitignore`):**
   ```bash
   pip install -q requests python-dotenv
   ```
   Store `JIRA_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_PROJECT_KEY=KAN`, `ABUSEIPDB_API_KEY`, and `VT_API_KEY` inside `.env`.
2. **Run Human-in-the-Loop Enrichment & Case Creation:**
   ```bash
   python3 03-python-soar-automation/alert_enricher.py
   ```

---

## Phase 6: Daily Codespace Wake-Up Routine (Whenever Codespace Sleeps)
```bash
sudo nohup tailscaled >/dev/null 2>&1 & sleep 2 && sudo tailscale up && cd /workspaces/vanguard-soc-operations && ./start-soc.sh
```