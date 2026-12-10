#!/usr/bin/env python3
"""
Check ACERIZ65A IFP device accessibility via SNMP/HTTP.
Run from a laptop on the same network as the devices.
"""

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# Your device serials from the original list
DEVICES = [
    "UX09791123412077150700",
    "UX09791123412077290700",
    "UX09791123412077470700",
    "UX09791123412077170700",
    "UX09791123412077A10700",
    "UX09791123412077A60700",
    "UX09791123412076D70700",
    "UX09791123412077B30700",
    "UX097911234120778E0700",
]

# Common default IP ranges for Acer IFPs (adjust for your network)
# Most common: 192.168.1.x or 192.168.10.x or 10.0.x.x
DEFAULT_IP_RANGE = "192.168.1"

# Default credentials to try
DEFAULT_CREDS = [
    ("admin", "password"),
    ("admin", "1234"),
    ("root", "password"),
    ("root", "1234"),
    ("admin", ""),
]

RESULTS = []


def test_http(ip, serial, timeout=3):
    """Test HTTP access to Acer IFP management interface."""
    results = []
    for port in [80, 443, 8080, 4321, 8081, 8082, 3456, 5000]:
        url = f"http://{ip}:{port}/"
        try:
            resp = subprocess.run(
                ["curl", "-s", "-m", str(timeout), url],
                capture_output=True, text=True
            )
            if resp.returncode == 0 and len(resp.stdout) > 0:
                # Try to extract useful info
                body = resp.stdout[:200]
                results.append({
                    "port": port,
                    "status": "up",
                    "response_snippet": body[:100]
                })
        except Exception as e:
            pass
    return results if results else None


def test_snmp(ip, serial, timeout=3):
    """Test SNMP access."""
    results = []
    # Try SNMPv2c with default community strings
    for community in ["public", "private", "admin"]:
        try:
            resp = subprocess.run(
                ["snmpwalk", "-v2c", "-c", community, "-Oq", f"{ip}:161", ".1.3.6.1.2.1.1.1"],
                capture_output=True, text=True, timeout=timeout
            )
            if resp.returncode == 0 and resp.stdout.strip():
                results.append({
                    "community": community,
                    "sys_description": resp.stdout.strip()[:100]
                })
        except Exception:
            pass
    return results if results else None


def test_ssh(ip, serial, timeout=3):
    """Test SSH access."""
    try:
        resp = subprocess.run(
            ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=3",
             f"admin@{ip}", "echo 'SSH accessible'"],
            capture_output=True, text=True, timeout=timeout
        )
        if resp.returncode == 0:
            return {"ssh": True, "output": resp.stdout[:100]}
    except Exception:
        pass
    return {"ssh": False}


def parse_serial_model(serial):
    """Extract model info from serial (our known mapping)."""
    model_map = {
        "03263": "ACERIZ65A (Zone 03263)",
        "03518": "ACERIZ65A (Zone 03518)",
    }
    for zone, model in model_map.items():
        if zone in serial:
            return model
    return "ACERIZ65A (unknown zone)"


def main():
    print(f"=== IFP Accessibility Check ===")
    print(f"Checked at: {datetime.now().isoformat()}")
    print(f"Devices: {len(DEVICES)} ACERIZ65A units")
    print()

    # Extract likely IP suffixes from serial numbers
    # UX09791123412077XXX - the last 3 digits may map to IP suffix
    serial_suffixes = set()
    for s in DEVICES:
        # Extract potential suffix from serial
        if len(s) >= 15:
            suffix = s[-3:]  # Last 3 chars
            serial_suffixes.add(suffix)

    print(f"Serial suffixes found: {sorted(serial_suffixes)}")
    print()

    checked_ips = set()

    for suffix in sorted(serial_suffixes):
        ip = f"{DEFAULT_IP_RANGE}.{suffix}"
        if ip in checked_ips:
            continue
        checked_ips.add(ip)

        print(f"Checking IP: {ip} (suffix: {suffix})")
        device_results = []

        # Find devices with this suffix
        matching_devices = [d for d in DEVICES if d.endswith(suffix)]
        serial_str = ", ".join(matching_devices)

        # Test HTTP
        http_results = test_http(ip, serial_str)
        if http_results:
            device_results.append(("HTTP", http_results))
            print(f"  ✓ HTTP ports open: {len(http_results)}")

        # Test SNMP
        snmp_results = test_snmp(ip, serial_str)
        if snmp_results:
            device_results.append(("SNMP", snmp_results))
            print(f"  ✓ SNMP accessible: {len(snmp_results)} community strings")

        # Test SSH
        ssh_results = test_ssh(ip, serial_str)
        device_results.append(("SSH", [ssh_results]))

        RESULTS.append({
            "ip": ip,
            "suffix": suffix,
            "devices": matching_devices,
            "results": device_results
        })

        # Small delay between checks
        time.sleep(0.5)

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    http_up = sum(1 for r in RESULTS if r["results"] and any(t == "HTTP" for t, _ in r["results"]))
    snmp_up = sum(1 for r in RESULTS if r["results"] and any(t == "SNMP" for t, _ in r["results"]))
    ssh_up = sum(1 for r in RESULTS if r["results"] and any(t == "SSH" for t, _ in r["results"]))

    print(f"✓ HTTP reachable: {http_up}/{len(RESULTS)} IPs")
    print(f"✓ SNMP accessible: {snmp_up}/{len(RESULTS)} IPs")
    print(f"✓ SSH accessible: {ssh_up}/{len(RESULTS)} IPs")

    # Save results
    output_path = Path("ifp_access_check.json")
    output_path.write_text(json.dumps({
        "checked_at": datetime.now().isoformat(),
        "devices": DEVICES,
        "results": RESULTS
    }, indent=2))

    print(f"\nFull results saved to: {output_path}")
    print("\nNext steps:")
    print("1. If HTTP/SNMP found: Use the monitoring script in the README")
    print("2. If nothing found: Check your network IP range (may not be 192.168.1.x)")
    print("3. Contact Acer with your serial numbers for official IDMS access")


if __name__ == "__main__":
    main()