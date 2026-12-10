"""Offline vocabulary receipts for individual roll projections and one set threshold.

See docs/wiki-evidence/named-item-rolls.md (673271, 617790, 719268) and
named-item-sets-structure.md (401923). Keys identify occurrences, never global aliases.
"""
import json
from src.vocabulary import IntegrityError

GENERAL = "One of the following"
TACTICS = GENERAL + " tactics bonuses"
TENDON = "Tendon Slice (on hit)"
BLOCKS = {"Axeblock": "slashing", "Hammerblock": "bludgeoning", "Spearblock": "piercing"}
LABELS = {TENDON, *(f"{block} (Shield of Morning)" for block in BLOCKS)}
PRESENCE = " Ranks presence only. Adds no duration or stacked proc chance."


def _rolls():
    # Host revision, printed draw, variant draw index, option index, shared index.
    for weapon, revision in (
        ("Drow Dagger", 693661), ("Drow Greataxe", 693659), ("Drow Khopesh", 693658),
        ("Drow Light Mace", 693657), ("Drow Longsword", 693654), ("Drow Maul", 693655),
        ("Drow Quarterstaff", 693656), ("Drow Rapier", 693653), ("Drow Scimitar", 693652),
        ("Drow Shortsword", 693651), ("Drow Warhammer", 693650), ("Duergar Waraxe", 693660),
    ):
        yield (weapon + " of the Weapon Master", revision, GENERAL, 0, 3, 3,
               "Tendon Slice", TENDON, "10% chance to Hamstring on damaging attacks." + PRESENCE)
    yield ("Seal of House Dun'Robar", 634539, GENERAL, 0, 3, 3, "Tendon Slice", TENDON,
           "10% chance to Hamstring on damaging attacks." + PRESENCE)
    yield ("Hide of the Goristro", 708590, TACTICS, 1, 2, 8, "Tendon Slice", TENDON,
           "Tendon Slice +10 (linked Hamstring effect; chance unverified)." + PRESENCE)
    for level, revision in ((25, 671200), (26, 671202), (27, 671205)):
        yield (f"Fell Shiv (level {level})", revision, TACTICS, 1, 2, 13, "Tendon Slice",
               TENDON, "10% chance to Hamstring on damaging attacks.")
    for level, revision in ((17, 649744), (18, 649742), (19, 649753),
                            (26, 649754), (27, 649756), (28, 649757)):
        indices, amount = ((0, 4, 6), 8) if level < 20 else ((0, 5, 7), 14)
        for (choice, damage), index in zip(BLOCKS.items(), indices):
            detail = (f"Reduces incoming {damage} damage by {amount}. Ranks presence only. "
                      "Numeric floors do not measure damage reduction.")
            yield (f"Shield of Morning (level {level})", revision, GENERAL, 0, index, index,
                   choice, choice + " (Shield of Morning)", detail)


def reviewed_occurrences(catalog, dataset, item_metadata):
    """Return only verified (channel, host, draw, position) vocabulary decisions."""
    expected = {}
    for host, revision, pool, draw, index, shared, choice, stat, detail in _rolls():
        if item_metadata.get(host, {}).get("revid") != revision:
            raise IntegrityError(f"wrong item revision for {host}")
        native = {"choice_name": choice, "effect_detail": detail,
                  "affixes": [{"name": stat, "type": "Bool", "value": "1"}]}
        exported = {"choice_name": choice, "effect_detail": detail, "raw": pool,
                    "stat": stat, "bonus_type": "Bool", "unit": "flat", "value": 1}
        expected["catalog", host, pool, index] = native, stat
        expected["shared", host, pool, shared] = exported, stat
        expected["variant", host, (draw, pool), index] = exported, stat

    expected["set", "Subtle Blade", 3, 0] = (
        {"stat": "Assassinate DCs", "bonus_type": "Artifact", "value": 3, "unit": "flat"},
        "Assassinate")
    verified = {}

    def check(key, row, relevant):
        if key not in expected and not relevant:
            return
        target, decision = expected.get(key, (None, None))
        # Distinguish boolean true from numeric one as well as extra compound grants.
        if key in verified or json.dumps(target, sort_keys=True) != json.dumps(row, sort_keys=True):
            raise IntegrityError(f"unverified scoped grant at {key!r}")
        verified[key] = decision

    for pool, hosts in catalog.items():
        for host, options in hosts.items():
            for index, row in enumerate(options):
                check(("catalog", host, pool, index), row,
                      any(a.get("name") in LABELS for a in row.get("affixes", [])))
    for host, options in dataset["roll_groups_per_item"].items():
        for index, row in enumerate(options):
            check(("shared", host, row.get("raw"), index), row, row.get("stat") in LABELS)
    for item in dataset["items"]:
        for draw, group in enumerate(item.get("roll_groups") or []):
            for index, row in enumerate(group["options"]):
                check(("variant", item["source_item"], (draw, group["raw"]), index), row,
                      row.get("stat") in LABELS)
    tiers = dataset["augment_set_defs"]["Subtle Blade"]["tiers"]
    if len(tiers) != 1 or len(tiers[0]["affixes"]) != 1 or type(tiers[0]["pieces_required"]) is not int:
        raise IntegrityError("unexpected Subtle Blade tier or compound")
    check(("set", "Subtle Blade", tiers[0]["pieces_required"], 0), tiers[0]["affixes"][0], True)
    if verified.keys() != expected.keys():
        raise IntegrityError(f"missing scoped grants: {expected.keys() - verified.keys()}")
    return verified
