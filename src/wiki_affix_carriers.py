"""Reconstruct explicitly owned ordered affixes from exact item revisions."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from src.harvest_affixes import fmt, offhand_affixes, _OFFHAND_RECEIPTS

SHARD = Path(__file__).resolve().parents[1] / "data/seed/compendium/wiki_item_affixes.json"


@lru_cache(maxsize=1)
def _records(path, timestamp):
    return json.loads(path.read_text())["records"]


def signature(name, receipt):
    fields = [name, receipt["revid"], receipt["affixes"]]
    return hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()


def offhand_signature(name, receipt, result):
    payload = [signature(name, receipt), result]
    return "offhand:" + hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


def carrier_affixes(item):
    name = item["name"]
    receipt = _records(SHARD, SHARD.stat().st_mtime_ns).get(name, {})
    values = receipt.get("affixes")
    token = item["affix_carrier_source"]
    if not isinstance(token, str):
        raise ValueError(f"{name}: invalid affix carrier signature")
    if token.startswith("offhand:"):
        if (name not in _OFFHAND_RECEIPTS or item.get("affixes") != [] or receipt.get("unread")
                or not receipt.get("revid") or not values):
            raise ValueError(f"{name}: missing or duplicate offhand receipt")
        result = offhand_affixes(name, receipt)
        if token != offhand_signature(name, receipt, result):
            raise ValueError(f"{name}: changed offhand receipt")
        return receipt["revid"], result
    numeric = token.startswith("numeric:")
    expected = token.removeprefix("numeric:")
    if (item.get("affixes") != [] or not receipt.get("revid") or receipt.get("unread")
            or not values or signature(name, receipt) != expected):
        raise ValueError(f"{name}: missing, changed or duplicate affix carrier")
    output = []
    for stat, bonus, value in values:
        if bonus == "Bool":
            if type(value) is not int or value != 1:
                raise ValueError(f"{name}: invalid presence value")
        elif not numeric or type(value) not in (int, float):
            raise ValueError(f"{name}: unsupported affix value")
        output.append(dict(name=stat, type=bonus, value=fmt(stat, value, bonus)))
    return receipt["revid"], output
