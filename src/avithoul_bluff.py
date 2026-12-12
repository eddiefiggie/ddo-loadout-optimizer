"""Seal of House Avithoul, item revision 677131, printed Improved Deception (#1312)."""

NAME = "Seal of House Avithoul"
NOTE = "Improved Deception: a chance to envelop the target in darkness, briefly making it vulnerable to sneak attacks."
VIA = "Seal of House Avithoul’s Improved Deception"


def restore(variants, records):
    hosts = [v for v in variants if v["source_item"] == NAME]
    if len(hosts) != 1 or records.get(NAME, {}).get("revid") != 677131:
        raise ValueError("Review Seal of House Avithoul identity and revision")
    host = hosts[0]
    if (host["variant_id"], host["ml"], host["slot"], host["type"], host["wiki_url"]) != (
            NAME, 21, "Ring", "Finger items", "https://ddowiki.com/page/Item:Seal_of_House_Avithoul"):
        raise ValueError("Review Seal of House Avithoul variant")
    # The printed first line is a selectable ability. Only the next three
    # inscriptions are fixed; derived components have their own provenance.
    fixed = [a for a in host["affixes"] if not a.get("via")]
    if ([(a["stat"], a["bonus_type"], str(a["value"])) for a in fixed] != [
            ("Deception", "Enhancement", "5"), ("Deception", "Insight", "3"),
            ("Improved Deception", "Enhancement", "5")]
            or host.get("printed_effect_note") or any(a["stat"] == "Bluff" for a in host["affixes"])):
        raise ValueError("Review Seal of House Avithoul printed occurrence")
    fixed[2].update(stat="Bluff", via=VIA)
    host["printed_effect_note"] = NOTE
