"""Slave Lords four-slot crafting pools and host labels.

Wiki station revision 715666 supplies Prefix options. The six verified blanks
supply their own Prefix identity. Other slots combine verified station recipes
with residual catalog options and retain their existing host markers. Membership is handled separately in src/membership.py.
Each option stays atomic, keyed by tier and slot. The build expands umbrella
affixes within the option, preserving its exclusion key and displayed name.
"""
from __future__ import annotations

import re

from src import crafting_catalog
from src.spell_focus import ALL_SKILLS

SLOTS = ("Prefix", "Suffix", "Extra", "Bonus")
TIERS = ("heroic", "legendary")
# The data's own vocabulary. The wiki's page title for this system was not
# readable from the build container and is deliberately not asserted here
# (plan 2026-09-14-007); relabelling is a one-line change once it is read.
STATION = "Slaver's crafting"

LABEL_RE = re.compile(r"^(Legendary )?Slaver's (Prefix|Suffix|Extra|Bonus) Slot$")
SET_BONUS_RE = re.compile(r"^(Legendary )?Slaver's Set Bonus$")


def pool_key(slot: str, tier: str) -> str:
    """The catalog menu key AND the host `crafting[]` label — they are the same
    string, which is what lets the coverage gate key the served labels off the
    records themselves rather than off this module's name."""
    return f"{'Legendary ' if tier == 'legendary' else ''}Slaver's {slot} Slot"


POOL_KEYS = {(slot, tier): pool_key(slot, tier) for tier in TIERS for slot in SLOTS}
SET_BONUS_KEYS = {"heroic": "Slaver's Set Bonus", "legendary": "Legendary Slaver's Set Bonus"}


# Slave Lords Crafting (715666). The stable picker order predates Wiki ownership.
PREFIX_VALUES = {
    "Charisma": (5, 13), "Constitution": (5, 13), "Dexterity": (5, 13),
    "False Life": (18, 50), "Fortification": (70, 142), "Intelligence": (5, 13),
    "Sheltering": (12, 33), "Strength": (5, 13), "Wisdom": (5, 13),
    "Wizardry": (96, 269),
}
PREFIX_HOSTS = {prefix + name: tier for prefix, tier in (("", "heroic"), ("Legendary ", "legendary"))
                for name in ("Chains", "Five Rings", "Shackles")}


# The six item receipts identify both wearable slots for each station blank.
BLANK_REVISIONS = {
    "Chains": 628933, "Legendary Chains": 631926,
    "Five Rings": 630873, "Legendary Five Rings": 632250,
    "Shackles": 634571, "Legendary Shackles": 632838,
}


BLANK_CATEGORIES = {
    "Necklace": "Neck items", "Belt": "Waist items", "Ring": "Finger items",
    "Trinket": "Trinket items", "Bracers": "Wrist items", "Boots": "Feet items",
}


# Slave Lords Crafting revision 715666, Augment Slot addition table.
STATION_SOCKET_CHOICES = ("Colorless", "Blue", "Yellow", "Green")
# Existing optimizer exports represent the finished Green configuration.
EXPORTED_SOCKET_CHOICE = "Green"


def alternate_blank_structure(name, metadata):
    """Second wearable position printed by the six revisioned Slave Lords blank pages."""
    tier = PREFIX_HOSTS.get(name)
    positions = {
        "Chains": ["Necklace", "Belt"], "Five Rings": ["Ring", "Trinket"],
        "Shackles": ["Bracers", "Boots"],
    }.get(name.removeprefix("Legendary "))
    if (not positions or not tier or metadata.get("revid") != BLANK_REVISIONS[name]
            or metadata.get("worn_slots") != positions or metadata.get("slot") != positions[0]
            or metadata.get("type") != BLANK_CATEGORIES[positions[0]]
            or metadata.get("ml") != (8 if tier == "heroic" else 28)):
        raise ValueError(f"{name}: missing exact alternate wearable position")
    return {"ml": metadata["ml"], "slot": positions[1], "type": BLANK_CATEGORIES[positions[1]]}


