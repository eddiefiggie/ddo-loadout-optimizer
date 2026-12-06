"""Item-page upgrade menus corroborated by Category:Upgradeable_augment_items, rev 299132."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote


def receipts(directory):
    hosts = {}
    with (Path(directory) / "upgradeable_augment_hosts.csv").open(encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows) != ["item_path", "ml", "type", "slot", "item_revision", "metadata_revision", "primary", "secondary"]:
            raise ValueError("Invalid upgradeable augment receipt table")
        for path, ml, category, slot, revision, metadata_revision, primary, secondary in rows:
            if (not path.startswith("/page/Item:") or not category or not slot or path in hosts
                    or min(int(revision), int(metadata_revision)) <= 0 or (primary, secondary) not in (
                        ("Yellow|Blue", "Green"), ("Yellow|Blue|Red", "Green|Orange|Purple"))):
                raise ValueError(f"{path}: invalid upgradeable augment receipt")
            key = (unquote(path[11:]).replace("_", " "), int(ml), category, slot, int(metadata_revision))
            menus = {"Upgradeable - Primary Augment": primary.split("|"),
                     "Upgradeable - Secondary Augment": secondary.split("|")}
            payload = json.dumps([299132, path, int(revision), key, menus], separators=(",", ":"))
            hosts[path] = key, menus, hashlib.sha256(payload.encode()).hexdigest()
    return hosts


def restore(item, hosts, metadata):
    entry = hosts.get(item.get("url"))
    fields = ("name", "ml", "type", "slot")
    identity = (*[item.get(field) for field in fields], metadata.get("revid"))
    if (not entry or identity != entry[0] or any(item.get(k) != metadata.get(k) for k in fields[1:])
            or item.get("upgrade_host_source") != entry[2] or "crafting" in item or "augmentUpgrades" in item):
        raise ValueError(f"{identity}: missing, changed or duplicate augment upgrade receipt")
    return {label: colors.copy() for label, colors in entry[1].items()}
