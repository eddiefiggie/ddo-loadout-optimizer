"""Gianthold chest and chain-reward copies confirmed on individual item pages."""
from copy import deepcopy

from src import colors


def expand(variants):
    origins = {"Arkat's Cord (level 12)": (None, 20),
               "Jeweled Cloak (level 12)": ("Colorless", 66),
               "Jeweled Cloak (level 23)": ("Colorless", 108)}
    copies = []
    for item in variants:
        name = item["variant_id"]
        if name not in origins:
            continue
        socket, amount = origins[name]
        # Keep the pre-existing ID for pins and old saves with unknown origin.
        item["affixes"] = [a for a in item["affixes"] if "(only from" not in a["stat"]]
        item["augment_slots"] = ["Yellow"] if name == "Jeweled Cloak (level 23)" else []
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
                copy["augment_slots"].append(socket)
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
