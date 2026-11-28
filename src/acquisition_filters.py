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


# Only explicit seasonal programs. Generic and historical source labels (including
# Timeline Fragment Exchange) do not establish a currently event-exclusive route.
SEASONAL_SOURCES = {
    "The Night Revels", "Treasure of Crystal Cove", "Anniversary Party",
    "Mimic Hunt", "Snowpeaks Festival", "Festivult",
}


def apply(variants, item_meta, pack_mapping, set_recipes, quest_corrections=None):
    # Drop sites are the Wiki table's raid column. The additional raids
    # are independently identified in the source ruling.
    raids = {recipe["drop_site"] for recipe in set_recipes.values()}
    raids.update(("Terror of the Demon Lords", "Threats Old and New", "Den of Vipers", "Relentless"))
    quest_corrections = quest_corrections or {}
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
                elif place in SEASONAL_SOURCES and pack_mapping.get(place, {}).get("kind") == "event":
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
        elif (name == "The Admiral of Bling" and v.get("location_quest") == "Special event items"):
            # Its own page gives an explicit Crystal Cove crafting route (#262).
            routes.add("event")
        elif name in NIGHT_REVELS_ITEMS:
            routes.add("event")
        else:
            source = v.get("location_quest")
            quests = item_meta.get(name, {}).get("quests") or quest_corrections.get(name, {}).get("quests")
            # Require the item's Wiki source and the emitted candidate to agree.
            # A craft predecessor is a second route we have not adjudicated.
            if source and quests == [source] and not v.get("location_lineage"):
                # The Wiki recipe is specifically the Legendary Cataclysmic weapon
                # and shield family. Calamitous shares the same four sockets.
                meta = item_meta.get(name, {})
                cataclysmic = (source == "Viktranium Experiment crafting"
                               and name.startswith("Legendary Cataclysmic ")
                               and meta.get("ml") == 34 and meta.get("slot") in ("Weapon", "Offhand"))
                if source in raids or cataclysmic:
                    routes.add("raid")
                elif source in SEASONAL_SOURCES:
                    routes.add("event")
        if routes:
            v["acquisition_routes"] = sorted(routes)
