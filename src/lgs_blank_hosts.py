"""Legendary Green Steel blank table, DDO Wiki revision 668146."""
import csv
import hashlib
import json
from pathlib import Path


def load_hosts(directory):
    hosts = {}
    with (Path(directory) / "lgs_blank_hosts.csv").open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream)
        if next(reader) != ["item_path", "type", "slot", "domain"]:
            raise ValueError("Invalid Legendary Green Steel blank table")
        for path, category, slot, domain in reader:
            if (not path.startswith("/page/Item:Legendary_Green_Steel_") or not category or not slot
                    or domain not in ("Weapon", "Equipment") or (slot == "Weapon") != (domain == "Weapon")):
                raise ValueError(f"{path}: invalid Legendary Green Steel blank")
            name = path[11:].replace("_", " ")
            key = (path, name, 26, category, slot)
            labels = tuple(f"T{tier} ({domain})" for tier in (1, 2, 3))
            payload = json.dumps(["Legendary_Green_Steel_items", 668146, key, labels], separators=(",", ":"))
            if key in hosts:
                raise ValueError(f"{path}: duplicate Legendary Green Steel blank")
            hosts[key] = hashlib.sha256(payload.encode()).hexdigest(), labels
    return hosts
