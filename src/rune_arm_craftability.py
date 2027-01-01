"""Reconstruct only the Essence menus supported by the exact Rune Arm receipt."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote

EXTRA = "Essence Crafting: Rune Arm - Extra"
PREFIX_SUFFIX = ("Essence Crafting: Rune Arm - Prefix", "Essence Crafting: Rune Arm - Suffix")


def menus_at_level(ml):
    return (EXTRA, *PREFIX_SUFFIX) if ml >= 11 else PREFIX_SUFFIX


def host_receipts(directory):
    hosts = {}
    with (Path(directory) / "rune_arm_craftability.csv").open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["item_path", "printed_ml", "craftable_rune_arm_rating"]:
            raise ValueError("invalid rune arm receipt header")
        for row in reader:
            path, level, rating = row["item_path"], row["printed_ml"], row["craftable_rune_arm_rating"]
            if (None in row or not path or not path.startswith("/page/Item:") or path in hosts
                    or rating not in {"+2", "+3", "+4", "+5"} or not level
                    or (level != "???" and not (level.isdecimal() and int(level) > 0))):
                raise ValueError("invalid or duplicate rune arm receipt")
            ml = None if level == "???" else int(level)
            payload = ["Category:Rune_Arms", 622595, "Craftable_Rune_Arm", 682685,
                       "Essence_Crafting", 739382, "Essence_Crafting_steps", 692707,
                       path, level, rating]
            token = hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()
            hosts[path] = (ml, token)
    return hosts


def restore_menus(item, hosts):
    path = item.get("url")
    entry = hosts.get(path)
    ml = item.get("ml")
    if (entry is None or type(ml) is not int or entry != (ml, item["rune_arm_essence_source"])
            or item.get("type") != "Rune Arms" or item.get("slot") != "Offhand"
            or unquote(path[11:]).replace("_", " ") != item["name"]):
        raise ValueError("unverified Rune Arm Essence host")
    # #1366: all three menus are receipt-owned where supported. Never
    # reattach an obsolete Extra declaration from the historical roster.
    if "crafting" in item:
        raise ValueError("unexpected retained Rune Arm Essence declarations")
    return list(menus_at_level(ml))
