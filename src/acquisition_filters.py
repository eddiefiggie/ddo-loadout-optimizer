"""Positive acquisition restrictions from retained DDO Wiki item and recipe evidence."""


FESTIVE_DIAMONDS = {
    f"Diamond of Festive {ability} +2"
    for ability in ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma")
}


# Reward tables on The Night Revels (Wiki revision reviewed Nov 28, 2026).
# A higher-tier recipe consumes the previous event reward at the same vendor.
NIGHT_LEVELS = (4, 8, 12, 16, 20, 24, 28, 32, 36)

NIGHT_REVELS_ITEMS = {
    f"{family} (level {level})"
    for family in ("Crystallized Eternity", "Pick of Endless Light", "Star of Endless Night",
                   "Spectral Dagger", "Spectral Great Axe", "Spectral Great Crossbow",
                   "Spectral Longbow", "Spectral Throwing Dagger", "Spectral Warhammer")
    for level in NIGHT_LEVELS
}
for family in ("Cloak of Night", "Docent of Shadow", "Robe of Shadow",
               "Spectre Deflector", "Wraps of Endless Light"):
    for level in NIGHT_LEVELS:
        prefix = ""
        if 20 <= level <= 28:
            prefix = "Epic "
        elif level >= 32 and family != "Wraps of Endless Light":
            prefix = "Legendary "
        NIGHT_REVELS_ITEMS.add(f"{prefix}{family} (level {level})")
NIGHT_REVELS_ITEMS.update((
    "Bottled Fear", "Death's Smile", "Delighter's Docent", "Hat of the Night Hag",
    "Hood of Unrest", "Long Broom of Mystery", "Pumpkin Head", "Reveler's Regalia",
    "Short Broom of Mystery", "Silence of the Tasty Hams", "Skull Head",
    "The Astral Projector", "The Epic Astral Projector",
))


# Time Flies reward table and the corresponding individual Wiki item sources.
TIMELINE_REWARDS = {
    f"{family} (level {level})"
    for family in ("The Commander of Bling", "Minos Lorica", "Malicia's Crown", "Cloak of Summer's End",
                   "Cloak of Winter's End", "Dread Pirate's Cloak", "Chain Shirt of Toppling",
                   "Coat of the Wanderer", "Grand Ringmaster's Plate", "Robe of Resonance",
                   "Dragonsoul Vestments", "Quorforged Docent of Victory")
    for level in NIGHT_LEVELS
}


# Only explicit seasonal programs. Generic and historical source labels (such as
# Special event items) do not establish a currently event-exclusive route.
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
            locations = v.get("augment_locations") or []
            has_revels_recipe = any(row.get("detail", "").split(" ; ")[0] ==
                                    "The Night Revels event craftable augment" for row in locations)
            for row in locations:
                place = row["place"]
                if place in raids:
                    routes.add("raid")
                elif place == "Mabar Endless Night Festival" and has_revels_recipe:
                    routes.add("event")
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
        elif (name in ("The Admiral of Bling", "Green Steel Greatclub") and v.get("location_quest") == "Special event items"):
            # Reviewed Cove hat recipe and explicitly uncraftable Festivult blank (#262).
            routes.add("event")
        elif (name in NIGHT_REVELS_ITEMS and v.get("location_quest") == "The Night Revels"
              and item_meta.get(name, {}).get("quests") in (None, [], ["The Night Revels"])
              and (not v.get("location_lineage") or v["location_lineage"].get("from") in NIGHT_REVELS_ITEMS)):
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
                elif source in SEASONAL_SOURCES or (source == "Timeline Fragment Exchange" and name in TIMELINE_REWARDS):
                    routes.add("event")
        if routes:
            v["acquisition_routes"] = sorted(routes)
