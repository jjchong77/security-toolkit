"""Command-line IPv4 network planner for security camera installations."""

import csv
import ipaddress
import json
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output" / "network_plans"


def prompt_yes_no(message, default=True):
    suffix = " [Y/n] " if default else " [y/N] "
    while True:
        answer = input(message + suffix).strip().lower()
        if not answer:
            return default
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please enter y or n.")


def prompt_network():
    while True:
        raw = input("IPv4 network in CIDR notation (e.g. 192.168.1.0/24): ").strip()
        try:
            network = ipaddress.ip_network(raw, strict=False)
            if not isinstance(network, ipaddress.IPv4Network):
                raise ValueError("Only IPv4 networks are supported in this version.")
            if network.num_addresses < 4:
                raise ValueError("Choose a subnet with at least four addresses.")
            return network
        except ValueError as exc:
            print(f"Invalid network: {exc}")


def prompt_ip(label, network, used, suggested=None, allow_blank=False):
    while True:
        hint = f" [{suggested}]" if suggested else ""
        raw = input(f"{label}{hint}: ").strip()
        if not raw and suggested:
            raw = str(suggested)
        elif not raw and allow_blank:
            return ""
        try:
            address = ipaddress.ip_address(raw)
            if not isinstance(address, ipaddress.IPv4Address):
                raise ValueError("Enter an IPv4 address.")
            if address not in network:
                raise ValueError(f"{address} is outside {network}.")
            if address == network.network_address or address == network.broadcast_address:
                raise ValueError("The network and broadcast addresses cannot be assigned to devices.")
            if address in used:
                raise ValueError(f"{address} is already assigned to another device.")
            used.add(address)
            return str(address)
        except ValueError as exc:
            print(f"Invalid IP address: {exc}")


def prompt_count(label, maximum):
    while True:
        raw = input(f"{label} (0-{maximum}): ").strip()
        try:
            count = int(raw)
            if 0 <= count <= maximum:
                return count
        except ValueError:
            pass
        print(f"Enter a whole number between 0 and {maximum}.")


def build_device_plan(network):
    hosts = iter(network.hosts())
    used = set()
    devices = []

    def suggested_next():
        for candidate in hosts:
            if candidate not in used:
                return candidate
        return None

    print("\nDEVICE ADDRESSING")
    print("Suggested addresses are sequential starting with the first usable host.")
    print("You can accept each suggestion or enter a different unused address.\n")

    router_suggestion = suggested_next()
    router_ip = prompt_ip("Router / default gateway IP", network, used, router_suggestion)
    devices.append({"device_type": "Router", "device_name": "Router / Gateway", "ip_address": router_ip})

    nvr_suggestion = suggested_next()
    nvr_ip = prompt_ip("NVR IP address", network, used, nvr_suggestion)
    devices.append({"device_type": "NVR", "device_name": "NVR", "ip_address": nvr_ip})

    remaining_hosts = network.num_addresses - 2 - len(devices)
    camera_count = prompt_count("Number of cameras", remaining_hosts)
    for index in range(1, camera_count + 1):
        suggestion = suggested_next()
        if suggestion is None:
            print("No usable addresses remain; stopping camera allocation.")
            break
        camera_ip = prompt_ip(f"Camera {index} IP address", network, used, suggestion)
        devices.append({"device_type": "Camera", "device_name": f"Camera {index}", "ip_address": camera_ip})

    remaining_hosts = network.num_addresses - 2 - len(devices)
    extra_count = prompt_count("Number of additional devices (e.g. PoE switches)", remaining_hosts)
    for index in range(1, extra_count + 1):
        device_type = input(f"Additional device {index} type: ").strip() or "Other"
        device_name = input(f"Additional device {index} name: ").strip() or f"{device_type} {index}"
        suggestion = suggested_next()
        if suggestion is None:
            print("No usable addresses remain; stopping additional device allocation.")
            break
        device_ip = prompt_ip(f"{device_name} IP address", network, used, suggestion)
        devices.append({"device_type": device_type, "device_name": device_name, "ip_address": device_ip})

    return devices


def export_plan(network, devices, dns, plan_name):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = "_".join(part for part in plan_name.strip().split() if part) or "network_plan"
    base = OUTPUT_DIR / f"{safe_name}_{stamp}"

    plan = {
        "plan_name": plan_name,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "network": str(network),
        "subnet_mask": str(network.netmask),
        "network_address": str(network.network_address),
        "broadcast_address": str(network.broadcast_address),
        "first_usable_host": str(next(network.hosts())),
        "last_usable_host": str(network.broadcast_address - 1),
        "usable_host_count": network.num_addresses - 2,
        "dns_server": dns,
        "devices": devices,
    }

    json_path = base.with_suffix(".json")
    csv_path = base.with_suffix(".csv")
    json_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["Plan name", plan_name])
        writer.writerow(["Network", str(network)])
        writer.writerow(["Subnet mask", str(network.netmask)])
        writer.writerow(["Network address", str(network.network_address)])
        writer.writerow(["Broadcast address", str(network.broadcast_address)])
        writer.writerow(["DNS server", dns])
        writer.writerow([])
        writer.writerow(["Device type", "Device name", "IP address", "Subnet mask", "Default gateway", "DNS server"])
        gateway = next((d["ip_address"] for d in devices if d["device_type"].lower() == "router"), "")
        for device in devices:
            writer.writerow([device["device_type"], device["device_name"], device["ip_address"], str(network.netmask), gateway, dns])

    # A stable copy makes the latest plan easy to import into an installation report.
    latest_json = OUTPUT_DIR / "latest_network_plan.json"
    latest_json.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    return csv_path, json_path


def run_network_planner():
    print("\n--- IP NETWORK PLANNER ---")
    print("This tool creates an IPv4 addressing plan; it does not configure devices.\n")
    plan_name = input("Plan / customer name: ").strip() or "Network Plan"
    network = prompt_network()

    print("\nNETWORK SUMMARY")
    print(f"Network address : {network.network_address}")
    print(f"Subnet mask     : {network.netmask}")
    print(f"CIDR            : /{network.prefixlen}")
    print(f"Broadcast       : {network.broadcast_address}")
    print(f"Usable hosts    : {network.num_addresses - 2}")
    print(f"Host range      : {next(network.hosts())} - {network.broadcast_address - 1}")

    devices = build_device_plan(network)
    dns = input("DNS server IP (optional): ").strip()
    if dns:
        try:
            parsed_dns = ipaddress.ip_address(dns)
            if not isinstance(parsed_dns, ipaddress.IPv4Address):
                raise ValueError
            dns = str(parsed_dns)
        except ValueError:
            print("That DNS value is not a valid IPv4 address; leaving it blank.")
            dns = ""

    print("\n--- PROPOSED DEVICE PLAN ---")
    print(f"{'TYPE':<14} {'DEVICE':<24} IP ADDRESS")
    print("-" * 58)
    for device in devices:
        print(f"{device['device_type']:<14} {device['device_name']:<24} {device['ip_address']}")

    if not prompt_yes_no("Export this network plan to CSV and JSON?", default=True):
        print("Export cancelled.")
        return

    csv_path, json_path = export_plan(network, devices, dns, plan_name)
    print("\nNetwork plan exported:")
    print(f"CSV : {csv_path}")
    print(f"JSON: {json_path}")
    print("The latest plan is also saved as output/network_plans/latest_network_plan.json")
