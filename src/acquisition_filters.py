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


# Exact titles in DDO Wiki Category:Raids, reviewed November 28, 2026.
RAID_SOURCES = {
    "A Vision of Destruction", "Ascension Chamber", "Caught in the Web", "Defiler of the Just",
    "Den of Vipers", "Fire on Thunder Peak", "Fire Over Morgrave", "Hound of Xoriat",
    "Hunt or Be Hunted", "Killing Time", "Legendary Hound of Xoriat", "Legendary Lord of Blades",
    "Legendary Master Artificer", "Legendary Tempest's Spine", "Legendary Vision of Destruction",
    "Old Baba's Hut", "Plane of Night", "Project Nemesis", "Relentless", "Riding the Storm Out",
    "Skeletons in the Closet", "Tempest's Spine", "Temple of the Deathwyrm", "Terror of the Demon Lords",
    "The Chronoscope", "The Chronoscope (Legendary)", "The Codex and the Shroud", "The Curse of Strahd",
    "The Dryad and the Demigod", "The Fall of Truth", "The Lord of Blades", "The Mark of Death",
    "The Master Artificer", "The Reaver's Fate", "The Shroud", "The Titan Awakes", "The Twilight Forge",
    "The Vault of Night", "Threats Old and New", "Too Hot to Handle", "Tower of Despair", "Zawabi's Revenge",
}


# Each finished recipe requires the same raid-exclusive Sigil of the Warblade.
# Keep the station and acquisition alternatives independent of this dependency.
WARBLADE_SIGIL_RECIPES = {
    "Docent of the Warblade's Reflection": 685123,
    "Heavy Armor of the Warblade's Reflection": 685226,
    "Light Armor of the Warblade's Reflection": 685449,
    "Medium Armor of the Warblade's Reflection": 685466,
    "Outfit of the Warblade's Reflection": 685488,
    "Robe of the Warblade's Reflection": 685527,
    "Reflection of the Warblade": 634179,
}


def apply(variants, item_meta, pack_mapping, set_recipes, quest_corrections=None):
    quest_corrections = quest_corrections or {}
    upgraded_states = []
    classified = {}
    for v in variants:
        if v.get("upgraded_from"):
            upgraded_states.append(v)
            continue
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
                if place in RAID_SOURCES:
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
        elif (name == "Dinosaur Bone Armor" and v.get("source") == "dino_crafting_blank"
              and v.get("slot") == "Armor" and v.get("minimum_level") == 31):
            # Synthetic armor family. All represented blanks drop from the raid chests.
            routes.add("raid")
        elif name in WARBLADE_SIGIL_RECIPES:
            # Structural refresh can legitimately update the item URL and its revision
            # together. Require review of this independent recipe before publishing.
            meta = item_meta.get(name) or {}
            if (meta.get("revid") != WARBLADE_SIGIL_RECIPES[name]
                    or meta.get("quests") != ["Ritual Table"]
                    or v.get("location_quest") != "Ritual Table"):
                raise ValueError(f"{name}: review the required Warblade Sigil acquisition receipt")
            routes.add("raid")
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
                if source in RAID_SOURCES or cataclysmic:
                    routes.add("raid")
                elif source in SEASONAL_SOURCES or (source == "Timeline Fragment Exchange" and name in TIMELINE_REWARDS):
                    routes.add("event")
        if routes:
            v["acquisition_routes"] = sorted(routes)
            classified[name] = v["acquisition_routes"]

    # A fixed upgrade needs its base item. Resolve after all base routes are known.
    for state in upgraded_states:
        routes = classified.get(state["upgraded_from"]["item"])
        if routes:
            state["acquisition_routes"] = list(routes)
