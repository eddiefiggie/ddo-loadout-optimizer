"""Issue #1269: one printed no-effect marker on the ML31 Horn."""
from pathlib import Path

HOST = "Doctor Lifestone's Hunting Horn"
MARKER = "Spell: Summon Raptor"
RECEIPT = Path(__file__).resolve().parents[1] / "data/seed/compendium/hunting_horn_marker.json"


def separate_marker(variants, records, receipt):
    hosts = [v for v in variants if v["variant_id"] == HOST]
    if len(hosts) != 1:
        raise ValueError("Review the Hunting Horn identity before retiring its marker")
    host = hosts[0]
    meta = records.get(HOST, {})
    if (receipt.get("name") != HOST or host.get("source_item") != HOST
            or receipt.get("url") != "/page/Item:Doctor_Lifestone%27s_Hunting_Horn"
            or host.get("wiki_url") != "https://ddowiki.com" + receipt["url"]
            or receipt.get("revision") != 720046 or meta.get("revid") != receipt["revision"]
            or any(receipt.get(k) != expected or host.get(k) != expected or meta.get(k) != expected
                   for k, expected in (("ml", 31), ("slot", "Trinket"), ("type", "Trinket items")))
            or receipt.get("activation") != "Summon Legendary Dinosaur"
            or receipt.get("activation_uses_per_day") != 1 or receipt.get("marker") != MARKER
            or receipt.get("tooltip") != "This enchantment has no effect."):
        raise ValueError("Review Hunting Horn identity, revision and both summon claims")
    clicky = receipt["activation"] + " clicky"
    labels = [a for a in host["affixes"] if a["stat"] in (clicky, MARKER)]
    if [(a["stat"], a["bonus_type"], a["value"]) for a in labels] != [
        (clicky, "Bool", 1), (MARKER, "Bool", 1)
    ]:
        raise ValueError("Review the separate Hunting Horn activation and no-effect row")
    if any(a["stat"] == MARKER for v in variants if v is not host for a in v["affixes"]):
        raise ValueError("Review new carrier before retiring the Summon Raptor target")
    host["affixes"] = [a for a in host["affixes"] if a["stat"] != MARKER]
    host["printed_effect_note"] = MARKER + " — No effect."
