"""Individual ability-roll host receipts observed on December 6, 2026."""
import hashlib
import json
from pathlib import Path

from src.shadowfell_gianthold_rolls import ABILITY, option


def host_receipts():
    from src.crafting_catalog import load_catalog

    table = Path(__file__).resolve().parents[1] / "data/seed/compendium/ability_roll_hosts.json"
    pool = load_catalog()[ABILITY]
    hosts = {}
    for row in json.loads(table.read_text()):
        path, ml, category, slot, revision, abilities, enhancement, insight = row
        name = path.removeprefix("/page/Item:").replace("_", " ")
        expected = [option(stat, kind, value) for stat in abilities
                    for kind, value in (("Enhancement", enhancement), ("Insight", insight))]
        if path in hosts or pool.get(name) != expected:
            raise ValueError(f"{path}: duplicate host or ability options differ from the printed order")
        digest = hashlib.sha256(json.dumps(row, separators=(",", ":")).encode()).hexdigest()
        hosts[path] = (name, ml, category, slot, revision), digest
    return hosts


def restore_marker(item, hosts, metadata):
    key = tuple(item.get(k) for k in ("name", "ml", "type", "slot")) + (metadata.get("revid"),)
    if (hosts.get(item.get("url")) != (key, item.get("ability_roll_source")) or "crafting" in item
            or any(metadata.get(k) != item.get(k) for k in ("ml", "type", "slot"))):
        raise ValueError(f"{key}: missing, changed or duplicate ability-roll receipt")
    return [ABILITY]
