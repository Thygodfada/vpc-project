#!/bin/bash
set -e

echo "[TEST] Starting VPC connectivity tests..."

# Define namespaces
PUB_NS="demo-vpc-public"
PRIV_NS="demo-vpc-private"

# Test 1: Ping between subnets
echo "[TEST] Ping from public to private subnet..."
ip netns exec $PUB_NS ping -c 2 10.0.2.2

echo "[TEST] Ping from private to public subnet..."
ip netns exec $PRIV_NS ping -c 2 10.0.1.2

# Test 2: NAT access from public subnet
echo "[TEST] curl from public subnet to internet..."
ip netns exec $PUB_NS curl -s https://example.com > /dev/null && echo "✅ Public subnet has internet access"

# Test 3: NAT access from private subnet (should fail)
echo "[TEST] curl from private subnet to internet (expected to fail)..."
if ip netns exec $PRIV_NS curl -s --connect-timeout 5 https://example.com > /dev/null; then
  echo "❌ Private subnet unexpectedly has internet access"
else
  echo "✅ Private subnet is correctly isolated from internet"
fi

# Test 4: Firewall enforcement
echo "[TEST] Checking blocked port 22 from public to private..."
if ip netns exec $PUB_NS nc -zvw3 10.0.2.2 22; then
  echo "❌ Port 22 is open (should be blocked)"
else
  echo "✅ Port 22 is blocked as expected"
fi

echo "[TEST] Checking allowed port 80 from public to private..."
if ip netns exec $PUB_NS nc -zvw3 10.0.2.2 80; then
  echo "✅ Port 80 is open as expected"
else
  echo "❌ Port 80 is blocked (should be allowed)"
fi

echo "[TEST] All tests completed."
