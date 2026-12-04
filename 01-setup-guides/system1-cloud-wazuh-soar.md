# System 1 Setup Guide — Cloud SOC Center (Wazuh SIEM + Python SOAR)

## 1. Environment Specifications
- **Host Environment:** Cloud-hosted Ubuntu Linux VM (4 vCPU, 16 GB RAM, Docker Engine)
- **SIEM Stack:** Wazuh v4.9.2 Single-Node (`wazuh.indexer`, `wazuh.manager`, `wazuh.dashboard`)
- **OpenSearch Heap Allocation:** `4 GB` (`-Xms4g -Xmx4g`)

## 2. Deployment Steps Executed
1. Configured kernel memory map requirement (`vm.max_map_count=262144`) for OpenSearch.
2. Cloned `wazuh/wazuh-docker` (`v4.9.2`), tuned OpenSearch heap to `4g`, generated internal TLS certificates via `wazuh-certs-generator`, and launched the stack with `docker compose up -d`.
3. Resolved initial OpenSearch `.kibana_1` migration lock and verified all 3 SIEM containers healthy on ports `443`, `1514`, `1515`, `9200`, and `55000`.

## 3. Evidence
![Wazuh SIEM Overview Dashboard](../assets/screenshots/01-system1-wazuh-siem-dashboard.png)
