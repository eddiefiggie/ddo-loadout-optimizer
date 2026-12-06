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
    if token.startswith("viktranium:"):
        from src.viktranium_weapon_hosts import UNIQUE_WEAPON_PAGES
        suffix = "The_Shattering_Death"
        revision, _, effect, damage = UNIQUE_WEAPON_PAGES[suffix]
        if (name != suffix.replace("_", " ") or receipt.get("revid") != revision or receipt.get("unread")
                or values != [["Enhancement Bonus (Weapon)", "Enhancement", 15]] or item.get("affixes") != []):
            raise ValueError(f"{name}: invalid complete weapon affix carrier")
        result = [dict(name=values[0][0], type="Enhancement", value=fmt(values[0][0], 15, "Enhancement")),
                  dict(name=effect, type="Bool", value=1),
                  dict(name=f"Revel in Blood ({damage})", type="Bool", value=1)]
        payload = json.dumps((name, revision, result), separators=(",", ":"))
        if token != "viktranium:" + hashlib.sha256(payload.encode()).hexdigest():
            raise ValueError(f"{name}: changed complete weapon affix carrier")
        return revision, result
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
