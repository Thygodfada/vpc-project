# VPC CLI Tool
VPCCTL - Virtual Private Cloud CLI (Linux-Based)
================================================

Overview
--------
vpcctl is a command-line tool that simulates a cloud-style Virtual Private Cloud (VPC) using native Linux networking features. It helps DevOps learners understand how cloud VPCs work under the hood by building them manually with namespaces, bridges, routing, and firewall rules.

This tool is ideal for beginners who want hands-on experience with Linux networking and DevOps automation.

Key Concepts
------------
- VPC: A virtual network with isolated subnets and routing
- Subnet: A network namespace with its own IP range
- Bridge: Acts as the VPC router connecting subnets
- veth pair: Virtual Ethernet cable linking namespaces to the bridge
- NAT: Allows public subnets to access the internet
- Firewall: Uses iptables to control traffic rules

Features
--------
- Create and delete VPCs with custom CIDR blocks
- Add public and private subnets to a VPC
- Enable routing between subnets
- Configure NAT for internet access from public subnets
- Enforce firewall rules using JSON-based policies
- Support VPC peering for controlled cross-VPC traffic
- Clean up all resources with a single command

Installation
------------
1. Clone the repository:
   git clone https://github.com/yourusername/vpcctl.git

2. Navigate into the project folder:
   cd vpcctl

3. Make scripts executable:
   chmod +x vpcctl.py cleanup.sh

Usage Examples
--------------
Create a VPC:
   ./vpcctl.py create --name my-vpc --cidr 10.0.0.0/16

Add subnets:
   ./vpcctl.py add-subnet --vpc my-vpc --name public --cidr 10.0.1.0/24 --type public
   ./vpcctl.py add-subnet --vpc my-vpc --name private --cidr 10.0.2.0/24 --type private

Enable NAT for public subnet:
   ./vpcctl.py setup-nat --cidr 10.0.1.0/24 --interface eth0

Apply firewall policy:
   ./vpcctl.py apply-policy --subnet my-vpc-public --file policy.json

Peer two VPCs:
   ./vpcctl.py peer --vpc1 my-vpc --vpc2 peer-vpc

Delete a VPC:
   ./vpcctl.py delete --name my-vpc

Sample Firewall Policy (policy.json)
------------------------------------
{
  "subnet": "10.0.1.0/24",
  "ingress": [
    {"port": 80, "protocol": "tcp", "action": "ACCEPT"},
    {"port": 22, "protocol": "tcp", "action": "DROP"}
  ]
}

Testing Checklist
-----------------
- Subnets in the same VPC can communicate
- Public subnet has internet access
- Private subnet is isolated from internet
- VPCs are isolated by default
- Peering allows controlled cross-VPC traffic
- Firewall rules block or allow traffic as defined
- Cleanup removes all resources cleanly

Cleanup
-------
To remove all VPC components (namespaces, bridges, veth pairs, firewall rules):
   ./cleanup.sh

Demo
----
A screen recording is available in demo/screen-recording.mp4 showing:
- VPC creation
- Subnet setup
- NAT and firewall configuration
- Peering and isolation tests
- Cleanup process

Blog Post
---------
A beginner-friendly walkthrough is available in blog/vpc_walkthrough.md

License
-------
MIT License — free to use for learning and experimentation
