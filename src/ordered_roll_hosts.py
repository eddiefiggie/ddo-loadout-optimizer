"""Verified printed menus and their existing export order (whole options only)."""
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote

from src import crafting_catalog, dino_native, dino_wiki_menus


def signature(data):
    return hashlib.sha256(json.dumps(data, separators=(",", ":")).encode()).hexdigest()


def canonical_options(layout):
    options = layout["options"]
    names = [row["printed"] for row in options]
    if not options or len(set(names)) != len(options):
        raise ValueError("missing or duplicate printed alternative")
    typed = [row["typed"] for row in options]
    if len({signature(row) for row in typed}) != len(typed):
        raise ValueError("duplicate typed alternative")
    # Existing family order: canonical stat (or compound name), Enhancement before
    # Insight for ability pairs. Compounds move as a whole, including effect detail.
    if all("set" in row for row in typed):
        return typed
    return sorted(typed, key=lambda row: (row.get("roll_name") or row["affixes"][0]["name"],
                                          row["affixes"][0].get("type", "")))


def host_receipts():
    directory = Path(__file__).resolve().parents[1] / "data/seed/compendium"
    table = json.loads((directory / "ordered_roll_receipts.json").read_text())
    catalog = crafting_catalog.load_catalog()
    hosts = {}
    for row in table["hosts"]:
        path, ml, category, slot, rev, keys = row
        name = unquote(path[11:]).replace("_", " ")
        layouts = [table["layouts"][key] for key in keys]
        markers = [layout["marker"] for layout in layouts]
        menus = [layout.get("catalog_menu", layout["marker"]) for layout in layouts]
        if path in hosts or len(set(menus)) != len(menus):
            raise ValueError(f"{path}: duplicate receipt")
        for marker, layout in zip(menus, layouts):
            if canonical_options(layout) != catalog[marker].get(name):
                raise ValueError(f"{path}: typed alternatives differ")
        hosts[path] = ((name, ml, category, slot, rev), signature([row, layouts]), markers)
    return hosts


def staff_receipts():
    printed = [f"{part} (Weapon)" for part in ("Scale", "Fang", "Claw", "Horn")]
    if sorted(printed) != dino_native.ordinary_weapon_prefix():
        raise ValueError("quarterstaff class layout differs")
    labels = [label + " (quarterstaff)" if label in printed[:2] else label for label in printed]
    menus = dino_wiki_menus.menus()
    pools = [menus[label] for label in labels]
    hosts = {}
    for name, rev in (("Attuned Bone Quarterstaff", 628368), ("Dinosaur Bone Quarterstaff", 691395)):
        path = "/page/Item:" + name.replace(" ", "_")
        key = (name, 31, "Quarterstaffs", "Weapon", rev)
        hosts[path] = (key, signature([path, key, 704041, printed, labels, pools]), sorted(labels))
    return hosts


def restore(item, hosts, meta, source):
    entry = hosts.get(item.get("url"))
    identity = tuple(item.get(k) for k in ("name", "ml", "type", "slot")) + (meta.get("revid"),)
    if (not entry or entry[:2] != (identity, item[source]) or "crafting" in item
            or any(item.get(k) != meta.get(k) for k in ("ml", "type", "slot"))
            or (source == "staff_insert_source" and (item.get("socket_source") != "wiki_tail"
                                                      or "augmentUpgrades" in item))):
        raise ValueError(f"{identity}: invalid ordered host receipt")
    return list(entry[2])
