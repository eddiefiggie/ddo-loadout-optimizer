"""Join reviewed nonweapon blank identities to the retained Dinosaur Bone crafting host table."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote

from src.dino_native import native_dino_seed


def blank_prefixes(directory, metadata):
    directory = Path(directory)
    layouts = {row["host_category"]: row for row in native_dino_seed()["crafted_hosts"]}
    with (directory / "fixed_host_sockets.csv").open() as stream:
        receipts = {(r["item_path"], r["category"], r["slot"], r["revision"])
                    for r in csv.DictReader(stream) if r["ml"] == "31" and r["source_kind"] == "category"
                    and r["status"] in ("owned socket tail", "owned export tail")}
    hosts = {}
    with (directory / "ordinary_bone_nonweapon_hosts.csv").open() as stream:
        for row in csv.DictReader(stream):
            path, category, slot = (row[k] for k in ("item_path", "category", "slot"))
            group = row["host_class"]
            layout = layouts.get(group)
            name = unquote(path[11:]).replace("_", " ")
            meta = metadata.get(name, {})
            key = (path, name, 31, category, slot)
            if (key in hosts or not path.startswith("/page/Item:") or layout is None
                    or row["class_member"] not in layout["items"]
                    or (path, category, slot, row["category_revision"]) not in receipts
                    or (meta.get("ml"), meta.get("type"), meta.get("slot"), meta.get("revid"))
                    != (31, category, slot, int(row["item_revision"]))):
                raise ValueError(f"{key}: invalid nonweapon bone blank evidence")
            artifact = group == "Minor Artifact Accessories"
            labels = [f"{s['type']} ({s['category']})" + (" (artifact)" if artifact else "")
                      for s in layout["iod_slots"]]
            if layout["set_bonus_slot"]:
                labels.append("Isle of Dread: Set Bonus Slot: Empty")
            fields = [key, row["category_revision"], row["item_revision"], group,
                      row["class_member"], layout["iod_slots"], layout["set_bonus_slot"]]
            signature = hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()
            hosts[key] = (signature, sorted(labels), artifact)
    return hosts
