"""
GNS3 Network Automation Script
================================
Topology:
import telnetlib
import time
import sys

# ─────────────────────────────────────────────
# Connection details (update if yours differ)
# ─────────────────────────────────────────────
DEVICES = {
    "R1": {
        "host": "127.0.0.1",
        "port": 5000,
    },
    "IOU1": {
        "host": "192.168.182.130",
        "port": 5000,
    },
    "PC1": {
        "host": "192.168.182.130",
        "port": 5001,
    },
}

# ─────────────────────────────────────────────
# Network parameters
# ─────────────────────────────────────────────
VLAN_ID          = "10"
VLAN_NAME        = "DATA"
NETWORK          = "192.168.10.0"
SUBNET_MASK      = "255.255.255.0"
GATEWAY_IP       = "192.168.10.1"          # R1 subinterface IP (also DHCP default-router)
DHCP_POOL_NAME   = "VLAN10_POOL"
DHCP_EXCLUDE_LOW = "192.168.10.1"
DHCP_EXCLUDE_HIGH= "192.168.10.10"
DNS_SERVER       = "8.8.8.8"

# SSH credentials on R1
SSH_HOSTNAME     = "R1"
SSH_DOMAIN       = "lab.local"
SSH_USERNAME     = "admin"
SSH_PASSWORD     = "CHANGE_ME"
SSH_SECRET       = "CHANGE_ME"                 # enable secret
RSA_KEY_BITS     = "1024"


# ─────────────────────────────────────────────
# Helper functions
# ─────────────────────────────────────────────

def connect(device_name: str) -> telnetlib.Telnet:
    info = DEVICES[device_name]
    print(f"\n[+] Connecting to {device_name} ({info['host']}:{info['port']}) ...")
    tn = telnetlib.Telnet(info["host"], info["port"], timeout=15)
    time.sleep(1)
    return tn


def send(tn: telnetlib.Telnet, cmd: str, wait: float = 0.5) -> str:
    tn.write(cmd.encode("ascii") + b"\n")
    time.sleep(wait)
    output = tn.read_very_eager().decode("ascii", errors="ignore")
    print(f"  >> {cmd.strip()}")
    return output


def wait_for(tn: telnetlib.Telnet, prompt: str, timeout: int = 20):
    """Block until prompt string appears in output."""
    try:
        tn.read_until(prompt.encode(), timeout=timeout)
    except EOFError:
        pass


def enter_enable(tn: telnetlib.Telnet, secret: str = ""):
    send(tn, "")
    send(tn, "enable")
    if secret:
        send(tn, secret)
    send(tn, "terminal length 0")


# ─────────────────────────────────────────────
# Device configuration functions
# ─────────────────────────────────────────────

def configure_router(tn: telnetlib.Telnet):
    """
    R1 configuration:
      • Enable secret & local user (SSH)
      • Crypto RSA key generation
      • VTY SSH-only
      • FastEthernet0/0 up (no IP, acts as trunk trunk to switch)
      • Subinterface Fa0/0.10 for VLAN 10 (router-on-a-stick)
      • DHCP pool for VLAN 10
    """
    print("\n===  Configuring R1  ===")
    enter_enable(tn, SSH_SECRET)

    cmds = [
        # ── Global config ──────────────────────────────────────────
        "configure terminal",

        # Hostname & domain (required for SSH)
        f"hostname {SSH_HOSTNAME}",
        f"ip domain-name {SSH_DOMAIN}",

        # Enable secret
        f"enable secret {SSH_SECRET}",

        # Local user for SSH login
        f"username {SSH_USERNAME} privilege 15 secret {SSH_PASSWORD}",

        # ── Physical interface (no IP – dot1q subinterfaces carry vlans) ──
        "interface FastEthernet0/0",
        "no shutdown",
        "no ip address",
        "exit",

        # ── Subinterface for VLAN 10 ────────────────────────────────
        "interface FastEthernet0/0.10",
        f"encapsulation dot1Q {VLAN_ID}",
        f"ip address {GATEWAY_IP} {SUBNET_MASK}",
        "no shutdown",
        "exit",

        # ── DHCP pool ───────────────────────────────────────────────
        f"ip dhcp excluded-address {DHCP_EXCLUDE_LOW} {DHCP_EXCLUDE_HIGH}",
        f"ip dhcp pool {DHCP_POOL_NAME}",
        f"network {NETWORK} {SUBNET_MASK}",
        f"default-router {GATEWAY_IP}",
        f"dns-server {DNS_SERVER}",
        "lease 1",
        "exit",

        # ── SSH ─────────────────────────────────────────────────────
        "ip ssh version 2",
        "line vty 0 4",
        "transport input ssh",
        "login local",
        "exit",
    ]

    for cmd in cmds:
        send(tn, cmd, wait=0.3)

    # RSA key generation takes longer
    print("  >> crypto key generate rsa  (this may take ~30 s ...)")
    tn.write(f"crypto key generate rsa modulus {RSA_KEY_BITS}\n".encode())
    # Some IOS versions ask for confirmation – send 'yes' just in case
    time.sleep(2)
    tn.write(b"yes\n")
    time.sleep(30)
    tn.read_very_eager()

    send(tn, "end")
    send(tn, "write memory", wait=3)
    print("[✓] R1 configuration done.")


def configure_switch(tn: telnetlib.Telnet):
    """
    IOU1 (switch) configuration:
      • VLAN 10
      • Ethernet0/0  → access port, VLAN 10  (to PC1)
      • Ethernet3/3  → trunk port            (to R1)
    """
    print("\n===  Configuring IOU1 (Switch)  ===")
    enter_enable(tn)

    cmds = [
        "configure terminal",

        # ── Create VLAN ─────────────────────────────────────────────
        f"vlan {VLAN_ID}",
        f"name {VLAN_NAME}",
        "exit",

        # ── Access port toward PC1 ──────────────────────────────────
        "interface Ethernet0/0",
        "switchport mode access",
        f"switchport access vlan {VLAN_ID}",
        "no shutdown",
        "spanning-tree portfast",
        "exit",

        # ── Trunk port toward R1 ────────────────────────────────────
        "interface Ethernet3/3",
        "switchport trunk encapsulation dot1q",
        "switchport mode trunk",
        f"switchport trunk allowed vlan {VLAN_ID}",
        "no shutdown",
        "exit",

        "end",
    ]

    for cmd in cmds:
        send(tn, cmd, wait=0.3)

    send(tn, "write memory", wait=3)
    print("[✓] IOU1 configuration done.")


def configure_pc(tn: telnetlib.Telnet):
    """PC1 (VPCS): request IP via DHCP."""
    print("\n===  Configuring PC1 (VPCS)  ===")
    send(tn, "")
    send(tn, "dhcp", wait=5)   # VPCS DHCP request
    output = send(tn, "show ip")
    print(f"\nPC1 IP info:\n{output}")
    print("[✓] PC1 DHCP done.")


# ─────────────────────────────────────────────
# Verification helpers
# ─────────────────────────────────────────────

def verify_router(tn: telnetlib.Telnet):
    print("\n===  Verifying R1  ===")
    enter_enable(tn, SSH_SECRET)
    for cmd in [
        "show ip interface brief",
        "show ip dhcp pool",
        "show ip dhcp binding",
        "show ip ssh",
    ]:
        out = send(tn, cmd, wait=1)
        print(out)


def verify_switch(tn: telnetlib.Telnet):
    print("\n===  Verifying IOU1  ===")
    enter_enable(tn)
    for cmd in [
        "show vlan brief",
        "show interfaces trunk",
        "show interfaces Ethernet0/0 switchport",
        "show interfaces Ethernet3/3 switchport",
    ]:
        out = send(tn, cmd, wait=1)
        print(out)


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────

def main():
    print("=" * 50)
    print("  GNS3 Lab Automation Script")
    print("=" * 50)

    try:
        # 1. Configure the switch first
        tn_sw = connect("IOU1")
        configure_switch(tn_sw)

        # 2. Configure the router
        tn_r1 = connect("R1")
        configure_router(tn_r1)

        # 3. Configure PC1
        tn_pc = connect("PC1")
        configure_pc(tn_pc)

        # 4. Optional verification
        answer = input("\nRun verification commands? [y/N]: ").strip().lower()
        if answer == "y":
            verify_switch(tn_sw)
            verify_router(tn_r1)

        print("\n[✓] All done! Your lab is fully configured.")
        print(f"\nSummary:")
        print(f"  VLAN {VLAN_ID} ({VLAN_NAME}) created on IOU1")
        print(f"  Trunk port  : IOU1 Ethernet3/3 ↔ R1 FastEthernet0/0")
        print(f"  Access port : IOU1 Ethernet0/0 → PC1")
        print(f"  DHCP gateway: {GATEWAY_IP}")
        print(f"  DHCP range  : {DHCP_EXCLUDE_HIGH.split('.')[-1]} excluded, rest of /24 available")
        print(f"  SSH         : ssh {SSH_USERNAME}@{GATEWAY_IP}  (password: {SSH_PASSWORD})")

    except ConnectionRefusedError as e:
        print(f"\n[ERROR] Cannot connect: {e}")
        print("Make sure GNS3 devices are started and console ports are correct.")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        raise


if __name__ == "__main__":
    main()