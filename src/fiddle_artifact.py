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
