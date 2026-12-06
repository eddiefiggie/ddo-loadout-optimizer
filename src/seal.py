"""Seal-slot crafting parser (strict provenance).

DDO's "Sealed in X" unique enchantments (``Sealed in Fire / Undeath / Gloom /
Mist``) let an item have its power *unsealed* at a crafting table, gaining
**one** effect chosen from a pool keyed to the item's gear category — the wiki:
"adding one effect. Attempting to add another will remove the original." So a
seal slot is the same gated **select-one choice-slot** as a Nearly Complete slot
or a Viktranium typed slot; this module mirrors ``src/viktranium.py``, only
simpler: the pool is keyed by ``seal_type`` alone (each seal type is one flat
pool over its category domain) and there is a single magnitude tier, not the
Heroic/Legendary split.

Strict wiki provenance. An option is solver-eligible only with a canonical
``bonus_type`` (in ``affix_parser.BONUS_TYPES``), a present ``stat`` (run through
the item pipeline stat name to match the item pipeline's vocabulary), an integer
``value``, and a non-empty ``wiki_url``. Anything else is quarantined with a
reason, never inferred.

All four pools are enumerated and verified: Undeath and Fire from the Ritual
Table, Gloom and Mist from the Augmentation Altar (Den of Vipers). Sourced via
Claude-in-Chrome (plain fetch returns empty for ddowiki).
"""
from __future__ import annotations

from src.affix_parser import BONUS_TYPES

# The seal-enchantment types (the wiki's "Sealed in X" Unique_enchantment names).
# "Amber" is intentionally absent: it is Ravenloft "The Vampire Hunters" quest
# content, not a stat-choice seal in this family.
SEAL_TYPES = {"Undeath", "Fire", "Gloom", "Mist"}

# Seal types with a hand-verified, solver-eligible pool. All four are verified.
#
# Fire's six options are all `{{Unique enchantment}}` procs — five reduce an enemy
# stat, one grants temporary hitpoints on a cooldown — so none carries a wearer
# magnitude and all six are presence. That is the accurate reading rather than a
# concession: the numbers on those pages (`-7 MRR`, `-20 Universal Spell Power`)
# are penalties applied to the enemy, and crediting one to the player would invent
# a value the wiki never states about them. The same six names already ship as
# `Bool` presence via Viktranium and the Dino inserts, so this is a third route to
# effects the dataset already models. See docs/wiki-evidence/sealed-in-fire.md.
#
# Gloom and Mist unseal at the AUGMENTATION ALTAR (Den of Vipers raid, U72),
# not the Ritual Table. Mist is the same six Legendary procs as Fire (presence);
# Gloom is 18 ability options whose bonus types are wiki-stated in the tooltip
# layer (Enhancement +15 / Insight +7 / Quality +3), matching the native pool
# exactly. See docs/wiki-evidence/sealed-in-gloom-mist.md.
VERIFIED_SEAL_TYPES = {"Undeath", "Fire", "Gloom", "Mist"}
# The gear domain each seal type's pool applies to (informational; carried for display).
_SEAL_DOMAIN = {"Undeath": "clothing/jewelry", "Fire": "weapons",
                "Gloom": "equipment/accessories", "Mist": "weapons"}


