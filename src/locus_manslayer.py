"""Epic Locus of Vol's item-specific nonfunctional weapon effect (#1299).

https://ddowiki.com/index.php?title=Item:Epic_Locus_of_Vol&oldid=693990
The generic Manslayer tooltip describes a weapon effect. The item's Tips
explicitly identify that version as nonfunctional on this necklace.
"""

HOST = "Epic Locus of Vol"
NOTE = "Manslayer — No effect on this necklace."


def separate_marker(variants, records):
    hosts = [item for item in variants if item["variant_id"] == HOST]
    if len(hosts) != 1 or records.get(HOST, {}).get("revid") != 693990:
        raise ValueError("Recheck Epic Locus of Vol identity and revision")
    host = hosts[0]
    if (host["source_item"], host["wiki_url"], host["ml"], host["slot"], host["type"]) != (
            HOST, "https://ddowiki.com/page/Item:Epic_Locus_of_Vol", 27, "Necklace", "Neck items"):
        raise ValueError("Recheck the ML27 Epic Locus of Vol necklace")
    affixes = host["affixes"]
    if ([a["stat"] for a in affixes[:4]] != ["Taint of Evil", "Fearsome", "Blood Rage", "Manslayer"]
            or (affixes[3]["bonus_type"], affixes[3]["value"]) != ("Bool", 1)
            or any(a["stat"] == "Manslayer" for a in affixes[4:]) or host.get("printed_effect_note")):
        raise ValueError("Recheck the printed Manslayer occurrence on Epic Locus of Vol")
    host["affixes"] = affixes[:3] + affixes[4:]
    host["printed_effect_note"] = NOTE
