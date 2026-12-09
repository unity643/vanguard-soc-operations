# System 2 Setup Guide — Inline Suricata NIDS, Zeek NSM & Hybrid Tailscale Mesh

## 1. Environment Specifications
- **Inline Security Gateway (`suricata-gw-01`):** Dual-homed Ubuntu 24.04 VM (`10.20.1.254/24` <-> `10.20.2.254/24`, Tailscale `100.75.191.5`)
- **Protected Target Endpoint (`ubuntu-ssh-01`):** Ubuntu 24.04 Linux Server (`10.20.2.20/24`, Tailscale `100.101.19.83`)
- **Attacker Emulation Node (`Kali-RedTeam`):** Isolated Kali Linux host (`10.20.1.10/24`) on `intnet-attacker`
- **Network Inspection Stack:** Suricata NIDS (`v7.0.3`), Zeek Network Security Monitor (`v9.0.2`), Wazuh Agent (`v4.9.2`)

## 2. Deployment & Routing Steps Executed
1. Configured dual internal networks (`intnet-attacker` on `10.20.1.0/24` and `intnet-protected` on `10.20.2.0/24`) and enabled Linux kernel IP forwarding (`net.ipv4.ip_forward=1`) on `suricata-gw-01`.
2. Configured symmetric static routes across `10.20.1.0/24` and `10.20.2.0/24` so all cross-subnet traffic traverses `suricata-gw-01` inline (verified via `TTL=63` hop decrement).
3. Configured Suricata (`HOME_NET: "[10.20.1.0/24,10.20.2.0/24]"`) and Zeek (`enp0s8`), forwarding `/var/log/suricata/eve.json` and `/opt/zeek/logs/current/conn.log` into the local Wazuh Agent.
4. Joined `suricata-gw-01` and `ubuntu-ssh-01` to the encrypted Tailscale WireGuard mesh (`100.93.207.40`) and enrolled both agents (`ID 001` & `ID 002`) with the Cloud Wazuh SIEM Manager.

## 3. Evidence

### Inline Gateway Interfaces, Suricata NIDS & Zeek Setup
![Suricata and Zeek Setup](../assets/screenshots/02-system2-suricata-zeek-gateway.png)

### Cross-Subnet Inline Routing Verification (`TTL=63`)
![Inline Gateway Routing Proof](../assets/screenshots/03-system2-inline-routing-verified.png)

### Tailscale Zero-Trust Mesh VPN Connectivity
![Tailscale Mesh VPN](../assets/screenshots/04-tailscale-hybrid-mesh.png)

### Registered & Active Wazuh Endpoint Agents
![Wazuh Active Endpoints](../assets/screenshots/05-wazuh-agents-connected.png)