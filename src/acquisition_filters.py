"""Positive acquisition restrictions from retained DDO Wiki item and recipe evidence."""


FESTIVE_DIAMONDS = {
    f"Diamond of Festive {ability} +2"
    for ability in ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma")
}


# Individually harvested supplement item pages, #874.
NIGHT_REVELS_ITEMS = {
    f"Spectral {weapon} (level {level})"
    for weapon in ("Great Axe", "Great Crossbow", "Warhammer") for level in (32, 36)
}


def apply(variants, item_meta, pack_mapping, set_recipes):
    # The Named item sets table identifies the raids and original gear for the
    # Cauldron recipes. Most ordinary item metadata stores only the first quest;
    # a match on that single field is insufficient to exclude arbitrary gear.
    raids = {recipe["drop_site"] for recipe in set_recipes.values()}
    raids.add("Terror of the Demon Lords")
    originals = {recipe["original_item"]: recipe["drop_site"] for recipe in set_recipes.values()}
    for v in variants:
        name = v["variant_id"]
        routes = set()
        if v.get("set_augment") and v.get("set") in set_recipes:
            routes.add("raid")
        elif v.get("category") == "augment":
            if name in FESTIVE_DIAMONDS:
                continue
            for row in v.get("augment_locations") or []:
                place = row["place"]
                if place in raids:
                    routes.add("raid")
                elif pack_mapping.get(place, {}).get("kind") == "event":
                    routes.add("event")
                elif row.get("detail", "").split(" ; ")[0] in (
                    "The Night Revels event craftable augment", "Snowpeaks Festival event craftable augment",
                    "Treasure of Crystal Cove event craftable augment",
                ):
                    routes.add("event")
                else:
                    # A vendor, unclassified location or other route may be accessible.
                    routes.clear()
                    break
        elif name in NIGHT_REVELS_ITEMS:
            routes.add("event")
        else:
            quests = item_meta.get(name, {}).get("quests") or []
            if len(quests) == 1 and quests[0] == v.get("location_quest"):
                vipers_host = quests[0] == "Den of Vipers" and any(
                    slot.get("seal_type") in ("Gloom", "Mist") for slot in v.get("seal_slots", [])
                )
                if vipers_host or quests[0] == "Terror of the Demon Lords" or originals.get(name) == quests[0]:
                    routes.add("raid")
        if routes:
            v["acquisition_routes"] = sorted(routes)
