"""Join explicit station membership to the independent typed weapon table."""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote


def weapon_prefixes(directory):
    directory = Path(directory)
    identity = defaultdict(list)
    with (directory / "fixed_host_sockets.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["slot"] == "Weapon" and row["source_kind"] == "category":
                identity[row["item_path"]].append(row)

    families = {"heroic": ("657527", 8), "legendary": ("657527", 34), "cataclysmic": ("674490", 34)}
    hosts = {}
    seen = set()
    with (directory / "viktranium_weapon_members.csv").open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != ["item_path", "family", "membership_revision"]:
            raise ValueError("invalid Viktranium membership header")
        for path, family, revision in reader:
            if family not in families or path in seen or not path.startswith("/page/Item:"):
                raise ValueError(f"{path}: ambiguous Viktranium membership")
            seen.add(path)
            expected_revision, ml = families[family]
            rows = identity[path]
            if revision != expected_revision or len(rows) != 1 or rows[0]["ml"] != str(ml):
                raise ValueError(f"{path}: invalid Viktranium weapon identity")
            row = rows[0]
            key = (path, unquote(path[11:]).replace("_", " "), ml, row["category"], "Weapon")
            moods = ("Melancholic", "Dolorous", "Miserable")
            if ml == 34:
                moods += ("Woeful",)
            printed = tuple(f"Lamordia: {mood} Slot (Weapon)" for mood in moods)
            payload = (720728, family, revision, key, row["revision"], printed)
            digest = hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()
            hosts[key] = digest, tuple(sorted(f"{mood} (Weapon)" for mood in moods))
    return hosts


def shield_prefixes(directory, metadata):
    """Four individual ML34 item pages, independent of the weapon station roster."""
    pages = (
        ("Legendary_Cataclysmic_Buckler", "Bucklers", 683764),
        ("Legendary_Cataclysmic_Large_Shield", "Large shields", 683761),
        ("Legendary_Cataclysmic_Small_Shield", "Small shields", 683760),
        ("Legendary_Cataclysmic_Tower_Shield", "Tower shields", 683757),
    )
    moods = ("Melancholic", "Dolorous", "Miserable", "Woeful")
    enhancements = ("+15 Enhancement Bonus", *(f"Lamordia: {mood} Slot (Weapon)" for mood in moods),
                    "Purple Augment Slot", "Orange Augment Slot")
    hosts = {}
    with (Path(directory) / "fixed_host_sockets.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    for suffix, category, revision in pages:
        path = "/page/Item:" + suffix
        name = suffix.replace("_", " ")
        key = (path, name, 34, category, "Offhand")
        meta = metadata.get(name, {})
        if (meta.get("ml"), meta.get("type"), meta.get("slot"), meta.get("revid")) != (*key[2:], revision):
            raise ValueError(f"{name}: shield item page metadata mismatch")
        matches = [r for r in rows if r["item_path"] == path and r["ml"] == "34"
                   and r["category"] == category and r["slot"] == "Offhand"]
        if len(matches) != 1 or matches[0]["ordered_colors"] != "Purple|Orange":
            raise ValueError(f"{name}: shield socket receipt mismatch")
        payload = (key, revision, enhancements)
        digest = hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()
        hosts[key] = digest, tuple(sorted(f"{mood} (Weapon)" for mood in moods))
    return hosts


UNIQUE_WEAPON_PAGES = {
    "The_Bloody_End": (687007, "Heavy Picks", "Murderous Point", "Piercing"),
    "The_Cleaving_Claw": (678377, "Kamas", "Murderous Edge", "Slashing"),
    "The_Piercing_Pain": (681921, "Light Picks", "Murderous Point", "Piercing"),
    "The_Reaper_of_Lives": (700887, "Sickles", "Murderous Edge", "Slashing"),
    "The_Shattering_Death": (665374, "Mauls", "Murderous Swing", "Bludgeoning"),
    "The_Slaughtering_Shot": (667266, "Light Crossbows", "Murderous Point", "Piercing"),
}


def unique_weapon_lines(suffix):
    _, _, effect, damage = UNIQUE_WEAPON_PAGES[suffix]
    moods = ("Melancholic", "Dolorous", "Miserable", "Woeful")
    return ("+15 Enhancement Bonus", effect, f"Revel in Blood ({damage})",
            *(f"Lamordia: {m} Slot (Weapon)" for m in moods), "Orange Augment Slot",
            "Purple Augment Slot", "Mythic Weapon Boost +2 or +4")


def unique_weapon_receipts(metadata):
    hosts = {}
    moods = ("Melancholic", "Dolorous", "Miserable", "Woeful")
    for suffix, (revision, category, effect, damage) in UNIQUE_WEAPON_PAGES.items():
        name = suffix.replace("_", " ")
        key = ("/page/Item:" + suffix, name, 34, category, "Weapon")
        meta = metadata.get(name, {})
        if (meta.get("ml"), meta.get("type"), meta.get("slot"), meta.get("revid")) != (*key[2:], revision):
            raise ValueError(f"{name}: unique weapon item page mismatch")
        lines = unique_weapon_lines(suffix)
        payload = json.dumps((key, revision, lines), separators=(",", ":"))
        hosts[key] = hashlib.sha256(payload.encode()).hexdigest(), tuple(f"{m} (Weapon)" for m in sorted(moods))
    return hosts
