"""Gianthold chest and chain-reward copies confirmed on individual item pages."""
from copy import deepcopy
from typing import NamedTuple

from src import colors


class SocketReceipt(NamedTuple):
    path: str
    ml: int
    category: str
    slot: str
    revision: int
    common: tuple[str, ...]
    condition: str
    extra: str

    def colors_for(self, condition):
        return self.common + ((self.extra,) if condition == self.condition else ())


# Item tooltips observed on 2026-12-06. Common sockets precede the
# conditional socket in the historical serialized crafting list.
SOCKET_RECEIPTS = {
    "Daggertooth's Belt (level 24)": SocketReceipt(
        "/page/Item:Daggertooth%27s_Belt_(level_24)", 24, "Waist items", "Belt",
        641405, ("Green",), "mythic", "Colorless"),
    "Daggertooth's Belt (level 25)": SocketReceipt(
        "/page/Item:Daggertooth%27s_Belt_(level_25)", 25, "Waist items", "Belt",
        641406, ("Green",), "mythic", "Yellow"),
    "Jeweled Cloak (level 12)": SocketReceipt(
        "/page/Item:Jeweled_Cloak_(level_12)", 12, "Back items", "Cloak",
        650013, (), "Chain end reward", "Colorless"),
    "Jeweled Cloak (level 23)": SocketReceipt(
        "/page/Item:Jeweled_Cloak_(level_23)", 23, "Back items", "Cloak",
        650027, ("Yellow",), "Chain end reward", "Colorless"),
}


def serialized_socket_labels(item, metadata):
    receipt = SOCKET_RECEIPTS.get(item["name"])
    # A belt represents the finished mythic socket configuration. A cloak's
    # legacy list includes the reward possibility before acquisition expansion.
    condition = {"wiki_mythic": "mythic", "wiki_origin_union": "Chain end reward"}[item["socket_source"]]
    if (receipt is None or condition != receipt.condition
            or (item["url"], item["ml"], item["type"], item["slot"], metadata.get("revid"))
            != (receipt.path, receipt.ml, receipt.category, receipt.slot, receipt.revision)
            or "crafting" in item or "augmentUpgrades" in item):
        raise ValueError(f"{item['name']}: invalid conditional socket receipt")
    return [color + " Augment Slot" for color in receipt.colors_for(condition)]


def expand(variants):
    origins = {"Arkat's Cord (level 12)": (None, 20),
               "Jeweled Cloak (level 12)": (SOCKET_RECEIPTS["Jeweled Cloak (level 12)"], 66),
               "Jeweled Cloak (level 23)": (SOCKET_RECEIPTS["Jeweled Cloak (level 23)"], 108)}
    copies = []
    for item in variants:
        name = item["variant_id"]
        if name not in origins:
            continue
        socket, amount = origins[name]
        # Keep the pre-existing ID for pins and old saves with unknown origin.
        item["affixes"] = [a for a in item["affixes"] if "(only from" not in a["stat"]]
        item["augment_slots"] = list(socket.common) if socket else []
        colors.annotate_variant(item)
        for route in ("End chest", "Chain end reward"):
            copy = deepcopy(item)
            qualified = f"{name} [{route}]"
            copy.update(variant_id=qualified, source_item=qualified, acquisition_base=name, acquisition_origin=route)
            if route == "Chain end reward":
                copy.pop("location_url", None)
                copy["location_quest"] = None
                copy["acquisition_source"] = "Gianthold chain end reward"
            else:
                copy["acquisition_source"] = copy["location_quest"] + " — end chest"
            if socket and route == "Chain end reward":
                copy["augment_slots"] = list(socket.colors_for(route))
            if socket and route == "End chest":
                copy["affixes"].append({"stat": "Magnetism", "bonus_type": "Equipment", "value": amount, "unit": "flat"})
            if not socket and route == "Chain end reward":
                copy["affixes"].append({"stat": "False Life", "bonus_type": "Vitality", "value": amount, "unit": "flat"})
            colors.annotate_variant(copy)
            copies.append(copy)
        item["acquisition_origin"] = "Unknown"
        item["effect_note"] = "Acquisition source unknown. Only properties shared by chest and chain rewards are shown."
        item["location_quest"] = None
        item["acquisition_source"] = "Gianthold chest or chain end reward (origin unknown)"
        item.pop("location_url", None)
    variants.extend(copies)
