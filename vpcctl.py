#!/usr/bin/env python3
import argparse
import subprocess
import json
import logging

logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')

def run(cmd):
    logging.info(f"Running: {cmd}")
    subprocess.run(cmd, shell=True, check=True)

def create_vpc(name, cidr):
    bridge = f"br-{name}"
    result = subprocess.run(f"ip link show {bridge}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode == 0:
        logging.info(f"Bridge '{bridge}' already exists. Skipping creation.")
        return
    run(f"ip link add {bridge} type bridge")
    run(f"ip link set {bridge} up")
    run(f"ip addr add {cidr.split('/')[0]}/16 dev {bridge}")
    run(f"ip addr add 10.0.1.1/24 dev {bridge}")
    logging.info(f"Created VPC '{name}' with bridge '{bridge}'")

def delete_vpc(name):
    bridge = f"br-{name}"
    result = subprocess.run(f"ip link show {bridge}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if result.returncode == 0:
        run(f"ip link set {bridge} down")
        run(f"ip link delete {bridge} type bridge")
        logging.info(f"Deleted VPC '{name}'")
    else:
        logging.info(f"Bridge '{bridge}' not found. Skipping deletion.")

def add_subnet(vpc, subnet, cidr, subnet_type):
    ns = f"{vpc}-{subnet}"
    bridge = f"br-{vpc}"
    suffix = subnet[:4].replace('-', '_')
    veth_host = f"veth0_{suffix}"
    veth_ns = f"veth1_{suffix}"
    run(f"ip netns add {ns}")
    run(f"ip link add {veth_host} type veth peer name {veth_ns}")
    run(f"ip link set {veth_ns} netns {ns}")
    run(f"ip link set {veth_host} up")
    run(f"ip link set {veth_host} master {bridge}")
    run(f"ip netns exec {ns} ip link set lo up")
    run(f"ip netns exec {ns} ip link set {veth_ns} up")
    subnet_ip = cidr.split('/')[0]
    gateway_ip = subnet_ip.rsplit('.', 1)[0] + '.1'
    host_ip = subnet_ip.rsplit('.', 1)[0] + '.2'
    run(f"ip netns exec {ns} ip addr add {host_ip}/24 dev {veth_ns}")
    run(f"ip netns exec {ns} ip route add default via {gateway_ip}")
    logging.info(f"Added subnet '{subnet}' to VPC '{vpc}'")

def setup_nat(cidr, interface):
    run("sysctl -w net.ipv4.ip_forward=1")
    run(f"iptables -t nat -A POSTROUTING -s {cidr} -o {interface} -j MASQUERADE")
    logging.info(f"NAT configured for CIDR '{cidr}' via interface '{interface}'")

def apply_policy(subnet, file):
    with open(file) as f:
        policy = json.load(f)
    ns = subnet
    run(f"ip netns exec {ns} iptables -P INPUT DROP")
    for rule in policy["ingress"]:
        port = rule["port"]
        proto = rule["protocol"]
        action = rule["action"].upper()
        run(f"ip netns exec {ns} iptables -A INPUT -p {proto} --dport {port} -j {action}")
    logging.info(f"Applied firewall policy to subnet '{subnet}'")

def peer_vpcs(vpc1, vpc2):
    veth1 = f"peer-{vpc1}"
    veth2 = f"peer-{vpc2}"
    br1 = f"br-{vpc1}"
    br2 = f"br-{vpc2}"
    run(f"ip link add {veth1} type veth peer name {veth2}")
    run(f"ip link set {veth1} up")
    run(f"ip link set {veth2} up")
    run(f"ip link set {veth1} master {br1}")
    run(f"ip link set {veth2} master {br2}")
    logging.info(f"Peered VPC '{vpc1}' with VPC '{vpc2}'")

def add_router(router_name="myvpc-router", pub_ip="10.0.1.1/24", priv_ip="10.0.2.1/24",
               pub_iface=("veth0_pubr", "veth1_pubr"), priv_iface=("veth0_privr", "veth1_privr"),
               bridge="br-myvpc"):
    try:
        run(f"ip netns add {router_name}")
    except subprocess.CalledProcessError:
        print(f"[!] Namespace {router_name} may already exist. Skipping creation.")
    try:
        run(f"ip link add {pub_iface[0]} type veth peer name {pub_iface[1]}")
    except subprocess.CalledProcessError:
        print(f"[!] Public veth pair already exists. Skipping creation.")
    run(f"ip link set {pub_iface[1]} netns {router_name}")
    run(f"ip link set {pub_iface[0]} up")
    run(f"ip link set {pub_iface[0]} master {bridge}")
    try:
        run(f"ip link add {priv_iface[0]} type veth peer name {priv_iface[1]}")
    except subprocess.CalledProcessError:
        print(f"[!] Private veth pair already exists. Skipping creation.")
    run(f"ip link set {priv_iface[1]} netns {router_name}")
    run(f"ip link set {priv_iface[0]} up")
    run(f"ip link set {priv_iface[0]} master {bridge}")
    run(f"ip netns exec {router_name} ip link set lo up")
    run(f"ip netns exec {router_name} ip link set {pub_iface[1]} up")
    run(f"ip netns exec {router_name} ip link set {priv_iface[1]} up")
    run(f"ip netns exec {router_name} ip addr add {pub_ip} dev {pub_iface[1]}")
    run(f"ip netns exec {router_name} ip addr add {priv_ip} dev {priv_iface[1]}")
    run(f"ip netns exec {router_name} sysctl -w net.ipv4.ip_forward=1")
    run(f"ip netns exec {router_name} iptables -t nat -A POSTROUTING -s 10.0.2.0/24 -o {pub_iface[1]} -j MASQUERADE")
    print(f"[✓] Router {router_name} configured with NAT and forwarding.")

def delete_router(router_name="myvpc-router", pub_iface=("veth0_pubr", "veth1_pubr"), priv_iface=("veth0_privr", "veth1_privr")):
    for iface in [pub_iface[0], priv_iface[0]]:
        try:
            run(f"ip link delete {iface}")
        except subprocess.CalledProcessError:
            print(f"[!] Interface {iface} not found. Skipping.")
    try:
        run(f"ip netns delete {router_name}")
    except subprocess.CalledProcessError:
        print(f"[!] Namespace {router_name} not found. Skipping.")
    print(f"[✓] Router {router_name} and interfaces removed.")

def main():
    parser = argparse.ArgumentParser(description="vpcctl - Virtual Private Cloud CLI")
    sub = parser.add_subparsers(dest="cmd")

    c = sub.add_parser("create")
    c.add_argument("--name", required=True)
    c.add_argument("--cidr", required=True)

    d = sub.add_parser("delete")
    d.add_argument("--name", required=True)

    a = sub.add_parser("add-subnet")
    a.add_argument("--vpc", required=True)
    a.add_argument("--name", required=True)
    a.add_argument("--cidr", required=True)
    a.add_argument("--type", choices=["public", "private"], required=True)

    n = sub.add_parser("setup-nat")
    n.add_argument("--cidr", required=True)
    n.add_argument("--interface", required=True)

    p = sub.add_parser("apply-policy")
    p.add_argument("--subnet", required=True)
    p.add_argument("--file", required=True)

    peer = sub.add_parser("peer")
    peer.add_argument("--vpc1", required=True)
    peer.add_argument("--vpc2", required=True)

    router = sub.add_parser("router")
    router_sub = router.add_subparsers(dest="action")

    add_router_cmd = router_sub.add_parser("add")
    add_router_cmd.add_argument("--name", default="myvpc-router")
    add_router_cmd.add_argument("--pub-ip", default="10.0.1.1/24")
    add_router_cmd.add_argument("--priv-ip", default="10.0.2.1/24")

if __name__ == "__main__":
    main()
