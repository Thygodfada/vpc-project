#!/bin/bash
set -e
echo "[INFO] Cleaning up VPC resources..."

# Delete VPC-related namespaces
for ns in $(ip netns list | awk '{print $1}' | grep -E 'myvpc|peer-vpc'); do
  echo "[INFO] Deleting namespace: $ns"
  ip netns delete "$ns" || true
done

# Delete VPC bridges
for br in $(ip link show | grep -o 'br-[^:]*'); do
  echo "[INFO] Deleting bridge: $br"
  ip link set "$br" down || true
  ip link delete "$br" type bridge || true
done

# Delete veth pairs
for veth in $(ip link show | grep -o 'veth-[^:]*'); do
  echo "[INFO] Deleting veth: $veth"
  ip link delete "$veth" || true
done

# Flush NAT rules
iptables -t nat -F || true

echo "[INFO] Cleanup complete."
