"""Revision-bound display-only inscription on Skybreaker (#1280)."""

HOST = "Skybreaker, Hand of the Stormreaver"
MARKER = "The Reaver's Resolve"
URL = "https://ddowiki.com/page/Item:Skybreaker,_Hand_of_the_Stormreaver"


def separate_marker(variants, records):
    # Item revision 634856: the fixed inscription explicitly has no effect.
    hosts = [item for item in variants if item["variant_id"] == HOST]
    if len(hosts) != 1 or records.get(HOST, {}).get("revid") != 634856:
        raise ValueError("Review the Skybreaker source revision and identity")
    host = hosts[0]
    if (host["wiki_url"], host["source_item"], host["ml"], host["type"]) != (URL, HOST, 25, "Great Swords"):
        raise ValueError("Review the Skybreaker host")
    affixes = host["affixes"]
    if ([a["stat"] for a in affixes] != ["Enhancement Bonus (Weapon)", "Skybreaker", MARKER, "Attuned to Heroism"]
            or (affixes[2]["bonus_type"], affixes[2]["value"]) != ("Bool", 1)
            or any(a["stat"] == MARKER for item in variants if item is not host for a in item["affixes"])):
        raise ValueError("Review the fixed Skybreaker inscription before retiring its priority")
    host["affixes"] = affixes[:2] + affixes[3:]
    host["printed_effect_note"] = MARKER + " — No effect."
