"""Literal item links retained in individual tooltips and equipment category tables."""
import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote


ARMOR_REVISIONS = {"Light armor": "412487", "Medium armor": "412492", "Heavy armor": "535846"}
SHIELD_REVISIONS = {"Small shields": "326877", "Large shields": "326875",
                    "Tower shields": "326878", "Bucklers": "326874"}
SOCKET_STATUSES = {"owned", "owned socket tail", "owned export", "owned export tail",
                   "owned sun-first", "owned moon-first", "owned sun-first tail", "owned moon-first tail"}


def receipt_paths(directory, metadata):
    """Return all corroborating receipts per identity; reject conflicting literal links."""
    directory = Path(directory)
    index = defaultdict(dict)

    def rows(table):
        with (directory / (table + ".csv")).open(encoding="utf-8", newline="") as stream:
            yield from csv.DictReader(stream)

    def add(table, row, category, slot, kind, revision):
        path = row["item_path"]
        level = row.get("ml", row.get("minimum_level"))
        if not path.startswith("/page/Item:") or not re.fullmatch(r"[1-9][0-9]*", revision or ""):
            return
        if level == "None" and (kind == "item" or table in ("trinket_identity_rows", "finger_identity_rows", "back_identity_rows", "head_identity_rows", "neck_identity_rows", "wrist_identity_rows", "hand_identity_rows", "feet_identity_rows", "waist_identity_rows", "eye_identity_rows")):
            ml = 1
        elif re.fullmatch(r"[1-9][0-9]*", level or ""):
            ml = int(level)
        else:
            return
        name = unquote(path[len("/page/Item:"):]).replace("_", " ")
        if row.get("catalog_name", name) != name:
            return
        if kind == "item":
            meta = metadata.get(name, {})
            if (meta.get("revid"), meta.get("ml"), meta.get("type"), meta.get("slot")) != (
                    int(revision), ml, category, slot):
                return
        fields = [table, path, level, category, slot, kind, revision]
        signature = hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()
        key = name, ml, category, slot
        entries = index[key]
        if entries and path != next(iter(entries.values())):
            raise ValueError(f"{key}: conflicting literal item links")
        entries["wiki_receipt_path:" + signature] = path

    # A new item-page observation and the older typed metadata harvest each
    # retain their own revision. Both observed paths participate in ownership.
    for row in rows("individual_url_checks"):
        canonical = row["canonical_path"]
        if not canonical.startswith("/page/Item:") or not row["revision"].isdecimal():
            raise ValueError("invalid individual item-page receipt")
        source = f"individual_url_checks:{canonical}:{row['revision']}"
        add(source, row, row["category"], row["slot"], "item", row["metadata_revision"])

    for table in ("weapon_blank_properties", "ranked_weapon_families", "weapon_proc_rosters",
                  "fixed_rune_arm_grants", "cannith_weapon_tooltips"):
        for row in rows(table):
            if table == "cannith_weapon_tooltips":
                if row["status"] != "verified":
                    continue
                name = unquote(row["item_path"][11:]).replace("_", " ")
                category = metadata.get(name, {}).get("type")
                add(table, row, category, "Weapon", "item", row["revision"])
            elif table == "fixed_rune_arm_grants":
                add(table, row, "Rune Arms", row["slot"], "item", row["item_revision"])
            else:
                add(table, row, row["category"].replace("_", " "), "Weapon", "item", row["item_revision"])

    for row in rows("fixed_host_sockets"):
        if row["status"] in SOCKET_STATUSES and row["source_kind"] in ("item", "category"):
            add("fixed_host_sockets", row, row["category"], row["slot"], row["source_kind"], row["revision"])
    weapon_revisions = {"Dwarven War Axes": "671067", "Bastard Swords": "670917",
                        "Daggers": "671053", "Handwraps": "670930", "Long Swords": "671061",
                        "Rapiers": "670919", "Falchions": "671064", "Light Hammers": "670922",
                        "Mauls": "670924", "Great Swords": "671062", "Light Picks": "670921",
                        "Kamas": "670928"}
    for row in rows("weapon_category_url_rows"):
        category = row["category"]
        add("weapon_category_url_rows", row, category, "Weapon", "category", weapon_revisions[category])
    for table in ("trinket_identity_rows", "trinket_crafting_rows"):
        for row in rows(table):
            add(table, row, "Trinket items", "Trinket", "category", "353097")
    for table in ("finger_identity_rows", "finger_crafting_rows"):
        for row in rows(table):
            add(table, row, "Finger items", "Ring", "category", "650636")
    for table in ("back_identity_rows", "back_crafting_rows"):
        for row in rows(table):
            add(table, row, "Back items", "Cloak", "category", "206371")
    for table in ("head_identity_rows", "head_crafting_rows"):
        for row in rows(table):
            add(table, row, "Head items", "Helm", "category", "206374")
    for table in ("neck_identity_rows", "neck_crafting_rows"):
        for row in rows(table):
            add(table, row, "Neck items", "Necklace", "category", "206376")
    for table in ("wrist_identity_rows", "wrist_crafting_rows"):
        for row in rows(table):
            add(table, row, "Wrist items", "Bracers", "category", "206369")
    for table in ("waist_identity_rows", "waist_crafting_rows"):
        for row in rows(table):
            add(table, row, "Waist items", "Belt", "category", "206367")
    for table, category, slot, revision in (
        ("heavymace_identity_rows", "Heavy Maces", "Weapon", "671054"),
        ("morningstar_identity_rows", "Morningstars", "Weapon", "671055"),
        ("dart_identity_rows", "Darts", "Weapon", "671069"),
        ("greataxe_identity_rows", "Great Axes", "Weapon", "670965"),
        ("quiver_identity_rows", "Quiver items", "Quiver", "570232"),
        ("orb_identity_rows", "Orbs", "Offhand", "383631"),
        ("eye_identity_rows", "Eye items", "Goggles", "206373"),
        ("cloth_identity_rows", "Cloth armor", "Armor", "512261"),
    ):
        for row in rows(table):
            add(table, row, category, slot, "category", revision)
    for table, category, revision in (
        ("longbow_identity_rows", "Long Bows", "671066"),
        ("shortsword_identity_rows", "Short Swords", "706056"),
        ("scimitar_identity_rows", "Scimitars", "671063"),
    ):
        for row in rows(table):
            add(table, row, category, "Weapon", "category", revision)
    for table in ("docent_identity_rows", "club_identity_rows"):
        category, slot, revision = ("Docents", "Armor", "412496") if table == "docent_identity_rows" else ("Clubs", "Weapon", "671051")
        for row in rows(table):
            add(table, row, category, slot, "category", revision)
    for table in ("quarterstaff_identity_rows", "quarterstaff_crafting_rows"):
        for row in rows(table):
            add(table, row, "Quarterstaffs", "Weapon", "category", "671052")
    for table in ("hand_identity_rows", "hand_crafting_rows"):
        for row in rows(table):
            add(table, row, "Hand items", "Gloves", "category", "206372")
    for table in ("feet_identity_rows", "feet_crafting_rows"):
        for row in rows(table):
            add(table, row, "Feet items", "Boots", "category", "206368")
    from src.acquisition_origins import SOCKET_RECEIPTS
    for name, receipt in SOCKET_RECEIPTS.items():
        row = {"item_path": receipt.path, "ml": str(receipt.ml), "catalog_name": name}
        add("conditional_item_pages", row, receipt.category, receipt.slot, "item", str(receipt.revision))
    for row in rows("armor_ac"):
        category = row["armor_type"]
        add("armor_ac", row, category, "Armor", "category", ARMOR_REVISIONS[category])
    for row in rows("cloth_armor_ac"):
        if row["source_route"] == "table":
            add("cloth_armor_ac", row, "Cloth armor", "Armor", "category", "512261")
    for row in rows("shield_bonuses"):
        category = row["shield_type"]
        add("shield_bonuses", row, category, "Offhand", "category", SHIELD_REVISIONS[category])
    for table, manifest in (("fixed_destruction", "fixed_destruction_tables"),
                            ("fixed_weapon_effects", "fixed_weapon_effect_tables")):
        revisions = {r["category"]: r["revision"] for r in rows(manifest)}
        for row in rows(table):
            category = row["category"]
            add(table, row, category.replace("_", " "), "Weapon", "category", revisions[category])
    return index
