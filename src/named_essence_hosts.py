"""Exact non-rune host eligibility from Essence Crafting 739382 and six item pages."""
import hashlib
import json

# Literal path suffix, printed minimum level, item revision, type, slot, family, item evidence.
ITEM_PAGES = (
    ("Trinket", "None", 722369, "Trinket items", "Trinket", "Trinket", "Craftable (hidden)"),
    ("Gem_of_Many_Facets", "5", 684173, "Trinket items", "Trinket", "Trinket", "Craftable (hidden)"),
    ("Epic_Gem_of_Many_Facets", "20", 684169, "Trinket items", "Trinket", "Trinket", "Craftable (hidden)"),
    ("Legendary_Gem_of_Many_Facets", "30", 684172, "Trinket items", "Trinket", "Trinket", "Craftable (hidden)"),
    ("Fire_Touch_Heavy_Mace", "None", 630838, "Heavy Maces", "Weapon", "Melee", "Craftable (+5)"),
    ("Mysterious_Ring", "11", 699547, "Finger items", "Ring", "Ring", "Craftable"),
)


def host_receipts():
    hosts = {}
    for suffix, level, revision, category, slot, family, evidence in ITEM_PAGES:
        path = "/page/Item:" + suffix
        # Both literal None receipts have independently verified ML1 item metadata.
        ml = 1 if level == "None" else int(level)
        key = (suffix.replace("_", " "), ml, category, slot, revision)
        menus = tuple(f"Essence Crafting: {family} - {menu}" for menu in ("Extra", "Prefix", "Suffix"))
        payload = json.dumps([739382, path, level, key, evidence, menus, 10], separators=(",", ":"))
        hosts[path] = key, menus, hashlib.sha256(payload.encode()).hexdigest()
    return hosts


def restore_menus(item, hosts, metadata):
    entry = hosts.get(item.get("url"))
    key = tuple(item.get(k) for k in ("name", "ml", "type", "slot")) + (metadata.get("revid"),)
    tail = item.get("crafting", [])
    if (not entry or entry[0] != key or entry[2] != item.get("named_essence_source")
            or any(metadata.get(k) != item.get(k) for k in ("ml", "type", "slot"))
            or not isinstance(tail, list) or any(label.startswith("Essence Crafting:") for label in tail)):
        raise ValueError(f"{key}: invalid or duplicate named Essence host")
    return [*entry[1], *tail]
