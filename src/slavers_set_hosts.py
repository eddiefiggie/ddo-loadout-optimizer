"""Named items with Against the Slave Lords Set Bonus, joined to station 715666."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote

from src.slavers import SET_BONUS_KEYS


def host_receipts(directory):
    hosts = {}
    with (Path(directory) / "slavers_set_hosts.csv").open(encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows) != ["item_path", "ml", "type", "slot", "item_revision", "printed_line"]:
            raise ValueError("Invalid Slave Lords set host table")
        for path, ml, category, slot, revision, printed in rows:
            if (path in hosts or not path.startswith("/page/Item:") or ml not in ("8", "28")
                    or not category or not slot or int(revision) <= 0
                    or printed != "Against the Slave Lords Set Bonus"):
                raise ValueError(f"{path}: invalid Slave Lords set host")
            key = (unquote(path[11:]).replace("_", " "), int(ml), category, slot)
            label = SET_BONUS_KEYS["heroic" if ml == "8" else "legendary"]
            payload = json.dumps([715666, path, int(revision), printed, key, label], separators=(",", ":"))
            hosts[path] = key, int(revision), label, hashlib.sha256(payload.encode()).hexdigest()
    return hosts


def restore_set_marker(item, hosts, metadata):
    entry = hosts.get(item.get("url"))
    key = tuple(item.get(k) for k in ("name", "ml", "type", "slot"))
    if (not entry or key != entry[0] or metadata.get("revid") != entry[1]
            or any(metadata.get(k) != item.get(k) for k in ("ml", "type", "slot"))
            or item.get("slavers_set_source") != entry[3]
            or item.get("socket_source") != "wiki_tail" or "crafting" in item or "augmentUpgrades" in item):
        raise ValueError(f"{key}: missing, changed or duplicate Slave Lords set receipt")
    return [entry[2]]
