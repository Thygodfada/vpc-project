# Makefile for vpcctl - Full VPC Lifecycle and Test Automation

.PHONY: setup router-up router-down full-setup teardown test deploy-public deploy-private peer firewall nat multi-vpc help demo

# VPC and subnet config
VPC1=myvpc
VPC2=peer-vpc
PUBLIC_SUBNET=public-subnet
PRIVATE_SUBNET=private-subnet
PUBLIC_NS=$(VPC1)-$(PUBLIC_SUBNET)
PRIVATE_NS=$(VPC1)-$(PRIVATE_SUBNET)
PEER_SUBNET=peer-subnet
CIDR1=10.0.0.0/16
CIDR2=10.1.0.0/16
PUBLIC_CIDR=10.0.1.0/24
PRIVATE_CIDR=10.0.2.0/24
PEER_CIDR=10.1.1.0/24
INTERNET_INTERFACE=eth0
POLICY_FILE=policy.json

setup:
	@echo "[SETUP] Creating VPC: $(VPC1)"
	sudo ./vpcctl.py create --name $(VPC1) --cidr $(CIDR1)
	@echo "[SETUP] Adding public and private subnets"
	sudo ./vpcctl.py add-subnet --vpc $(VPC1) --name $(PUBLIC_SUBNET) --cidr $(PUBLIC_CIDR) --type public
	sudo ./vpcctl.py add-subnet --vpc $(VPC1) --name $(PRIVATE_SUBNET) --cidr $(PRIVATE_CIDR) --type private

router-up:
	@echo "[ROUTER] Creating router namespace and enabling NAT"
	sudo ./vpcctl.py router add

router-down:
	@echo "[ROUTER] Deleting router namespace and interfaces"
	sudo ./vpcctl.py router delete

full-setup: setup router-up

multi-vpc:
	@echo "[SETUP] Creating second VPC: $(VPC2)"
	sudo ./vpcctl.py create --name $(VPC2) --cidr $(CIDR2)
	sudo ./vpcctl.py add-subnet --vpc $(VPC2) --name $(PEER_SUBNET) --cidr $(PEER_CIDR) --type public

peer:
	@echo "[PEERING] Connecting $(VPC1) and $(VPC2)"
	sudo ./vpcctl.py peer --vpc1 $(VPC1) --vpc2 $(VPC2)

nat:
	@echo "[NAT] Configuring NAT for public subnet"
	sudo ./vpcctl.py setup-nat --cidr $(PUBLIC_CIDR) --interface $(INTERNET_INTERFACE)

firewall:
	@echo "[FIREWALL] Applying firewall policy to public subnet"
	sudo ./vpcctl.py apply-policy --subnet $(PUBLIC_SUBNET) --file $(POLICY_FILE)

deploy-public:
	@echo "[DEPLOY] Simulating app in public subnet"
	sudo ip netns exec $(PUBLIC_SUBNET) python3 -m http.server 80 &

deploy-private:
	@echo "[DEPLOY] Simulating app in private subnet"
	sudo ip netns exec $(PRIVATE_SUBNET) python3 -m http.server 80 &

test:
	@echo "[TEST] Validating VPC connectivity and isolation"
	@echo "→ Ping between public and private subnets"
	sudo ip netns exec $(PUBLIC_NS) ping -c 2 10.0.2.2
	sudo ip netns exec $(PRIVATE_NS) ping -c 2 10.0.1.2
	@echo "→ NAT access from public subnet"
	sudo ip netns exec $(PUBLIC_NS) curl -s https://example.com
	@echo "→ NAT isolation from private subnet"
	-sudo ip netns exec $(PRIVATE_NS) curl -s --connect-timeout 5 https://example.com
	@echo "→ Firewall enforcement (port 22 should be blocked)"
	-sudo ip netns exec $(PUBLIC_NS) nc -zvw3 10.0.2.2 22
	@echo "→ Firewall enforcement (port 80 should be allowed)"
	sudo ip netns exec $(PUBLIC_NS) nc -zvw3 10.0.2.2 80
	@echo "→ VPC peering test (if configured)"
	-sudo ip netns exec $(PUBLIC_NS) ping -c 2 10.1.1.2
teardown:
	@echo "[TEARDOWN] Deleting VPCs and cleaning up"
	sudo ./vpcctl.py router delete
	sudo ./vpcctl.py delete --name $(VPC1)
	sudo ./vpcctl.py delete --name $(VPC2)
	sudo ./cleanup.sh

demo:
	@echo "[DEMO] Running full lifecycle demo"
	make full-setup
	make nat
	make firewall
	make deploy-public
	make deploy-private
	make multi-vpc
	make peer
	make test
	make router-down
	make teardown

help:
	@echo "Available targets:"
	@echo "  setup           - Create VPC and subnets"
	@echo "  router-up       - Create router namespace and enable NAT"
	@echo "  router-down     - Delete router namespace and interfaces"
	@echo "  full-setup      - VPC + subnets + router"
	@echo "  nat             - Configure NAT for public subnet"
	@echo "  firewall        - Apply firewall policy"
	@echo "  deploy-public   - Run app in public subnet"
	@echo "  deploy-private  - Run app in private subnet"
	@echo "  multi-vpc       - Create second VPC"
	@echo "  peer            - Peer two VPCs"
	@echo "  test            - Run connectivity and isolation tests"
	@echo "  teardown        - Delete all VPC components"
	@echo "  demo            - Full setup → test → teardown sequence"