# Exact rendered host rosters, DDO Wiki revisions 601290, 601291, 626548, 626547.
_HOSTS = {
    "Fire": [
        "Aeon, the Blazing Reign",
        "Bastard Sword of the Undying Age",
        "Battle Axe of the Undying Age",
        "Blessed Longsword of the Undying Age",
        "Booming Longsword of the Undying Age",
        "Brimstone, the Heart of the Dracolich",
        "Burning Longsword of the Undying Age",
        "Caustic Longsword of the Undying Age",
        "Club of the Undying Age",
        "Dagger of the Undying Age",
        "Dart of the Undying Age",
        "Deathly Longsword of the Undying Age",
        "Dwarven Waraxe of the Undying Age",
        "Falchion of the Undying Age",
        "Finality, the Fall of the Sun",
        "Flamefang, the Blazing Bite",
        "Folly, the Thorn of Cormanthyr",
        "Freezing Longsword of the Undying Age",
        "Gleaming Longsword of the Undying Age",
        "Great Crossbow of the Undying Age",
        "Greataxe of the Undying Age",
        "Greatclub of the Undying Age",
        "Greatsword of the Undying Age",
        "Hand Axe of the Undying Age",
        "Handwraps of the Undying Age",
        "Heavy Crossbow of the Undying Age",
        "Heavy Mace of the Undying Age",
        "Heavy Pick of the Undying Age",
        "Kama of the Undying Age",
        "Khopesh of the Undying Age",
        "Kindling, the Twin Flames of the City",
        "Kinetic Longsword of the Undying Age",
        "Kukri of the Undying Age",
        "Light Crossbow of the Undying Age",
        "Light Hammer of the Undying Age",
        "Light Mace of the Undying Age",
        "Light Pick of the Undying Age",
        "Longbow of the Undying Age",
        "Longsword of the Undying Age",
        "Maul of the Undying Age",
        "Maw, the Dracolich's Bite",
        "Mending Longsword of the Undying Age",
        "Morningstar of the Undying Age",
        "Nova, the Wild Star",
        "Omen, Herald of the Fall",
        "Palisade, the Ward of Karliath",
        "Quarterstaff of the Undying Age",
        "Rapier of the Undying Age",
        "Reflection of the Artblade",
        "Reflection of the Crownblade",
        "Reflection of the Warblade",
        "Repeating Heavy Crossbow of the Undying Age",
        "Repeating Light Crossbow of the Undying Age",
        "Scimitar of the Undying Age",
        "Shocking Longsword of the Undying Age",
        "Shortbow of the Undying Age",
        "Shortsword of the Undying Age",
        "Shuriken of the Undying Age",
        "Sickle of the Undying Age",
        "Spur, the Claw of Death",
        "Throwing Axe of the Undying Age",
        "Throwing Dagger of the Undying Age",
        "Throwing Hammer of the Undying Age",
        "Warhammer of the Undying Age"
    ],
    "Undeath": [
        "Bauble of Draconic Resistance",
        "Bracers of the Battlerager",
        "Breath of Vitality",
        "Death's Deferral",
        "Dracolich's Eye",
        "Footfalls of the Dracolich",
        "Ophael's Cincture",
        "Red Wizard's Sight",
        "Thayan Pactmage's Bangle"
    ],
    "Gloom": [
        "Rocard, Champion's Cuffs",
        "Syne, the Way of the Melody",
        "The Hydra's Heart",
        "Trifalny, Gauntlet of Grace"
    ],
    "Mist": [
        "Acera, the Dissolution of All",
        "Acrida, the Caustic Arbalest",
        "Amplin, the Channeling Bolt",
        "Arctica, the Mystic Cold",
        "Audion, the Shattering Way",
        "Caustica, the Volley of Pain",
        "Clank, the Echo of Despair",
        "Clatter, the Blunted Edge",
        "Collision, the Unstoppable Arcana",
        "Conduct, the Bolt of Rage",
        "Erosion, the Crumbling Arcana",
        "Iceshard, the Bitter Bite",
        "Kinesis, the Hidden Force",
        "Lash, the Arbalest of Arcs",
        "Soniar, the Echo of Pain",
        "Statica, the Concentrated Charge",
        "Waste, the Weak's End",
        "Wither, the Venomous Voice"
    ]
}
SEAL_BY_HOST = {host: family for family, hosts in _HOSTS.items() for host in hosts}


HOST_LIST_REVISIONS = {"Fire": 601290, "Undeath": 601291, "Gloom": 626548, "Mist": 626547}


def owned_host_label(name, revision):
    families = [family for family, hosts in _HOSTS.items() if name in hosts]
    if len(families) != 1 or HOST_LIST_REVISIONS[families[0]] != revision:
        raise ValueError(f"{name}: missing or conflicting Seal host receipt")
    return f"Sealed in {families[0]}"


_SEAL_LABELS = {f"Sealed in {family}" for family in SEAL_TYPES}


def crafting_labels(item):
    """Replace upstream seal declarations with the Wiki host's display label."""
    labels = [c for c in item.get("crafting") or []
              if not isinstance(c, str) or c not in _SEAL_LABELS]
    family = SEAL_BY_HOST.get(item.get("name"))
    if family:
        labels.insert(0, f"Sealed in {family}")
    return labels


def normalize_seal_type(name):
    """Fold a "Sealed in X" name (or a bare "X") to its canonical seal type.
    Returns None if unrecognized."""
    s = (name or "").strip()
    if s.lower().startswith("sealed in "):
        s = s[len("sealed in "):].strip()
    s = s.title()
    return s if s in SEAL_TYPES else None


