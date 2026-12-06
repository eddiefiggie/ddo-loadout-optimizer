"""Single Scale Slot (Weapon) item receipts, matched to Dinosaur Bone crafting 704041."""
from urllib.parse import unquote

# All seven ML31 pages print "Isle of Dread: Scale Slot (Weapon): Empty".
ITEMS = {
    "/page/Item:Legendary_Bottle_o%27_Rum": (671232, "Daggers"),
    "/page/Item:Legendary_Fimbric,_Lost_Longsword": (635902, "Long Swords"),
    "/page/Item:Legendary_Firesplitter": (671308, "Hand Axes"),
    "/page/Item:Legendary_Masthead": (666249, "Great Crossbows"),
    "/page/Item:Legendary_Naildriver": (632635, "Heavy Picks"),
    "/page/Item:Legendary_Shipbreaker": (632907, "Mauls"),
    "/page/Item:The_Legendary_Compass_Rose": (668746, "Shurikens"),
}


def restore_scale(item, metadata):
    path = item.get("url", "")
    receipt = ITEMS.get(path)
    if (not receipt or receipt != (item["named_scale_source"], item.get("type"))
            or metadata.get("revid") != receipt[0] or item.get("ml") != 31 or item.get("slot") != "Weapon"
            or any(item.get(k) != metadata.get(k) for k in ("ml", "type", "slot"))
            or unquote(path[11:]).replace("_", " ") != item.get("name")
            or item.get("socket_source") != "wiki_tail" or "crafting" in item or "augmentUpgrades" in item):
        raise ValueError(f"{path}: invalid named weapon Scale receipt")
    return ["Scale (Weapon)"]
