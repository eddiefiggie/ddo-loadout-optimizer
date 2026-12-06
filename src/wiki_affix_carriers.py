"""Reconstruct explicitly owned ordered Boolean affixes from exact item revisions."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

SHARD = Path(__file__).resolve().parents[1] / "data/seed/compendium/wiki_item_affixes.json"


@lru_cache(maxsize=1)
def _records(path, timestamp):
    return json.loads(path.read_text())["records"]


def signature(name, receipt):
    fields = [name, receipt["revid"], receipt["affixes"]]
    return hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()


def carrier_affixes(item):
    name = item["name"]
    receipt = _records(SHARD, SHARD.stat().st_mtime_ns).get(name, {})
    values = receipt.get("affixes")
    if (item.get("affixes") != [] or not receipt.get("revid") or receipt.get("unread")
            or not values or any(len(a) != 3 or a[1] != "Bool" or type(a[2]) is not int or a[2] != 1 for a in values)
            or signature(name, receipt) != item["affix_carrier_source"]):
        raise ValueError(f"{name}: missing, changed or duplicate affix carrier")
    return receipt["revid"], [dict(name=n, type=t, value=v) for n,t,v in values]
