"""Preserve #864 individual presence semantics for the ML33 orb (#1309)."""

HOST = "Legendary The Cold of Night"
STAT = "Improved Cold Augmentation"
NOTE = "Improved Cold Augmentation IX: +3 caster levels when casting Cold spells of level 9 or lower."


def apply_presence(variants, records):
    # Item revision 633070, printed position 4; #864's tooltip receipt is
    # retained in utility_procs.json. IX is the eligible spell level limit.
    hosts = [v for v in variants if v["source_item"] == HOST]
    if len(hosts) != 1 or records.get(HOST, {}).get("revid") != 633070:
        raise ValueError("Review Cold of Night source revision and unique host")
    host = hosts[0]
    if (host["variant_id"], host["ml"], host["type"], host["slot"], host["wiki_url"]) != (
        HOST, 33, "Orbs", "Off Hand", "https://ddowiki.com/page/Item:Legendary_The_Cold_of_Night"
    ):
        raise ValueError("Review Cold of Night orb identity")
    grants = host["affixes"]
    if ([g["stat"] for g in grants] != [
        "Universal Spell Power", "Orb Bonus", "Glaciation", "Ice Lore", STAT, "Deathblock"
    ] or grants[4]["bonus_type"] is not None or str(grants[4]["value"]) != "9"
            or host.get("printed_effect_note")):
        raise ValueError("Review Cold of Night inscription, rank and type")
    grants[4].update(bonus_type="Bool", value=1)
    host["printed_effect_note"] = NOTE
