"""Printed group order on the four item pages rechecked 2026-12-06."""
import hashlib
import json
from pathlib import Path

from src.named_essence_hosts import ITEM_PAGES

MARKERS = {
    "Gem_of_Many_Facets": ("Random set 1 (from Red Fens or Vault of Night)",
                           "Random set 2 (from Chronoscope or Sands of Menechtarun)"),
    "Epic_Gem_of_Many_Facets": ("Random set 1 (from Epic Vault of Night or Epic Red Fens)",
                               "Random set 2 (from Epic Chronoscope or Epic Sands of Menechtarun)"),
    "Legendary_Gem_of_Many_Facets": ("Random set 1 (Legendary Vault of Night or Legendary Red Fens)",
                                    "Random set 2 (Legendary Chronoscope or Legendary Sands of Menechtarun)"),
    "Mysterious_Ring": ("One of the following sets, at random",),
}


def host_receipts():
    path = Path(__file__).resolve().parents[1] / "data/seed/joker_sets.json"
    pools = json.loads(path.read_text())["items"]
    hosts = {}
    for suffix, level, rev, category, slot, _, _ in ITEM_PAGES:
        if suffix not in MARKERS:
            continue
        name = suffix.replace("_", " ")
        item_path = "/page/Item:" + suffix
        receipt = pools[name]
        groups = receipt["groups"]
        lengths = [4] if suffix == "Mysterious_Ring" else [13, 9]
        if [len(g) for g in groups] != lengths:
            raise ValueError(f"{name}: incomplete membership groups")
        identity = (name, int(level), category, slot, rev)
        markers = MARKERS[suffix]
        payload = json.dumps([item_path, identity, markers, receipt], separators=(",", ":"))
        hosts[item_path] = identity, markers, hashlib.sha256(payload.encode()).hexdigest()
    return hosts


def restore_markers(item, hosts, meta):
    entry = hosts.get(item.get("url"))
    identity = tuple(item.get(k) for k in ("name", "ml", "type", "slot")) + (meta.get("revid"),)
    if (not entry or entry[0] != identity or item["random_membership_source"] != entry[2]
            or any(item.get(k) != meta.get(k) for k in ("ml", "type", "slot")) or "crafting" in item):
        raise ValueError(f"{identity}: missing, conflicting or duplicate membership receipt")
    return list(entry[1])
