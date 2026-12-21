"""#906 — overlay our own wiki-harvested item metadata on the vendored records.

Own item harvest (#911), Phase 1. For each gear-planner raw record the build
takes minimum level, slot, type and quests from `wiki_item_meta.json` — the
values the item's wiki page states, read by `src/wiki_item_meta.py` — instead of
gear-planner's. Affixes are untouched (Phase 2, #907).

Three rules:

  * A field the page does not state keeps gear-planner's value, counted as a
    fallback in the coverage stamp. Nothing is inferred to fill it.
  * A field `harvest_meta_rulings.json` rules for gear-planner keeps it.
  * `worn_slots` (#915) has no gear-planner counterpart: it is the pair of body
    slots a dual-slot item's tips state, and `planner_items` turns it into the
    record's `alt_slots`.
  * Every vendored record must be in the shard, or the build fails: a re-vendor
    that brings records the harvest never saw needs a re-harvest, not a silent
    fallback to upstream for everything new.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARD_PATH = os.path.join(ROOT, "data", "seed", "compendium", "wiki_item_meta.json")
RULINGS_PATH = os.path.join(ROOT, "data", "seed", "compendium", "harvest_meta_rulings.json")
FIELDS = ("ml", "slot", "type", "quests", "worn_slots")


# Fixed ordinary memberships from the item tooltips in marshwalker-set-speed.md.
_MARSHWALKER_MEMBERS = {
    'Boots of the Mire': (628681, 'Marshwalker'),
    'Epic Boots of the Mire': (629853, 'Epic Marshwalker'),
    'Epic Ring of the Mire': (630337, 'Epic Marshwalker'),
    'Legendary Boots of the Mire': (631861, 'Legendary Marshwalker'),
    'Legendary Ring of the Mire': (632773, 'Legendary Marshwalker'),
    'Ring of the Mire': (634298, 'Marshwalker'),
}


_PAIRED_SET_MEMBERS = {
    "Barbette's Bracers": (628427, "Captain's Set", "The Devil's Handiwork"),
    "Eagle's Eye": (629695, 'Griffon Set', "The Devil's Handiwork"),
    "Epic Barbette's Bracer": (629828, "Epic Captain's Set", "Epic The Devil's Handiwork"),
    "Epic Eagle's Eye": (630014, 'Epic Griffon Set', "Epic The Devil's Handiwork"),
    "Epic Lion's Mane": (630208, 'Epic Griffon Set', "Epic The Devil's Handiwork"),
    'Epic Ship Kickers': (630415, "Epic Captain's Set", "Epic The Devil's Handiwork"),
    "Lion's Mane": (633261, 'Griffon Set', "The Devil's Handiwork"),
    'Ship Kickers': (634705, "Captain's Set", "The Devil's Handiwork"),
}


# Complete rosters in eight-fixed-set-definitions.md. The paired members above
# have individual receipts for both memberships. These rows add one membership.
_ROSTER_GROUPS = (
    (14, "The Devil's Handiwork", ("Dice", "Slice", "Ivy Helix", "Laurel Helix")),
    (28, "Epic The Devil's Handiwork", ("Epic Dice", "Epic Slice", "Epic Ivy Helix", "Epic Laurel Helix")),
    (29, "Astute Alchemist", ("Legendary Alchemist's Crown", "Legendary Alchemist's Pendant")),
    (29, "Conduit of the Titans", ("Legendary Toven's Hammer", "Titan Control Matrix")),
    (29, "The Labyrinthian Inferno", ("The Inferno's Demands", "The Inferno's Desire")),
    (14, "Renegade Champion", ("Construct Champion's Bands", "Quarantine", "Stormreach Guardian's Axe",
                              "Stormreach Guardian's Crossbow", "Stormreach Guardian's Hammer")),
    (18, "Fried & Frozen Frenzy", ("Fried Sword Fish", "Frozen Sword Fish")),
    (32, "Legendary Fried & Frozen Frenzy", ("Legendary Fried Sword Fish", "Legendary Frozen Sword Fish")),
)
_ROSTER_MEMBERS = {name: (ml, membership) for ml, membership, names in _ROSTER_GROUPS for name in names}


def category_memberships():
    path = os.path.join(os.path.dirname(SHARD_PATH), "fixed_category_memberships.csv")
    with open(path, newline="", encoding="utf-8") as stream:
        memberships = {}
        for row in csv.DictReader(stream):
            key = row["item_path"], int(row["ml"]), row["category"], row["slot"]
            names = memberships.setdefault(key, [])
            if row["membership"] in names:
                raise ValueError(f"{key}: duplicate roster receipt")
            names.append(row["membership"])
        return memberships


def apply_category_membership(item, memberships):
    """Restore the fixed memberships in their recorded item order."""
    key = item.get("url"), item.get("ml"), item.get("type"), item.get("slot")
    names = memberships.get(key)
    if not names:
        return item
    remaining = item.get("sets", [])
    if any(name in remaining for name in names):
        raise ValueError(f"{item['name']}: duplicate fixed category membership")
    return dict(item, sets=[*names, *remaining])


def load(path: str = SHARD_PATH) -> dict:
    with open(path, encoding="utf-8") as fh:
        shard = json.load(fh)
    if not shard.get("records"):
        raise SystemExit("wiki_item_meta.json carries no records — refusing to overlay nothing")
    # An explicit empty list records the absence of a documented direct quest.
    # Crafting predecessors and no-known-drop disclosures have separate evidence.
    from src import crafting_lineage, no_drop_source
    lineage = crafting_lineage.load()
    verdicts = no_drop_source.load(os.path.join(os.path.dirname(SHARD_PATH), "no_drop_source.json"))
    for name, record in shard["records"].items():
        if record.get("quests") != []:
            continue
        verdict = verdicts.get(name, {}).get("verdict")
        blade_rev = shard.get("reviewed_empty_blade_locations", {}).get(name)
        if blade_rev and blade_rev == record.get("revid") and not verdict and name not in lineage:
            continue
        if lineage.get(name, {}).get("location_revid") and not verdict:
            continue
        expected = "wiki_has_source" if name in lineage else "confirmed_no_source"
        if verdict != expected:
            raise ValueError(f"{name}: explicit empty direct quest requires reviewed acquisition evidence")
    return shard


def load_rulings(path: str = RULINGS_PATH) -> dict:
    with open(path, encoding="utf-8") as fh:
        return {(r["name"], r["field"]): r["ruling"] for r in json.load(fh)["rulings"]}


def category_item_paths():
    """Index actual revisioned item links by their decoded title and roster identity."""
    paths = {}
    with open(os.path.join(os.path.dirname(SHARD_PATH), "fixed_category_memberships.csv"),
              newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            path = row["item_path"]
            if not path.startswith("/page/Item:") or int(row["source_revision"]) <= 0:
                raise ValueError(f"Invalid item path receipt: {path}")
            name = unquote(path[len("/page/Item:"):]).replace("_", " ")
            key = (name, int(row["ml"]), row["category"], row["slot"])
            if paths.setdefault(key, path) != path:
                raise ValueError(f"Ambiguous item path for {key}")
    return paths


# Item-level tooltips and item links retained with these specific published receipts.
ITEM_LINK_RECEIPTS = (
    "cannith_recipe_headings.csv",
    "cove_tier_labels.csv",
    "defensive_effects.csv",
    "fear_metalline.csv",
    "fell_shiv_fixed.csv",
    "fixed_ac_and_tier_labels.csv",
    "fixed_accessory_families.csv",
    "fixed_activated_effects.csv",
    "fixed_alchemical_attunements.csv",
    "fixed_armor_shield_labels.csv",
    "fixed_category_procs.csv",
    "fixed_combat_ranks.csv",
    "fixed_doubleshot.csv",
    "fixed_enhancement_combat.csv",
    "fixed_equipment_lore.csv",
    "fixed_ghostly_void.csv",
    "fixed_guard_immunities.csv",
    "fixed_guard_procs.csv",
    "fixed_intensity.csv",
    "fixed_longsword_proficiency.csv",
    "fixed_material_labels.csv",
    "fixed_named_effect_families.csv",
    "fixed_ranked_equipment.csv",
    "fixed_reactive_guards.csv",
    "fixed_sensory_defense.csv",
    "fixed_speed_riposte.csv",
    "fixed_upgrade_properties.csv",
    "fixed_vorpal_insight.csv",
    "fixed_wards_lore.csv",
    "fixed_weapon_effect_labels.csv",
    "ranked_bleeding.csv",
)


def revision_item_paths():
    paths = {}
    for filename in ITEM_LINK_RECEIPTS:
        with open(os.path.join(os.path.dirname(SHARD_PATH), filename),
                  newline="", encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                revision = row["item_revision"]
                path = row["item_path"]
                if not revision.isdigit() or int(revision) <= 0:
                    continue
                if not path.startswith("/page/Item:"):
                    raise ValueError(f"{filename}: invalid item URL {path}")
                title = unquote(path[len("/page/Item:"):]).replace("_", " ")
                if title != row["catalog_name"]:
                    continue
                key = (title, int(row["ml"]), row["category"], row["slot"], int(revision))
                if paths.setdefault(key, path) != path:
                    raise ValueError(f"{key}: ambiguous revisioned item URL")
    return paths


def _socket_export_orders(directory):
    orders = {}
    with open(os.path.join(directory, "socket_export_order.csv"), newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream, strict=True)
        fields = ["item_path", "receipt_sha256", "positions"]
        if next(reader, None) != fields:
            raise ValueError("invalid socket export policy columns")
        for cells in reader:
            if len(cells) != len(fields) or not all(cell.strip() for cell in cells):
                raise ValueError(f"invalid socket export policy cells at line {reader.line_num}")
            row = dict(zip(fields, cells, strict=True))
            path = row["item_path"]
            if not re.fullmatch(r"[0-9a-f]{64}", row["receipt_sha256"]):
                raise ValueError(f"{path}: invalid socket export receipt digest")
            if path in orders:
                raise ValueError(f"{path}: duplicate socket export order")
            orders[path] = row
    return orders


def _socket_export_colors(row, colors, policy):
    """Apply published display positions to an exact, independently sourced receipt."""
    fields = ("item_path", "ml", "category", "slot", "ordered_colors", "source_kind", "revision", "status")
    receipt = json.dumps([row[field] for field in fields], separators=(",", ":")).encode()
    if policy is None or hashlib.sha256(receipt).hexdigest() != policy["receipt_sha256"]:
        raise ValueError(f"{row['item_path']}: missing or changed socket export receipt")
    positions = [int(p) for p in policy["positions"].split("|")]
    if (len(set(colors)) != len(colors)
            or sorted(positions) != list(range(1, len(colors) + 1))):
        raise ValueError(f"{row['item_path']}: invalid socket export permutation")
    return [colors[p - 1] for p in positions]


def fixed_host_sockets(status="owned"):
    """Only complete, checked lists may supply a host's ordered crafting markers."""
    from src.colors import CANONICAL
    socket_tail = " tail" if status == "owned socket tail" else ""
    first_colors = {f"owned {color.lower()}-first{socket_tail}": color
                    for color in ("Sun", "Moon")}
    sockets = {}
    directory = os.path.dirname(SHARD_PATH)
    orders = _socket_export_orders(directory)
    with open(os.path.join(directory, "fixed_host_sockets.csv"),
              newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            first_color = first_colors.get(row["status"])
            path = row["item_path"]
            colors = row["ordered_colors"].split("|")
            if row["status"] in ("owned export", "owned export tail"):
                colors = _socket_export_colors(row, colors, orders.pop(path, None))
            if row["status"] not in (status, f"owned export{socket_tail}") and first_color is None:
                continue
            if (not path.startswith("/page/Item:") or not set(colors) <= CANONICAL
                    or row["source_kind"] not in ("item", "category") or int(row["revision"]) <= 0):
                raise ValueError(f"{path}: invalid fixed socket receipt")
            if first_color:
                # The published catalog puts Sun or Moon first. Preserve the relative
                # order of the other sockets only on separately checked hosts.
                if colors[-1] != first_color or colors.count(first_color) != 1 or len(colors) < 2:
                    raise ValueError(f"{path}: invalid {first_color} ordering receipt")
                colors = colors[-1:] + colors[:-1]
            title = unquote(path[len("/page/Item:"):]).replace("_", " ")
            # The rendered item infobox spells no level requirement "None".
            # Like infobox zero in wiki_item_meta, this means usable at level 1.
            printed_ml = row["ml"]
            if printed_ml == "None" and row["source_kind"] == "item":
                ml = 1
            elif printed_ml and printed_ml.isascii() and printed_ml.isdecimal() and int(printed_ml) > 0:
                ml = int(printed_ml)
            else:
                raise ValueError(f"{path}: missing or unknown fixed socket minimum level")
            key = (path, title, ml, row["category"], row["slot"])
            if key in sockets:
                raise ValueError(f"{key}: duplicate fixed socket receipt")
            sockets[key] = [color + " Augment Slot" for color in colors]
    if orders:
        raise ValueError(f"{next(iter(orders))}: socket export policy has no matching receipt")
    return sockets


def owned_socket_item_paths():
    """Index literal links in independently owned, ordinary socket receipts."""
    paths = {}
    directory = os.path.dirname(SHARD_PATH)
    with open(os.path.join(directory, "fixed_host_sockets.csv"), newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["status"] != "owned":
                continue
            path, level = row["item_path"], row["ml"]
            if (not path.startswith("/page/Item:") or not path[len("/page/Item:"):]
                    or row["source_kind"] not in ("item", "category")
                    or not re.fullmatch(r"[1-9][0-9]*", row["revision"])):
                raise ValueError(f"{path}: invalid owned URL receipt")
            if level == "None" and row["source_kind"] == "item":
                ml = 1
            elif re.fullmatch(r"[1-9][0-9]*", level):
                ml = int(level)
            else:
                raise ValueError(f"{path}: unknown owned URL receipt level")
            title = unquote(path[len("/page/Item:"):]).replace("_", " ")
            key = (title, ml, row["category"], row["slot"])
            if key in paths:
                raise ValueError(f"{key}: ambiguous owned URL receipt")
            # Pin the literal link, printed identity and its provenance on this owner.
            fields = [path, level, row["category"], row["slot"], row["source_kind"], row["revision"]]
            signature = hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()
            paths[key] = (path, "wiki_socket_path:" + signature)
    return paths


def ordinary_bone_weapon_hosts():
    """Bind each reviewed blank to its original linked weapon-category row."""
    directory = os.path.dirname(SHARD_PATH)
    with open(os.path.join(directory, "ordinary_bone_weapon_hosts.csv"), encoding="utf-8") as stream:
        hosts = {}
        for row in csv.DictReader(stream):
            key = (row["item_path"], row["category"], row["category_revision"])
            if key in hosts:
                raise ValueError(f"{key}: duplicate bone weapon identity")
            hosts[key] = int(row["item_revision"])
    matched = {}
    with open(os.path.join(directory, "fixed_host_sockets.csv"), encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = row["item_path"], row["category"], row["revision"]
            if key not in hosts:
                continue
            if (key in matched or row["ml"] != "31" or row["slot"] != "Weapon"
                    or row["category"] == "Quarterstaffs" or row["source_kind"] != "category"
                    or row["status"] != "owned socket tail" or row["ordered_colors"] != "Orange|Purple"):
                raise ValueError(f"{key}: conflicting bone weapon category receipt")
            matched[key] = hosts[key]
    if matched != hosts:
        raise ValueError("missing bone weapon category receipt")
    by_identity = {(path, category): revision for (path, category, _), revision in matched.items()}
    if len(by_identity) != len(matched):
        raise ValueError("ambiguous ordinary bone weapon identity")
    return by_identity


# Exact exceptions from the two item infoboxes. The raw-roster export uses
# the page's equipment category, while apply() consumes the base armor type.
# Fields are item revision, level, base, proficiency, material, and category.
_MITHRAL_ITEM_STRUCTURE = {
    "Epic Cavalry Plate (legacy) (level 24)": (
        708443, 24, "Heavy armor", "Medium Armor Proficiency", "Mithral", "Medium armor"),
    "Restored Elfcraft Breastplate": (
        708256, 23, "Medium armor", "Light Armor Proficiency", "Mithral", "Light armor"),
}


def _exception_structure(name, owner, receipt, shard):
    if owner == "excluded_index_714483":
        if (name != "Leaves of the Forest" or receipt or name not in shard.get("excluded", {})
                or any(shard["records"].get(f"{name} (level {ml})", {}).get("ml") != ml
                       for ml in (15, 16, 17, 22, 23, 24))):
            raise ValueError(f"{name}: missing family-index exclusion or variant")
        # Historical index-row serialization only. The index has no item ML.
        return {"ml": 1, "slot": "Armor", "type": "Medium armor", "revid": 714483}
    facts = _MITHRAL_ITEM_STRUCTURE.get(name)
    if facts:
        rev, ml, base, proficiency, material, category = facts
        if (owner == f"wiki_equipment_category_{rev}" and material == "Mithral"
                and proficiency == category.title() + " Proficiency"
                and (receipt.get("revid"), receipt.get("ml"), receipt.get("slot"), receipt.get("type"))
                    == (rev, ml, "Armor", base)):
            return dict(receipt, type=category)
    raise ValueError(f"{name}: unsupported item equipment category")


def _reward_pack(item, record, receipts):
    """Resolve the historic single-pack field for two documented reward systems."""
    row = receipts.get(item["name"], {})
    digest = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()
    if (item["reward_pack_source"] != digest or "pack" in item or not row
            or item.get("url") != row["path"]
            or any(item.get(key) != row[key] for key in ("ml", "type", "slot"))
            or record.get("revid") != row["metadata_revision"]
            or record.get("quests") != [row["location"]]):
        raise ValueError(f"{item['name']}: invalid reward pack receipt")
    if row["group"] == "Sharn artifacts" and row["ml"] == 29 and item.get("quests") == ["Sharn quests"]:
        return "Masterminds of Sharn"
    if row["location"] == "Eveningstar" and row["ml"] == 20 and row.get("commendations") in (5, 10, 15):
        # One supported currency route, retained for single-field export compatibility.
        return "Menace of the Underdark"
    raise ValueError(f"{item['name']}: unsupported reward pack route")


def resolve_structure(items, shard=None, paths=None, artifact_roster=None, revision_paths=None, socket_lists=None):
    """Resolve only explicitly owned fields, preserving row order and duplicate hosts."""
    from src.wiki_affix_carriers import category_enhancement_hosts, ordered_numeric_hosts
    from src import wiki_armor_effects
    armor_hosts = wiki_armor_effects.armor_effect_hosts()
    numeric_hosts = ordered_numeric_hosts()
    first_enhancement_hosts = category_enhancement_hosts()
    rune_arm_hosts = None
    prefix_hosts = {}
    blank_hosts = None
    bone_hosts = None
    finish_menus = None
    fixed_raids = None
    upgrade_hosts = None
    ordered_hosts = {}
    ability_hosts = None
    random_memberships = None
    named_essence = None
    named_slavers = None
    reward_packs = None
    purpose_hosts = None
    lgs_blanks = None
    retained_paths = None
    socket_paths = None
    socket_tails = None
    for item in items:
        if "literal_wiki_source" in item:
            from src.wiki_literal_grants import resolve_raw
            if shard is None:
                shard = load()
            item = resolve_raw(item, shard["records"])
        structure_owner = item.get("structure_source")
        if "structure_source" in item and item["name"] in armor_hosts and "armor_effect_source" not in item:
            raise ValueError(f"{item['name']}: missing reviewed armor effect source")
        if "occurrence_source" in item and "affix_carrier_source" not in item:
            raise ValueError(f"{item['name']}: missing occurrence carrier")
        if not any(k in item for k in ("reward_pack_source", "structure_source", "affix_carrier_source", "spell_roll_source", "url_source", "artifact_source", "socket_source", "seal_source", "finish_source", "trinket_prefix_source", "finger_prefix_source", "back_prefix_source", "head_prefix_source", "neck_prefix_source", "wrist_prefix_source", "waist_prefix_source", "hand_prefix_source", "feet_prefix_source", "quarterstaff_prefix_source", "runearm_prefix_source", "club_prefix_source", "docent_prefix_source", "longbow_prefix_source", "shortsword_prefix_source", "scimitar_prefix_source", "eye_prefix_source", "cloth_prefix_source", "greataxe_prefix_source", "heavymace_prefix_source", "orb_prefix_source", "large_shield_prefix_source", "tower_shield_prefix_source", "buckler_prefix_source", "small_shield_prefix_source", "heavy_prefix_source", "medium_prefix_source", "light_prefix_source", "viktranium_weapon_prefix_source", "viktranium_shield_prefix_source", "unique_weapon_prefix_source", "ordered_roll_source", "staff_insert_source", "ability_roll_source", "random_membership_source", "named_essence_source", "slavers_set_source", "fixed_raid_source", "upgrade_host_source", "lost_purpose_source", "lgs_blank_source", "rune_arm_essence_source", "bone_blank_source", "named_scale_source", "bone_weapon_source", "slavers_blank_source")):
            yield item
            continue
        if "structure_source" in item:
            if item["name"] in numeric_hosts and not str(item.get("affix_carrier_source", "")).startswith(
                    ("partial:lines:", "partial:category:lines:")):
                raise ValueError(f"{item['name']}: missing ordered numeric ownership")
            if item["name"] in first_enhancement_hosts and "affix_carrier_source" not in item:
                raise ValueError(f"{item['name']}: missing category enhancement ownership")
            if shard is None:
                shard = load()
            receipt = shard["records"].get(item["name"], {})
            fields = ("ml", "slot", "type")
            owner = item["structure_source"]
            if owner == "wiki_slavers_alternate":
                from src.slavers import alternate_blank_structure
                if item.get("slavers_blank_source") != "wiki":
                    raise ValueError(f"{item['name']}: missing Slave Lords blank receipt")
                receipt = dict(receipt, **alternate_blank_structure(item["name"], receipt))
            elif owner != "wiki":
                receipt = _exception_structure(item["name"], owner, receipt, shard)
            if (any(k in item for k in fields)
                    or not receipt.get("revid") or type(receipt.get("ml")) is not int
                    or not all(isinstance(receipt.get(k), str) and receipt[k] for k in ("slot", "type"))):
                raise ValueError(f"{item['name']}: invalid or duplicate structural source")
            item = dict(item, **{k: receipt[k] for k in fields})
            del item["structure_source"]
        if item.get("url_source") == "wiki_item_revision":
            if shard is None:
                shard = load()
            metadata = shard["records"].get(item["name"], {})
            if revision_paths is None:
                revision_paths = revision_item_paths()
            key = (item["name"], item["ml"], item["type"], item["slot"], metadata.get("revid"))
            if ("url" in item or key not in revision_paths or
                    any(item[f] != metadata.get(f) for f in ("ml", "type", "slot"))):
                raise ValueError(f"{key}: missing or duplicate revisioned item URL")
            item = dict(item, url=revision_paths[key])
            del item["url_source"]
        elif str(item.get("url_source", "")).startswith("wiki_receipt_path:"):
            if retained_paths is None:
                from src.receipt_urls import receipt_paths
                if shard is None:
                    shard = load()
                retained_paths = receipt_paths(os.path.dirname(SHARD_PATH), shard["records"])
            key = (item["name"], item["ml"], item["type"], item["slot"])
            path = retained_paths.get(key, {}).get(item["url_source"])
            if "url" in item or path is None:
                raise ValueError(f"{key}: missing, changed or duplicate retained item URL")
            item = dict(item, url=path)
            del item["url_source"]
        elif str(item.get("url_source", "")).startswith("wiki_socket_path:"):
            if socket_paths is None:
                socket_paths = owned_socket_item_paths()
            key = (item["name"], item["ml"], item["type"], item["slot"])
            entry = socket_paths.get(key)
            if "url" in item or entry is None or entry[1] != item["url_source"]:
                raise ValueError(f"{key}: missing, changed or duplicate owned URL receipt")
            item = dict(item, url=entry[0])
            del item["url_source"]
        elif "url_source" in item:
            if paths is None:
                paths = category_item_paths()
            key = (item["name"], item["ml"], item["type"], item["slot"])
            if item["url_source"] != "wiki" or "url" in item or key not in paths:
                raise ValueError(f"{key}: missing or duplicate category URL source")
            item = dict(item, url=paths[key])
            del item["url_source"]
        if "spell_roll_source" in item:
            from src.spell_rolls import host_label
            if shard is None:
                shard = load()
            label = host_label(item, shard["records"].get(item["name"], {}))
            item = dict(item, crafting=[label])
            del item["spell_roll_source"]
        if "unique_weapon_prefix_source" in item:
            from src.wiki_affix_carriers import PARTIAL_WEAPON_HOSTS
            if item["name"] in PARTIAL_WEAPON_HOSTS and "affix_carrier_source" not in item:
                raise ValueError(f"{item['name']}: missing partial weapon enhancement receipt")
        if "affix_carrier_source" in item:
            from src.wiki_affix_carriers import carrier_affixes
            if shard is None:
                shard = load()
            meta = shard["records"].get(item["name"], {})
            revision, affixes = carrier_affixes(item)
            path = item.get("url", "")
            if (meta.get("revid") != revision or not path.startswith("/page/Item:")
                    or unquote(path[11:]).replace("_", " ") != item["name"]
                    or any(meta.get(k) != item.get(k) for k in ("ml", "slot", "type"))):
                raise ValueError(f"{item['name']}: incorrect affix carrier identity")
            item = dict(item, affixes=affixes)
            del item["affix_carrier_source"]
            item.pop("occurrence_source", None)
            item.pop("armor_effect_source", None)
        elif "armor_effect_source" in item:
            # Standalone reviewed prefixes pin a null carrier in their signature.
            metadata = (shard or load())["records"].get(item["name"], {})
            row = armor_hosts.get(item["name"])
            # Mithral structure receipts validate the exported equipment category.
            # The affix receipt identifies the printed base armor type.
            effect_item = item
            if item["name"] in _MITHRAL_ITEM_STRUCTURE and structure_owner == f"wiki_equipment_category_{metadata['revid']}":
                effect_item = dict(item, type=metadata["type"])
            item = dict(item, affixes=wiki_armor_effects.restore(effect_item, row, metadata))
            del item["armor_effect_source"]
        if item["name"] == "Hyrsam's Fiddle":
            from src.fiddle_artifact import validate_artifact, load_evidence
            meta = (shard or load())["records"].get(item["name"], {})
            validate_artifact(item, meta, load_evidence(), item.get("artifact", True))
            item = dict(item, artifact=True)
        if "artifact_source" in item:
            if artifact_roster is None:
                from src.harvest_affixes import _artifact_capacities
                artifact_roster = _artifact_capacities()
            identity = (item["url"], item["ml"])
            if item["artifact_source"] != "wiki" or "artifact" in item or identity not in artifact_roster:
                raise ValueError(f"{identity}: missing or duplicate Minor Artifact listing")
            item = dict(item, artifact=True)
            del item["artifact_source"]
        for source in ("ordered_roll_source", "staff_insert_source"):
            if source in item:
                from src import ordered_roll_hosts
                if source not in ordered_hosts:
                    ordered_hosts[source] = (ordered_roll_hosts.host_receipts() if source == "ordered_roll_source"
                                             else ordered_roll_hosts.staff_receipts())
                if shard is None:
                    shard = load()
                markers = ordered_roll_hosts.restore(item, ordered_hosts[source], shard["records"].get(item["name"], {}), source)
                item = dict(item, crafting=markers)
                del item[source]
        if "ability_roll_source" in item:
            from src.ability_roll_hosts import host_receipts, restore_marker
            if ability_hosts is None:
                ability_hosts = host_receipts()
            if shard is None:
                shard = load()
            item = dict(item, crafting=restore_marker(item, ability_hosts, shard["records"].get(item["name"], {})))
            del item["ability_roll_source"]
        if "random_membership_source" in item:
            from src.random_membership_hosts import host_receipts, restore_markers
            if random_memberships is None:
                random_memberships = host_receipts()
            if shard is None:
                shard = load()
            item = dict(item, crafting=restore_markers(item, random_memberships, shard["records"].get(item["name"], {})))
            del item["random_membership_source"]
        if "named_essence_source" in item:
            from src.named_essence_hosts import host_receipts, restore_menus
            if named_essence is None:
                named_essence = host_receipts()
            if shard is None:
                shard = load()
            menus = restore_menus(item, named_essence, shard["records"].get(item["name"], {}))
            item = dict(item, crafting=menus)
            del item["named_essence_source"]
        if "slavers_set_source" in item:
            from src.slavers_set_hosts import host_receipts, restore_set_marker
            if named_slavers is None:
                named_slavers = host_receipts(os.path.dirname(SHARD_PATH))
            if shard is None:
                shard = load()
            item = dict(item, crafting=restore_set_marker(item, named_slavers, shard["records"].get(item["name"], {})))
            del item["slavers_set_source"]
        if "fixed_raid_source" in item:
            from src.upgraded_items import host_receipts, restore_marker
            if fixed_raids is None:
                fixed_raids = host_receipts(os.path.dirname(SHARD_PATH))
            if shard is None:
                shard = load()
            item = dict(item, crafting=restore_marker(item, fixed_raids, shard["records"].get(item["name"], {})))
            del item["fixed_raid_source"]
        if "upgrade_host_source" in item:
            from src.upgrade_hosts import receipts, restore
            if upgrade_hosts is None:
                upgrade_hosts = receipts(os.path.dirname(SHARD_PATH))
            if shard is None:
                shard = load()
            menus = restore(item, upgrade_hosts, shard["records"].get(item["name"], {}))
            item = dict(item, crafting=list(menus), augmentUpgrades=menus)
            del item["upgrade_host_source"]
        if "lost_purpose_source" in item:
            from src.lost_purpose_hosts import host_receipts, restore_host
            if purpose_hosts is None:
                purpose_hosts = host_receipts(os.path.dirname(SHARD_PATH))
            item = dict(item, crafting=restore_host(item, purpose_hosts))
            del item["lost_purpose_source"]
        if "lgs_blank_source" in item:
            from src.lgs_blank_hosts import load_hosts
            if lgs_blanks is None:
                lgs_blanks = load_hosts(os.path.dirname(SHARD_PATH))
            key = tuple(item.get(k) for k in ("url", "name", "ml", "type", "slot"))
            entry = lgs_blanks.get(key)
            if not entry or entry[0] != item["lgs_blank_source"] or "crafting" in item:
                raise ValueError(f"{key}: missing, changed or duplicate Legendary Green Steel blank receipt")
            item = dict(item, crafting=list(entry[1]))
            del item["lgs_blank_source"]
        if "rune_arm_essence_source" in item:
            from src.rune_arm_craftability import host_receipts, restore_menus
            if rune_arm_hosts is None:
                rune_arm_hosts = host_receipts(os.path.dirname(SHARD_PATH))
            item = dict(item, crafting=restore_menus(item, rune_arm_hosts))
            del item["rune_arm_essence_source"]
        for table in ("trinket", "finger", "back", "head", "neck", "wrist", "waist", "hand", "feet", "quarterstaff", "runearm", "club", "docent", "longbow", "shortsword", "scimitar", "eye", "cloth", "heavymace", "greataxe", "orb", "large_shield", "tower_shield", "buckler", "small_shield", "heavy", "medium", "light", "viktranium_weapon", "viktranium_shield", "unique_weapon"):
            source = table + "_prefix_source"
            if source not in item:
                continue
            from src.trinket_crafting import host_prefixes
            if table not in prefix_hosts:
                if table == "unique_weapon":
                    from src.viktranium_weapon_hosts import unique_weapon_receipts
                    if shard is None:
                        shard = load()
                    prefix_hosts[table] = unique_weapon_receipts(shard["records"])
                elif table == "viktranium_shield":
                    from src.viktranium_weapon_hosts import shield_prefixes
                    if shard is None:
                        shard = load()
                    prefix_hosts[table] = shield_prefixes(os.path.dirname(SHARD_PATH), shard["records"])
                else:
                    prefix_hosts[table] = host_prefixes(os.path.dirname(SHARD_PATH), table)
            key = (item.get("url"), item["name"], item.get("ml"), item.get("type"), item.get("slot"))
            entry = prefix_hosts[table].get(key)
            if (entry is None or entry[0] != item[source]
                    or item.get("socket_source") != "wiki_tail"
                    or "crafting" in item or "augmentUpgrades" in item):
                domain = {"quarterstaff": "weapon", "runearm": "rune arm", "club": "weapon", "viktranium_weapon": "weapon", "docent": "docent", "cloth": "cloth armor", "heavymace": "weapon", "greataxe": "weapon", "orb": "orb", "heavy": "heavy armor", "medium": "medium armor", "light": "light armor", "longbow": "weapon", "shortsword": "weapon", "scimitar": "weapon"}.get(table, "accessory")
                raise ValueError(f"{key}: invalid or duplicate {domain} crafting prefix")
            if any("(artifact)" in label for label in entry[1]):
                if item.get("artifact") is not True or artifact_roster is None or (key[0], key[2]) not in artifact_roster:
                    raise ValueError(f"{key}: missing independent artifact membership")
            item = dict(item, crafting=list(entry[1]))
            del item[source]
        if "bone_blank_source" in item:
            from src.bone_blank_prefixes import blank_prefixes
            if shard is None:
                shard = load()
            if blank_hosts is None:
                blank_hosts = blank_prefixes(os.path.dirname(SHARD_PATH), shard["records"])
            key = tuple(item.get(k) for k in ("url", "name", "ml", "type", "slot"))
            entry = blank_hosts.get(key)
            if (entry is None or item["bone_blank_source"] != entry[0]
                    or bool(item.get("artifact")) != entry[2]
                    or (entry[2] and (artifact_roster is None or (key[0], key[2]) not in artifact_roster))
                    or item.get("socket_source") != "wiki_tail" or "crafting" in item or "augmentUpgrades" in item):
                raise ValueError(f"{key}: invalid nonweapon bone blank prefix")
            item = dict(item, crafting=list(entry[1]))
            del item["bone_blank_source"]
        if "named_scale_source" in item:
            from src.named_dino_scales import restore_scale
            if shard is None:
                shard = load()
            item = dict(item, crafting=restore_scale(item, shard["records"].get(item["name"], {})))
            del item["named_scale_source"]
        if "bone_weapon_source" in item:
            from src.dino_native import ordinary_weapon_prefix
            if bone_hosts is None:
                bone_hosts = ordinary_bone_weapon_hosts()
            if shard is None:
                shard = load()
            meta = shard["records"].get(item["name"], {})
            path = item.get("url", "")
            revision = bone_hosts.get((path, item.get("type")))
            if (not revision or item["bone_weapon_source"] != revision or meta.get("revid") != revision
                    or unquote(path[11:]).replace("_", " ") != item["name"]
                    or (item["ml"], item["slot"]) != (31, "Weapon")
                    or any(item[k] != meta.get(k) for k in ("ml", "type", "slot"))
                    or item.get("socket_source") != "wiki_tail" or "crafting" in item
                    or "augmentUpgrades" in item):
                raise ValueError(f"{item['name']}: invalid ordinary bone weapon ownership")
            item = dict(item, crafting=ordinary_weapon_prefix())
            del item["bone_weapon_source"]
        if "finish_source" in item:
            from src.nearly_finished import host_menus
            if finish_menus is None:
                finish_menus = host_menus()
            if shard is None:
                shard = load()
            meta = shard["records"].get(item["name"], {})
            revision = meta.get("revid")
            options = finish_menus.get(item["name"], [])
            pools = {option["pool"] for option in options}
            dual_menu = item["name"] in ("Collective Sight", "Legendary Collective Sight")
            expected_pools = {"Almost There", "Nearly Finished"} if dual_menu else {"Nearly Finished"}
            if ("crafting" in item or item.get("socket_source") != "wiki_tail"
                    or any(item[k] != meta.get(k) for k in ("ml", "type", "slot"))
                    or not revision or item["finish_source"] != revision
                    or pools != expected_pools
                    or any(option["wiki_url"] != f"https://ddowiki.com/index.php?oldid={revision}"
                           for option in options)):
                raise ValueError(f"{item['name']}: invalid host-specific finishing receipt")
            # Existing export puts Almost There before Nearly Finished on the two dual-menu hosts.
            item = dict(item, crafting=sorted(pools))
            del item["finish_source"]
        if "seal_source" in item:
            from src.seal import owned_host_label
            # The exact path, title, level, category and slot are also checked
            # against the independent socket-tail receipt immediately below.
            if item.get("socket_source") != "wiki_tail" or "crafting" in item:
                raise ValueError(f"{item['name']}: missing socket tail or duplicate Seal prefix")
            item = dict(item, crafting=[owned_host_label(item["name"], item["seal_source"])])
            del item["seal_source"]
        if "socket_source" in item:
            key = (item["url"], item["name"], item["ml"], item["type"], item["slot"])
            if item["socket_source"] in ("wiki_mythic", "wiki_origin_union"):
                from src.acquisition_origins import serialized_socket_labels
                if shard is None:
                    shard = load()
                labels = serialized_socket_labels(item, shard["records"].get(item["name"], {}))
                item = dict(item, crafting=labels)
            elif item["socket_source"] == "wiki_tail":
                if socket_tails is None:
                    socket_tails = fixed_host_sockets("owned socket tail")
                prefix = item.get("crafting")
                if (key not in socket_tails or "augmentUpgrades" in item or
                        not isinstance(prefix, list) or not prefix or
                        any(not isinstance(v, str) or v.endswith(" Augment Slot") for v in prefix)):
                    raise ValueError(f"{key}: invalid fixed socket tail ownership")
                item = dict(item, crafting=prefix + socket_tails[key])
            else:
                if socket_lists is None:
                    socket_lists = fixed_host_sockets()
                if (item["socket_source"] != "wiki" or key not in socket_lists or
                        "crafting" in item or "augmentUpgrades" in item):
                    raise ValueError(f"{key}: missing or duplicate fixed socket ownership")
                item = dict(item, crafting=list(socket_lists[key]))
            del item["socket_source"]
        if "slavers_blank_source" in item:
            from src.slavers import blank_crafting_labels
            if item["slavers_blank_source"] != "wiki":
                raise ValueError(f"{item['name']}: invalid Slave Lords blank source")
            if shard is None:
                shard = load()
            item = dict(item, crafting=blank_crafting_labels(item, shard["records"].get(item["name"], {})))
            del item["slavers_blank_source"]
        if "reward_pack_source" in item:
            if shard is None:
                shard = load()
            if reward_packs is None:
                path = os.path.join(os.path.dirname(SHARD_PATH), "reward_pack_hosts.json")
                with open(path, encoding="utf-8") as stream:
                    reward_packs = json.load(stream)
            pack = _reward_pack(item, shard["records"].get(item["name"], {}), reward_packs)
            item = dict(item, pack=pack)
            del item["reward_pack_source"]
        yield dict(sorted(item.items()))


def load_structural_roster(path, shard=None):
    with open(path, encoding="utf-8") as stream:
        raw = json.load(stream)
    items = raw["items"] if isinstance(raw, dict) else raw
    return list(resolve_structure(items, shard))


# Exact historical export spellings for quest-owned pack identities.
_PACK_EXPORT_NAMES = {
    "Ruins of Threnal": "The Ruins of Threnal",
    "The Reaver's Reach": "Reaver's Reach",
    "Vault of Night": "The Vault of Night",
    "The Necropolis, Part 1": "The Necropolis Part 1",
    "The Necropolis, Part 2": "The Necropolis Part 2",
    "The Necropolis, Part 3": "The Necropolis Part 3",
    "The Necropolis, Part 4": "The Necropolis Part 4",
}


_PACK_ACCESS_REVISIONS = {
    "Ruins of Threnal": {"Hold for Reinforcements": 718179, "The Gate Chamber": 715820,
                         "The Threnal Arena": 715847},
    "The Reaver's Reach": {"Prey on the Hunter": 715957},
}


_REVIEWED_PACK_ACCESS = {
    "Legendary Hound of Xoriat": (715935, "Free to Play"),
    "Escape Plan": (715572, "Free to Play"),
    "Disciples of Shar": (715570, "Free to Play"),
    "Viktranium Experiment crafting": (720728, "The Chill of Ravenloft"),
}


def reviewed_pack_owner(name, receipt, quests, entries):
    if len(quests) != 1 or quests[0] not in _REVIEWED_PACK_ACCESS or len(entries) != 1:
        raise ValueError(f"{name}: missing reviewed access source")
    quest = quests[0]
    revision, pack = _REVIEWED_PACK_ACCESS[quest]
    entry = entries[0]
    if (entry.get("revision") != revision or entry.get("kind") != "pack-quest"
            or entry.get("pack") != pack):
        raise ValueError(f"{name}: changed reviewed access source")
    fields = [name, receipt["revid"], quest, revision, pack]
    digest = hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()
    return "wiki_access:" + digest


# The accessory blanks belong to the Isle of Dread crafting system (station
# revision 704041). Their exact item pages independently identify the location.
_DREAD_ACCESSORY_RECEIPTS = {
    "Dinosaur Bone Belt": (636042, "Waist items", "Belt"),
    "Dinosaur Bone Boots": (636044, "Feet items", "Boots"),
    "Dinosaur Bone Bracers": (636045, "Wrist items", "Bracers"),
    "Dinosaur Bone Gloves": (636046, "Hand items", "Gloves"),
    "Dinosaur Bone Necklace": (636047, "Neck items", "Necklace"),
    "Dinosaur Bone Ring": (636048, "Finger items", "Ring"),
}


def resolve_quest_sources(items, shard=None, rulings=None, pack_mapping=None):
    """Materialize explicitly Wiki-owned acquisition lists for catalog readers."""
    records = None if shard is None else shard["records"]
    for item in items:
        if "pack_source" in item and (item.get("quest_source") != "wiki" or
                                      "pack" in item):
            raise ValueError(f"{item['name']}: missing or duplicate Wiki pack owner")
        if "quest_source" not in item:
            yield item
            continue
        if records is None:
            records = load()["records"]
        receipt = records.get(item["name"], {})
        quests = receipt.get("quests")
        if (item["quest_source"] != "wiki" or "quests" in item or not receipt.get("revid")
                or (rulings or {}).get((item["name"], "quests")) == "gp"
                or not isinstance(quests, list) or not quests
                or not all(isinstance(q, str) and q.strip() for q in quests)):
            raise ValueError(f"{item['name']}: invalid or duplicate Wiki quest source")
        resolved = dict(item, quests=list(quests))
        if "pack_source" in resolved:
            if resolved["pack_source"] == "wiki_dread_accessory:704041":
                identity = (receipt["revid"], receipt.get("type"), receipt.get("slot"))
                if (_DREAD_ACCESSORY_RECEIPTS.get(item["name"]) != identity
                        or receipt.get("ml") != 31 or quests != ["The Isle of Dread"]):
                    raise ValueError(f"{item['name']}: invalid Dinosaur Bone accessory receipt")
                resolved["pack"] = quests[0]
                del resolved["quest_source"], resolved["pack_source"]
                yield dict(sorted(resolved.items()))
                continue
            if pack_mapping is None:
                from src import adventure_packs
                pack_mapping = adventure_packs.load()
            entries = [pack_mapping.get(quest, {}) for quest in quests]
            packs = {entry.get("pack") for entry in entries}
            if len(packs) != 1 or not all(entry.get("via") and entry.get("pack") for entry in entries):
                raise ValueError(f"{item['name']}: incomplete or conflicting quest-to-pack evidence")
            pack = packs.pop()
            owner = resolved.pop("pack_source")
            if isinstance(owner, str) and owner.startswith("wiki_access:"):
                if owner != reviewed_pack_owner(item["name"], receipt, quests, entries):
                    raise ValueError(f"{item['name']}: changed host access receipt")
                resolved["pack"] = pack
            elif owner == "wiki_quests":
                resolved["pack"] = pack
            elif (pack in _PACK_EXPORT_NAMES and owner == "wiki_quests_export:" + pack
                  and all(entry.get("kind") == "pack-quest" for entry in entries)):
                if pack in _PACK_ACCESS_REVISIONS:
                    revisions = _PACK_ACCESS_REVISIONS[pack]
                    if any(q not in revisions or entry.get("revision") != revisions[q]
                           for q, entry in zip(quests, entries)):
                        raise ValueError(f"{item['name']}: missing exact pack access revision")
                resolved["pack"] = _PACK_EXPORT_NAMES[pack]
            else:
                raise ValueError(f"{item['name']}: invalid pack export owner for {pack}")
        del resolved["quest_source"]
        yield dict(sorted(resolved.items()))


def apply(raw_items, shard: dict, rulings: dict | None = None):
    """Return `(records, stats)`: copies of `raw_items` with harvested metadata laid
    over them, and per-field counts. `stats["problems"]` non-empty means the shard
    no longer describes the vendored dump and nothing may ship."""
    rulings = rulings or {}
    recs = shard.get("records") or {}
    excluded = shard.get("excluded") or {}
    stats = {"records": 0, "problems": []}
    for f in FIELDS:
        stats[f] = {"wiki": 0, "changed": 0, "fallback": 0, "ruled_gp": 0}
    memberships = category_memberships()
    out, uncovered = [], []
    for it in resolve_quest_sources(resolve_structure(raw_items, shard), shard, rulings):
        name = it.get("name")
        if name in excluded:
            out.append(it)
            continue
        h = recs.get(name)
        if h is None:
            uncovered.append(name)
            out.append(it)
            continue
        stats["records"] += 1
        if h.get("quests") == [] and it.get("quests"):
            # The old generic crafting label is superseded by the exact III → IV link.
            if name != "Sir Squilliam IV, Esq." or it["quests"] != ["Epic Crafting"]:
                stats["problems"].append(f"{name}: upstream now records a quest; review the empty direct quest")
        fixed = dict(apply_category_membership(it, memberships))
        if name in _MARSHWALKER_MEMBERS:
            revision, set_name = _MARSHWALKER_MEMBERS[name]
            if h.get("revid") != revision or it.get("sets"):
                stats["problems"].append(f"{name}: recheck fixed membership and item revision")
            fixed["sets"] = [set_name]
        if name in _PAIRED_SET_MEMBERS:
            revision, pair, handiwork = _PAIRED_SET_MEMBERS[name]
            if h.get("revid") != revision or it.get("sets"):
                stats["problems"].append(f"{name}: recheck paired membership and item revision")
            fixed["sets"] = [pair, handiwork]
        if name in _ROSTER_MEMBERS:
            ml, membership = _ROSTER_MEMBERS[name]
            if h.get("ml") != ml or membership in fixed.get("sets", []):
                stats["problems"].append(f"{name}: recheck Wiki roster identity and membership")
            fixed["sets"] = [*fixed.get("sets", []), membership]
        for f in FIELDS:
            if rulings.get((name, f)) == "gp":
                stats[f]["ruled_gp"] += 1
            elif f in h:
                stats[f]["wiki"] += 1
                if h[f] != it.get(f) and not (f == "quests" and h[f] == [] and not it.get(f)):
                    stats[f]["changed"] += 1
                fixed[f] = list(h[f]) if isinstance(h[f], list) else h[f]
            else:
                stats[f]["fallback"] += 1
        out.append(fixed)
    for n in uncovered[:10]:
        stats["problems"].append(f"{n!r} is vendored but the metadata harvest never saw it — re-harvest "
                                 "(scripts/browser/harvest_items.js) and regenerate wiki_item_meta.json")
    if len(uncovered) > 10:
        stats["problems"].append(f"... and {len(uncovered) - 10} more uncovered record(s)")
    present_names = {it.get("name") for it in raw_items}
    stale = sorted(set(recs) - present_names)
    for n in stale[:10]:
        stats["problems"].append(f"{n!r} is in wiki_item_meta.json but no longer vendored — regenerate the shard")
    return out, stats
