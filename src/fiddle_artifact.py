"""Revision-pinned membership evidence for #1261, independent of capacity."""

import json
from pathlib import Path

NAME = "Hyrsam's Fiddle"
SOURCE = "https://ddowiki.com/index.php?title=Named_item_sets&oldid=730838"
IDENTITY = (29, "Offhand", "Orbs")
HEADINGS = ["Eminence of Spring (Legendary) [ML:29]", "Eminence of Winter (Legendary) [ML:29]"]


def load_evidence():
    path = Path(__file__).resolve().parents[1] / "data/seed/compendium/fiddle_artifact_evidence.json"
    return json.loads(path.read_text())


def validate_artifact(item, meta, evidence, claim):
    """Only an explicit MA marker in both audited rows supports this claim."""
    fields = ("ml", "slot", "type")
    if (item.get("name") != NAME or item.get("url") != "/page/Item:Hyrsam%27s_Fiddle"
            or tuple(item.get(k) for k in fields) != IDENTITY
            or tuple(meta.get(k) for k in fields) != IDENTITY or meta.get("revid") != 631504
            or evidence.get("source") != SOURCE or claim is not True):
        raise ValueError("Unsupported Hyrsam's Fiddle Minor Artifact claim")
    rows = evidence.get("rows", [])
    if [row[0] for row in rows] != HEADINGS:
        raise ValueError("Missing audited Spring/Winter membership receipt")
    for _, members in rows:
        matches = [line for line in members.splitlines() if line.startswith(NAME)]
        if matches != [NAME + " Raid MA - Orb (Spring/Winter)"]:
            raise ValueError("Missing, ambiguous or conflicting Minor Artifact marker")


# Item-page evidence pins identity independently of the set table's classification.
# The table has no documented negative default. Missing MA markers stay unknown.
AUDITED = {
    NAME: (631504, "Offhand", "Orbs", {
        0: " Raid MA - Orb (Spring/Winter)", 1: " Raid MA - Orb (Spring/Winter)"}),
    "Rosethorn Necklace": (636039, "Necklace", "Neck items", {
        0: " MA - Necklace (Spring/Autumn)"}),
    "Magmatic Grasp": (636038, "Gloves", "Hand items", {0: " MA - (Spring/Summer)"}),
    "The Prince's Gauntlet": (707889, "Gloves", "Hand items", {
        1: " MA - Gloves (Summer/Winter)"}),
    "Strap of Autumn Leaves": (636040, "Belt", "Waist items", {1: " MA (Autumn/Winter)"}),
}


SYNE = "Syne, the Way of the Melody"
SYNE_PAGE = "https://ddowiki.com/index.php?title=Item:Syne,_the_Way_of_the_Melody&oldid=691393"


def check_exported_claims(items, records, evidence):
    """Verify five set-table members and one directly classified item page."""
    from urllib.parse import quote

    rows = evidence.get("rows", [])
    if evidence.get("source") != SOURCE or [heading for heading, _ in rows] != HEADINGS:
        raise ValueError("Unreviewed set membership source or headings")
    pages = evidence.get("item_pages")
    if not isinstance(pages, list) or len(pages) != 1:
        raise ValueError("Missing or conflicting direct item-page classification")
    page = pages[0]
    if (page.get("name"), page.get("source"), page.get("scope"), page.get("classification"),
            page.get("ml"), page.get("slot")) != (SYNE, SYNE_PAGE, "item classification",
                                                   "Minor Artifact", 33, "Eye"):
        raise ValueError("Unreviewed direct item-page classification")
    seen = set()
    for item in items:
        name = item.get("source_item")
        if name == SYNE:
            meta = records.get(name, {})
            if (name in seen or item.get("variant_id") != name or item.get("artifact") is not True
                    or item.get("wiki_url") != "https://ddowiki.com/page/Item:Syne,_the_Way_of_the_Melody"
                    or tuple(item.get(k) for k in ("ml", "slot", "type")) != (33, "Goggles", "Eye items")
                    or tuple(meta.get(k) for k in ("ml", "slot", "type", "revid"))
                    != (33, "Goggles", "Eye items", 691393)):
                raise ValueError("Unreviewed Syne item identity or artifact claim")
            seen.add(name)
            continue
        if name not in AUDITED:
            continue
        revid, slot, kind, markers = AUDITED[name]
        meta = records.get(name, {})
        export_slot = "Off Hand" if slot == "Offhand" else slot
        url = "https://ddowiki.com/page/Item:" + quote(name.replace(" ", "_"))
        if (name in seen or item.get("variant_id") != name or item.get("wiki_url") != url
                or (item.get("ml"), item.get("slot"), item.get("type")) != (29, export_slot, kind)
                or tuple(meta.get(k) for k in ("ml", "slot", "type", "revid")) != (29, slot, kind, revid)):
            raise ValueError(f"Unreviewed equipment identity for {name}")
        for index, (_, members) in enumerate(rows):
            occurrences = [line.strip() for line in members.splitlines()
                           if line.strip().casefold().startswith(name.casefold())]
            expected = [name + markers[index]] if index in markers else []
            if occurrences != expected:
                raise ValueError(f"Missing, conflicting or ambiguous artifact evidence for {name}")
        if item.get("artifact") is not True:
            raise ValueError(f"Export disagrees with explicit Minor Artifact evidence for {name}")
        seen.add(name)
    required = set(AUDITED) | {SYNE}
    if seen != required:
        raise ValueError(f"Missing audited equipment: {sorted(required - seen)}")
    return {"positive": len(seen), "negative": 0, "unknown_to_this_audit": len(items) - len(seen)}