def blank_crafting_labels(item, metadata):
    name = item["name"]
    tier = PREFIX_HOSTS.get(name)
    if (tier is None or metadata.get("revid") != BLANK_REVISIONS[name]
            or item.get("url") != "/page/Item:" + name.replace(" ", "_")
            or item.get("slot") not in metadata.get("worn_slots", ())
            or item.get("type") != BLANK_CATEGORIES.get(item["slot"])
            or item.get("ml") != metadata.get("ml")
            or item["ml"] != (8 if tier == "heroic" else 28)):
        raise ValueError(f"{name}: missing Slave Lords blank identity")
    if "crafting" in item or "augmentUpgrades" in item:
        raise ValueError(f"{name}: duplicate Slave Lords crafting source")
    if EXPORTED_SOCKET_CHOICE not in STATION_SOCKET_CHOICES:
        raise ValueError(f"{name}: exported socket choice missing from station menu")
    # The picker historically displays these five labels alphabetically before sockets.
    labels = [pool_key(slot, tier) for slot in SLOTS] + [SET_BONUS_KEYS[tier]]
    return sorted(labels) + [f"{EXPORTED_SOCKET_CHOICE} Augment Slot"]


def prefix_options(tier):
    index = TIERS.index(tier)
    return [{"affixes": [{"name": stat, "type": "Enhancement", "value": values[index]}]}
            for stat, values in PREFIX_VALUES.items()]


# Wiki station 715666. Positions preserve the existing picker order, including
# interleaved options still supplied by the planner. Names below are canonical.
# (position, stat, bonus type, heroic value, legendary value)
OWNED = {
    "Bonus": [
        (2, "Charisma", "Quality", 1, 3), (4, "Constitution", "Quality", 1, 3),
        (5, "Dexterity", "Quality", 1, 3), (8, "False Life", "Quality", 4, 12),
        (9, "Fortification", "Quality", 17, 35), (13, "Intelligence", "Quality", 1, 3),
        (17, "Magical Sheltering", "Quality", 2, 8), (21, "Physical Sheltering", "Quality", 2, 8),
        (26, "Strength", "Quality", 1, 3), (29, "Wisdom", "Quality", 1, 3),
    ],
    "Extra": [(16, "Shatter", "Enhancement", 6, 15), (17, "Spell Focus Mastery", "Equipment", 2, 6),
              (18, "Spell Penetration", "Equipment", 3, 8), (26, "Vertigo", "Enhancement", 6, 15)],
    "Suffix": [
        (0, "Accuracy", "Competence", 8, 20), (21, "Resistance", "Resistance", 4, 10),
        (22, "Seeker", "Enhancement", 5, 13),
        *((pos, stat, "Equipment", 10, 21) for pos, stat in (
            (1, "Acid Lore"), (4, "Ice Lore"), (9, "Fire Lore"), (12, "Healing Lore"),
            (13, "Lightning Lore"), (14, "Void Lore"), (18, "Radiance Lore"),
            (20, "Repair Lore"), (23, "Sonic Lore"))),
        *((pos, stat, "Equipment", 70, 142) for pos, stat in (
            (2, "Corrosion"), (5, "Glaciation"), (8, "Magnetism"), (10, "Combustion"),
            (11, "Impulse"), (15, "Nullification"), (16, "Devotion"), (17, "Radiance"),
            (19, "Reconstruction"), (24, "Resonance"))),
    ],
}


def slot_options(slot, tier, catalog):
    if slot == "Prefix":
        return prefix_options(tier)
    if slot == "Bonus":
        # Station 715666 grants Quality skills. Preserve the established twenty
        # non-UMD choices and their picker order; UMD Bonus is unverified.
        value = 2 if tier == "heroic" else 5
        options = [{"affixes": [{"name": skill, "type": "Quality", "value": value}]}
                   for skill in ALL_SKILLS if skill != "Use Magic Device"]
    else:
        options = list(crafting_catalog.menu_options(pool_key(slot, tier), catalog))
    rows = list(OWNED[slot])
    if slot == "Suffix" and tier == "heroic":
        rows.append((6, "Deadly", "Competence", 4, None))
    for pos, name, bonus, heroic, legendary in sorted(rows):
        value = heroic if tier == "heroic" else legendary
        options.insert(pos, {"affixes": [{"name": name, "type": bonus, "value": value}]})
    return options


def crafting_labels(item):
    """Resolve Wiki-owned markers before vocabulary validation and host extraction."""
    from src.seal import crafting_labels as seal_labels
    labels = [label for label in seal_labels(item)
              if label not in (POOL_KEYS["Prefix", "heroic"], POOL_KEYS["Prefix", "legendary"])]
    tier = PREFIX_HOSTS.get(item.get("name"))
    if tier:
        # Keep the established display order, immediately before the set choice.
        anchor = SET_BONUS_KEYS[tier]
        index = labels.index(anchor) if anchor in labels else len(labels)
        labels.insert(index, POOL_KEYS["Prefix", tier])
    return labels


