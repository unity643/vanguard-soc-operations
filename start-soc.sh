#!/usr/bin/env bash
sudo sysctl -w vm.max_map_count=262144
cd /workspaces/vanguard-soc-operations/wazuh-docker/single-node && docker compose up -d
cd /workspaces/vanguard-soc-operations
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
