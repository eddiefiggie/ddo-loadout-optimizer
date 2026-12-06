"""Exact hosts in the Lost Purpose station's Found on list, revision 594782."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote


def host_receipts(directory):
    hosts = {}
    with (Path(directory) / "lost_purpose_hosts.csv").open(newline="", encoding="utf-8") as stream:
        rows = csv.reader(stream)
        if next(rows) != ["item_path", "ml", "type", "slot"]:
            raise ValueError("Invalid Lost Purpose host table")
        for path, ml, category, slot in rows:
            if (not path.startswith("/page/Item:") or ml not in ("18", "32")
                    or not category or not slot or path in hosts):
                raise ValueError(f"{path}: invalid or duplicate Lost Purpose host")
            name = unquote(path[11:]).replace("_", " ")
            identity = (name, int(ml), category, slot)
            label = "Lost Purpose" if ml == "18" else "Legendary Lost Purpose"
            payload = json.dumps(["Lost_Purpose", 594782, path, identity, label], separators=(",", ":"))
            hosts[path] = identity, label, hashlib.sha256(payload.encode()).hexdigest()
    return hosts


def restore_host(item, hosts):
    entry = hosts.get(item.get("url"))
    identity = tuple(item.get(k) for k in ("name", "ml", "type", "slot"))
    if (not entry or identity != entry[0] or item["lost_purpose_source"] != entry[2]
            or "crafting" in item):
        raise ValueError(f"{identity}: invalid or duplicate Lost Purpose host receipt")
    return [entry[1]]