def parse_label(label) -> tuple | None:
    """`"Legendary Slaver's Prefix Slot"` -> ("Prefix", "legendary"); None if not a
    Slaver's typed-slot label. Exact match, no name inference."""
    m = LABEL_RE.match(str(label or ""))
    if not m:
        return None
    return m.group(2), ("legendary" if m.group(1) else "heroic")


def parse_set_bonus_label(label) -> str | None:
    """`"Slaver's Set Bonus"` -> "heroic", `"Legendary Slaver's Set Bonus"` ->
    "legendary"; None otherwise."""
    m = SET_BONUS_RE.match(str(label or ""))
    if not m:
        return None
    return "legendary" if m.group(1) else "heroic"


def set_names_for_tier(tier: str) -> list:
    """Station choices (Wiki 715666), using the named-set identities (730838)."""
    prefix = {"heroic": "", "legendary": "Legendary "}[tier]
    return [prefix + name for name in ("Slave Lord's Might", "Slave Lord's Sorcery", "Slave's Endurance")]


def _option_name(affixes: list) -> str:
    """The catalog's Slaver's options carry no `name`, so the option IS its affix
    — named the way the wizard's picker already renders a nameless row
    (`craftOptionName`): `Charisma +5 (Enhancement)`. Unique within a pool,
    because two options differing only in bonus type differ here too."""
    a = affixes[0]
    stat, ty, val = a.get("stat"), a.get("bonus_type"), a.get("value")
    if ty == "Bool":
        return str(stat)
    return f"{stat} +{val} ({ty})"


def build_slavers(catalog: dict = None) -> dict:
    """Combine Wiki Prefix options and the remaining native catalog menus.

    Returns `{records, quarantined, coverage, source_options}`. `coverage` carries
    the source/eligible counts per pool and per tier so the registry gate can
    judge option -> record cardinality, and the build fills in the host counts.
    """
    catalog = crafting_catalog.load_catalog() if catalog is None else catalog
    records, by_pool, by_tier = [], {}, {}
    for tier in TIERS:
        by_tier[tier] = {"source_options": 0, "options_eligible": 0}
        for slot in SLOTS:
            key = POOL_KEYS[(slot, tier)]
            opts = slot_options(slot, tier, catalog)
            eligible = 0
            names = set()
            for opt in opts:
                affixes = [crafting_catalog.legacy_affix(aff)
                           for aff in crafting_catalog.iter_affixes(opt)]
                if not affixes:
                    continue   # an option may be DROPPED (nothing to craft), never split
                name = opt.get("name") or _option_name(affixes)
                if name in names:
                    raise crafting_catalog.CraftingCatalogError(f"Duplicate recipe {name} in {key}")
                names.add(name)
                affix = affixes[0]
                stat = affix["stat"]
                if stat == "Fortification" or (slot == "Suffix" and stat.endswith(" Lore")):
                    affix["unit"] = "pct"
                elif slot == "Extra" and stat == "Tendon Slice":
                    # This recipe grants proc probability. Worn Tendon Slice can
                    # instead rank duration in seconds. Keep the old option key.
                    affix.update(stat="Tendon Slice Proc Chance", unit="pct")
                records.append({
                    "name": name,
                    "slot": slot,
                    "tier": tier,
                    "pool_key": key,
                    "ml": opt.get("ml"),
                    "affixes": affixes,
                    "source_stations": crafting_catalog.source_stations(opt),
                })
                eligible += 1
            by_pool[key] = {"source_options": len(opts), "options_eligible": eligible}
            by_tier[tier]["source_options"] += len(opts)
            by_tier[tier]["options_eligible"] += eligible
    source_options = sum(pool["source_options"] for pool in by_pool.values())
    coverage = {
        "source_options": source_options,
        "options_eligible": len(records),
        "options_split": 0,
        "by_pool": by_pool,
        "by_tier": by_tier,
        "source": "Wiki recipes: https://ddowiki.com/?oldid=715666; remaining Suffix/Extra/Bonus options: gearplanner_crafting.json",
    }
    return {"records": records, "quarantined": [], "coverage": coverage,
            "source_options": source_options}