def parse_pools(pools):
    """Parse the seed's pool list into ``(records, quarantined)``.

    Each eligible record is ``{seal_type, domain, name, stat, bonus_type, value,
    unit, wiki_url}``. Unlike Viktranium there is a single magnitude tier, so one
    option yields one record.
    """
    records, quarantined = [], []
    for p in pools or []:
        seal_type = normalize_seal_type(p.get("seal_type"))
        domain = (p.get("domain") or "").strip()
        wiki_url = (p.get("wiki_url") or "").strip()
        if seal_type is None:
            quarantined.append({"raw": p.get("seal_type"), "reason": "unrecognized seal type"})
            continue
        if not wiki_url:
            quarantined.append({"raw": seal_type, "reason": "missing wiki_url"})
            continue
        for opt in p.get("options") or []:
            name = (opt.get("name") or "").strip()
            stat = (opt.get("stat") or "").strip()
            bonus_type = (opt.get("bonus_type") or "").strip()
            unit = (opt.get("unit") or "flat").strip()
            value = opt.get("value")
            if not stat or not bonus_type:
                quarantined.append({"raw": f"{seal_type}: {opt}",
                                    "reason": "missing stat or bonus_type"})
                continue
            if bonus_type not in BONUS_TYPES:
                quarantined.append({"raw": f"{seal_type}: {stat} ({bonus_type})",
                                    "reason": "unrecognized bonus type"})
                continue
            if not isinstance(value, int):
                quarantined.append({"raw": f"{seal_type}/{name}",
                                    "reason": "missing magnitude"})
                continue
            records.append({
                "seal_type": seal_type, "domain": domain, "name": name,
                "stat": stat, "bonus_type": bonus_type,
                "value": value, "unit": unit, "wiki_url": wiki_url,
            })
    return records, quarantined


def parse_seal(seed):
    """Parse a ``seal`` seed dict into structured records + coverage."""
    seed = seed or {}
    records, quarantined = parse_pools(seed.get("pools"))
    by_seal = {}
    for r in records:
        by_seal[r["seal_type"]] = by_seal.get(r["seal_type"], 0) + 1
    # Seal types present in the seed but with zero eligible options — pending harvest.
    seeded_types = {normalize_seal_type(p.get("seal_type")) for p in seed.get("pools") or []}
    seeded_types.discard(None)
    pending = sorted(t for t in seeded_types if by_seal.get(t, 0) == 0)
    coverage = {
        "seal_types_sourced": sorted(by_seal),
        "seal_types_pending": pending,
        "options_eligible": len(records),
        "options_quarantined": len(quarantined),
        "quarantined": quarantined,
        "by_seal": by_seal,
        "item_hosts": "resolved from a Sealed-in-X marker on gear-planner items "
                      "(crafting[] for Undeath/Mist/Gloom, affixes[] Bool for Fire)",
        "note": "single-pick choice-slot: one option per seal slot, mutually "
                "exclusive (adding another replaces the original). Legacy seed "
                "path: only Undeath was ever seeded here; the native path "
                "(build_seal) covers all four seal types.",
    }
    return {"records": records, "quarantined": quarantined, "coverage": coverage}


def build_seal() -> dict:
    """Build the Wiki-confirmed menus in the order used by existing saved builds."""
    ability_options = [
        (ability, bonus_type, value)
        for ability in ("Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom")
        for bonus_type, value in (("Enhancement", 15), ("Insight", 7), ("Quality", 3))
    ]
    proc_options = [
        ("Legendary " + proc, "Bool", 1)
        for proc in ("Affirmation", "Ash", "Dust", "Ooze", "Salt", "Vacuum")
    ]
    menus = {"Fire": proc_options, "Gloom": ability_options,
             "Mist": proc_options, "Undeath": ability_options}
    records = [
        {"stat": stat, "bonus_type": bonus_type, "value": value, "unit": "flat",
         "seal_type": seal_type, "domain": _SEAL_DOMAIN[seal_type], "name": "", "wiki_url": ""}
        for seal_type, options in menus.items()
        for stat, bonus_type, value in options
    ]
    source_options = sum(map(len, menus.values()))
    coverage = {
        "source_options": source_options, "seal_types_sourced": list(menus),
        "seal_types_pending": [], "options_eligible": len(records),
        "options_quarantined": 0, "quarantined": [],
        "by_seal": {name: len(options) for name, options in menus.items()},
        "source": "DDO Wiki Ritual Table and Augmentation Altar",
        "station_sources": {"Ritual Table": "https://ddowiki.com/?oldid=640738",
                            "Augmentation Altar": "https://ddowiki.com/?oldid=683831"},
        "item_hosts": "Exact titles from DDO Wiki seal enchantment host lists.",
        "note": "Each slot accepts one effect. A new selection replaces the previous one. "
                "Fire and Mist procs carry presence only.",
    }
    return {"records": records, "quarantined": [], "coverage": coverage,
            "source_options": source_options}
