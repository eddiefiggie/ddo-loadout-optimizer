"""Revision-bound literal Wiki item fields previously retained in the fallback."""

from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote

from src import charged_absorption

SHARD = Path(__file__).resolve().parents[1] / "data" / "seed" / "compendium"
RECEIPTS = SHARD / "literal_item_grants.json"
DIRECT_DR = "direct_item_damage_reduction"
DIRECT_PASSIVE = "direct_item_passive_values"
DIRECT_ACTIVATION = "direct_item_manual_activations"
DIRECT_FLAGS = "direct_item_literal_flags"
CARRIERS = frozenset(("activated_prefix_rows", "armor_effect_prefixes", "item_occurrence_prefixes",
                      "ordered_numeric_category_rows", "passive_item_prefix_rows", DIRECT_DR, DIRECT_PASSIVE, DIRECT_ACTIVATION, DIRECT_FLAGS))
TYPES = {"Insightful": "Insight", "Quality": "Quality", "Exceptional": "Exceptional"}
TYPED = re.compile(r"(Insightful|Quality|Exceptional) (.+) \+([1-9][0-9]*)")
# The item-page enchantment tooltip and clicky category separately identify each
# manual use and bind all charge fields without changing the public Bool grant.
JERKY_CLICKIES = {
    "Pouch of Jerky": (634005, 3, 10, "activated_prefix_rows", None, False),
    "Epic Pouch of Jerky": (630278, 5, 30, "activated_prefix_rows", None, False),
    "Legendary Pouch of Jerky": (632707, 5, 30, "activated_prefix_rows", 5, True),
    "Legendary Unkor's Cleaver": (645952, 3, 10, "passive_item_prefix_rows", 3, False),
}
JERKY_CATEGORY = "/page/Category:Jerky_clicky_items"
LESSER_MAXIMIZE_CATEGORY = "/page/Category:Lesser_Maximize_clicky_items"
LESSER_MAXIMIZE_TEXT = "Lesser Maximize — 5 Charges"
LESSER_MAXIMIZE_PROOF = dict(category=LESSER_MAXIMIZE_CATEGORY, charges=5,
                            uses_per_day=5, caster_level=12)
LESSER_MAXIMIZE_DAGGERS = {
    "Legendary Ornamented Dagger (level 32)": (718274, 32, "Spell Lore +12"),
    "Legendary Ornamented Dagger (level 36)": (716978, 36, "Spell Lore +14"),
}
DAGGER_MAXIMIZE_TEXT = "Lesser Maximize — 3 Charges"
DAGGER_MAXIMIZE_PROOF = dict(category=LESSER_MAXIMIZE_CATEGORY, charges=3,
                            uses_per_day=3, caster_level=12)


# These reviewed item revisions print the same charge line and clicky
# category independently. The adjacent forge marker is a separate occurrence.
_SHADOW_PHASE_REVISIONS = {"Shadowscale Docent": 687524, "Shadowscale Outfit": 708532,
                           "Shadowscale Robe": 708683}
_SHADOW_PHASE_TEXT = "Shadow Phase — 3 Charges (Recharged/Day:3)"
_SHADOW_PHASE_PROOF = dict(category="/page/Category:Shadow_Phase_clicky_items",
                           charges=3, recharge_per_day=3, caster_level=30,
                           tooltip="Shadow PhaseShadow PhaseCaster level: 30Charges: 3 (3/day)")


# The base Deific Diadem's nested upgrade is not a second base effect.
_HEIGHTEN_CLICKIES = {"Deific Diadem": (690596, 13, 3),
                     "Epic Deific Diadem": (690645, 26, 5)}


_MARSHREED_CAMOUFLAGE = {"Marshreed Cloak": (633433, 3, 10),
                        "Legendary Marshreed Cloak": (632597, 30, 30)}


_TRAGEDY_CLICKIES = {"Mask of Tragedy": (633437, 4, 3, 7, None),
                    "Legendary Mask of Tragedy": (632599, 30, 5, 30, 5)}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


@lru_cache(maxsize=None)
def _rows(path):
    return json.loads(path.read_bytes())["records"]


# Each exact retained source licenses only this printed passive.
_DIRECT_PASSIVE_FIELDS = {
    # Independently sourced fixed carriers; preserve the already-sourced nearby effects.
    'Legendary Official Kobold Union Buckle': (685405, 3, 'Carrying Capacity +15', 'Carrying Capacity +15Carrying Capacity +15: You gain a +15 Enhancement Bonus to Carrying Capacity, increasing your Carrying Capacity as if you had an additional +15 Strength.', {'name': 'Carrying Capacity', 'type': 'Enhancement', 'value': '15'}),
    'Seal of House Avithoul': (677131, 3, 'Improved Deception', 'Improved DeceptionImproved Deception: This item makes your weapons hard to focus upon and thus provides a +5 enhancement bonus to Bluff checks. In addition, while using this item your weapons have a chance to envelop the target in darkness, making them vulnerable to sneak attacks for a short time.', {'name': 'Improved Deception', 'type': 'Enhancement', 'value': '5'}),
    # Each variant explicitly limits this Enhancement bonus to carrying capacity.
    "Packrat's Rat Pack": (685489, 4, 'Carrying Capacity +5', 'Carrying Capacity +5Carrying Capacity +5: You gain a +5 Enhancement Bonus to Carrying Capacity, increasing your Carrying Capacity as if you had an additional +5 Strength.', {'name': 'Carrying Capacity', 'type': 'Enhancement', 'value': '5'}),
    "Legendary Packrat's Rat Pack": (685411, 4, 'Carrying Capacity +15', 'Carrying Capacity +15Carrying Capacity +15: You gain a +15 Enhancement Bonus to Carrying Capacity, increasing your Carrying Capacity as if you had an additional +15 Strength.', {'name': 'Carrying Capacity', 'type': 'Enhancement', 'value': '15'}),
    'Black Pearl Ring': (628574, 1, 'Frozen Depths Lore +22%', 'Frozen Depths Lore +22: Passive: Your Negative, Poison and Cold spells gain a +22% Equipment bonus to their chance to critical hit.', {'name': 'Frozen Depths Lore', 'type': 'Equipment', 'value': '22'}),
    'Slice': (671155, 4, '+5 Enhancement Bonus',
        '+5 Enhancement Bonus: +5 enhancement bonus to attack and damage rolls.', {'name': 'Enhancement Bonus (Weapon)', 'type': 'Enhancement', 'value': '+5'}),
    'Vestments of the Sun Soul': (708529, 1, 'Resistance +6',
        'Resistance +6: Passive: +6 Resistance bonus to Fortitude, Reflex, and Will Saving Throws.', {'name': 'Resistance', 'type': 'Resistance', 'value': '6'}),
    'Goggles of the Inquisition': (631188, 1, 'Intimidate +5',
        'Intimidate +5: Passive: +5 Competence bonus to the Intimidate skill.', {'name': 'Intimidate', 'type': 'Competence', 'value': '5'}),
    # Both variants independently state +5 enhancement Bluff; the existing proc is not scored.
    'Sunken Obscurity': (672483, 3, "Improved Deception", 'Improved DeceptionImproved Deception: This item makes your weapons hard to focus upon and thus provides a +5 enhancement bonus to Bluff checks. In addition, while using this item your weapons have a chance to envelop the target in darkness, making them vulnerable to sneak attacks for a short time.', {'name': 'Improved Deception', 'type': 'Enhancement', 'value': '5'}),
    'Legendary Sunken Obscurity': (672470, 3, "Improved Deception", 'Improved DeceptionImproved Deception: This item makes your weapons hard to focus upon and thus provides a +5 enhancement bonus to Bluff checks. In addition, while using this item your weapons have a chance to envelop the target in darkness, making them vulnerable to sneak attacks for a short time.', {'name': 'Improved Deception', 'type': 'Enhancement', 'value': '5'}),
    # Preserve the printed rank; fixed_power converts it to +20 SP after assembly.
    'Necromantic Robe': (708622, 2, 'Power II',
        'Power II: Passive: +20 Enhancement Bonus to Spell Points. (If you have Sorcerer or Favored Soul levels, you gain additional spell points proportionate to the ratio of those levels to other classes)', {'name': 'Power', 'type': 'Enhancement', 'value': '2'}),
    'Faedark Faerielights': (686467, 2, 'Quality Wizardry +67',
        'Quality Wizardry +67: +67 Quality bonus to spell points.', {'name': 'Wizardry', 'type': 'Quality', 'value': '67'}),
    'Jeweled Cloak (level 12)': (650013, 0, 'Competence Elemental Resistance - 5',
        'Competence Elemental Resistance - 5: This item provides a +5 Competence bonus to your Acid, Cold, Fire, and Electrical resistances.', {'name': 'Elemental Resistance', 'type': 'Competence', 'value': '5'}),
    "Daggertooth's Belt (level 12)": (641402, 1, 'Constitution +4',
        'This item gives the wearer improved health, granting a +4 Enhancement bonus to Constitution.', {'name': 'Constitution', 'type': 'Enhancement', 'value': '4'}),
    'Fanged Gloves': (630728, 1, 'Strength +6',
        ' Strength +6: This item gives the wearer the power of Ogre Strength, granting a +6 Enhancement bonus to Strength.', {'name': 'Strength', 'type': 'Enhancement', 'value': '6'}),
    'Arcane Goggles': (628287, 0, 'Concentration +3',
        'Passive: +3 Competence bonus to the Concentration skill.', {'name': 'Concentration', 'type': 'Competence', 'value': '3'}),
    "Gloves of Titan's Grip": (631143, 1, 'Strength +6',
        'This item gives the wearer the power of Ogre Strength, granting a +6 Enhancement bonus to Strength.', {'name': 'Strength', 'type': 'Enhancement', 'value': '6'}),
    'Legendary Cavernous Chill': (707457, 2, 'Wizardry +319',
        '+319 Enhancement bonus to spell points.', {'name': 'Wizardry', 'type': 'Enhancement', 'value': '319'}),
}


_DIRECT_PASSIVE_FIELDS_BY_POSITION = {
    # #911 receipt 8195062165. Untyped preserves #1429's historical ASF encoding.
    ('Fanged Gloves', 0): (630728, 0, 'Lesser Arcane Casting Dexterity',
        'Lesser Arcane Casting Dexterity: This ability reduces the arcane spell failure chance by -5%.',
        {'name': 'Arcane Casting Dexterity', 'type': 'Untyped', 'value': '5'}),
    # #911, 8138663103. The two hovers state different types despite the shared Inherent label.
    ("The Turmoil Within (level 25)", 3): (
        699746, 3, "Inherent Acid Resistance - 5",
        "Inherent Acid Resistance - 5Inherent Acid Resistance - 5: This item provides a +5 Competence bonus to your Acid resistance.",
        {"name": "Acid Resistance", "type": "Competence", "value": "5"}),
    ("The Turmoil Within (level 25)", 4): (
        699746, 4, "Inherent Acid Resistance - 10",
        "Inherent Acid Resistance - 10Inherent Acid Resistance - 10: This item provides a +10 Insight bonus to your Acid resistance.",
        {"name": "Acid Resistance", "type": "Insight", "value": "10"}),
    # Armor-only Max Dex Bonus, excluding tower shields.
    ("Daggertooth's Belt (level 23)", 0): (629299, 0, 'Armor Mastery +3', ' Armor Mastery +3 Armor Mastery +3: Passive: +3 Enhancement bonus to the Max Dex Bonus of your equipped light, medium, or heavy armor.  This benefit does not apply to the Max Dex Bonus of a Tower Shield.', {'name': 'Armor Mastery', 'type': 'Enhancement', 'value': '3'}),
    ("Daggertooth's Belt (level 24)", 0): (641405, 0, 'Armor Mastery +3', ' Armor Mastery +3 Armor Mastery +3: Passive: +3 Enhancement bonus to the Max Dex Bonus of your equipped light, medium, or heavy armor.  This benefit does not apply to the Max Dex Bonus of a Tower Shield.', {'name': 'Armor Mastery', 'type': 'Enhancement', 'value': '3'}),
    ("Daggertooth's Belt (level 13)", 0): (641403, 0, 'Armor Mastery +2', ' Armor Mastery +2 Armor Mastery +2: Passive: +2 Enhancement bonus to the Max Dex Bonus of your equipped light, medium, or heavy armor.  This benefit does not apply to the Max Dex Bonus of a Tower Shield.', {'name': 'Armor Mastery', 'type': 'Enhancement', 'value': '2'}),
    ("Daggertooth's Belt (level 14)", 0): (641404, 0, 'Armor Mastery +2', ' Armor Mastery +2 Armor Mastery +2: Passive: +2 Enhancement bonus to the Max Dex Bonus of your equipped light, medium, or heavy armor.  This benefit does not apply to the Max Dex Bonus of a Tower Shield.', {'name': 'Armor Mastery', 'type': 'Enhancement', 'value': '2'}),
    ("Daggertooth's Belt (level 12)", 0): (641402, 0, 'Armor Mastery +2', ' Armor Mastery +2 Armor Mastery +2: Passive: +2 Enhancement bonus to the Max Dex Bonus of your equipped light, medium, or heavy armor.  This benefit does not apply to the Max Dex Bonus of a Tower Shield.', {'name': 'Armor Mastery', 'type': 'Enhancement', 'value': '2'}),
    ("Daggertooth's Belt (level 25)", 0): (641406, 0, 'Armor Mastery +4', ' Armor Mastery +4 Armor Mastery +4: Passive: +4 Enhancement bonus to the Max Dex Bonus of your equipped light, medium, or heavy armor.  This benefit does not apply to the Max Dex Bonus of a Tower Shield.', {'name': 'Armor Mastery', 'type': 'Enhancement', 'value': '4'}),
    ("Guardian's Girdle (level 26)", 1): (649947, 1, 'Lightning Guard VII', 'Lightning Guard VIILightning Guard VII: When Hit in Melee: Deals 7 to 28 Electric damage to your attacker.', {'name': 'Lightning Guard', 'value': '7'}),
    ('Conduit of the Soul', 0): (629110, 0, 'Lesser Divine Augmentation IX', 'Lesser Divine Augmentation IX Divine Augmentation IX: This item increases your caster level when casting first through ninth level Divine spells by one.', {'name': 'Lesser Divine Augmentation', 'value': '9'}),
    ("Ik'thanor's Signet Ring", 1): (664079, 1, 'Lesser Divine Augmentation IX', 'Lesser Divine Augmentation IX Divine Augmentation IX: This item increases your caster level when casting first through ninth level Divine spells by one.', {'name': 'Lesser Divine Augmentation', 'value': '9'}),
    ('Legendary The Cold of Night', 4): (633070, 4, 'Improved Cold Augmentation IX', 'Improved Cold Augmentation IX Cold Augmentation IX: This item increases your caster level when casting  ninth level or lower spells that produce cold effects by three.', {'name': 'Improved Cold Augmentation', 'value': '9'}),
    ('Legendary The Dragon Dagger', 4): (718182, 4, "Dragon's Edge 7", "Dragon's Edge 7Dragon's Edge 7: +23% Enhancement bonus to bypass enemy Fortification. On Crit: 7d8 Bleeding Damage to those that are vulnerable to it.", {'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '7'}),
    ('Hallowsphere', 3): (631350, 3, 'Illusory Death 1', 'Illusory Death 1Illusory Death 1: Increases your caster level when casting illusion and necromancy spells by 1.', {'name': 'Illusory Death', 'value': '1'}),
    ('Legendary Hallowsphere', 3): (632425, 3, 'Illusory Death 3', 'Illusory Death 3Illusory Death 3: Increases your caster level when casting illusion and necromancy spells by 3.', {'name': 'Illusory Death', 'value': '3'}),
    ('Abyssal Arbalest', 4): (700102, 4, 'Vampirism 1', 'Vampirism 1Vampirism 1: This weapon thirsts for the blood of your enemies, healing you for +1d2 hit points with each hit.Note: internal cooldown of 1 second.', {'name': 'Vampirism', 'type': 'Bool', 'value': 1}),
    ('Dark Star of the Deep', 4): (707037, 4, 'Vampirism 1', 'Vampirism 1Vampirism 1: This weapon thirsts for the blood of your enemies, healing you for +1d2 hit points with each hit.Note: internal cooldown of 1 second.', {'name': 'Vampirism', 'type': 'Bool', 'value': 1}),
    ('Brightgaze', 3): (691049, 3, 'Radiant Glory 2', 'Radiant Glory 2Radiant Glory 2: On Harmful Spellcast: Do an additional 2d62 to 12 Light damage. This effect scales with Light Spell Power. Cooldown: 1 second.', {'name': 'Radiant Glory', 'value': '2'}),
    ('Lantern Ring', 2): (693982, 2, 'Radiant Glory 2', 'Radiant Glory 2Radiant Glory 2: On Harmful Spellcast: Do an additional 2d62 to 12 Light damage. This effect scales with Light Spell Power. Cooldown: 1 second.', {'name': 'Radiant Glory', 'value': '2'}),
    ('Antithesis', 4): (708653, 4, 'Ice Guard II', 'Ice Guard IIIce Guard II: When Hit in Melee: Deals 2 to 8 Cold damage to your attacker.', {'name': 'Ice Guard', 'value': '2'}),
    ('Frozen Plate', 4): (708371, 4, 'Ice Guard II', 'Ice Guard IIIce Guard II: When Hit in Melee: Deals 2 to 8 Cold damage to your attacker.', {'name': 'Ice Guard', 'value': '2'}),
    ("Page Regalia: Divinity's Hand", 1): (691073, 1, 'Purifying Flame Lore +23%', 'Purifying Flame Lore +23%Purifying Flame Lore +23: Passive: Your Fire and Light spells gain a +23% Equipment bonus to their chance to critical hit.', {'name': 'Purifying Flame Lore', 'type': 'Equipment', 'value': '23'}),
    ('Staff of Irian', 3): (690675, 3, 'Purifying Flame Lore +21%', 'Purifying Flame Lore +21%Purifying Flame Lore +21: Passive: Your Fire and Light spells gain a 21% Equipment bonus to their chance to critical hit.', {'name': 'Purifying Flame Lore', 'type': 'Equipment', 'value': '21'}),
    ("Legendary Slave Master's Staff", 6): (690661, 6, 'Elemental Resonance +142', 'Elemental Resonance +142Elemental Resonance +142: Passive: +142 Equipment bonus to Acid, Fire, Electric and Cold Spell Power.', {'name': 'Elemental Resonance', 'type': 'Equipment', 'value': '142'}),
    ('Infused Chaos Docent', 1): (687196, 1, 'Lesser Evocation Augmentation IX', 'Lesser Evocation Augmentation IX Evocation Augmentation IX: This item increases your caster level when casting  ninth level or lower evocation spells by one.', {'name': 'Lesser Evocation Augmentation', 'value': '9'}),
    ('Infused Chaosrobe', 1): (708654, 1, 'Lesser Evocation Augmentation IX', 'Lesser Evocation Augmentation IX Evocation Augmentation IX: This item increases your caster level when casting  ninth level or lower evocation spells by one.', {'name': 'Lesser Evocation Augmentation', 'value': '9'}),
    ('Perfected Salt-Pearl Ring', 5): (691050, 5, 'Anthem Melody: La Victoria!', 'Anthem Melody: La Victoria!Anthem Melody: La Victoria!: Sing the anthem of your heart! Your Inspire Courage grants you and your allies +1 additional attack, damage, saves versus Fear, and +3 additional Universal Spell Power.', {'name': 'Anthem Melody: La Victoria!', 'type': 'Bool', 'value': 1}),
    ('Syne, the Way of the Melody', 1): (691393, 1, 'Anthem Melody: La Victoria!', 'Anthem Melody: La Victoria!Anthem Melody: La Victoria!: Sing the anthem of your heart! Your Inspire Courage grants you and your allies +1 additional attack, damage, saves versus Fear, and +3 additional Universal Spell Power.', {'name': 'Anthem Melody: La Victoria!', 'type': 'Bool', 'value': 1}),
    ('Purple Dragon Gauntlets', 3): (634071, 3, "Knight's Loyalty", "Knight's LoyaltyKnight's Loyalty: When all three items from the set are equipped, you will gain a +3 artifact bonus to your To-Hit and Damage rolls, and a +3 Insight bonus to Natural Armor.", {'name': "Knight's Loyalty", 'type': 'Bool', 'value': 1}),
    ('Purple Dragon Helm', 3): (634072, 3, "Knight's Loyalty", "Knight's LoyaltyKnight's Loyalty: When all three items from the set are equipped, you will gain a +3 artifact bonus to your To-Hit and Damage rolls, and a +3 Insight bonus to Natural Armor.", {'name': "Knight's Loyalty", 'type': 'Bool', 'value': 1}),
    ('Poison-Tipped Crossbow', 1): (666311, 1, 'Poison', 'PoisonPoison: This weapon is dripping with poison. It deals an additional 1d61 to 6 poison damage on a successful hit.', {'name': 'Poison', 'type': 'Bool', 'value': 1}),
    ('Scorpion Tail Shortbow', 1): (634518, 1, 'Poison', 'PoisonPoison: This weapon is dripping with poison. It deals an additional 1d61 to 6 poison damage on a successful hit.', {'name': 'Poison', 'type': 'Bool', 'value': 1}),
    ('Rose Colored Goggles', 0): (722359, 0, 'Echoes of 2006: Take a trip into the past!', 'Echoes of 2006: Take a trip into the past!', {'name': 'Echoes of 2006: Take a trip into the past!', 'type': 'Bool', 'value': 1}),
    ("Arlyn's Staff", 2): (628309, 2, 'Force', 'ForceForce: This weapon is humming with magical force. It deals an additional 1d61 to 6 force damage on a successful hit.', {'name': 'Force', 'type': 'Bool', 'value': 1}),
    ('Maul of Might', 1): (633452, 1, 'Force', 'ForceForce: This weapon is humming with magical force. It deals an additional 1d61 to 6 force damage on a successful hit.', {'name': 'Force', 'type': 'Bool', 'value': 1}),
    ("Min's Handwraps", 0): (741905, 0, 'Minor Flaming', 'Minor FlamingMinor Flaming: This weapon is sheathed in fire. A flaming weapon deals an extra 1d41 to 4 fire damage on a successful hit.', {'name': 'Minor Flaming', 'type': 'Bool', 'value': 1}),
    ('Cloak of the Crownblade', 1): (685088, 1, 'Distant Incite +23', ' Distant Incite +23 Distant Incite +23: +23% bonus to increased threat generation from ranged damage', {'name': 'Distant Incite', 'value': '23'}),
    ('Legendary Cloak of the Crownblade', 1): (685292, 1, 'Distant Incite +44', ' Distant Incite +44 Distant Incite +44: +44% bonus to increased threat generation from ranged damage', {'name': 'Distant Incite', 'value': '44'}),
    ('Epic Shard of Vollun', 4): (742569, 4, 'Hidden effect: Radiance Guard', 'Hidden effect: Radiance GuardRadiance Guard: This item is imbued with a brilliant, radiant power. When the wearer of this item is successfully attacked in melee, the attacker has a chance of being hit by 4d6 points of light damage and has a chance of being blinded.', {'name': 'Radiance Guard', 'type': 'Bool', 'value': 1}),
    ('Flametouched Fiddle', 0): (742800, 0, 'Inspiration of the Inferno', 'Inspiration of the InfernoInspiration of the Inferno: While this Fiddle is equipped, you will use it to perform your Bardic Music.', {'name': 'Inspiration of the Inferno', 'type': 'Bool', 'value': 1}),
    ('Legendary Shard of Vollun', 4): (632846, 4, 'Hidden effect: Radiance Guard', 'Hidden effect: Radiance GuardRadiance Guard: This item is imbued with a brilliant, radiant power. When the wearer of this item is successfully attacked in melee, the attacker has a chance of being hit by 4d6 points of light damage and has a chance of being blinded.', {'name': 'Radiance Guard', 'type': 'Bool', 'value': 1}),
    ("Hyrsam's Fiddle", 6): (631504, 6, 'Inspiration of the Inferno', 'Inspiration of the InfernoInspiration of the Inferno: While this Fiddle is equipped, you will use it to perform your Bardic Music.', {'name': 'Inspiration of the Inferno', 'type': 'Bool', 'value': 1}),
    ('Signet of the Shining Sun', 3): (634762, 3, "Amaunator's Blessing", "Amaunator's BlessingAmaunator's Blessing: When all three items from the set are equipped, you will gain a 10% Enhancement discount to the Spell Point cost of all your spells.", {'name': "Amaunator's Blessing", 'type': 'Bool', 'value': 1}),
    ('Symbol of the Shining Sun', 3): (635197, 3, "Amaunator's Blessing", "Amaunator's BlessingAmaunator's Blessing: When all three items from the set are equipped, you will gain a 10% Enhancement discount to the Spell Point cost of all your spells.", {'name': "Amaunator's Blessing", 'type': 'Bool', 'value': 1}),
    ('Purifying Quiver', 0): (634069, 0, 'Burning Ammunition - 1d2', 'Burning Ammunition - 1d2Burning Ammunition - 1d2: On Ranged Attack: 1d21 to 2 Fire damage.', {'name': 'Burning Ammunition - 1d2', 'type': 'Bool', 'value': 1}),
    ('Quivering Quiver', 0): (634101, 0, 'Arrow Spitting', 'Arrow SpittingArrow Spitting: While this item is equipped and an enemy hits you, there is a chance that this item will produce a stack of 20 arrows of a random type. Where exactly the arrows come from remains a mystery.', {'name': 'Arrow Spitting', 'type': 'Bool', 'value': 1}),
    ('Legendary Crocodile Maw', 3): (672375, 3, 'Lifedrinker', 'LifedrinkerLifedrinker: This weapon uses the power of water to draw out the life essence of its targets. On an attack roll of 20 which is confirmed as a critical hit, this power comes to the surface, granting 25 temporary hit points to the wielder and dealing 5d5+2025 to 45 damage to the target. Creatures with the Fire trait take double this damage instead.', {'name': 'Lifedrinker', 'type': 'Bool', 'value': 1}),
    ('Boots of the Woodsman', 3): (628684, 3, "Woodsman's Guile", "Woodsman's GuileWoodsman's Guile: When all three items from the set are equipped, you will gain a +4 bonus to your To-Hit and +6 bonus to your Damage on any attack that would be considered a Sneak Attack.", {'name': "Woodsman's Guile", 'type': 'Bool', 'value': 1}),
    ('Battleworn Shield of Cyre', 1): (628499, 1, 'Darkwood', 'DarkwoodDarkwood: Darkwood is an unusually light and hardy type of wood. It is half the weight of normal wood, but +1 hardness. Armor check penalty reduced by 2.', {'name': 'Darkwood', 'type': 'Bool', 'value': 1}),
    ('Docent of Blood', 1): (684569, 1, 'Blood', 'BloodBlood: This Docent converts a portion of the wood and metal structure of the Warforged to living flesh. The Warforged will benefit more from positive energy healing such as cure spells and potions (+20 Positive Healing Amplification) but will also be more subject to critical hits (-10% fortification).', {'name': 'Blood', 'type': 'Bool', 'value': 1}),
    ("Doctor Lifestone's Hunting Horn", 5): (720046, 5, 'Spell: Summon Raptor', "Spell: Summon RaptorSpell: Summon Raptor: Rawr I'm a raptor!(This enchantment has no effect.)", {'name': 'Spell: Summon Raptor', 'type': 'Bool', 'value': 1}),
    ('Drow Quarterstaff of the Weapon Master', 1): (693656, 1, 'Maiming', 'MaimingMaiming: This weapon has a twisted haft or grip and spikes along its blade, head, or point. Whenever you score a critical hit with this weapon it deals an amount of extra untyped damage depending on its critical multiplier: x2 - 1 to 6, x3 - 2 to 12, x4 - 3 to 18.', {'name': 'Maiming', 'type': 'Bool', 'value': 1}),
    ('Echo of the Wand of Orcus', 5): (714124, 5, "Orcus' Magic: Nightmares", "Orcus' Magic: NightmaresOrcus' Magic: Nightmares: The tremendous power of the Wand sits within this Echo. When you hit an enemy with an offensive spell, there is a small chance this power rises to the surface. When it does, if your target has fewer than 3,420 Hit Points, a burst of pure terror emanates from this weapon, snuffing out its life as if it were the subject of a Phantasmal Killer spell if it fails a DC 122 Will saving throw.If your target has above 3,420 Hit Points, they take 15d2015 to 300 Force damage.", {'name': "Orcus' Magic: Nightmares", 'type': 'Bool', 'value': 1}),
    ('Elyd Charm', 3): (629763, 3, 'Melody: Imperial Resonance', 'Melody: Imperial ResonanceMelody: Imperial Resonance: This powerful item is attuned to your ability to perform musical magic. If you have 15 or more bonus effective Bard levels from Feats, additional Bard songs, or enhancements, it provides 30 Exceptional Sonic Spell Power and 15% Exceptional Sonic Spell Lore.', {'name': 'Melody: Imperial Resonance', 'type': 'Bool', 'value': 1}),
    ('Legendary Stonework Beam', 1): (679865, 1, 'Percussive Maintenance 3', "Percussive Maintenance 3Percussive Maintenance 3: Each strike from this weapon vibrates with disruptive levels of energy, interrupting your target's concentration. This weapon's strikes deal 3 Wisdom damage on each hit.", {'name': 'Percussive Maintenance', 'type': 'Bool', 'value': 1}),
    ('Legendary Stygian Wrath', 5): (632998, 5, 'Sinister Chill', 'Sinister ChillSinister Chill: Whenever you cast a Negative or Cold spell, you gain +50 Temporary Spell Points that last for 30 seconds. This can only trigger once every 45 seconds.', {'name': 'Sinister Chill', 'type': 'Bool', 'value': 1}),
    ("Malchor's Undersun Goggles", 0): (633394, 0, 'Undersun', 'UndersunUndersun: While this item is equipped in areas with Underdark radiation, your sight is augmented to allow you to discern your surroundings even with little or no light.', {'name': 'Undersun', 'type': 'Bool', 'value': 1}),
    ('Omniscience', 1): (633814, 1, 'Exceptional Resistance +2 (Reflex)', 'Exceptional Resistance +2 (Reflex)Exceptional Resistance +2 (Reflex): Passive: +2 bonus to Reflex saves that stacks with all other bonuses except Exceptional Resistance +2 (Reflex)', {'name': 'Resistance +2 (Reflex)', 'type': 'Bool', 'value': 1}),
    ('The Cleaving Claw', 1): (678377, 1, 'Murderous Edge', 'Murderous EdgeMurderous Edge: On hit: 16d6 Slashing Damage. This item is considered Metalline, bypassing all kinds of material damage resistance.', {'name': 'Murderous Edge', 'type': 'Bool', 'value': 1}),
    ("The Shadow Lord's Arcana", 5): (714344, 5, "Graz'zt's Magic: Trap the Soul", "Graz'zt's Magic: Trap the SoulGraz'zt's Magic: Trap the Soul: This weapon stores the innate magic of the Dark Prince. When you hit an enemy with an offensive spell, this power occasionally comes to the surface, sucking out the life force of an enemy with Hit Points less than 3,420 and imprisoning the essence of their body and soul in a gem if they fail a DC 122 Will saving throw.", {'name': "Graz'zt's Magic: Trap the Soul", 'type': 'Bool', 'value': 1}),
    ('Sun Blade', 2): (695256, 2, '+2 vs Evil', '+2 vs Evil+2 vs Evil: Grants an additional +2 enhancement bonus to attack chance against evil creatures.', {'name': '+2 vs Evil', 'type': 'Bool', 'value': 1}),
    ('Tainted Helm of Mystery', 1): (635245, 1, 'A Mysterious Effect', 'A Mysterious Effect - can be any one of these 4 sets:\n Dexterity +3 Dexterity +3: This item makes the wearer more nimble and dexterous, granting a +3 Enhancement bonus to Dexterity. and  Resistance +3 Resistance +3: Passive: +3 Resistance bonus to Fortitude, Reflex, and Will Saving Throws.\n Charisma +3 Charisma +3: This item makes the wearer have more flair, granting a +3 Enhancement bonus to Charisma. and Fortification  +75%Fortification  +75%: +75% Enhancement bonus to reduced chance of taking critical damage on a critical hit.\n Strength +3 Strength +3: This item gives the wearer the power of Ogre Strength, granting a +3 Enhancement bonus to Strength. and Protection +3Protection +3: Passive: +3 Deflection bonus to Armor Class.\n Constitution +3 Constitution +3: This item gives the wearer improved health, granting a +3 Enhancement bonus to Constitution. and  Spell Penetration I Spell Penetration I: Passive: +1 Equipment bonus to Spell Penetration checks.', {'name': 'A Mysterious Effect', 'type': 'Bool', 'value': 1}),
    ('Treason', 3): (677097, 3, 'Treason', 'TreasonTreason: This item reduces the threat generated by melee damage by 20%.', {'name': 'Treason', 'type': 'Bool', 'value': 1}),
    ("Toven's Hammer", 5): (695815, 5, 'Missing Parts', 'Missing Parts', {'name': 'Missing Parts', 'type': 'Bool', 'value': 1}),
    ('Spear of the Mournlands', 0): (690183, 0, "If your character's deity is the Lord of Blades", "If your character's deity is the Lord of Blades:\nFavor of the Lord of BladesFavor of the Lord of Blades: As you hold this spear in your hands, a steely voice echoes in your mind...My faithful child of the Creation Forge, you may wield this spear as if it were your own. With this weapon, I grant you my blessing.(This item counts as a Favored weapon.)", {'name': "If your character's deity is the Lord of Blades", 'type': 'Bool', 'value': 1}),
    ('Dull Dagger', 3): (713099, 3, 'If equipped on a character with Follower of the Blood of Vol', "If equipped on a character with Follower of the Blood of Vol:\nLesser Favor of the Lady VolLesser Favor of the Lady Vol: I will reward your faith.(This temporary enchantment allows this weapon to be upgraded into Keeper of the Crimson Covenant - see that item's page for details. It will be lost if this item is equipped on a character without Follower of the Blood of Vol.)", {'name': 'If equipped on a character with Follower of the Blood of Vol', 'type': 'Bool', 'value': 1}),
    ('Ring of Lies', 6): (722364, 6, 'Hidden Effect: Increases spellcasting, melee, and ranged threat by 15%✔', 'Hidden Effect: Increases spellcasting, melee, and ranged threat by 15%✔', {'name': 'Increases spellcasting, melee, and ranged threat by 15%✔', 'type': 'Bool', 'value': 1}),
    ('Enchanted Chocolates by Fabiano & Zelda', 0): (742413, 0, "Dark Chocolate 'Magma' Truffle (Lasting Haste, 3 minutes)", "Dark Chocolate 'Magma' Truffle (Lasting Haste, 3 minutes)", {'name': "Dark Chocolate 'Magma' Truffle (Lasting Haste, 3 minutes)", 'type': 'Bool', 'value': 1}),
    ('Enchanted Chocolates by Fabiano & Zelda', 1): (742413, 1, 'Nut-hull Toffee Surprise (Lasting Stoneskin, CL 10, 10 minutes)', 'Nut-hull Toffee Surprise (Lasting Stoneskin, CL 10, 10 minutes)', {'name': 'Nut-hull Toffee Surprise (Lasting Stoneskin, CL 10, 10 minutes)', 'type': 'Bool', 'value': 1}),
    ('Enchanted Chocolates by Fabiano & Zelda', 2): (742413, 2, "Choco-Bacon-Berry Dream Bar (Lasting Bear's Endurance and Lasting Bear's Stamina, 1 hour)", "Choco-Bacon-Berry Dream Bar (Lasting Bear's Endurance and Lasting Bear's Stamina, 1 hour)", {'name': "Choco-Bacon-Berry Dream Bar (Lasting Bear's Endurance and Lasting Bear's Stamina, 1 hour)", 'type': 'Bool', 'value': 1}),
    ('Cranium Cracker', 1): (723978, 1, 'Lesser Elemental Bane', "Lesser Elemental BaneLesser Elemental Bane: A bane weapon excels at attacking one type or subtype of creature. Against Elementals, this weapon's effective enhancement bonus is +1 better than its normal enhancement bonus. It deals an extra 1 to 6 points of damage against the foe.", {'name': 'Lesser Elemental Bane', 'type': 'Bool', 'value': 1}),
    ('Cranium Cracker', 3): (723978, 3, 'Hardened Spikes', 'Hardened SpikesHardened Spikes: The sharp, hardened spikes on this item deal an additional 4d6 Piercing damage when used to strike an enemy.', {'name': 'Hardened Spikes', 'type': 'Bool', 'value': 1}),
    ('Epic Cranium Cracker', 1): (723977, 1, 'Greater Elemental Bane', "Greater Elemental BaneGreater Elemental Bane: A bane weapon excels at attacking one type or subtype of creature. Against Elementals, this weapon's effective enhancement bonus is +4 better than its normal enhancement bonus. It deals an extra 3 to 18 points of damage against the foe.", {'name': 'Greater Elemental Bane', 'type': 'Bool', 'value': 1}),
    ('Epic Cranium Cracker', 3): (723977, 3, 'Hardened Spikes', 'Hardened SpikesHardened Spikes: The sharp, hardened spikes on this item deal an additional 4d6 Piercing damage when used to strike an enemy.', {'name': 'Hardened Spikes', 'type': 'Bool', 'value': 1}),
    ("Chieftain's Spear", 1): (742155, 1, 'Bleed', 'BleedBleed: This weapon is cruelly sharp and will do an additional 1d81 to 8 damage to targets that are vulnerable to bleeding.', {'name': 'Bleed', 'type': 'Bool', 'value': 1}),
    ("Chieftain's Spear", 3): (742155, 3, 'Puncturing', 'PuncturingPuncturing: Critical hits by this weapon deal an extra 1d61 to 6 points of Constitution damage from blood loss.', {'name': 'Puncturing', 'type': 'Bool', 'value': 1}),
    ("Archivist's Goggles", 0): (741882, 0, 'Concentration +3', 'Concentration +3Concentration +3: Passive: +3 Competence bonus to the Concentration skill.', {'name': 'Concentration', 'type': 'Competence', 'value': '3'}),
    ("Archivist's Goggles", 1): (741882, 1, 'Power I', 'Power IPower I: Passive: +10 Enhancement Bonus to Spell Points. (If you have Sorcerer or Favored Soul levels, you gain additional spell points proportionate to the ratio of those levels to other classes)', {'name': 'Power', 'type': 'Enhancement', 'value': '1'}),
    ('Moldy Longbow', 0): (743880, 0, 'Starter', 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.', {'name': 'Starter', 'type': 'Bool', 'value': 1}),
    ('Jolly Roger Bomb', 0): (743117, 0, 'Special: Casts Slay Living at caster level 10.', 'Special: Casts Slay Living at caster level 10.', {'name': 'Special: Casts Slay Living at caster level 10.', 'type': 'Bool', 'value': 1}),
    ('Greater Vial of Seafog', 0): (742911, 0, 'Special: Casts Solid Fog at caster level 10.', 'Special: Casts Solid Fog at caster level 10.', {'name': 'Special: Casts Solid Fog at caster level 10.', 'type': 'Bool', 'value': 1}),
    ('Runed Ogre Femur', 1): (744139, 1, 'Anti-Magic Runes', 'Anti-Magic RunesAnti-Magic Runes: The runes inscribed on this weapon activate on a critical hit and attempt to suppress the spell casting abilities of the target. The target must make a DC 20 Fortitude save or be unable to cast spells for 18 seconds.', {'name': 'Anti-Magic Runes', 'type': 'Bool', 'value': 1}),
    ('Savage Sword', 1): (744150, 1, 'Enfeebling', 'EnfeeblingEnfeebling: Critical hits by this weapon deal an extra 1d61 to 6 points of Strength damage.', {'name': 'Enfeebling', 'type': 'Bool', 'value': 1}),
    ('+1 Starter Longbow', 2): (741913, 2, 'Starter', 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.', {'name': 'Starter', 'type': 'Bool', 'value': 1}),
    ('Ember Longbow', 2): (742407, 2, 'Starter', 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.', {'name': 'Starter', 'type': 'Bool', 'value': 1}),
    ('Faedark Faerielights', 1): (686467, 1, 'Illusory Death 3', 'Illusory Death 3Illusory Death 3: Increases your caster level when casting illusion and necromancy spells by 3.', {'name': 'Illusory Death', 'value': '3'}),
    ("Legendary Tailara's Wraps", 4): (683276, 4, "Dragon's Edge 7", "Dragon's Edge 7Dragon's Edge 7: +23% Enhancement bonus to bypass enemy Fortification. On Crit: 7d8 Bleeding Damage to those that are vulnerable to it.", {'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '7'}),
    ("Tailara's Wraps", 6): (683275, 6, "Dragon's Edge 3", "Dragon's Edge 3Dragon's Edge 3: +9% Enhancement bonus to bypass enemy Fortification. On Crit: 3d8 Bleeding Damage to those that are vulnerable to it.", {'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '3'}),
    ("Legendary Drysvayla's Razor", 4): (683735, 4, "Dragon's Edge 7", "Dragon's Edge 7Dragon's Edge 7: +23% Enhancement bonus to bypass enemy Fortification. On Crit: 7d8 Bleeding Damage to those that are vulnerable to it.", {'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '7'}),
    ("Drysvayla's Razor", 4): (683734, 4, "Dragon's Edge 2", "Dragon's Edge 2Dragon's Edge 2: +8% Enhancement bonus to bypass enemy Fortification. On Crit: 2d8 Bleeding Damage to those that are vulnerable to it.", {'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '2'}),
    ('Legendary Burning Blade of Estelar', 4): (683341, 4, "Dragon's Edge 7", "Dragon's Edge 7Dragon's Edge 7: +23% Enhancement bonus to bypass enemy Fortification. On Crit: 7d8 Bleeding Damage to those that are vulnerable to it.", {'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '7'}),
    ('Burning Blade of Estelar', 4): (682900, 4, "Dragon's Edge 2", "Dragon's Edge 2Dragon's Edge 2: +8% Enhancement bonus to bypass enemy Fortification. On Crit: 2d8 Bleeding Damage to those that are vulnerable to it.", {'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '2'}),
    ('Mantle of the Deep', 2): (690655, 2, 'Feather Falling', 'Feather FallingFeather Falling: This item is engraved with feathers and bestows a powerful magical effect. Whenever the wearer begins to fall from any height, this effect slows the descent dramatically, causing the wearer to fall like a feather.', {'name': 'Feather Falling', 'type': 'Bool', 'value': 1}),
    ('Official Kobold Union Buckle', 0): (685479, 0, 'Speed +15%', ' Speed +15% Speed +15%: +15% enhancement bonus to movement speed, 5% bonus to attack speed.', {'name': 'Speed', 'type': 'Enhancement', 'value': '15'}),
    ("Legendary Baron Aubrecker's Family Amulet", 0): (689834, 0, 'Power in Pact +3', ' Power in Pact +3 Power in Pact +3: You gain a +3 Enhancement bonus to Pact Dice.', {'name': 'Power in Pact', 'type': 'Enhancement', 'value': '3'}),
    ("Baron Aubrecker's Family Amulet", 0): (691087, 0, 'Power in Pact +1', ' Power in Pact +1 Power in Pact +1: You gain a +1 Enhancement bonus to Pact Dice.', {'name': 'Power in Pact', 'type': 'Enhancement', 'value': '1'}),
    ('Legendary Purple Chiton Pouch', 0): (707321, 0, 'Power in Pact +3', ' Power in Pact +3 Power in Pact +3: You gain a +3 Enhancement bonus to Pact Dice.', {'name': 'Power in Pact', 'type': 'Enhancement', 'value': '3'}),
    ('Legendary Spectre Deflector (level 36)', 1): (722691, 1, 'Protection from Evil +7', 'Protection from Evil +7Protection from Evil +7: You have a +7 Deflection bonus to AC, and a +7 Resistance bonus to Saves vs Evil Monsters.', {'name': 'Protection from Evil', 'type': 'Deflection', 'value': '7'}),
    ('Scales of Demogorgon', 5): (699161, 5, 'Smoke Screen +21%', 'Smoke Screen +21%Smoke Screen +21%: +21% Enhancement bonus to Concealment Percentage.', {'name': 'Smoke Screen', 'type': 'Enhancement', 'value': '21'}),
    ('Legendary Spectre Deflector (level 32)', 1): (722690, 1, 'Protection from Evil +6', 'Protection from Evil +6Protection from Evil +6: You have a +6 Deflection bonus to AC, and a +6 Resistance bonus to Saves vs Evil Monsters.', {'name': 'Protection from Evil', 'type': 'Deflection', 'value': '6'}),
    ('Legendary Goristro-Hide Bracers', 2): (707400, 2, 'Smoke Screen +39%', 'Smoke Screen +39%Smoke Screen +39%: +39% Enhancement bonus to Concealment Percentage.', {'name': 'Smoke Screen', 'type': 'Enhancement', 'value': '39'}),
    ('Legendary Scales of Demogorgon', 5): (699722, 5, 'Smoke Screen +39%', 'Smoke Screen +39%Smoke Screen +39%: +39% Enhancement bonus to Concealment Percentage.', {'name': 'Smoke Screen', 'type': 'Enhancement', 'value': '39'}),
    ('The Legendary Willbreaker', 3): (713490, 3, 'Critical Bewildering 3', 'Critical Bewildering 3Critical Bewildering 3: This deadly weapon saps the willpower and sense from your enemies, dealing 3 Wisdom damage on each critical hit.', {'name': 'Critical Bewildering', 'value': '3'}),
    ('The Legendary Willbreaker', 4): (713490, 4, 'Bewildering 3', 'Bewildering 3Bewildering 3: This weapon saps the willpower and sense from your enemies, dealing 3 Wisdom damage on each hit.', {'name': 'Bewildering', 'type': 'Bool', 'value': 1}),
    ('Goristro-Hide Bracers', 2): (707422, 2, 'Smoke Screen +21%', 'Smoke Screen +21%Smoke Screen +21%: +21% Enhancement bonus to Concealment Percentage.', {'name': 'Smoke Screen', 'type': 'Enhancement', 'value': '21'}),
    ('Rune-Sigiled Belt', 3): (634406, 3, 'Protection from Evil +2', 'Protection from Evil +2Protection from Evil +2: You have a +2 Deflection bonus to AC, and a +2 Resistance bonus to Saves vs Evil Monsters.', {'name': 'Protection from Evil', 'type': 'Deflection', 'value': '2'}),
    ('Legendary Rune-Sigiled Belt', 3): (632804, 3, 'Protection from Evil +6', 'Protection from Evil +6Protection from Evil +6: You have a +6 Deflection bonus to AC, and a +6 Resistance bonus to Saves vs Evil Monsters.', {'name': 'Protection from Evil', 'type': 'Deflection', 'value': '6'}),
    ('Icon of Mielikki', 3): (685236, 3, 'Protection from Evil +1', 'Protection from Evil +1Protection from Evil +1: You have a +1 Deflection bonus to AC, and a +1 Resistance bonus to Saves vs Evil Monsters.', {'name': 'Protection from Evil', 'type': 'Deflection', 'value': '1'}),
    ('Epic Icon of Mielikki', 3): (685172, 3, 'Protection from Evil +5', 'Protection from Evil +5Protection from Evil +5: You have a +5 Deflection bonus to AC, and a +5 Resistance bonus to Saves vs Evil Monsters.', {'name': 'Protection from Evil', 'type': 'Deflection', 'value': '5'}),
    ('Legendary Cavernous Chill', 0): (707457, 0, 'Ice Intensity +24%', ' Ice Intensity +24% Ice Intensity +24%: +24% Enhancement bonus to critical damage with Cold spells.', {'name': 'Ice Intensity', 'type': 'Enhancement', 'value': '24'}),
    ('Ruler of Ruin', 0): (707445, 0, 'Kinetic Intensity +12%',
                            ' Kinetic Intensity +12% Kinetic Intensity +12%: +12% Enhancement bonus to critical damage with Force and Physical spells.',
                            {'name': 'Kinetic Intensity', 'type': 'Enhancement', 'value': '12'}),
    ('Minotaur Calling Horn', 0): (707453, 0, 'Sonic Intensity +12%', ' Sonic Intensity +12% Sonic Intensity +12%: +12% Enhancement bonus to critical damage with Sonic spells.', {'name': 'Sonic Intensity', 'type': 'Enhancement', 'value': '12'}),
    ('Lightning Soles', 0): (707450, 0, 'Lightning Intensity +12%', ' Lightning Intensity +12% Lightning Intensity +12%: +12% Enhancement bonus to critical damage with Electric spells.', {'name': 'Lightning Intensity', 'type': 'Enhancement', 'value': '12'}),
    ("Mad Angels' Manacles", 0): (707448, 0, 'Radiance Intensity +12%', ' Radiance Intensity +12% Radiance Intensity +12%: +12% Enhancement bonus to critical damage with Light and Alignment spells.', {'name': 'Radiance Intensity', 'type': 'Enhancement', 'value': '12'}),
    ('Legendary Cracked Symbol of Lolth', 0): (707449, 0, 'Void Intensity +24%', ' Void Intensity +24% Void Intensity +24%: +24% Enhancement bonus to critical damage with Negative and Poison spells.', {'name': 'Void Intensity', 'type': 'Enhancement', 'value': '24'}),
    ("Legendary Karazikar's Cube", 0): (711509, 0, 'Repair Intensity +24%', ' Repair Intensity +24% Repair Intensity +24%: +24% Enhancement bonus to critical damage with Repair and Rust spells.', {'name': 'Repair Intensity', 'type': 'Enhancement', 'value': '24'}),
    ('Sceptre of the Oozing Hunger', 5): (703490, 5, 'Acid Intensity +12%', ' Acid Intensity +12% Acid Intensity +12%: +12% Enhancement bonus to critical damage with Acid spells.', {'name': 'Acid Intensity', 'type': 'Enhancement', 'value': '12'}),
    ('Legendary Sceptre of the Oozing Hunger', 6): (703495, 6, 'Acid Intensity +25%', ' Acid Intensity +25% Acid Intensity +25%: +25% Enhancement bonus to critical damage with Acid spells.', {'name': 'Acid Intensity', 'type': 'Enhancement', 'value': '25'}),
    ("Muck's Ascension", 3): (701975, 3, 'Acid Intensity +13%', ' Acid Intensity +13% Acid Intensity +13%: +13% Enhancement bonus to critical damage with Acid spells.', {'name': 'Acid Intensity', 'type': 'Enhancement', 'value': '13'}),
    ("Legendary Muck's Ascension", 3): (701999, 3, 'Acid Intensity +25%', ' Acid Intensity +25% Acid Intensity +25%: +25% Enhancement bonus to critical damage with Acid spells.', {'name': 'Acid Intensity', 'type': 'Enhancement', 'value': '25'}),
    ('Jellysight', 0): (707455, 0, 'Acid Intensity +12%', ' Acid Intensity +12% Acid Intensity +12%: +12% Enhancement bonus to critical damage with Acid spells.', {'name': 'Acid Intensity', 'type': 'Enhancement', 'value': '12'}),
    ('Legendary Jellysight', 0): (707452, 0, 'Acid Intensity +24%', ' Acid Intensity +24% Acid Intensity +24%: +24% Enhancement bonus to critical damage with Acid spells.', {'name': 'Acid Intensity', 'type': 'Enhancement', 'value': '24'}),
    ('Dream Visor (level 24)', 0): (649050, 0, 'Dream Vision +4', 'Dream Vision +4Dream Vision +4: Passive: +4 Competence bonus to Attack and Damage rolls.  your melee and ranged attacks are also able to bypass the miss chance for attacking Incorporeal enemies as if they had Ghost Touch.', {'name': 'Dream Vision', 'type': 'Competence', 'value': '4'}),
    ('Dream Visor (level 25)', 0): (649069, 0, 'Dream Vision +5', 'Dream Vision +5Dream Vision +5: Passive: +5 Competence bonus to Attack and Damage rolls.  your melee and ranged attacks are also able to bypass the miss chance for attacking Incorporeal enemies as if they had Ghost Touch.', {'name': 'Dream Vision', 'type': 'Competence', 'value': '5'}),
    ('Dream Visor (level 14)', 0): (649045, 0, 'Dream Vision +2', 'Dream Vision +2Dream Vision +2: Passive: +2 Competence bonus to Attack and Damage rolls.  your melee and ranged attacks are also able to bypass the miss chance for attacking Incorporeal enemies as if they had Ghost Touch.', {'name': 'Dream Vision', 'type': 'Competence', 'value': '2'}),
    ('Dream Visor (level 23)', 0): (649066, 0, 'Dream Vision +3', 'Dream Vision +3Dream Vision +3: Passive: +3 Competence bonus to Attack and Damage rolls.  your melee and ranged attacks are also able to bypass the miss chance for attacking Incorporeal enemies as if they had Ghost Touch.', {'name': 'Dream Vision', 'type': 'Competence', 'value': '3'}),
    ('Dream Visor (level 12)', 0): (649061, 0, 'Dream Vision +1', 'Dream Vision +1Dream Vision +1: Passive: +1 Competence bonus to Attack and Damage rolls.  your melee and ranged attacks are also able to bypass the miss chance for attacking Incorporeal enemies as if they had Ghost Touch.', {'name': 'Dream Vision', 'type': 'Competence', 'value': '1'}),
    ('Dream Visor (level 13)', 0): (649052, 0, 'Dream Vision +1', 'Dream Vision +1Dream Vision +1: Passive: +1 Competence bonus to Attack and Damage rolls.  your melee and ranged attacks are also able to bypass the miss chance for attacking Incorporeal enemies as if they had Ghost Touch.', {'name': 'Dream Vision', 'type': 'Competence', 'value': '1'}),
    ('Divine Artillery', 2): (666220, 2, 'Eldritch III', 'Eldritch IIIEldritch III: On Hit: 3d43 to 12 Force Damage.', {'name': 'Eldritch', 'value': '3'}),
    ('Epic Divine Artillery', 2): (666232, 2, 'Eldritch VI', 'Eldritch VIEldritch VI: On Hit: 6d46 to 24 Force Damage.', {'name': 'Eldritch', 'value': '6'}),
    ('+1 Starter Heavy Mace', 1): (627668, 1, '+1 Enhancement Bonus', '+1 Enhancement Bonus+1 Enhancement Bonus: +1 enhancement bonus to attack and damage rolls.', {'name': 'Enhancement Bonus (Weapon)', 'type': 'Enhancement', 'value': '+1'}),
    ('Helm of the Artblade', 0): (685230, 0, 'Power of Creeping Dust +87', 'Power of Creeping Dust +87Power of Creeping Dust +87: Passive: +87 Equipment bonus to Cold and Acid Power.', {'name': 'Power of Creeping Dust', 'type': 'Equipment', 'value': '87'}),
    ('Legendary Helm of the Artblade', 0): (685368, 0, 'Power of Creeping Dust +156', 'Power of Creeping Dust +156Power of Creeping Dust +156: Passive: +156 Equipment bonus to Cold and Acid Power.', {'name': 'Power of Creeping Dust', 'type': 'Equipment', 'value': '156'}),
    ('Creeping Dust Conduit', 3): (689887, 3, 'Power of Creeping Dust +94', 'Power of Creeping Dust +94Power of Creeping Dust +94: Passive: +94 Equipment bonus to Cold and Acid Power.', {'name': 'Power of Creeping Dust', 'type': 'Equipment', 'value': '94'}),
    ('Legendary Creeping Dust Conduit', 3): (688276, 3, 'Power of Creeping Dust +142', 'Power of Creeping Dust +142Power of Creeping Dust +142: Passive: +142 Equipment bonus to Cold and Acid Power.', {'name': 'Power of Creeping Dust', 'type': 'Equipment', 'value': '142'}),
    ('Staff of the Demonic Resurrector', 3): (699660, 3, 'Blighted Lore +13%', 'Blighted Lore +13%Blighted Lore +13: Passive: Your Acid, Negative, Poison and Evil spells gain a 13% Equipment bonus to their chance to critical hit.', {'name': 'Blighted Lore', 'type': 'Equipment', 'value': '13'}),
    ('Legendary Staff of the Demonic Resurrector', 3): (700285, 3, 'Blighted Lore +25%', 'Blighted Lore +25%Blighted Lore +25: Passive: Your Acid, Negative, Poison and Evil spells gain a 25% Equipment bonus to their chance to critical hit.', {'name': 'Blighted Lore', 'type': 'Equipment', 'value': '25'}),
    ('Ring of Waterbreathing', 1): (741890, 1, 'Starter', 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.', {'name': 'Starter', 'type': 'Bool', 'value': 1}),
    ('Flame Blade (level 10)', 4): (742747, 4, 'Incineration', 'IncinerationIncineration: This weapon stores the power of a raging inferno deep within. Occasionally, this destructive power comes to the surface, devastating enemies with massive fire damage.', {'name': 'Incineration', 'type': 'Bool', 'value': 1}),
    ('Flame Blade (level 15)', 4): (742748, 4, 'Incineration', 'IncinerationIncineration: This weapon stores the power of a raging inferno deep within. Occasionally, this destructive power comes to the surface, devastating enemies with massive fire damage.', {'name': 'Incineration', 'type': 'Bool', 'value': 1}),
    ('Flame Blade (level 15)', 5): (742748, 5, 'Blinding Embers', ' Blinding Embers Blinding Embers: This weapon sheds tiny embers that can impair a creatures sight. If you roll a 20 when attacking and confirm the critical hit, the target will become blinded by a burst of fiery sparks.', {'name': 'Blinding Embers', 'type': 'Bool', 'value': 1}),
    ('Flame Blade (level 20)', 4): (742749, 4, 'Overwhelming Incineration', 'Overwhelming IncinerationOverwhelming Incineration: This weapon stores the power of a raging inferno deep within. Occasionally, this destructive power comes to the surface, devastating enemies with overwhelming fire damage.', {'name': 'Overwhelming Incineration', 'type': 'Bool', 'value': 1}),
    ('Flame Blade (level 20)', 5): (742749, 5, 'Blinding Embers', ' Blinding Embers Blinding Embers: This weapon sheds tiny embers that can impair a creatures sight. If you roll a 20 when attacking and confirm the critical hit, the target will become blinded by a burst of fiery sparks.', {'name': 'Blinding Embers', 'type': 'Bool', 'value': 1}),
    ('Flame Blade (level 25)', 4): (742750, 4, 'Overwhelming Incineration', 'Overwhelming IncinerationOverwhelming Incineration: This weapon stores the power of a raging inferno deep within. Occasionally, this destructive power comes to the surface, devastating enemies with overwhelming fire damage.', {'name': 'Overwhelming Incineration', 'type': 'Bool', 'value': 1}),
    ('Flame Blade (level 25)', 5): (742750, 5, 'Blinding Embers', ' Blinding Embers Blinding Embers: This weapon sheds tiny embers that can impair a creatures sight. If you roll a 20 when attacking and confirm the critical hit, the target will become blinded by a burst of fiery sparks.', {'name': 'Blinding Embers', 'type': 'Bool', 'value': 1}),
    ('Flame Blade (level 30)', 4): (742751, 4, 'Overwhelming Incineration', 'Overwhelming IncinerationOverwhelming Incineration: This weapon stores the power of a raging inferno deep within. Occasionally, this destructive power comes to the surface, devastating enemies with overwhelming fire damage.', {'name': 'Overwhelming Incineration', 'type': 'Bool', 'value': 1}),
    ('Flame Blade (level 30)', 5): (742751, 5, 'Legendary Blinding Embers', 'Legendary Blinding EmbersLegendary Blinding Embers: This weapon sheds tiny embers that can impair a creatures sight. If you roll a 20 when attacking and confirm the critical hit, the target will become blinded by a burst of fiery sparks.', {'name': 'Legendary Blinding Embers', 'type': 'Bool', 'value': 1}),
    ("Apprentice's Robe", 0): (741897, 0, 'Concentration +1', 'Concentration +1Concentration +1: Passive: +1 Competence bonus to the Concentration skill.', {'name': 'Concentration', 'type': 'Competence', 'value': '1'}),
    ("Apprentice's Robe", 2): (741897, 2, 'Starter', 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.', {'name': 'Starter', 'type': 'Bool', 'value': 1}),
    ('+1 Starter Shortbow', 1): (741918, 1, 'Starter', 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.', {'name': 'Starter', 'type': 'Bool', 'value': 1}),
    ('Battleworn Shield', 1): (741895, 1, 'Starter', 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.', {'name': 'Starter', 'type': 'Bool', 'value': 1}),
    ('Claws of Phinorae', 2): (683319, 2, 'Corroding 7', 'Corroding 7Corroding 7: This effect causes the edges of this weapon to drip with acid, dealing 7d6 Acid damage on each critical hit.', {'name': 'Corroding', 'value': '7'}),
    ('Claws of Phinorae', 4): (683319, 4, "Dragon's Edge 3", "Dragon's Edge 3Dragon's Edge 3: +9% Enhancement bonus to bypass enemy Fortification. On Crit: 3d8 Bleeding Damage to those that are vulnerable to it.", {'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '3'}),
    ('Legendary Claws of Phinorae', 2): (683321, 2, 'Corroding 16', 'Corroding 16Corroding 16: This effect causes the edges of this weapon to drip with acid, dealing 16d6 Acid damage on each critical hit.', {'name': 'Corroding', 'value': '16'}),
    ('Legendary Claws of Phinorae', 4): (683321, 4, "Dragon's Edge 7", "Dragon's Edge 7Dragon's Edge 7: +23% Enhancement bonus to bypass enemy Fortification. On Crit: 7d8 Bleeding Damage to those that are vulnerable to it.", {'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '7'}),
    ('Robe of Insight', 4): (708651, 4, 'Quality\xa0Armor Bonus +2', 'Quality\xa0Armor Bonus +2Quality\xa0Armor Bonus +2: This item surrounds the wearer with an invisible but tangible field of force, granting +2 armor bonus to AC, just as though he were wearing armor.', {'name': 'Armor Class', 'type': 'Quality', 'value': '2'}),
    ('Epic Robe of Insight', 4): (630345, 4, 'Quality\xa0Armor Bonus +4', 'Quality\xa0Armor Bonus +4Quality\xa0Armor Bonus +4: This item surrounds the wearer with an invisible but tangible field of force, granting +4 armor bonus to AC, just as though he were wearing armor.', {'name': 'Armor Class', 'type': 'Quality', 'value': '4'}),
    ('Giantcraft Docent', 0): (668404, 0, 'Armor Bonus +5', 'Armor Bonus +5Armor Bonus +5: This item surrounds the wearer with an invisible but tangible field of force, granting +5 armor bonus to AC, just as though he were wearing armor.', {'name': 'Armor Class', 'type': 'Armor', 'value': '5'}),
    ("Legendary Karissa's Goggles", 2): (685377, 2, 'Improved Deception +21', 'Improved Deception +21Improved Deception: This item makes your weapons hard to focus upon and thus provides a +21 enhancement bonus to Bluff checks. In addition, while using this item your weapons have a chance to envelop the target in darkness, making them vulnerable to sneak attacks for a short time.', {'name': 'Improved Deception', 'type': 'Enhancement', 'value': '21'}),
    ("Karissa's Goggles", 2): (685240, 2, 'Improved Deception +7', 'Improved Deception +7Improved Deception: This item makes your weapons hard to focus upon and thus provides a +7 enhancement bonus to Bluff checks. In addition, while using this item your weapons have a chance to envelop the target in darkness, making them vulnerable to sneak attacks for a short time.', {'name': 'Improved Deception', 'type': 'Enhancement', 'value': '7'}),
    ('Legendary Duskbone Ring', 3): (632143, 3, 'Hardened Exterior 2', 'Hardened Exterior 2Hardened Exterior 2: You gain a +2 profane bonus to AC.', {'name': 'Hardened Exterior', 'type': 'Profane', 'value': '2'}),
    ('Duskbone Ring', 3): (629682, 3, 'Hardened Exterior 2', 'Hardened Exterior 2Hardened Exterior 2: You gain a +2 profane bonus to AC.', {'name': 'Hardened Exterior', 'type': 'Profane', 'value': '2'}),
    ('Lesser Bold Trinket', 1): (633209, 1, 'Damage Bonus +1', 'Damage Bonus +1Damage Bonus +1: Provides a +1 competence bonus to damage.', {'name': 'Deadly', 'type': 'Competence', 'value': '1'}),
    ('Greater Bold Trinket', 1): (631232, 1, 'Damage Bonus +1', 'Damage Bonus +1Damage Bonus +1: Provides a +1 competence bonus to damage.', {'name': 'Deadly', 'type': 'Competence', 'value': '1'}),
    ("Molb's Fist", 2): (633513, 2, 'Ice Lore III', 'Ice Lore IIIIce Lore III: Passive: Your Cold spells gain a 13% Equipment bonus to their chance to critical hit.', {'name': 'Cold Lore', 'type': 'Equipment', 'value': '3'}),
    ('Draconic Necklace', 1): (629595, 1, 'Constitution +6', ' Constitution +6 Constitution +6: This item gives the wearer improved health, granting a +6 Enhancement bonus to Constitution.', {'name': 'Constitution', 'type': 'Enhancement', 'value': '6'}),
    ('Epic Cavalry Plate (legacy) (level 20)', 5): (708416, 5, 'Resistance +5', ' Resistance +5 Resistance +5: Passive: +5 Resistance bonus to Fortitude, Reflex, and Will Saving Throws.', {'name': 'Resistance', 'type': 'Resistance', 'value': '5'}),
    ('Cavalry Plate (legacy) (level 16)', 5): (708410, 5, 'Resistance +4', ' Resistance +4 Resistance +4: Passive: +4 Resistance bonus to Fortitude, Reflex, and Will Saving Throws.', {'name': 'Resistance', 'type': 'Resistance', 'value': '4'}),
    ('Arcane Goggles', 1): (628287, 1, 'Power I', 'Power IPower I: Passive: +10 Enhancement Bonus to Spell Points. (If you have Sorcerer or Favored Soul levels, you gain additional spell points proportionate to the ratio of those levels to other classes)', {'name': 'Power', 'type': 'Enhancement', 'value': '1'}),
    ("Witchdoctor's Mantle", 1): (635841, 1, 'Power II', 'Power IIPower II: Passive: +20 Enhancement Bonus to Spell Points. (If you have Sorcerer or Favored Soul levels, you gain additional spell points proportionate to the ratio of those levels to other classes)', {'name': 'Power', 'type': 'Enhancement', 'value': '2'}),
    ("Crystallized Widow's Eye", 0): (629265, 0, 'Power X', 'Power XPower X: Passive: +100 Enhancement Bonus to Spell Points. (If you have Sorcerer or Favored Soul levels, you gain additional spell points proportionate to the ratio of those levels to other classes)', {'name': 'Power', 'type': 'Enhancement', 'value': '10'}),
    ('Intricate Lenses', 0): (631572, 0, 'Intelligence +6', " Intelligence +6 Intelligence +6: This item focuses the power of the wearer's mind, granting a +6 Enhancement bonus to Intelligence.", {'name': 'Intelligence', 'type': 'Enhancement', 'value': '6'}),
    ('Tattered Gloves', 0): (635252, 0, 'Power II', 'Power IIPower II: Passive: +20 Enhancement Bonus to Spell Points. (If you have Sorcerer or Favored Soul levels, you gain additional spell points proportionate to the ratio of those levels to other classes)', {'name': 'Power', 'type': 'Enhancement', 'value': '2'}),
    ('Tattered Gloves', 1): (635252, 1, 'Fire Lore II', 'Fire Lore IIFire Lore II: Passive: Your Fire spells gain a 12% Equipment bonus to their chance to critical hit.', {'name': 'Fire Lore', 'type': 'Equipment', 'value': '2'}),
    ("Lindal's Mighty Belt", 0): (633258, 0, 'Extra Lay on Hands +3', 'Extra Lay on Hands +3Extra Lay on Hands +3: You have +3 Lay on Hands charges.', {'name': 'Extra Lay on Hands', 'value': '3'}),
}


def literal_grant(text, kind):
    if kind == "lesser_maximize_clicky":
        if text not in (LESSER_MAXIMIZE_TEXT, DAGGER_MAXIMIZE_TEXT):
            raise ValueError("Wiki Lesser Maximize must explicitly state the reviewed charge count")
        return dict(name="Lesser Maximize clicky", type="Bool", value=1)
    if kind == "jerky_clicky":
        if not isinstance(text, str) or not re.fullmatch(r"Jerky — [1-9][0-9]* Charges(?: \(Recharged/Day:[1-9][0-9]*\))?", text):
            raise ValueError("Wiki Jerky must explicitly state its printed charge count")
        return dict(name="Jerky clicky", type="Bool", value=1)
    if kind == "presence":
        if not isinstance(text, str) or not text or text.strip() != text:
            raise ValueError("Invalid exact presence label")
        return dict(name=text, type="Bool", value=1)
    if kind == "damage_reduction":
        match = re.fullmatch(r"DR ([1-9][0-9]*)/(-|Piercing|Chaotic|Evil|Adamantine|Bludgeoning|Lawful)",
                             text) if isinstance(text, str) else None
        if not match:
            raise ValueError("Wiki DR must explicitly state one reviewed qualifier and amount")
        amount, qualifier = match.groups()
        return dict(name="DR", type=qualifier, value=amount)
    hit = TYPED.fullmatch(text) if kind == "numeric" and isinstance(text, str) else None
    if not hit:
        raise ValueError("Wiki text must explicitly state the type and positive value")
    printed_type, stat, magnitude = hit.groups()
    return dict(name=stat, type=TYPES[printed_type], value=magnitude)


# Host-specific printed labels differ from the Insight type in the item harvest.
# Revision, intake index, typed index, printed index (None if unobserved), stat, value.
_INSIGHT_FIELDS = {
    "Adamantine Cloak of the Wolf": (628152, 0, 0, 0, "Seeker", 5),
    "Mithral Cloak of the Wolf": (633509, 0, 0, 0, "Seeker", 4),
    "Iron Cloak of the Wolf": (631587, 0, 0, 0, "Seeker", 3),
    "Barnacled Buckler": (628429, 0, 1, 2, "Elemental Resistance", 10),
    "Epic Chain of Conviction": (684804, 0, 3, 4, "Elemental Resistance", 10),
    "Epic Death's Rampart": (684797, 0, 3, 4, "Elemental Resistance", 10),
    "Jeweled Cloak (level 23)": (650027, 0, 0, 0, "Elemental Resistance", 10),
    "Jeweled Cloak (level 24)": (650021, 0, 0, 0, "Elemental Resistance", 10),
    "Helm of the Warblade": (685233, 1, 1, 3, "Seeker", 3),
    "Legendary Helm of the Warblade": (685371, 1, 1, 3, "Seeker", 5),
    "Slice": (671155, 0, 2, 2, "Seeker", 3),
    "Horseshoe Crab Shield (level 26)": (700838, 0, 3, None, "Seeker", 5),
    "Jeweled Cloak (level 25)": (649321, 0, 0, None, "Elemental Resistance", 10),
}


def _restore_insight(name, proof, out):
    """Reconstruct the engraved intake once, before the existing typed overlay."""
    revision, raw, typed, printed, stat, value = _INSIGHT_FIELDS[name]
    receipt = _rows(SHARD / "wiki_item_affixes.json")[name]
    if stat == "Seeker":
        engraved = "Exceptional"
        tooltip = (f"Exceptional Seeker +{value}: Provides a +{value} Insight bonus to confirm critical hits, "
                   f"and a +{value} Insight bonus to critical hit damage (before multipliers are applied).")
    else:
        engraved = "Competence"
        tooltip = ("Competence Elemental Resistance - 10: This item provides a +10 Insight bonus "
                   "to your Acid, Cold, Fire, and Electrical resistances.")
    expected = dict(raw=raw, typed_index=typed, printed_index=printed,
                    tooltip=tooltip, typed_sha256=digest(receipt))
    if (proof["revision"] != revision or receipt["revid"] != revision
            or proof.get("insight") != expected or typed >= len(receipt["affixes"])
            or receipt["affixes"][typed] != [stat, "Insight", value]
            or type(receipt["affixes"][typed][2]) is not int
            or raw > len(out) or any(a["name"] == stat for a in out)):
        raise ValueError(f"{name}: changed Insight receipt, scope or ownership")
    out.insert(raw, dict(name=stat, type=engraved, value=str(value)))


# #911 observations 8100681046 and 8101849393. The typed harvest omits
# these ranks. Bind its neighboring grants and the existing carrier separately.
_METAMAGIC_HOSTS = {
    # revision, ML, slot, type, quest, printed index, feat, magnitude
    "Acidic Insignia": (628144, 27, "Trinket", "Trinket items", "Riding the Storm Out", 1, "Intensify", 2),
    "Elder's Focus": (629716, 7, "Necklace", "Neck items", "The Last Stand", 0, "Extend", 1),
    "Attunement's Gaze": (691213, 29, "Goggles", "Eye items", "Project Nemesis", 2, "Embolden", 2),
    # #911 direct observations 8102413779, 8102708159 and 8103863369.
    "Bolt Insignia": (628652, 27, "Trinket", "Trinket items", "Riding the Storm Out", 1, "Intensify", 2),
    "Flame Insignia": (630877, 27, "Trinket", "Trinket items", "Riding the Storm Out", 1, "Intensify", 2),
    "Glacial Insignia": (631097, 27, "Trinket", "Trinket items", "Riding the Storm Out", 1, "Intensify", 2),
    "Bluescale Guides": (628648, 27, "Gloves", "Hand items", "Riding the Storm Out", 0, "Embolden", 2),
    "Legendary Night Hag's Heartstone": (691068, 31, "Trinket", "Trinket items", "Siegebreaker", 3, "Embolden", 2),
    # #911 Extend receipts 8105447671, 8105833329 and 8106250263.
    "Ring of the Black Abishai": (690556, 5, "Ring", "Finger items", "The Chronoscope", 3, "Extend", 1),
    "Epic Ring of the Black Abishai": (690516, 20, "Ring", "Finger items", "Epic Crafting", 3, "Extend", 2),
    "Legendary Ring of the Black Abishai": (690537, 30, "Ring", "Finger items", "The Chronoscope (Legendary)", 3, "Extend", 2),
    "Epic Elder's Focus": (690949, 20, "Necklace", "Neck items", "Altar of Epic Rituals", 3, "Extend", 2),
    "Intricate Lenses": (631572, 15, "Goggles", "Eye items", "Advance to level 15", 1, "Extend", 2),
}


def _restore_metamagic(item, meta, proof):
    name = item["name"]
    rev, ml, slot, kind, quest, pos, feat, amount = _METAMAGIC_HOSTS[name]
    title = "Item:" + name.replace(" ", "_").replace("'", "%27")
    stat = "Efficient Metamagic - " + feat
    label = stat + (" I" if amount == 1 else " II")
    typed = _rows(SHARD / "wiki_item_affixes.json")[name]
    expected = dict(
        source_revision_url=f"https://ddowiki.com/index.php?title={title}&oldid={rev}",
        raw=0, printed_index=pos, printed=label, typed_index=None, typed_sha256=digest(typed),
        carrier=item.get("affix_carrier_source"),
        tooltip=f"{label}: The additional spell point cost for using the {feat} Metamagic feat is reduced by {amount} SP.",
        stated_bonus_type=None, discount_sp=amount,
        rule_revision=741329, rule_url="https://ddowiki.com/index.php?title=Efficient_Metamagic&oldid=741329",
        rule_effect=("The additional spell point cost for using the Metamagic feat is reduced by 1 SP "
                     "per magnitude (doubled for Maximize)."),
        stacking=("These effects stack with the similarly-named enhancements, but do not stack with like item "
                  "effects. i.e., Efficient Metamagic - Maximize I and Efficient Metamagic - Maximize II do not "
                  "stack, only the higher effect would apply."),
    )
    # The existing literal owner checks the separate Heighten tooltip.
    neighbors = [(o["table"], o["position"], o["raw"], o["printed"]) for o in proof["occurrences"]]
    required = [(DIRECT_FLAGS, 3, 1, "Improved Metamagic: Heighten")] if name == "Attunement's Gaze" else []
    if name == "Intricate Lenses":
        # Intelligence is already owned directly, without an affix carrier.
        if "affix_carrier_source" in item:
            raise ValueError(f"{name}: unexpected second carrier")
        required = [(DIRECT_PASSIVE, 0, 0, "Intelligence +6")]
        direct = _rows(SHARD / (DIRECT_PASSIVE + ".json"))[name]
        expected.update(carrier=DIRECT_PASSIVE + ":" + digest(direct),
                        race_required="Deep Gnome", binding="Bound to Character on Acquire",
                        acquisition="Advance to level 15 end reward", sentient_food=False)
    if (item["affixes"] or not expected["carrier"] or proof.get("metamagic") != expected
            or neighbors != required
            or (proof["revision"], proof["ml"], proof["slot"], proof["type"]) != (rev, ml, slot, kind)
            or proof["url"] != "/page/" + title or meta.get("quests") != [quest]
            or typed["revid"] != rev or any(a[0] == stat for a in typed["affixes"])):
        raise ValueError(f"{name}: changed metamagic field, rule or owner")
    # Enhancement is only the historical rank encoding. No bonus type is stated.
    return dict(name=stat, type="Enhancement", value=str(amount))


# #911 / 8141783671. Pin the complete ordered proof and separately the rendered
# evidence, including prior signatures. The set and category keep their own dates.
_RECERTIFIED = {
    'Flame Blade (level 10)': (
        DIRECT_PASSIVE,
        "79a2468afc97af96f2a6130dc0ecb3c7cd3c9bfbcd228895fc805aa668e9147f",
        "db07462b5e931155b488199f4dd93959fcd2dd00e1827f54506638645f92aa04",
    ),
    "Protector's Gloves": (
        DIRECT_DR,
        "e6a987571ef038b524f763c25bfd010b6f69fffaf78a3728c82c05ab10045aa8",
        "f6a03cab6e0bb1ae75ae1b649701bd6c06f60d85595ea93b8a38367e5c76aefe",
    ),
}


def _check_recertification(item, meta, proof, direct):
    name = item["name"]
    table, proof_hash, direct_hash = _RECERTIFIED[name]
    if digest(proof) != proof_hash or digest(direct) != direct_hash:
        raise ValueError(f"{name}: changed recertified field or historical evidence")
    revision = direct["revision"]
    typed = _rows(SHARD / "wiki_item_affixes.json")[name]
    prefix = _rows(SHARD / "passive_item_prefix_rows.json")[name]
    if (proof["occurrences"][0]["table"] != table
            or meta != dict(direct["prior_metadata"], revid=revision)
            or typed != dict(direct["prior_typed_affix_receipt"], revid=revision)
            or prefix != dict(direct["prior_passive_receipt"], item_revision=revision)
            or item.get("affix_carrier_source") != direct["current_affix_carrier"]
            or item.get("url_source") != direct["prior_url_source"]):
        raise ValueError(f"{name}: changed revision, neighbor or carrier")


# Numeric +N is duration, distinct from the weapon percentage branch (r673271).
# Bind the rendered facts, host, pre-existing carrier, typed grants and prefix.
# Untyped is the historical duration encoding, not a source claim about stacking.
_TENDON_DURATION = {
    'Legendary Wallwatch Circlet': (10, "216ac88041ed88487c522b19570aba3296739b7240319705f99fa1133a9533b2"),
    "Cloak of the Forest's Arrow": (6, "5490735f70c00d18101b7f1ef962e08023cf86fba04d39e76b1d167402685b44"),
    "Cloak of the Forest's Blade": (6, "3865412b5bbc7474233f17a5f101103f2fd03dc4c2b6ae659e4e30b62555fd1a"),
    "Legendary Cloak of the Forest's Arrow": (12, "3d3a2f71cb85a51e036624a61ba786b811df77aca6b2e604314c70680d07f4a6"),
    "Legendary Cloak of the Forest's Blade": (12, "00d7fa77e5f25356f07576633edb666188b973b174568cc2a57258d847cf27c9"),
    'Ludendorf Class Ring': (4, "c0ec063d6b90c3a7721b52e2e6a830e451bf8dc4b3809682e71b2f02fe77ff0e"),
    'Legendary Ludendorf Class Ring': (12, "0bcd9e8767e6c8b24a78ed850cb8423b2bd15a88998022fe7a66be81276c1dba"),
    'Memories of the Mighty': (3, "c901d0f49af799c4af8085caf21a8bb64c57a0a178be08b1afe421c7540f89ec"),
    'Epic Memories of the Mighty': (9, "72e6b99e0bec52700d072ba862be5500f7b9b4273b2457895bbe61ffc801252c"),
    "Bottle o' Rum": (4, "a522558ff8a2cb05bf6f5465e110eef6c533d361c329745a11b0ff4b1def42c4"),
    "Legendary Bottle o' Rum": (11, "39828e3605baf0346d23d60ac731b6b54b0cb339e3a758c21a2dae8fafa8457e"),
}


def _restore_tendon_duration(item, meta, proof):
    name = item["name"]
    seconds, expected = _TENDON_DURATION[name]
    typed = _rows(SHARD / "wiki_item_affixes.json")[name]
    prefix = _rows(SHARD / "passive_item_prefix_rows.json").get(name)
    field = proof.get("tendon_duration", {})
    if (digest([proof, meta, item, typed, prefix]) != expected
            or item["affixes"] or proof["occurrences"]
            or typed["revid"] != proof["revision"] or any(a[0] == "Tendon Slice" for a in typed["affixes"])
            or field["printed"] != f"Tendon Slice +{seconds}" or field["duration_seconds"] != seconds
            or (field["trigger"], field["chance_percent"], field["slow_percent"]) != ("on hit", 6, 50)):
        raise ValueError(f"{name}: changed numeric Tendon Slice source, scope or carrier")
    return dict(name="Tendon Slice", type="Untyped", value=str(field["duration_seconds"]))


# #911: bind each ordered rank receipt to the host, typed grants and prefix.
# Only the printed rank enters historical intake, as for Stone Wall. Physical
# DR, bypasses and highest-applicable scope are evidence, not scored grants.
_BLOCK_RANK_HOSTS = {
    "Kobold Admiral's Uniform": "45628b6c9a306e165fd725dcfc5f7bf598ae2f7527c916de8603c79ed53cd533",
    "Fencer's Garb": "c7bf309d1a56b39332fa576228246606d2fcf509e62e2af3089592e9c3362ab1",
    "Axe Bane": "051584ceb45a6fbd5024547348792d97e51386f5c24853e88935edc3a8812b4e",
    "Spear Bane": "f043d5013d96980ad9c24ac31c6cd1b6342f1e291e897896f0d45481eb267906",
    "Lost Docent of the Mastermind": "2e98e0c9c1dd36c6b39b04842179b1c4297a4df9861cac5d4c45b2d81a8c1303",
    "Stonedust Chain": "0fe926bcce0e6d988154e18058afc6ccf831a39d72bbd941330dc02d8ee5899b",
    "Stonedust Leather": "8d02792e63cb80cefcd17047399d820634f59416be311f878bf6a788465f82c1",
    "Spider Silk Robe": "3bc887e9540fc01f60eacdbe0ef167bc2a200d98a3450776a7d8e1ff348af26d",
    "Epic Silken Mail": "db1752315ae26352b6ca203d0824983d38403c8ad746770dcf3a97a59b56b5de",
    "Legendary Silken Mail": "fc8cdf51e76a2b035cf781706f5b6b0c77f4ad753b08ba5a55a4c61911ac311c",
    'Widow Weave Cloak': "70d50616576a589fa29c8e08e95028f46baf59853248b03d5e6241abf47ec38e",
    'The Falling Darkness': "59d2165235e92fb32ba3fe98062032798d12d1c5e3586e4d45d189b56d456436",
    "Furor's Hide": "524a1056fcbc03d36fedc53b21c6f0d9f630098a70b2b1a656aaa069674c7517",
    'Ring of the Mire': "90032248b446e09738b8dea7c98c192af76bc32fc015ec22df4a6bc466a03d51",
    'Epic Ring of the Mire': "478bae53ecef9874b75b72b353fd9cc98da29563be15a532dbb779b593d92121",
    'Bramble-Casters': "f3c121f7351ad479e203b8e8499e493a091f844b2d04bd0333b08d670a3b4fe2",
    'Epic Bramble-Casters': "c77068e5ea741f1721e7379d56fdf7046d1e5f26238c202b9def57001a097276",
    'Legendary Bramble-Casters': "4404fa03167ae357de16918f6dee5b96ecc433244fa7eba031fd4e5735702367",
    'Silken Mail': "aae8ad4dcdfa71af3f4f63c0aff6071f5eddfec49b703731ffac3da5b73e375c",
    "Guardian's Helmet (level 27)": "15f83aa85ac8e7439a6dc5c77eb4d05bce5cd7d2a180db3040fa0e63bbed2488",
    "Slave Master's Cloak": "7a3a5df57a9738a3a620e31305f92b1e65d7795701afe19ca0248bebe8dc65da",
    "Legendary Slave Master's Cloak": "279011f5bbab9f5a54ae69a171c049dfd4b4c10c8c4cb1892ab375e4e24a766a",
    'Guardian Mantle': "4d218b0831840b42adbf7a1b3074ba356fa6afe651a788de4597bee1dd5851dc",
    'Mantle of Stria': "0f1d1803587a38cf52c44f55d37c36881e12db116d7dda05341f072c7c5881f7",
    "Kobold Admiral's Tiller": "f3d908426fa0a8ecad6b12a36dce986a55b7be6ad887e2393cc8c9d68c5a87db",
    "Guardian's Helmet (level 19)": "2dde85c8e327e896539017ba9beb653a96e5e44f752a65500d030e93fb42a53d",
    "Guardian's Cloak (level 19)": "4af74f25f1d6da64fa0981f09907c67e0ba2482c52a36ac28bc7688502dd352f",
    "Guardian's Cloak (level 27)": "7f4c24884869ebcd7c9807a503b1d73f6d37115522bf740f4929b7ef900455a3",
}


def _restore_block_ranks(item, meta, proof):
    name = item["name"]
    typed = _rows(SHARD / "wiki_item_affixes.json")[name]
    prefix = _rows(SHARD / "passive_item_prefix_rows.json").get(name)
    if (digest([proof, meta, item, typed, prefix]) != _BLOCK_RANK_HOSTS[name]
            or item["affixes"] or proof["occurrences"] or typed["revid"] != proof["revision"]):
        raise ValueError(f"{name}: changed block rank evidence or owner")
    grants = []
    for field in proof["block_ranks"]["fields"]:
        stat, rank = field["name"], field["rank"]
        if (field["raw"] != len(grants) or field["physical_dr"] != 2 * rank
                or any(a[0] == stat for a in typed["affixes"])):
            raise ValueError(f"{name}: inconsistent or duplicate block rank")
        grants.append(dict(name=stat, type="Untyped", value=str(rank)))
    return grants


def restore(item, meta, receipt=None):
    """Restore only the pinned occurrences, before existing owners and scoring."""
    name = item["name"]
    proof = _rows(RECEIPTS).get(name) if receipt is None else receipt
    if not proof or item.get("literal_wiki_source") != digest(proof):
        raise ValueError(f"{name}: missing or changed literal Wiki receipt")
    from src.wiki_affix_carriers import restore_acd, restore_literal_void
    item = restore_literal_void(item, proof)
    item = restore_acd(item, "literal")
    if name in charged_absorption.OWNED_HOSTS:
        item = charged_absorption.restore_presence(
            item, proof, _rows(SHARD / "charged_absorption_receipts.json")[name],
            _rows(SHARD / "wiki_item_affixes.json")[name])
    path = proof["url"]
    if (not path.startswith("/page/Item:") or unquote(path[11:]).replace("_", " ") != name
            or proof["revision"] != meta.get("revid")
            or any(proof[k] != meta.get(k) or (k in item and item[k] != proof[k])
                   for k in ("ml", "slot", "type"))
            or ("url" in item and item["url"] != path)
            or proof["residual"] != digest(item["affixes"])):
        raise ValueError(f"{name}: mismatched literal source identity or residual order")
    out = list(item["affixes"])
    if name == "Fanged Gloves":
        direct = _rows(SHARD / "direct_item_passive_values.json")[name]
        typed = _rows(SHARD / "wiki_item_affixes.json")[name]
        # Bind both printed labels (including Strength's leading space) and
        # the independent Strength receipt. ACD has no second typed owner.
        if (out or digest(direct) != "1f1c2ed485280eb9c2fa8d76fec2a73acb5350e728448182c93b757b702c74eb"
                or digest(proof) != "8dc725a7fb728dd8456d8e32624d38b30f4acacb8fbd13970d9e30738dfdd5d7"
                or typed != {"revid": 630728, "affixes": [["Strength", "Enhancement", 6]]}):
            raise ValueError(f"{name}: changed direct passive order, tooltip or ownership")
    if name == "The Turmoil Within (level 25)":
        # Recreate the original two-field tail before the independent Accuracy owner.
        typed = _rows(SHARD / "wiki_item_affixes.json")[name]
        observed = _rows(SHARD / "direct_item_passive_values.json")[name]
        if (out or (path, proof["ml"], proof["slot"], proof["type"]) !=
                ("/page/Item:The_Turmoil_Within_(level_25)", 25, "Offhand", "Rune Arms")
                or item.get("armor_effect_source") != "2326032b82c850ca4d62a3720a2f51286a4fc1f7332cebd4303301b5c4df4c23"
                or typed != {"revid": 699746, "affixes": [["Acid Resistance", "Competence", 5],
                                                         ["Acid Resistance", "Insight", 10]]}
                or [(o["table"], o["position"], o["raw"]) for o in proof["occurrences"]] !=
                   [(DIRECT_PASSIVE, 3, 0), (DIRECT_PASSIVE, 4, 1)]
                or observed.get("positions") != [[3, 0], [4, 1]]
                or observed.get("source_revision_url") != "https://ddowiki.com/index.php?oldid=699746"
                or observed.get("source_url") != "https://ddowiki.com/page/Item:The_Turmoil_Within_(Level_25)"
                or observed.get("resistance_link") != "/page/Acid_Resistance#Inherent_Resistances"
                or observed.get("bonus_links") != ["/page/Competence_bonus", "/page/Insight_bonus"]
                or observed.get("receipt") != "https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8138663103"):
            raise ValueError(f"{name}: changed typed resistance pair or ownership")
    if name in _INSIGHT_FIELDS:
        _restore_insight(name, proof, out)
    elif "insight" in proof:
        raise ValueError(f"{name}: unsupported Insight receipt")
    before = -1
    if name in _BLOCK_RANK_HOSTS:
        out.extend(_restore_block_ranks(item, meta, proof))
        before = len(out) - 1
    elif "block_ranks" in proof:
        raise ValueError(f"{name}: unsupported block rank receipt")
    if name in _TENDON_DURATION:
        out.append(_restore_tendon_duration(item, meta, proof))
        before = 0
    elif "tendon_duration" in proof:
        raise ValueError(f"{name}: unsupported Tendon Slice duration receipt")
    if name in _METAMAGIC_HOSTS:
        out.append(_restore_metamagic(item, meta, proof))
        # Lenses raw residual 0 follows the separately validated Intelligence at 0.
        if name != "Intricate Lenses":
            before = 0
    elif "metamagic" in proof:
        raise ValueError(f"{name}: unsupported metamagic receipt")
    for o in proof["occurrences"]:
        t = o["table"]
        if t not in CARRIERS:
            raise ValueError(f"{name}: not a retained Wiki source table")
        observed = _rows(SHARD / (t + ".json"))[name]
        lines = observed.get("lines", observed.get("prefix"))
        r = observed.get("revision", observed.get("item_revision"))
        pos, raw = o["position"], o["raw"]
        if ((r, observed["url"], observed["ml"], observed["slot"], observed["type"])
                != (proof["revision"], path, proof["ml"], proof["slot"], proof["type"])
                or type(pos) is not int or not 0 <= pos < len(lines) or lines[pos] != o["printed"]
                or type(raw) is not int or not before < raw <= len(out)):
            raise ValueError(f"{name}: literal source field or position changed")
        if t == DIRECT_DR:
            if o["kind"] != "damage_reduction":
                raise ValueError(f"{name}: direct damage reduction table cannot supply another effect")
            grant = literal_grant(lines[pos], "damage_reduction")
            amount, qualifier = grant["value"], grant["type"]
            body = (f"Reduces all physical damage by {amount}." if qualifier == "-"
                    else f"Reduces  physical damage by {amount}, except from {qualifier} attacks.")
            tooltip = f"Damage Reduction {amount}/{qualifier}: {body}"
            if observed["tooltips"].get(str(pos)) != tooltip or o.get("tooltip") != tooltip:
                raise ValueError(f"{name}: exact damage reduction tooltip or qualifier changed")
        elif t == DIRECT_PASSIVE and o["kind"] == "direct_exact_devoted_goggles":
            # Preserve the printed Roman Power rank, exact Heal amount and class qualifier.
            # New acquisition location is retained as evidence, not a source-only behavior change.
            fields = {'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Goggles', 'printed_slot': 'Eye', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'Sacrifices, End reward; The Maleficent Cabal chain reward', 'printed_description': "This pair of goggles will augment a cleric's ability to cast spells.", 'printed_tips': ['This item cannot be fed to sentient jewels.'], 'rank_categories': ['No minimum level items', 'Binds to character', 'Binds on acquire', 'Leather items', 'Sacrifices reward items', 'The Maleficent Cabal reward items', 'Heal +3 items', 'Power I items', 'Nonstandard Spell Power items', 'Devoted Heart set items', 'Non-sentient food items', 'Eye items'], 'printed_adjacent_tooltips': ['Devoted HeartDevoted Heart: +36 Equipment bonus to Healing Spell Power'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Devoted_Goggles&oldid=741883', 'prior_metadata_revision': 629456, 'prior_typed_affix_receipt': {'affixes': [['Heal', 'Competence', 3]], 'revid': 629456}, 'level_category_row': '9954\tDevoted Goggles\titems\tcatalog\t.27 catalog identity'}
            exact_lines, exact_tips = ['Heal +3', 'Power I', 'Devoted Heart'], ['Heal +3Heal +3: Passive: +3 Competence bonus to the Heal skill.', 'Power IPower I: Passive: +10 Enhancement Bonus to Spell Points. (If you have Sorcerer or Favored Soul levels, you gain additional spell points proportionate to the ratio of those levels to other classes)', 'Devoted HeartDevoted Heart: +36 Equipment bonus to Healing Spell Power']
            grants = [{'name': 'Heal', 'type': 'Competence', 'value': '3'}, {'name': 'Power', 'type': 'Enhancement', 'value': '1'}]
            if ((name, r, proof["ml"], proof["slot"], proof["type"]) != ("Devoted Goggles", 741883, 1, "Goggles", "Eye items")
                    or (pos, raw) not in ((0, 0), (1, 1))
                    or lines != exact_lines or observed.get("positions") != [[0, 0], [1, 1]]
                    or observed["tooltips"] != {str(i): tip for i, tip in enumerate(exact_tips)}
                    or o.get("tooltip") != exact_tips[pos]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != {'affixes': [['Heal', 'Competence', 3]], 'revid': 741883}
                    or meta.get("quests") != ["Sacrifices"] or item.get("url_source") != "wiki"
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Devoted Goggles source")
            grant = grants[pos]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_PASSIVE and o["kind"] == "direct_exact_calitomes_wizardry":
            # The fixed suffix is distinct from the Greater Spark activation;
            # retain the printed Roman rank, not an inferred numeric magnitude.
            fields = {'printed_ml': '18', 'printed_item_type': 'Clothing / Belt', 'printed_slot': 'Waist', 'printed_binding': 'Bound to Character\xa0on Acquire, Exclusive', 'printed_location': 'Sins of Attrition, Any End Chest; Tower of Despair, Nythirios chest', 'printed_description': 'This finely embroidered azure sash was worn by the Air Savant, Calitomes, when she journeyed to Shavarath to assist the Angelic Host.', 'rank_categories': ['Minimum level 18 items', 'Binds to character', 'Binds on acquire', 'Exclusive', 'Leather items', 'Sins of Attrition loot', 'Greater Spark items', 'Wizardry VI items', 'Air Savant set items', 'Generic Reaper Bonus items', 'Reaper Belt Enchantment items', 'Waist items', 'Tower of Despair loot'], 'printed_adjacent_tooltips': ['Greater SparkGreater Spark: When Activated, this effect provides a +20 Alchemical bonus to your Electric Spell Power for three minutes. - 3 Charges (Recharged/Day: 3)', 'Air SavantAir Savant: This item is one of the two pieces of the Air Savant set. When both items are equipped, you gain a +2% Artifact bonus to your Electric Spell Critical Chance.'], 'printed_conditional_reaper': ['Reaper Belt EnchantmentReaper Belt Enchantment: +10 Reaper Bonus to hit points, and +3 PRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Calitomes%27_Sash&oldid=628848', 'wizardry_rule_revision': 617801, 'wizardry_rule_url': 'https://ddowiki.com/page/Wizardry', 'rank': 6, 'rule_type': 'Enhancement', 'typed_item_receipt': {'affixes': [['Wizardry', 'Enhancement', 6]], 'revid': 628848}}
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Calitomes' Sash", 628848, 18, "Belt", "Waist items", 1, 1)
                    or lines != ['Greater Spark - 3 Charges (Recharged/Day: 3)', 'Wizardry VI', 'Air Savant', 'Possible Reaper bonuses (at most one of the following):'] or observed.get("positions") != [[1, 1]]
                    or observed["tooltips"].get("1") != ' Wizardry VIWizardry VI: This item grants the wearer +150 maximum spell points. Sorcerers and Favored Souls gain up to double spell points from items.' or o.get("tooltip") != ' Wizardry VIWizardry VI: This item grants the wearer +150 maximum spell points. Sorcerers and Favored Souls gain up to double spell points from items.'
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_item_receipt"]
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Wizardry rank or source identity")
            grant = dict(name="Wizardry", type="Enhancement", value="6")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "exact_existing_wizardry_rank":
            # Revision-bound printed Roman suffix and typed receipt; retain the
            # historical rank encoding, not a converted magnitude. Revision 617801
            # explicitly states the standard Roman-rank Enhancement SP rule.
            exact = {
                'Mysterious Bauble': ('armor_effect_prefixes', 633640, 18, 'Trinket', 'Trinket items', 1, 0, 'Wizardry VI', {'wizardry_rule_revision': 617801, 'wizardry_rule_url': 'https://ddowiki.com/page/Wizardry', 'rank': 6, 'rule_type': 'Enhancement', 'typed_item_receipt': {'affixes': [['Wizardry', 'Enhancement', 6]], 'revid': 633640}, 'source_prefix': {'slot': 'Trinket', 'type': 'Trinket items', 'ml': 18, 'name': 'Mysterious Bauble', 'url': '/page/Item:Mysterious_Bauble', 'revision': 633640, 'wiki_type': 'Jewelry/Trinket', 'race_required': 'None', 'prefix': ['Major Mnemonic Aid', 'Wizardry VI'], 'positions': [[0, 0]], 'tooltips': {'Major Mnemonic Aid': 'Restores 105–600 Spell Points. Caster level 15, one charge, one recharged per day.', 'Wizardry VI': '+150 maximum Spell Points. Sorcerers and Favored Souls gain up to double Spell Points from items.'}}}, {'name': 'Wizardry', 'type': 'Enhancement', 'value': '6'}),
                "Molb's Fist": ('armor_effect_prefixes', 633513, 7, 'Gloves', 'Hand items', 0, 0, 'Wizardry II', {'wizardry_rule_revision': 617801, 'wizardry_rule_url': 'https://ddowiki.com/page/Wizardry', 'rank': 2, 'rule_type': 'Enhancement', 'typed_item_receipt': {'affixes': [['Wizardry', 'Enhancement', 2], ['Cold Lore', 'Equipment', 13]], 'revid': 633513}, 'source_prefix': {'name': "Molb's Fist", 'url': '/page/Item:Molb%27s_Fist', 'type': 'Hand items', 'slot': 'Gloves', 'ml': 7, 'revision': 633513, 'prefix': ['Wizardry II', 'Efficient Metamagic - Enlarge I', 'Ice Lore III'], 'positions': [[1, 1]], 'metamagic_rule': {'url': 'https://ddowiki.com/page/Efficient_Metamagic', 'revision': 741329, 'stated_bonus_type': None, 'discount_sp': {'Enlarge': 1}}}}, {'name': 'Wizardry', 'type': 'Enhancement', 'value': '2'}),
                'Shadowmail (level 16)': ('item_occurrence_prefixes', 708483, 16, 'Armor', 'Medium armor', 3, 1, 'Wizardry VII', {'wizardry_rule_revision': 617801, 'wizardry_rule_url': 'https://ddowiki.com/page/Wizardry', 'rank': 7, 'rule_type': 'Enhancement', 'typed_item_receipt': {'affixes': [['Enhancement Bonus (Armor)', 'Enhancement', 4], ['Wizardry', 'Enhancement', 7], ['Spell Lore', 'Equipment', 3]], 'revid': 708483}, 'source_prefix': {'name': 'Shadowmail (level 16)', 'url': '/page/Item:Shadowmail_(level_16)', 'ml': 16, 'slot': 'Armor', 'type': 'Medium armor', 'revision': 708483, 'prefix': ['+4 Enhancement Bonus', 'Twilight', 'One of the following spell powers', 'Wizardry VII', 'Spell Lore III'], 'positions': [[4, 2, 2]], 'armor_bonus': 12}}, {'name': 'Wizardry', 'type': 'Enhancement', 'value': '7'}),
                'Shadowmail (level 23)': ('item_occurrence_prefixes', 708492, 23, 'Armor', 'Medium armor', 3, 1, 'Wizardry IX', {'wizardry_rule_revision': 617801, 'wizardry_rule_url': 'https://ddowiki.com/page/Wizardry', 'rank': 9, 'rule_type': 'Enhancement', 'typed_item_receipt': {'affixes': [['Enhancement Bonus (Armor)', 'Enhancement', 6], ['Wizardry', 'Enhancement', 9], ['Spell Lore', 'Equipment', 3]], 'revid': 708492}, 'source_prefix': {'name': 'Shadowmail (level 23)', 'url': '/page/Item:Shadowmail_(level_23)', 'ml': 23, 'slot': 'Armor', 'type': 'Medium armor', 'revision': 708492, 'prefix': ['+6 Enhancement Bonus', 'Greater Twilight', 'One of the following spell powers', 'Wizardry IX', 'Spell Lore III'], 'positions': [[4, 2, 2]], 'armor_bonus': 17}}, {'name': 'Wizardry', 'type': 'Enhancement', 'value': '9'}),
                'Shadowmail (level 24)': ('item_occurrence_prefixes', 708494, 24, 'Armor', 'Medium armor', 3, 1, 'Wizardry IX', {'wizardry_rule_revision': 617801, 'wizardry_rule_url': 'https://ddowiki.com/page/Wizardry', 'rank': 9, 'rule_type': 'Enhancement', 'typed_item_receipt': {'affixes': [['Enhancement Bonus (Armor)', 'Enhancement', 7], ['Wizardry', 'Enhancement', 9], ['Spell Lore', 'Equipment', 6]], 'revid': 708494}, 'source_prefix': {'name': 'Shadowmail (level 24)', 'url': '/page/Item:Shadowmail_(level_24)', 'ml': 24, 'slot': 'Armor', 'type': 'Medium armor', 'revision': 708494, 'prefix': ['+7 Enhancement Bonus', 'Greater Twilight', 'One of the following spell powers', 'Wizardry IX', 'Spell Lore VI'], 'positions': [[4, 2, 2]], 'armor_bonus': 18}}, {'name': 'Wizardry', 'type': 'Enhancement', 'value': '9'}),
                'Spidersilk Robes': ('item_occurrence_prefixes', 713833, 22, 'Armor', 'Cloth armor', 3, 0, 'Wizardry IX', {'wizardry_rule_revision': 617801, 'wizardry_rule_url': 'https://ddowiki.com/page/Wizardry', 'rank': 9, 'rule_type': 'Enhancement', 'typed_item_receipt': {'affixes': [['Potency', 'Equipment', 72], ['Wizardry', 'Enhancement', 9], ['Resistance', 'Resistance', 6], ['Concentration', 'Competence', 15], ['False Life', 'Vitality', 20]], 'revid': 713833}, 'source_prefix': {'name': 'Spidersilk Robes', 'url': '/page/Item:Spidersilk_Robes', 'ml': 22, 'slot': 'Armor', 'type': 'Cloth armor', 'revision': 713833, 'prefix': ['One of the following ability scores', 'Armor Bonus +9', 'Potency +72', 'Wizardry IX', 'Resistance +6', 'Concentration +15', 'Vitality +20'], 'positions': [[2, 0, 0], [4, 2, 2], [5, 3, 3], [6, 4, 4]], 'armor_bonus': 9}}, {'name': 'Wizardry', 'type': 'Enhancement', 'value': '9'}),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported exact Wizardry rank")
            table, revision, ml, slot, typ, position, exported, label, fields, grant = exact
            typed = _rows(SHARD / "wiki_item_affixes.json")[name]
            if ((t, r, proof["ml"], proof["slot"], proof["type"], pos, raw, lines[pos])
                    != (table, revision, ml, slot, typ, position, exported, label)
                    or observed != fields["source_prefix"] or typed != fields["typed_item_receipt"]
                    or any(o.get(k) != v for k, v in fields.items()) or grant in out):
                raise ValueError(f"{name}: changed direct Wizardry rank, position or typed receipt")
            out.insert(raw, dict(grant))
            before = raw
            continue
        elif o["kind"] == "pinned_roman_lore":
            # Exact pinned item text, typed Wiki harvest, and original category
            # membership distinguish printed rank from Equipment percentage.
            from src.wiki_affix_carriers import lore_rank_carrier, _lore_members
            from src.harvest_affixes import fmt, _shroud_void_lore
            members_path = SHARD / "roman_element_lore.json"
            member_rows = _lore_members(members_path, members_path.stat().st_mtime_ns)
            cases = {
                ("Brine Shaman's Staff", 4, 0): ("ordered_numeric_category_rows", 628794, 6, "Weapon", "Quarterstaffs", "Ice Lore I", "Ice Lore", "Cold Lore", "1", 4, "lore:03fd4098e9330935761c6c081ebb6e3b54e419581d6e1517295eb6042385ad5d"),
                ("Brine Shaman's Staff", 5, 1): ("ordered_numeric_category_rows", 628794, 6, "Weapon", "Quarterstaffs", "Lightning Lore I", "Lightning Lore", "Lightning Lore", "1", 5, "lore:03fd4098e9330935761c6c081ebb6e3b54e419581d6e1517295eb6042385ad5d"),
                ("Signet of the Shining Sun", 2, 0): ("ordered_numeric_category_rows", 634762, 20, "Ring", "Finger items", "Healing Lore VI", "Healing Lore", "Healing Lore", "6", 2, "lore:47bd26f676c53d3fb400356a5e90f4883b9cb4e439c617a59b1db3696c009d35"),
                ("Shroud of the Abbot", 3, 0): ("item_occurrence_prefixes", 708661, 14, "Armor", "Cloth armor", "Void Lore V", "Void Lore", "Negative Lore", "5", 1, "void:937a95c8bd977be38a89ac08d757ede569eba0b7b759840b56e46b14567a49f9"),
                ("Shroud of the Abbot", 4, 1): ("item_occurrence_prefixes", 708661, 14, "Armor", "Cloth armor", "Lightning Lore V", "Lightning Lore", "Lightning Lore", "5", 2, "lore:b2723ba0b2b7eb512b9077be0b7454c0ee0f48bb8a287ac6c1c3935e62bd031b"),
            }
            expected = cases.get((name, pos, raw))
            if expected is None or (t, r, proof["ml"], proof["slot"], proof["type"], lines[pos]) != expected[:6]:
                raise ValueError(f"{name}: exact pinned Roman Lore identity or printed rank changed")
            stat, raw_name, rank, typed_index, expected_token = expected[6:]
            members = member_rows.get(name, [])
            member = [m for m in members if m.get("stat") == stat]
            if len(member) != 1 or o.get("member") != member[0] or member[0].get("from") != rank:
                raise ValueError(f"{name}: exact pinned Roman Lore category or rank changed")
            item_receipt = _rows(SHARD / "wiki_item_affixes.json")[name]
            grant = dict(name=raw_name, type="Equipment", value=rank)
            if stat == "Void Lore":
                # This exact host already has a reviewed Void/Negative + Poison owner.
                # Reuse its typed grant test, keeping only the original raw rank here.
                token = "void:" + digest([item_receipt, member[0]])
                typed = [dict(name=n, type=b, value=fmt(n, v, b)) for n, b, v in item_receipt["affixes"]]
                typed_grant = _shroud_void_lore((path, proof["ml"], proof["type"], name, proof["slot"]), typed, item_receipt["revid"])
                if typed[typed_index] != typed_grant or str(typed_grant["value"]) != member[0]["to"]:
                    raise ValueError(f"{name}: pinned Roman Void Lore representation disagrees")
            else:
                identity = [path, proof["ml"], proof["type"], proof["slot"], r]
                token, typed = lore_rank_carrier(name, item_receipt, members if name == "Brine Shaman's Staff" else member, identity)
                if typed[typed_index] != grant:
                    raise ValueError(f"{name}: pinned Roman Lore representation disagrees")
            if token != o.get("lore_receipt") or token != expected_token or grant in out:
                raise ValueError(f"{name}: exact pinned Roman Lore category or typed receipt changed")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_PASSIVE:
            expected = _DIRECT_PASSIVE_FIELDS_BY_POSITION.get((name, pos), _DIRECT_PASSIVE_FIELDS.get(name))
            if (expected is None or o["kind"] != "direct_passive"
                    or (r, pos, lines[pos], o.get("tooltip")) != expected[:4]
                    or observed["tooltips"].get(str(pos)) != expected[3]):
                raise ValueError(f"{name}: direct passive source or tooltip changed")
            if name in ("Daggertooth's Belt (level 12)", "Daggertooth's Belt (level 13)", "Daggertooth's Belt (level 14)", "Daggertooth's Belt (level 23)", "Daggertooth's Belt (level 24)", "Daggertooth's Belt (level 25)") and pos == 0:
                variants = {
                    "Daggertooth's Belt (level 23)": (23, 'Armor Mastery 3 items', 'https://ddowiki.com/index.php?title=Item:Daggertooth%27s_Belt_(level_23)&oldid=629299', '68d91ebb0066d20b67cf5b2380a79c3479c89e5200ede34290d586b63a31bb2f'),
                    "Daggertooth's Belt (level 24)": (24, 'Armor Mastery 3 items', 'https://ddowiki.com/index.php?title=Item:Daggertooth%27s_Belt_(level_24)&oldid=641405', '886a8cf04d690a34fbfa4b9e40f54d06e7510c1dc2660682856fbfb54c1857dd'),
                    "Daggertooth's Belt (level 13)": (13, 'Armor Mastery 2 items', 'https://ddowiki.com/index.php?title=Item:Daggertooth%27s_Belt_(level_13)&oldid=641403', 'b5298a65afc0b2f79ace84dd900b61733742c7c88904524837de716512389b2a'),
                    "Daggertooth's Belt (level 14)": (14, 'Armor Mastery 2 items', 'https://ddowiki.com/index.php?title=Item:Daggertooth%27s_Belt_(level_14)&oldid=641404', '27a95cc512bc428a7df938799fd6b2df46ce4ffb586dbeaa54a6a893fe52a0dc'),
                    "Daggertooth's Belt (level 12)": (12, 'Armor Mastery 2 items', 'https://ddowiki.com/index.php?title=Item:Daggertooth%27s_Belt_(level_12)&oldid=641402', '5e82ae4ca3ec37edb25df1354c5dfe5200efd83e90ddaf08d93442a5ae43122e'),
                    "Daggertooth's Belt (level 25)": (25, 'Armor Mastery 4 items', 'https://ddowiki.com/index.php?title=Item:Daggertooth%27s_Belt_(level_25)&oldid=641406', '31aeee4d984049e271971df3ee73df6fa57a49b6464702f5a32f9fd761a71fed'),
                }
                ml, category, permalink, evidence_sha = variants[name]
                fields = observed.get("direct_fields")
                if ((proof["ml"], proof["slot"], proof["type"], pos, raw) != (ml, "Belt", "Waist items", 0, 0)
                        or observed.get("positions") != ([[0, 0], [1, 1]] if ml == 12 else [[0, 0]])
                        or observed.get("categories") != {"0": category} or o.get("rank_category") != category
                        or observed.get("source_revision_url") != permalink
                        or digest(fields) != evidence_sha or o.get("source_evidence_sha") != evidence_sha
                        or lines != fields["lines"] or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                        or any(item.get(k) != v for k, v in fields["owner_tokens"].items())
                        or proof["occurrences"][1:] != (fields["prior_literal_proof"]["occurrences"] if ml == 12 else [])
                        or observed.get("tooltips") != ({"0": fields["tooltips"][0], **fields["prior_direct_row"]["tooltips"]} if ml == 12 else {"0": fields["tooltips"][0]})):
                    raise ValueError(f"{name}: changed exact Armor Mastery direct passive or prior adjacent receipt")
            if name in ("Legendary Official Kobold Union Buckle", "Seal of House Avithoul"):
                variants = {
                    'Legendary Official Kobold Union Buckle': (33, 'Belt', 'Waist items', 3, 'Carrying Capacity +15 items', 'https://ddowiki.com/index.php?title=Item:Legendary_Official_Kobold_Union_Buckle&oldid=685405', '874cbc71ec994aeac4c2efff5dd47ddd14c87e4ac01e7d6dbde0fe4a84df3c0c'),
                    'Seal of House Avithoul': (21, 'Ring', 'Finger items', 3, 'Improved Deception items', 'https://ddowiki.com/index.php?title=Item:Seal_of_House_Avithoul&oldid=677131', '4a301457bc923d195bf07dfea301366ab5f30476572fe261814ef338c6772428'),
                }
                ml, slot, typ, position, category, permalink, evidence_sha = variants[name]
                direct_fields = observed.get("direct_fields")
                if ((proof["ml"], proof["slot"], proof["type"], pos, raw) != (ml, slot, typ, position, 0)
                        or observed.get("positions") != [[position, 0]]
                        or observed.get("categories") != {str(position): category} or o.get("rank_category") != category
                        or observed.get("source_revision_url") != permalink
                        or digest(direct_fields) != evidence_sha or o.get("source_evidence_sha") != evidence_sha
                        or lines != direct_fields["lines"]
                        or observed.get("tooltips") != {str(j): text for j, text in enumerate(direct_fields["tooltips"])}
                        or _rows(SHARD / "wiki_item_affixes.json")[name] != direct_fields["typed_receipt"]
                        or _rows(SHARD / (direct_fields["adjacent_table"] + ".json"))[name] != direct_fields["adjacent_receipt"]
                        or any(item.get(k) != v for k, v in direct_fields["owner_tokens"].items())):
                    raise ValueError(f"{name}: changed exact fixed source or neighboring owner")
            if name in ("Packrat's Rat Pack", "Legendary Packrat's Rat Pack"):
                variants = {
                    "Packrat's Rat Pack": (4, 'Carrying Capacity +5 items', 'https://ddowiki.com/index.php?title=Item:Packrat%27s_Rat_Pack&oldid=685489', '244c697653920dc53294cbedc74dbaeb87745364e548ef5e9d8b5a089de67cbc'),
                    "Legendary Packrat's Rat Pack": (33, 'Carrying Capacity +15 items', 'https://ddowiki.com/index.php?title=Item:Legendary_Packrat%27s_Rat_Pack&oldid=685411', '6bcca488d14e4dd630f454a035f932f8dbb0b9e83f8d147c87ae5bf9077fb316'),
                }
                ml, category, permalink, evidence_sha = variants[name]
                direct_fields = observed.get("direct_fields")
                if ((proof["ml"], proof["slot"], proof["type"], pos, raw) != (ml, "Cloak", "Back items", 4, 0)
                        or observed.get("positions") != [[4, 0]]
                        or observed.get("categories") != {"4": category} or o.get("rank_category") != category
                        or observed.get("source_revision_url") != permalink
                        or digest(direct_fields) != evidence_sha or o.get("source_evidence_sha") != evidence_sha
                        or lines != direct_fields["lines"]
                        or observed.get("tooltips") != {str(j): text for j, text in enumerate(direct_fields["tooltips"])}
                        or _rows(SHARD / "wiki_item_affixes.json")[name] != direct_fields["typed_receipt"]):
                    raise ValueError(f"{name}: changed exact carrying capacity receipt")
            if name in ("The Legendary Willbreaker", "Goristro-Hide Bracers", "Legendary Goristro-Hide Bracers", "Legendary Scales of Demogorgon", "Scales of Demogorgon", "Legendary Spectre Deflector (level 32)", 'Legendary Spectre Deflector (level 36)', 'Legendary Purple Chiton Pouch', "Baron Aubrecker's Family Amulet", "Legendary Baron Aubrecker's Family Amulet", 'Official Kobold Union Buckle', 'Mantle of the Deep', 'Burning Blade of Estelar', 'Legendary Burning Blade of Estelar', "Drysvayla's Razor", "Legendary Drysvayla's Razor", "Tailara's Wraps", "Legendary Tailara's Wraps", "Legendary The Dragon Dagger"):
                # Preserve exact per-position Wisdom damage, concealment and defense modifiers.
                hosts = {
                    "The Legendary Willbreaker": (713490, 29, "Weapon", "Short Swords", [[3, 0], [4, 1]], {"3": "Critical Bewildering 3 items", "4": "Bewildering 3 items"}, "https://ddowiki.com/index.php?title=Item:The_Legendary_Willbreaker&oldid=713490"),
                    'Legendary Goristro-Hide Bracers': (707400, 35, 'Bracers', 'Wrist items', [[2, 0]], {'2': 'Smoke Screen +39% items'}, 'https://ddowiki.com/index.php?title=Item:Legendary_Goristro-Hide_Bracers&oldid=707400'),
                    'Legendary Scales of Demogorgon': (699722, 35, 'Armor', 'Heavy armor', [[5, 0]], {'5': 'Smoke Screen +39% items'}, 'https://ddowiki.com/index.php?title=Item:Legendary_Scales_of_Demogorgon&oldid=699722'),
                    'Scales of Demogorgon': (699161, 11, 'Armor', 'Heavy armor', [[5, 0]], {'5': 'Smoke Screen +21% items'}, 'https://ddowiki.com/index.php?title=Item:Scales_of_Demogorgon&oldid=699161'),
                    'Legendary Spectre Deflector (level 36)': (722691, 36, 'Offhand', 'Bucklers', [[1, 0]], {'1': 'Protection from Evil +7 items'}, 'https://ddowiki.com/index.php?title=Item:Legendary_Spectre_Deflector_(level_36)&oldid=722691'),
                    'Legendary Purple Chiton Pouch': (707321, 35, 'Trinket', 'Trinket items', [[0, 0]], {'0': 'Power in Pact 3 items'}, 'https://ddowiki.com/index.php?title=Item:Legendary_Purple_Chiton_Pouch&oldid=707321'),
                    "Baron Aubrecker's Family Amulet": (691087, 8, 'Necklace', 'Neck items', [[0, 0]], {'0': 'Power in Pact 1 items'}, 'https://ddowiki.com/index.php?title=Item:Baron_Aubrecker%27s_Family_Amulet&oldid=691087'),
                    "Legendary Baron Aubrecker's Family Amulet": (689834, 34, 'Necklace', 'Neck items', [[0, 0]], {'0': 'Power in Pact 3 items'}, 'https://ddowiki.com/index.php?title=Item:Legendary_Baron_Aubrecker%27s_Family_Amulet&oldid=689834'),
                    'Official Kobold Union Buckle': (685479, 3, 'Belt', 'Waist items', [[0, 0]], {'0': 'Speed 15% items'}, 'https://ddowiki.com/index.php?title=Item:Official_Kobold_Union_Buckle&oldid=685479'),
                    'Mantle of the Deep': (690655, 15, 'Cloak', 'Back items', [[2, 0]], {'2': 'Feather Falling items'}, 'https://ddowiki.com/index.php?title=Item:Mantle_of_the_Deep&oldid=690655'),
                    'Burning Blade of Estelar': (682900, 10, 'Weapon', 'Long Swords', [[4, 0]], {'4': "Dragon's Edge 2 items"}, 'https://ddowiki.com/index.php?title=Item:Burning_Blade_of_Estelar&oldid=682900'),
                    'Legendary Burning Blade of Estelar': (683341, 34, 'Weapon', 'Long Swords', [[4, 0]], {'4': "Dragon's Edge 7 items"}, 'https://ddowiki.com/index.php?title=Item:Legendary_Burning_Blade_of_Estelar&oldid=683341'),
                    "Drysvayla's Razor": (683734, 10, 'Weapon', 'Long Swords', [[4, 0]], {'4': "Dragon's Edge 2 items"}, 'https://ddowiki.com/index.php?title=Item:Drysvayla%27s_Razor&oldid=683734'),
                    "Legendary Drysvayla's Razor": (683735, 34, 'Weapon', 'Long Swords', [[4, 0]], {'4': "Dragon's Edge 7 items"}, 'https://ddowiki.com/index.php?title=Item:Legendary_Drysvayla%27s_Razor&oldid=683735'),
                    "Tailara's Wraps": (683275, 10, 'Weapon', 'Handwraps', [[6, 0]], {'6': "Dragon's Edge 3 items"}, 'https://ddowiki.com/index.php?title=Item:Tailara%27s_Wraps&oldid=683275'),
                    "Legendary Tailara's Wraps": (683276, 34, 'Weapon', 'Handwraps', [[4, 0]], {'4': "Dragon's Edge 7 items"}, 'https://ddowiki.com/index.php?title=Item:Legendary_Tailara%27s_Wraps&oldid=683276'),
                    'Legendary The Dragon Dagger': (718182, 34, 'Weapon', 'Daggers', [[4, 0]], {'4': "Dragon's Edge 7 items"}, 'https://ddowiki.com/index.php?title=Item:Legendary_The_Dragon_Dagger&oldid=718182'),
                    'Legendary Spectre Deflector (level 32)': (722690, 32, 'Offhand', 'Bucklers', [[1, 0]], {'1': 'Protection from Evil +6 items'}, 'https://ddowiki.com/index.php?title=Item:Legendary_Spectre_Deflector_(level_32)&oldid=722690'),
                    "Goristro-Hide Bracers": (707422, 11, "Bracers", "Wrist items", [[2, 0]], {"2": "Smoke Screen +21% items"}, "https://ddowiki.com/index.php?title=Item:Goristro-Hide_Bracers&oldid=707422"),
                }
                rev, ml, slot, typ, positions, categories, perma = hosts[name]
                if ((r, proof["ml"], proof["slot"], proof["type"]) != (rev, ml, slot, typ)
                        or observed.get("positions") != positions or [pos, raw] not in positions
                        or observed.get("categories") != categories or o.get("rank_category") != categories[str(pos)]
                        or observed.get("source_revision_url") != perma):
                    raise ValueError(f"{name}: changed exact Bewildering or Smoke Screen receipt")
            if name in ("Icon of Mielikki", "Epic Icon of Mielikki", "Rune-Sigiled Belt", "Legendary Rune-Sigiled Belt"):
                # Keep both explicitly printed Deflection AC and Resistance saves versus Evil in the tooltip.
                category, permalink = {
                    "Icon of Mielikki": ("Protection from Evil +1 items", "https://ddowiki.com/index.php?title=Item:Icon_of_Mielikki&oldid=685236"),
                    'Rune-Sigiled Belt': ('Protection from Evil +2 items', 'https://ddowiki.com/index.php?title=Item:Rune-Sigiled_Belt&oldid=634406'),
                    'Legendary Rune-Sigiled Belt': ('Protection from Evil +6 items', 'https://ddowiki.com/index.php?title=Item:Legendary_Rune-Sigiled_Belt&oldid=632804'),
                    "Epic Icon of Mielikki": ("Protection from Evil +5 items", "https://ddowiki.com/index.php?title=Item:Epic_Icon_of_Mielikki&oldid=685172"),
                }[name]
                if (observed.get("rank_category") != category or o.get("rank_category") != category
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("source_revision_url") != permalink):
                    raise ValueError(f"{name}: changed direct Protection from Evil receipt")
            if name in ("Dream Visor (level 12)", "Dream Visor (level 13)",
                        "Dream Visor (level 14)", "Dream Visor (level 23)",
                        "Dream Visor (level 24)", "Dream Visor (level 25)"):
                # The exact item tooltip gives both combat bonuses and incorporeal bypass.
                # Preserve the existing compound grant and the separately sourced Spot.
                category = {"Dream Visor (level 12)": "Dream Vision 1 items",
                            "Dream Visor (level 13)": "Dream Vision 1 items",
                            "Dream Visor (level 14)": "Dream Vision 2 items",
                            "Dream Visor (level 23)": "Dream Vision 3 items",
                            "Dream Visor (level 24)": "Dream Vision 4 items",
                            "Dream Visor (level 25)": "Dream Vision 5 items"}[name]
                if (observed.get("rank_category") != category
                        or o.get("rank_category") != category
                        or observed.get("positions") != [[0, 0]]
                        or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                    raise ValueError(f"{name}: direct passive Dream Vision receipt changed")
            if name in ("Jellysight", "Legendary Jellysight"):
                # The exact item tooltips state Enhancement, critical damage, Acid spells.
                category = {"Jellysight": "Acid Intensity +12% items",
                            "Legendary Jellysight": "Acid Intensity +24% items"}[name]
                if (observed.get("rank_category") != category or o.get("rank_category") != category
                        or observed.get("positions") != [[0, 0]]
                        or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                    raise ValueError(f"{name}: changed direct passive acid intensity receipt")
            if name in ("Muck's Ascension", "Legendary Muck's Ascension"):
                # Independently observed exact item tooltip and category, not an inherited rank.
                category = {"Muck's Ascension": "Acid Intensity +13% items",
                            "Legendary Muck's Ascension": "Acid Intensity +25% items"}[name]
                if (observed.get("rank_category") != category or o.get("rank_category") != category
                        or observed.get("positions") != [[3, 0]]
                        or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                    raise ValueError(f"{name}: changed direct passive acid intensity receipt")
            if name in ("Sceptre of the Oozing Hunger", "Legendary Sceptre of the Oozing Hunger"):
                # Explicit adjacent Insightful and Enhancement grants are separate.
                category, insight_category, insight_tip = {
                    "Sceptre of the Oozing Hunger": (
                        "Acid Intensity +12% items", "Insightful Acid Intensity +7% items",
                        "Insightful Acid Intensity +7%Insightful Acid Intensity +7%: +7% Insightful bonus to critical damage with Acid spells."),
                    "Legendary Sceptre of the Oozing Hunger": (
                        "Acid Intensity +25% items", "Insightful Acid Intensity +14% items",
                        "Insightful Acid Intensity +14%Insightful Acid Intensity +14%: +14% Insightful bonus to critical damage with Acid spells."),
                }[name]
                if (observed.get("rank_category") != category or o.get("rank_category") != category
                        or observed.get("insight_category") != insight_category
                        or o.get("insight_category") != insight_category
                        or observed["tooltips"].get(str(pos - 1)) != insight_tip
                        or o.get("insight_tooltip") != insight_tip
                        or observed.get("positions") != [[pos, 0]]
                        or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                    raise ValueError(f"{name}: changed direct passive acid intensity receipt")
            if name in ("Legendary Cracked Symbol of Lolth", "Legendary Karazikar's Cube"):
                # Exact item tooltips preserve both explicitly printed spell channels.
                category = {"Legendary Cracked Symbol of Lolth": "Void Intensity +24% items",
                            "Legendary Karazikar's Cube": "Repair Intensity +24% items"}[name]
                if (observed.get("rank_category") != category or o.get("rank_category") != category
                        or observed.get("positions") != [[0, 0]]
                        or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                    raise ValueError(f"{name}: changed direct passive intensity receipt")
            if name in ("Lightning Soles", "Mad Angels' Manacles"):
                # Retain explicit item-specific Electric or Light/Alignment critical damage.
                category = {"Lightning Soles": "Lightning Intensity +12% items",
                            "Mad Angels' Manacles": "Radiance Intensity +12% items"}[name]
                if (observed.get("rank_category") != category or o.get("rank_category") != category
                        or observed.get("positions") != [[0, 0]]
                        or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                    raise ValueError(f"{name}: changed direct passive intensity receipt")
            if name == "Ruler of Ruin":
                # #911, 8136000381. The item hover only names Force and Physical.
                if ((path, proof["ml"], proof["slot"], proof["type"], raw) !=
                        ("/page/Item:Ruler_of_Ruin", 11, "Ring", "Finger items", 0)
                        or lines != ["Kinetic Intensity +12%", "Kinetic Lore +12%", "Force Absorption +12%"]
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_category") != "Kinetic Intensity +12% items"
                        or o.get("rank_category") != "Kinetic Intensity +12% items"
                        or observed.get("rank_category_href") != "/page/Category:Kinetic_Intensity_%2B12%25_items"
                        or observed.get("source_revision_url") != "https://ddowiki.com/index.php?title=Item:Ruler_of_Ruin&oldid=707445"
                        or observed.get("receipt") != "https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8136000381"):
                    raise ValueError(f"{name}: changed direct passive intensity receipt")
            if name == "Minotaur Calling Horn":
                if (observed.get("rank_category") != "Sonic Intensity +12% items"
                        or o.get("rank_category") != "Sonic Intensity +12% items"
                        or observed.get("positions") != [[0, 0]]
                        or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                    raise ValueError(f"{name}: changed direct passive intensity receipt")
            if (name, pos) == ("Legendary Cavernous Chill", 0):
                # The separate Wizardry grant at position 2 is unchanged.
                if (observed.get("rank_category") != "Ice Intensity +24% items"
                        or o.get("rank_category") != "Ice Intensity +24% items"
                        or observed.get("positions") != [[0, 0], [2, 1]]
                        or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                    raise ValueError(f"{name}: changed direct passive intensity receipt")
            if name in ("Divine Artillery", "Epic Divine Artillery"):
                # Printed rank only, not a new inferred damage value or bonus type.
                category = {"Divine Artillery": "Eldritch III items",
                            "Epic Divine Artillery": "Eldritch VI items"}[name]
                if (observed.get("rank_category") != category or o.get("rank_category") != category
                        or observed.get("positions") != [[2, 1]]
                        or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                    raise ValueError(f"{name}: changed exact Eldritch rank or occurrence")
            if name in ('Burning Blade of Estelar', 'Legendary Burning Blade of Estelar'):
                categories = {'Burning Blade of Estelar': ["Dragon's Edge 2 items", 'Armor-Piercing - 8% items'], 'Legendary Burning Blade of Estelar': ["Dragon's Edge 7 items", 'Armor-Piercing - 23% items']}[name]
                if observed.get("rank_categories") != categories or o.get("rank_categories") != categories:
                    raise ValueError(f"{name}: changed Dragon Edge bypass category")
            if name in ("Drysvayla's Razor", "Legendary Drysvayla's Razor"):
                categories = {"Drysvayla's Razor": ["Dragon's Edge 2 items", 'Armor-Piercing - 8% items'], "Legendary Drysvayla's Razor": ["Dragon's Edge 7 items", 'Armor-Piercing - 23% items']}[name]
                if observed.get("rank_categories") != categories or o.get("rank_categories") != categories:
                    raise ValueError(f"{name}: changed Dragon Edge bypass category")
            if name in ("Tailara's Wraps", "Legendary Tailara's Wraps"):
                categories = {"Tailara's Wraps": ["Dragon's Edge 3 items", 'Armor-Piercing - 9% items'], "Legendary Tailara's Wraps": ["Dragon's Edge 7 items", 'Armor-Piercing - 23% items']}[name]
                if observed.get("rank_categories") != categories or o.get("rank_categories") != categories:
                    raise ValueError(f"{name}: changed Dragon Edge bypass category")
            if name == 'Legendary The Dragon Dagger':
                if observed.get("rank_categories") != ["Dragon's Edge 7 items", 'Armor-Piercing - 23% items'] or o.get("rank_categories") != ["Dragon's Edge 7 items", 'Armor-Piercing - 23% items']:
                    raise ValueError(f"{name}: changed Dragon Edge bypass category")
            if (name, pos) == ('Faedark Faerielights', 1):
                if ((r, proof["ml"], proof["slot"], proof["type"], raw) != (686467, 29, 'Helm', 'Head items', 0)
                        or observed.get("positions") != [[1, 0], [2, 1]]
                        or observed.get("categories") != {"1": 'Illusory Death 3 items'} or o.get("rank_category") != 'Illusory Death 3 items'
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Faedark_Faerielights&oldid=686467'):
                    raise ValueError(f"{name}: changed Illusory Death rank or occurrence")
            if name == 'Hallowsphere':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (631350, 5, 'Offhand', 'Orbs', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("categories") != {'3': 'Illusory Death 1 items'} or o.get("rank_category") != 'Illusory Death 1 items'
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Hallowsphere&oldid=631350'):
                    raise ValueError(f"{name}: changed Illusory Death rank or occurrence")
            if name == 'Legendary Hallowsphere':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (632425, 29, 'Offhand', 'Orbs', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("categories") != {'3': 'Illusory Death 3 items'} or o.get("rank_category") != 'Illusory Death 3 items'
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Legendary_Hallowsphere&oldid=632425'):
                    raise ValueError(f"{name}: changed Illusory Death rank or occurrence")
            if name == 'Abyssal Arbalest':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (700102, 11, 'Weapon', 'Repeating Heavy Crossbows', 4, 0)
                        or observed.get("positions") != [[4, 0]]
                        or observed.get("categories") != {'4': 'Vampirism 1 items'} or o.get("rank_category") != 'Vampirism 1 items'
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Abyssal_Arbalest&oldid=700102'):
                    raise ValueError(f"{name}: changed Vampirism rank or occurrence")
            if name == 'Dark Star of the Deep':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (707037, 11, 'Weapon', 'Shurikens', 4, 0)
                        or observed.get("positions") != [[4, 0]]
                        or observed.get("categories") != {'4': 'Vampirism 1 items'} or o.get("rank_category") != 'Vampirism 1 items'
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Dark_Star_of_the_Deep&oldid=707037'):
                    raise ValueError(f"{name}: changed Vampirism rank or occurrence")
            if name == 'Brightgaze':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (691049, 29, 'Goggles', 'Eye items', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("categories") != {'3': 'Radiant Glory 2 items'} or o.get("rank_category") != 'Radiant Glory 2 items'
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Brightgaze&oldid=691049'):
                    raise ValueError(f"{name}: changed Radiant Glory base rank or occurrence")
            if name == 'Lantern Ring':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (693982, 26, 'Ring', 'Finger items', 2, 0)
                        or observed.get("positions") != [[2, 0]]
                        or observed.get("categories") != {'2': 'Radiant Glory 2 items'} or o.get("rank_category") != 'Radiant Glory 2 items'
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Lantern_Ring&oldid=693982'):
                    raise ValueError(f"{name}: changed Radiant Glory base rank or occurrence")
            if name == 'Antithesis':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (708653, 12, 'Armor', 'Cloth armor', 4, 0)
                        or observed.get("positions") != [[4, 0]]
                        or observed.get("categories") != {'4': 'Ice Guard II items'} or o.get("rank_category") != 'Ice Guard II items'
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Antithesis&oldid=708653'):
                    raise ValueError(f"{name}: changed Ice Guard rank or occurrence")
            if name == 'Frozen Plate':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (708371, 6, 'Armor', 'Heavy armor', 4, 0)
                        or observed.get("positions") != [[4, 0]]
                        or observed.get("categories") != {'4': 'Ice Guard II items'} or o.get("rank_category") != 'Ice Guard II items'
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Frozen_Plate&oldid=708371'):
                    raise ValueError(f"{name}: changed Ice Guard rank or occurrence")
            if name == "Page Regalia: Divinity's Hand":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (691073, 32, 'Cloak', 'Back items', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Purifying Flame Lore +23 items', 'Fire Lore +23 items', 'Radiance Lore +23 items'] or o.get("rank_categories") != ['Purifying Flame Lore +23 items', 'Fire Lore +23 items', 'Radiance Lore +23 items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Page_Regalia:_Divinity%27s_Hand&oldid=691073'):
                    raise ValueError(f"{name}: changed exact Purifying Flame Lore")
            if name == 'Staff of Irian':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (690675, 28, 'Weapon', 'Quarterstaffs', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("rank_categories") != ['Purifying Flame Lore +21 items', 'Fire Lore +21 items', 'Radiance Lore +21 items'] or o.get("rank_categories") != ['Purifying Flame Lore +21 items', 'Fire Lore +21 items', 'Radiance Lore +21 items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Staff_of_Irian&oldid=690675'):
                    raise ValueError(f"{name}: changed exact Purifying Flame Lore")
            if name == "Legendary Slave Master's Staff":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (690661, 28, 'Weapon', 'Quarterstaffs', 6, 0)
                        or observed.get("positions") != [[6, 0]]
                        or observed.get("rank_categories") != ['Elemental Resonance items'] or o.get("rank_categories") != ['Elemental Resonance items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Legendary_Slave_Master%27s_Staff&oldid=690661'):
                    raise ValueError(f"{name}: changed exact Elemental Resonance")
            if name in ("Conduit of the Soul", "Ik'thanor's Signet Ring"):
                # IX is the explicit spell level ceiling; caster level increases by one.
                # The ring's adjacent Arcane rank and explicit suppression bug remain a hold.
                hosts = {'Conduit of the Soul': (629110, 15, 'Necklace', 'Neck items', 0, 0, 'https://ddowiki.com/index.php?title=Item:Conduit_of_the_Soul&oldid=629110', ['Lesser Divine Augmentation IX', 'Wizardry +154', 'Healing Lore +14%', 'Quality Devotion +23', 'Yellow\xa0Augment\xa0Slot', 'Mythic Neck Boost +1 or +3', 'Possible Reaper bonuses (at most one of the following):']), "Ik'thanor's Signet Ring": (664079, 12, 'Ring', 'Finger items', 1, 1, 'https://ddowiki.com/index.php?title=Item:Ik%27thanor%27s_Signet_Ring&oldid=664079', ['Lesser Arcane Augmentation IX', 'Lesser Divine Augmentation IX', 'Alchemical Conservation', 'Use Magic Device +2', 'Yellow\xa0Augment\xa0Slot', 'Mythic Ring Boost +1 or +3', 'Possible Reaper bonuses (at most one of the following):'])}
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw, observed.get("source_revision_url"), lines) != hosts[name]
                        or observed.get("positions") != [[pos, raw]]
                        or observed.get("rank_categories") != ['Lesser Divine Augmentation IX items'] or o.get("rank_categories") != ['Lesser Divine Augmentation IX items']
                        or (name == "Ik'thanor's Signet Ring" and (
                            item["affixes"] != [{'name': 'Lesser Arcane Augmentation', 'type': 'Untyped', 'value': '9'}]
                            or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_tips': "Bug: Due to how Spell Augmentation works, the application of Divine Augmentation will disable this item's Arcane Augmentation. Effectively, this item's Arcane Augmentation does nothing.", 'arcane_tooltip': 'Lesser Arcane Augmentation IX Arcane Augmentation IX: This item increases your caster level when casting first through ninth level sorcerer or wizard spells by one.', 'arcane_category': 'Lesser Arcane Augmentation IX items'}.items())))):
                    raise ValueError(f"{name}: changed exact Divine spell ceiling or adjacent Arcane suppression")
            if name == "Guardian's Girdle (level 26)":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (649947, 26, "Belt", "Waist items", 1, 0)
                        or lines != ['Hit Points +50', 'Lightning Guard VII', 'Possible Reaper bonuses (at most one of the following):']
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Lightning Guard VII items'] or o.get("rank_categories") != ['Lightning Guard VII items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Guardian%27s_Girdle_(level_26)&oldid=649947'
                        or observed["tooltips"].get("0") != 'Hit Points +50Hit Points +50: Passive: +50 Enhancement Bonus to Hit Points' or o.get("adjacent_hp_tooltip") != 'Hit Points +50Hit Points +50: Passive: +50 Enhancement Bonus to Hit Points'
                        or item.get("affix_carrier_source") != 'partial:item:passive:a983974c079c717f12156c14993e137575168b712b2ac42738af9d18a00a5803'):
                    raise ValueError(f"{name}: changed exact Lightning Guard rank, trigger, or adjacent HP receipt")
            if name == 'Legendary The Cold of Night':
                # Rank IX encodes the printed spell-level ceiling, not a +9 caster-level bonus.
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (633070, 33, 'Offhand', 'Orbs', 4, 0)
                        or observed.get("positions") != [[4, 0]]
                        or observed.get("rank_categories") != ['Improved Cold Augmentation IX items'] or o.get("rank_categories") != ['Improved Cold Augmentation IX items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Legendary_The_Cold_of_Night&oldid=633070'):
                    raise ValueError(f"{name}: changed exact Improved Cold Augmentation rank")
            if name == 'Infused Chaos Docent':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (687196, 14, 'Armor', 'Docents', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Lesser Evocation Augmentation IX items'] or o.get("rank_categories") != ['Lesser Evocation Augmentation IX items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Infused_Chaos_Docent&oldid=687196'):
                    raise ValueError(f"{name}: changed exact Lesser Evocation Augmentation rank")
            if name == 'Infused Chaosrobe':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (708654, 14, 'Armor', 'Cloth armor', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Lesser Evocation Augmentation IX items'] or o.get("rank_categories") != ['Lesser Evocation Augmentation IX items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Infused_Chaosrobe&oldid=708654'):
                    raise ValueError(f"{name}: changed exact Lesser Evocation Augmentation rank")
            if name == 'Perfected Salt-Pearl Ring':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (691050, 30, 'Ring', 'Finger items', 5, 0)
                        or observed.get("positions") != [[5, 0]]
                        or observed.get("rank_categories") != ['Anthem Melody: La Victoria! items'] or o.get("rank_categories") != ['Anthem Melody: La Victoria! items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Perfected_Salt-Pearl_Ring&oldid=691050'):
                    raise ValueError(f"{name}: changed exact Anthem Melody")
            if name == 'Syne, the Way of the Melody':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (691393, 33, 'Goggles', 'Eye items', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Anthem Melody: La Victoria! items'] or o.get("rank_categories") != ['Anthem Melody: La Victoria! items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Syne,_the_Way_of_the_Melody&oldid=691393'):
                    raise ValueError(f"{name}: changed exact Anthem Melody")
            if name == 'Purple Dragon Gauntlets':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (634071, 20, 'Gloves', 'Hand items', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("rank_categories") != ["Knight's Loyalty set items"] or o.get("rank_categories") != ["Knight's Loyalty set items"]
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Purple_Dragon_Gauntlets&oldid=634071'):
                    raise ValueError(f"{name}: changed exact Knight's Loyalty set marker")
            if name == 'Purple Dragon Helm':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (634072, 20, 'Helm', 'Head items', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("rank_categories") != ["Knight's Loyalty set items"] or o.get("rank_categories") != ["Knight's Loyalty set items"]
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Purple_Dragon_Helm&oldid=634072'):
                    raise ValueError(f"{name}: changed exact Knight's Loyalty set marker")
            if name == 'Poison-Tipped Crossbow':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (666311, 4, 'Weapon', 'Light Crossbows', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Poison items'] or o.get("rank_categories") != ['Poison items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Poison-Tipped_Crossbow&oldid=666311'):
                    raise ValueError(f"{name}: changed exact Poison effect")
            if name == 'Scorpion Tail Shortbow':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (634518, 4, 'Weapon', 'Short Bows', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Poison items'] or o.get("rank_categories") != ['Poison items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Scorpion_Tail_Shortbow&oldid=634518'):
                    raise ValueError(f"{name}: changed exact Poison effect")
            if name == 'Rose Colored Goggles':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (722359, 30, 'Goggles', 'Eye items', 0, 0)
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Rose_Colored_Goggles&oldid=722359'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'description': 'Feeling nostalgic? Put these on to bring yourself back to 2006, where things were so much simpler.', 'qualifier': 'Does not actually lower level instead will inflict 20 negative levels, as such a fun but generally useless item.', 'host_categories': ['Minimum level 30 items', 'Anniversary Party reward items', 'Eye items']}.items())):
                    raise ValueError(f"{name}: changed exact Echoes of 2006 marker")
            if name == "Arlyn's Staff":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (628309, 6, 'Weapon', 'Quarterstaffs', 2, 0)
                        or observed.get("positions") != [[2, 0]]
                        or observed.get("rank_categories") != ['Force items'] or o.get("rank_categories") != ['Force items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Arlyn%27s_Staff&oldid=628309'):
                    raise ValueError(f"{name}: changed exact Force effect")
            if name == 'Maul of Might':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (633452, 4, 'Weapon', 'Mauls', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Force items'] or o.get("rank_categories") != ['Force items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Maul_of_Might&oldid=633452'):
                    raise ValueError(f"{name}: changed exact Force effect")
            if name == "Min's Handwraps":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (741905, 1, 'Weapon', 'Handwraps', 0, 0)
                        or lines != ['Minor Flaming'] or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_categories") != ['Minor Flaming items'] or o.get("rank_categories") != ['Minor Flaming items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Min%27s_Handwraps&oldid=741905'
                        or item.get("url_source") != 'wiki_receipt_path:0270e82422409bf8e63ca471a1635d2ee578d857d4c30d1c3f86fbce4617ab38'
                        or _rows(SHARD / "wiki_item_affixes.json")[name] != {"affixes":[],"revid":741905}
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k,v in {'printed_ml': 'None', 'ml_category': 'No minimum level weapons', 'printed_weapon_type': 'Handwrap / Bludgeoning weapons', 'printed_damage': '[1d6] + 0 Bludgeon', 'printed_critical': '20 / x2', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'The Collaborator, End reward', 'printed_race': 'None', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_description': 'This strip of cloth, once worn by the promising disciple Min, has been enhanced to do additional fire damage to your opponents.', 'printed_tips': ['This item cannot be fed to sentient jewels.'], 'explicit_trigger': 'on a successful hit', 'prior_metadata_revision': 672397, 'retained_url_source': 'wiki_receipt_path:0270e82422409bf8e63ca471a1635d2ee578d857d4c30d1c3f86fbce4617ab38'}.items())):
                    raise ValueError(f"{name}: changed exact weapon marker or ranged threat field")
            if name == 'Cloak of the Crownblade':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (685088, 13, 'Cloak', 'Back items', 1, 0)
                        or lines != ['Incite +69', 'Distant Incite +23', 'Mystic Incite +23', 'Natural Armor +7', 'Legendary Conditioning +15%'] or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Distant Incite +23 items'] or o.get("rank_categories") != ['Distant Incite +23 items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Cloak_of_the_Crownblade&oldid=685088'
                        or item.get("affix_carrier_source") != 'partial:lines:2b973de6b807ddd9c66bfbe146b7e189fd0600c619b7ee59c043a3fb8b6ac062' or item.get("occurrence_source") != '38cfd2b39e7f656c50ac80282d5daa609df8897c7684b1059cf59e265fd1edc9'
                        or _rows(SHARD / "wiki_item_affixes.json")[name] != {'affixes': [['Incite', 'Enhancement', 69], ['Distant Incite', 'Enhancement', 23], ['Mystic Incite', 'Enhancement', 23], ['Armor Class', 'Natural', 7]], 'revid': 685088}
                        or _rows(SHARD / "ordered_numeric_category_rows.json")[name]["positions"] != [0, 2, 3]
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k,v in {'printed_ml': '13', 'printed_item_type': 'Clothing / Cloak', 'printed_slot': 'Back', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': "Ruins of Myth Drannor, Goranathanil's chest\xa0(rare)", 'printed_description': 'When the Echo broke off from the Crownblade, the force of its defiance manifested this cloak, and shares its clarity of purpose.', 'explicit_value_percent': 23, 'explicit_scope': 'increased threat generation from ranged damage', 'stated_bonus_type': None, 'printed_adjacent_tooltips': ['  Incite +69  Incite +69: +69% Enhancement bonus to increased threat generation from melee damage', ' Mystic Incite +23 Mystic Incite +23: +23% bonus to increased threat generation from spell damage', 'Natural Armor +7Natural Armor +7: Passive: +7 Natural Armor Bonus to Armor Class.', 'Legendary Conditioning +15%Legendary Conditioning +15%: You have a +15% Legendary bonus to Maximum Hit Points.'], 'retained_numeric_owner': 'partial:lines:2b973de6b807ddd9c66bfbe146b7e189fd0600c619b7ee59c043a3fb8b6ac062', 'retained_occurrence_owner': '38cfd2b39e7f656c50ac80282d5daa609df8897c7684b1059cf59e265fd1edc9', 'retained_url_source': 'wiki_receipt_path:9008694bd8af315851bd1024085202900a3ad1547a154760b9fa9b21185b23b3', 'typed_receipt_not_owned_at_position_1': {'affixes': [['Incite', 'Enhancement', 69], ['Distant Incite', 'Enhancement', 23], ['Mystic Incite', 'Enhancement', 23], ['Armor Class', 'Natural', 7]], 'revid': 685088}}.items())):
                    raise ValueError(f"{name}: changed exact weapon marker or ranged threat field")
            if name == 'Legendary Cloak of the Crownblade':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (685292, 33, 'Cloak', 'Back items', 1, 0)
                        or lines != ['Incite +133', 'Distant Incite +44', 'Mystic Incite +44', 'Natural Armor +14', 'Legendary Conditioning +15%'] or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Distant Incite +44 items'] or o.get("rank_categories") != ['Distant Incite +44 items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Legendary_Cloak_of_the_Crownblade&oldid=685292'
                        or item.get("affix_carrier_source") != 'partial:lines:77946d7d5014176d0ab91c2e6585ec8b2fafaf1fbaee3695bc2c0c3de34c2569' or item.get("occurrence_source") != 'fcd4c39a1060c128846c740605d9a37cdafae1ad06922560a966417c5b3fef69'
                        or _rows(SHARD / "wiki_item_affixes.json")[name] != {'affixes': [['Incite', 'Enhancement', 133], ['Distant Incite', 'Enhancement', 44], ['Mystic Incite', 'Enhancement', 44], ['Armor Class', 'Natural', 14]], 'revid': 685292}
                        or _rows(SHARD / "ordered_numeric_category_rows.json")[name]["positions"] != [0, 2, 3]
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k,v in {'printed_ml': '33', 'printed_item_type': 'Clothing / Cloak', 'printed_slot': 'Back', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': "Ruins of Myth Drannor, Goranathanil's chest\xa0(rare)", 'printed_description': 'When the Echo broke off from the Crownblade, the force of its defiance manifested this cloak, and shares its clarity of purpose.', 'explicit_value_percent': 44, 'explicit_scope': 'increased threat generation from ranged damage', 'stated_bonus_type': None, 'printed_adjacent_tooltips': ['  Incite +133  Incite +133: +133% Enhancement bonus to increased threat generation from melee damage', ' Mystic Incite +44 Mystic Incite +44: +44% bonus to increased threat generation from spell damage', 'Natural Armor +14Natural Armor +14: Passive: +14 Natural Armor Bonus to Armor Class.', 'Legendary Conditioning +15%Legendary Conditioning +15%: You have a +15% Legendary bonus to Maximum Hit Points.'], 'retained_numeric_owner': 'partial:lines:77946d7d5014176d0ab91c2e6585ec8b2fafaf1fbaee3695bc2c0c3de34c2569', 'retained_occurrence_owner': 'fcd4c39a1060c128846c740605d9a37cdafae1ad06922560a966417c5b3fef69', 'retained_url_source': 'wiki_receipt_path:40d2e3313a8caed8eb6fbd5ec6a391ba0ddc352a3bcbba95a6ac03dfcf8393d2', 'typed_receipt_not_owned_at_position_1': {'affixes': [['Incite', 'Enhancement', 133], ['Distant Incite', 'Enhancement', 44], ['Mystic Incite', 'Enhancement', 44], ['Armor Class', 'Natural', 14]], 'revid': 685292}}.items())):
                    raise ValueError(f"{name}: changed exact legendary ranged threat field")
            if name == 'Epic Shard of Vollun':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (742569, 20, 'Trinket', 'Trinket items', 4, 0)
                        or observed.get("positions") != [[4, 0]]
                        or observed.get("rank_categories") != ['Radiance Guard items'] or o.get("rank_categories") != ['Radiance Guard items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Epic_Shard_of_Vollun&oldid=742569'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_ml': '20', 'printed_item_type': 'Jewelry / Trinket', 'printed_location': 'Epic version of Shard of Vollun', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_adjacent_tooltips': ['Insightful Radiance +55Insightful Radiance +55: Passive: +55 Insight bonus to Light and Alignment Spell Power.', 'Insightful Combustion +55Insightful Combustion +55: Passive: +55 Insight bonus to Fire Spell Power.', 'Insightful Devotion +55Insightful Devotion +55: Passive: +55 Insight bonus to Positive (Healing) Spell Power.', ' Wizardry +195 Wizardry +195: +195 Enhancement bonus to spell points.'], 'printed_slot': 'Trinket', 'printed_sockets': ['Yellow\xa0Augment\xa0Slot', 'Green\xa0Augment\xa0Slot'], 'printed_set': "The Epic Desert's Burning Sun"}.items())):
                    raise ValueError(f"{name}: changed exact item identity or conditional marker")
            if name == 'Flametouched Fiddle':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (742800, 1, 'Quiver', 'Quiver items', 0, 0)
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_categories") != ['Inspiration of the Inferno items'] or o.get("rank_categories") != ['Inspiration of the Inferno items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Flametouched_Fiddle&oldid=742800'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_ml': 'None', 'printed_item_type': 'Quiver / Quiver', 'printed_location': 'Advance to level 15', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_adjacent_tooltips': [], 'printed_note': 'This fiddle is Bound to Account and has no race requirement (this has been confirmed by equipping the quiver on a heroic-level dwarf bard). On a non-scoundrel, it affects the way bard songs are played, however it does not play on every spell cast as it does on a Tiefling Scoundrel.\nThis animation is slightly faster than the standard lute.', 'ml_category': 'No minimum level armor'}.items())):
                    raise ValueError(f"{name}: changed exact item identity or conditional marker")
            if name == 'Legendary Shard of Vollun':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (632846, 30, 'Trinket', 'Trinket items', 4, 0)
                        or observed.get("positions") != [[4, 0]]
                        or observed.get("rank_categories") != ['Radiance Guard items'] or o.get("rank_categories") != ['Radiance Guard items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Legendary_Shard_of_Vollun&oldid=632846'):
                    raise ValueError(f"{name}: changed exact hidden Radiance Guard effect")
            if name == "Hyrsam's Fiddle":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (631504, 29, 'Offhand', 'Orbs', 6, 0)
                        or observed.get("positions") != [[6, 0]]
                        or observed.get("rank_categories") != ['Inspiration of the Inferno items'] or o.get("rank_categories") != ['Inspiration of the Inferno items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Hyrsam%27s_Fiddle&oldid=631504'):
                    raise ValueError(f"{name}: changed exact Inspiration of the Inferno field")
            if name == 'Signet of the Shining Sun':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (634762, 20, 'Ring', 'Finger items', 3, 1)
                        or observed.get("positions") != [[3, 1]]
                        or observed.get("rank_categories") != ["Amaunator's Blessing set items"] or o.get("rank_categories") != ["Amaunator's Blessing set items"]
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Signet_of_the_Shining_Sun&oldid=634762'):
                    raise ValueError(f"{name}: changed exact Amaunator set marker")
            if name == 'Symbol of the Shining Sun':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (635197, 20, 'Necklace', 'Neck items', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("rank_categories") != ["Amaunator's Blessing set items"] or o.get("rank_categories") != ["Amaunator's Blessing set items"]
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Symbol_of_the_Shining_Sun&oldid=635197'):
                    raise ValueError(f"{name}: changed exact Amaunator set marker")
            if name == 'Purifying Quiver':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (634069, 10, 'Quiver', 'Quiver items', 0, 0)
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_categories") != ['Minimum level 10 armor', 'Burning Ammunition items', 'Quiver items'] or o.get("rank_categories") != ['Minimum level 10 armor', 'Burning Ammunition items', 'Quiver items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Purifying_Quiver&oldid=634069'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_ml': '10', 'item_type': 'Quiver / Thin Quiver', 'description': 'While using this quiver, your ranged weapons will burn with enchanted flames.'}.items())):
                    raise ValueError(f"{name}: changed exact quiver field")
            if name == 'Quivering Quiver':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (634101, 1, 'Quiver', 'Quiver items', 0, 0)
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_categories") != ['No minimum level armor', 'Arrow Spitting items', 'Quiver items'] or o.get("rank_categories") != ['No minimum level armor', 'Arrow Spitting items', 'Quiver items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Quivering_Quiver&oldid=634101'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_ml': 'None', 'item_type': 'Quiver / Wide Quiver', 'note': 'Randomly produces stacks of 20 arrows (never bolts) of the following if you are hit:'}.items())):
                    raise ValueError(f"{name}: changed exact quiver field")
            if name == 'Legendary Crocodile Maw':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (672375, 30, 'Weapon', 'Handwraps', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("rank_categories") != ['Minimum level 30 weapons', 'Lifedrinker items', 'Handwraps', 'Handwraps (level 30)'] or o.get("rank_categories") != ['Minimum level 30 weapons', 'Lifedrinker items', 'Handwraps', 'Handwraps (level 30)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Legendary_Crocodile_Maw&oldid=672375'):
                    raise ValueError(f"{name}: changed exact item effect field")
            if name == 'Boots of the Woodsman':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (628684, 20, 'Boots', 'Feet items', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("rank_categories") != ['Minimum level 20 items', "Woodsman's Guile set items", 'Feet items'] or o.get("rank_categories") != ['Minimum level 20 items', "Woodsman's Guile set items", 'Feet items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Boots_of_the_Woodsman&oldid=628684'):
                    raise ValueError(f"{name}: changed exact item effect field")
            if name == 'Battleworn Shield of Cyre':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (628499, 1, 'Offhand', 'Large shields', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['No minimum level large shields', 'Special event items loot', 'Darkwood items', 'Large shields'] or o.get("rank_categories") != ['No minimum level large shields', 'Special event items loot', 'Darkwood items', 'Large shields']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Battleworn_Shield_of_Cyre&oldid=628499'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_ml': 'None', 'material': 'Wood', 'shield_type': 'Large Shield'}.items())):
                    raise ValueError(f"{name}: changed exact Darkwood field")
            if name == 'Docent of Blood':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (684569, 4, 'Armor', 'Docents', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Blood items', 'Minimum level 4 docents', 'Docents'] or o.get("rank_categories") != ['Blood items', 'Minimum level 4 docents', 'Docents']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Docent_of_Blood&oldid=684569'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'race_requirement': 'Warforged'}.items())):
                    raise ValueError(f"{name}: changed exact item effect field")
            if name == "Doctor Lifestone's Hunting Horn":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (720046, 31, 'Trinket', 'Trinket items', 5, 0)
                        or observed.get("positions") != [[5, 0]]
                        or observed.get("rank_categories") != ['Minimum level 31 items', 'Summon Legendary Dinosaur clicky items', 'Spell: Summon Raptor items', 'Trinket items'] or o.get("rank_categories") != ['Minimum level 31 items', 'Summon Legendary Dinosaur clicky items', 'Spell: Summon Raptor items', 'Trinket items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Doctor_Lifestone%27s_Hunting_Horn&oldid=720046'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'activation_tooltip': 'Summon Legendary DinosaurSummon Legendary DinosaurCharges: 1 (1/day) — 1 Charges (Recharged/Day:1)', 'note': 'Although the enhancements state this item summons a raptor, it also has a chance to summon other dinosaurs, such as a Dread Protoceratops or a Dread Polecanthus.'}.items())):
                    raise ValueError(f"{name}: changed exact item effect field")
            if name == 'Drow Quarterstaff of the Weapon Master':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (693656, 21, 'Weapon', 'Quarterstaffs', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Minimum level 21 weapons', 'Maiming items', 'Quarterstaffs', 'Quarterstaffs (level 21)'] or o.get("rank_categories") != ['Minimum level 21 weapons', 'Maiming items', 'Quarterstaffs', 'Quarterstaffs (level 21)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Drow_Quarterstaff_of_the_Weapon_Master&oldid=693656'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'separate_roll': ['Insightful Combat Mastery +5', 'Shatter +10', 'Stunning +10', 'Vertigo +10', 'Tendon Slice 10%']}.items())
                        or item.get("ordered_roll_source") != "94bb7b4b39584928fe602fe620dd40d37bf00a26e5e9d4083a2f0393dc26fcbe"):
                    raise ValueError(f"{name}: changed exact fixed Maiming or independent roll")
            if name == 'Echo of the Wand of Orcus':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (714124, 35, 'Weapon', 'Clubs', 5, 1)
                        or out != [dict(name="Legendary Negation", type="Bool", value=1)]
                        or observed.get("positions") != [[5, 1]]
                        or observed.get("rank_categories") != ['Minimum level 35 weapons', "Orcus' Magic: Nightmares items", 'Clubs', 'Clubs (level 35)'] or o.get("rank_categories") != ['Minimum level 35 weapons', "Orcus' Magic: Nightmares items", 'Clubs', 'Clubs (level 35)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Echo_of_the_Wand_of_Orcus&oldid=714124'):
                    raise ValueError(f"{name}: changed exact item effect field")
            if name == 'Elyd Charm':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (629763, 28, 'Necklace', 'Neck items', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("rank_categories") != ['Minimum level 28 items', 'Melody: Imperial Resonance items', 'Neck items'] or o.get("rank_categories") != ['Minimum level 28 items', 'Melody: Imperial Resonance items', 'Neck items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Elyd_Charm&oldid=629763'):
                    raise ValueError(f"{name}: changed exact item effect field")
            if name == 'Legendary Stonework Beam':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (679865, 28, 'Weapon', 'Quarterstaffs', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Minimum level 28 weapons', 'Percussive Maintenance 3 items', 'Quarterstaffs', 'Quarterstaffs (level 28)'] or o.get("rank_categories") != ['Minimum level 28 weapons', 'Percussive Maintenance 3 items', 'Quarterstaffs', 'Quarterstaffs (level 28)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Legendary_Stonework_Beam&oldid=679865'):
                    raise ValueError(f"{name}: changed exact item effect field")
            if name == 'Legendary Stygian Wrath':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (632998, 29, 'Offhand', 'Orbs', 5, 0)
                        or observed.get("positions") != [[5, 0]]
                        or observed.get("rank_categories") != ['Minimum level 29 orbs', 'Sinister Chill items', 'Orbs'] or o.get("rank_categories") != ['Minimum level 29 orbs', 'Sinister Chill items', 'Orbs']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Legendary_Stygian_Wrath&oldid=632998'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_choices': ['Insightful Intelligence +6', 'Insightful Wisdom +6', 'Insightful Charisma +6']}.items())
                        or item.get("finish_source") != 632998):
                    raise ValueError(f"{name}: changed exact item effect field")
            if name == "Malchor's Undersun Goggles":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (633394, 1, 'Goggles', 'Eye items', 0, 0)
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_categories") != ['No minimum level items', 'Undersun items', 'Eye items', 'Quest items'] or o.get("rank_categories") != ['No minimum level items', 'Undersun items', 'Eye items', 'Quest items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Malchor%27s_Undersun_Goggles&oldid=633394'
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'wiki_minimum_level_literal': 'None', 'no_ml_census_row': "24553\tMalchor's Undersun Goggles\titems\tcatalog\t.27 catalog identity", 'source_note': 'This item cannot be fed to sentient jewels.', 'source_acquisition': 'This item is obtained from Beli Bragason (Optics Merchant) in The Underdark.'}.items())
                        or "24553\tMalchor's Undersun Goggles\titems\tcatalog\t.27 catalog identity" not in (SHARD.parents[2] / 'docs/wiki-evidence/no-minimum-level-census.tsv').read_text(encoding='utf-8').splitlines()):
                    raise ValueError(f"{name}: changed exact Undersun or no-minimum-level field")
            if name == 'Omniscience':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (633814, 20, 'Ring', 'Finger items', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Minimum level 20 items', 'Exceptional Resistance (Reflex) +2 items', 'Finger items'] or o.get("rank_categories") != ['Minimum level 20 items', 'Exceptional Resistance (Reflex) +2 items', 'Finger items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Omniscience&oldid=633814'
                        or lines != ['Heightened Awareness 4', 'Exceptional Resistance +2 (Reflex)', 'Exceptional Fortification (+25%)']
                        or item.get("affix_carrier_source") != 'partial:item:passive:9439088b199c1d1344a7bc1947169e21e8bd51ce328905b2b0013948584fabad'):
                    raise ValueError(f"{name}: changed exact Reflex save field or adjacent carrier")
            if name == 'The Cleaving Claw':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (678377, 34, 'Weapon', 'Kamas', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Minimum level 34 weapons', 'Murderous Edge items', 'Kamas', 'Kamas (level 34)'] or o.get("rank_categories") != ['Minimum level 34 weapons', 'Murderous Edge items', 'Kamas', 'Kamas (level 34)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:The_Cleaving_Claw&oldid=678377'
                        or item.get("affix_carrier_source") != 'partial:0:0:c383a4ec2a9a41f77ee3e7220c74dc0116bebfba2c8e0156b1ad81f7fe0fbd9a'
                        or lines != ['+15 Enhancement Bonus', 'Murderous Edge', 'Revel in Blood (Slashing)', 'Lamordia: Melancholic Slot (Weapon)', 'Lamordia: Dolorous Slot (Weapon)', 'Lamordia: Miserable Slot (Weapon)', 'Lamordia: Woeful Slot (Weapon)', 'Orange\xa0Augment\xa0Slot', 'Purple\xa0Augment\xa0Slot']
                        or item.get("unique_weapon_prefix_source") != '28fe2488b958c3bc346f07e0953211ee063fa4f17c6d2b9637e7aacb2a6c57eb'):
                    raise ValueError(f"{name}: changed exact item effect field or adjacent carrier")
            if name == "The Shadow Lord's Arcana":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (714344, 35, 'Weapon', 'Clubs', 5, 1)
                        or observed.get("positions") != [[5, 1]]
                        or observed.get("rank_categories") != ['Minimum level 35 weapons', "Graz'zt's Magic: Trap the Soul items", 'Clubs', 'Clubs (level 35)'] or o.get("rank_categories") != ['Minimum level 35 weapons', "Graz'zt's Magic: Trap the Soul items", 'Clubs', 'Clubs (level 35)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:The_Shadow_Lord%27s_Arcana&oldid=714344'
                        or item.get("affix_carrier_source") != 'partial:item:passive:d51b5fd5cfc9de11963da34abf0c4a6058b442f3f102191e06a85f5173cb10c6'
                        or out != [dict(name="Legendary Negation", type="Bool", value=1)]
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_choices': ['Abjuration Focus +14', 'Conjuration Focus +14', 'Enchantment Focus +14', 'Evocation Focus +14', 'Illusion Focus +14', 'Necromancy Focus +14', 'Transmutation Focus +14']}.items())
                        or item.get("club_prefix_source") != '8e76e85d8220c46b05b71eb1b3e5acc39c62aec261a1bdfce2fe69694b63ff9e'):
                    raise ValueError(f"{name}: changed exact item effect field or adjacent carrier")
            if name == 'Sun Blade':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (695256, 6, 'Weapon', 'Short Swords', 2, 0)
                        or observed.get("positions") != [[2, 0]]
                        or observed.get("rank_categories") != ['Minimum level 6 weapons', '+2 vs Evil items', 'Short Swords', 'Short Swords (level 6)'] or o.get("rank_categories") != ['Minimum level 6 weapons', '+2 vs Evil items', 'Short Swords', 'Short Swords (level 6)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Sun_Blade&oldid=695256'
                        or lines != ['+2 Enhancement Bonus', 'Flametouched Iron', '+2 vs Evil', 'Extra damage vs Undead']
                        or item.get("affix_carrier_source") != 'partial:category:0:0:c6310c8181385d7c9769d90e0d6d1555c6bcac719e03d77e692b088d383665ef'
                        or item.get("armor_effect_source") != '63105d1d609d4b52d417da4e8ba1c42c6fbc57e1c087aa14f24af51d24570928'):
                    raise ValueError(f"{name}: changed exact target-qualified to-hit or adjacent carrier")
            if name == 'Tainted Helm of Mystery':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (635245, 5, 'Helm', 'Head items', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Minimum level 5 items', 'Special event items loot', 'A Mysterious Effect items', 'Head items'] or o.get("rank_categories") != ['Minimum level 5 items', 'Special event items loot', 'A Mysterious Effect items', 'Head items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Tainted_Helm_of_Mystery&oldid=635245'
                        or lines != ['Taint of Evil', 'A Mysterious Effect']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_choice_heading': 'A Mysterious Effect - can be any one of these 4 sets:', 'printed_choices': ['Dexterity +3 and Resistance +3', 'Charisma +3 and Fortification +75%', 'Strength +3 and Protection +3', 'Constitution +3 and Spell Penetration I']}.items())
                        or any(item.get(k) != v for k, v in {'affix_carrier_source': 'partial:item:passive:cf3749c7f58d26320dfffd94b7b0960dd2905be9fa93db3d5649b70ef4709c2c'}.items())):
                    raise ValueError(f"{name}: changed exact marker, conditional choices, or adjacent carrier")
            if name == 'Treason':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (677097, 14, 'Weapon', 'Short Swords', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("rank_categories") != ['Minimum level 14 weapons', 'Treason items', 'Short Swords', 'Short Swords (level 14)'] or o.get("rank_categories") != ['Minimum level 14 weapons', 'Treason items', 'Short Swords', 'Short Swords (level 14)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Treason&oldid=677097'
                        or lines != ['+5 Enhancement Bonus', 'Deception', 'Sneak Attack Bonus +3', 'Treason', 'Armor-Piercing 10%', 'Upgradeable Item (Stormreaver)']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_upgrade_choices': ['Sneak Attack Bonus +3 → Sneak Attack Bonus +4', 'Armor-Piercing 10% → Armor-Piercing 15%']}.items())
                        or any(item.get(k) != v for k, v in {'fixed_raid_source': '043c16cb463aba14dff10fa06d4dc855fa74c7b39592f2ddd8c249250bd262b0', 'affix_carrier_source': 'partial:category:0:0:201b4e37ea1f991f48b6ef7c061cd849910bcf867b06b697e1560ca1cd96e423', 'armor_effect_source': '045e449522c2c9a709d3bb44b1323d68525c269709d8e6250c01687c505427c7'}.items())):
                    raise ValueError(f"{name}: changed exact marker, conditional choices, or adjacent carrier")
            if name == "Toven's Hammer":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (695815, 19, 'Offhand', 'Rune Arms', 5, 0)
                        or observed.get("positions") != [[5, 0]]
                        or observed.get("rank_categories") != ['Minimum level 19 weapons', 'Craftable rune arms', 'Rune Arms'] or o.get("rank_categories") != ['Minimum level 19 weapons', 'Craftable rune arms', 'Rune Arms']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Toven%27s_Hammer&oldid=695815'
                        or lines != ['Maximum Charge Tier: V', 'Electrical Storm', 'Lightning Strike Weapons', 'Potency +48', 'Exceptional Fortification (+10%)', 'Missing Parts']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_required_trait': 'Artificer Rune Arm Use', 'printed_upgrade': 'Alchemical Crafting', 'printed_imbue': 'Rune Arm Imbue: Electrical IV', 'printed_crafting': 'Craftable Rune Arm'}.items())
                        or any(item.get(k) != v for k, v in {'rune_arm_essence_source': '1c070dce0726a809596b79f8f85bd35ffcf9a755c05e7bfd17c1672afd31fb34', 'affix_carrier_source': 'partial:item:armor', 'armor_effect_source': 'decfc070bccc54b1ad6cc58f44037c5a2e08a5bb7a2e8270cb2a4927e8428c67'}.items())):
                    raise ValueError(f"{name}: changed exact marker, conditional text, or adjacent carrier")
            if name == 'Spear of the Mournlands':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (690183, 29, 'Weapon', 'Quarterstaffs', 0, 0)
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_categories") != ['Minimum level 29 weapons', 'Legendary Lord of Blades loot', 'Favor of the Lord of Blades items', 'Quarterstaffs', 'Quarterstaffs (level 29)'] or o.get("rank_categories") != ['Minimum level 29 weapons', 'Legendary Lord of Blades loot', 'Favor of the Lord of Blades items', 'Quarterstaffs', 'Quarterstaffs (level 29)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Spear_of_the_Mournlands&oldid=690183'
                        or lines != ["If your character's deity is the Lord of Blades", '+15 Enhancement Bonus', 'Touch of the Mournlands', 'Fetters of Unreality', 'Keen', 'Improved Destruction', 'Red\xa0Augment\xa0Slot', 'Orange\xa0Augment\xa0Slot']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_condition': "If your character's deity is the Lord of Blades:", 'printed_nested_grant': 'Favor of the Lord of Blades'}.items())
                        or any(item.get(k) != v for k, v in {'affix_carrier_source': 'partial:item:occurrences', 'occurrence_source': '4a51d33913be0f3d08b316d0032b9bb1a40287f4ac3f4f56160f64ab1597471a', 'armor_effect_source': '42cab28c7bdfde973fd40fe44e11f44ffe0cc50e432c2054cb9958492af702bd'}.items())):
                    raise ValueError(f"{name}: changed exact marker, conditional text, or adjacent carrier")
            if name == 'Dull Dagger':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (713099, 29, 'Weapon', 'Daggers', 3, 0)
                        or observed.get("positions") != [[3, 0]]
                        or observed.get("rank_categories") != ['Minimum level 29 weapons', 'Legendary Vision of Destruction loot', 'Lesser Favor of the Lady Vol items', 'Daggers', 'Daggers (level 29)'] or o.get("rank_categories") != ['Minimum level 29 weapons', 'Legendary Vision of Destruction loot', 'Lesser Favor of the Lady Vol items', 'Daggers', 'Daggers (level 29)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Dull_Dagger&oldid=713099'
                        or lines != ['+15 Enhancement Bonus', 'Keen', 'Cold Iron', 'If equipped on a character with Follower of the Blood of Vol', 'Red\xa0Augment\xa0Slot', 'Orange\xa0Augment\xa0Slot']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_condition': 'If equipped on a character with Follower of the Blood of Vol:', 'printed_nested_grant': 'Lesser Favor of the Lady Vol', 'printed_upgrade': 'Mark of Death to Keeper of the Crimson Covenant'}.items())
                        or any(item.get(k) != v for k, v in {'affix_carrier_source': 'partial:category:item:passive:135a2eb58feaab2cbe8cd77b6a707d15367521f6ec7dd7d3e64d56e7558c71b7'}.items())):
                    raise ValueError(f"{name}: changed exact marker, conditional text, or adjacent carrier")
            if name == 'Ring of Lies':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (722364, 13, 'Ring', 'Finger items', 6, 0)
                        or observed.get("positions") != [[6, 0]]
                        or observed.get("rank_categories") != ['Minimum level 13 items', "The Reaver's Fate loot", 'Upgradeable items', 'Finger items'] or o.get("rank_categories") != ['Minimum level 13 items', "The Reaver's Fate loot", 'Upgradeable items', 'Finger items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Ring_of_Lies&oldid=722364'
                        or lines != ['Charisma +6', 'Diplomacy +10', 'Bluff +10', 'Haggle +10', 'Perform +10', 'Deception', 'Hidden Effect: Increases spellcasting, melee, and ranged threat by 15%✔', 'Upgradeable Item (Stormreaver)', 'Mythic Ring Boost +1 or +3', 'Possible Reaper bonuses (at most one of the following):']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'printed_verification': "'''Hidden Effect: Increases spellcasting, melee, and ranged threat by 15%''' has been verified in-game by an unknown editor.", 'printed_upgrade_choices': ['Adds Charisma Skills - Exceptional Bonus +2', 'Deception → Improved Deception']}.items())
                        or any(item.get(k) != v for k, v in {'fixed_raid_source': '535f5395f7973b2c53e9629e770ce1748165d6afda5e0a4795ac0c440d45980a', 'affix_carrier_source': 'partial:lines:a588f81307eee57322edeff4d983d26632c668770e0a19cd7bb6b61602b7ce73'}.items())):
                    raise ValueError(f"{name}: changed hidden effect, qualification, or adjacent carrier")
            if name == 'Enchanted Chocolates by Fabiano & Zelda':
                # The current item page directly re-establishes all structural
                # metadata. The category receipt remains unchanged, and the old
                # empty typed-affix harvest is not used to restore these choices.
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) not in [(742413, 1, 'Trinket', 'Trinket items', 0, 0), (742413, 1, 'Trinket', 'Trinket items', 1, 1), (742413, 1, 'Trinket', 'Trinket items', 2, 2)]
                        or observed.get("positions") != [[0, 0], [1, 1], [2, 2]]
                        or observed.get("rank_categories") != ['No minimum level items', 'Binds to character', 'Binds on equip', 'No Material items', 'DDO Store loot', 'Non-sentient food items', 'Game bugs', 'Trinket items'] or o.get("rank_categories") != ['No minimum level items', 'Binds to character', 'Binds on equip', 'No Material items', 'DDO Store loot', 'Non-sentient food items', 'Game bugs', 'Trinket items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Enchanted_Chocolates_by_Fabiano_%26_Zelda&oldid=742413'
                        or lines != ["Dark Chocolate 'Magma' Truffle (Lasting Haste, 3 minutes)", 'Nut-hull Toffee Surprise (Lasting Stoneskin, CL 10, 10 minutes)', "Choco-Bacon-Berry Dream Bar (Lasting Bear's Endurance and Lasting Bear's Stamina, 1 hour)", 'Glacial Mint Bon Bon (Cone of Cold, CL 10)']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 629788, 'printed_ml': 'None', 'level_category_row': '34150\tEnchanted Chocolates by Fabiano & Zelda\titems\tcatalog\t.27 catalog identity', 'printed_item_type': 'Jewelry / Trinket', 'printed_location': 'DDO Store, Seasonal Items', 'printed_binding': 'Bound to Character\xa0on Equip', 'printed_charge_context': '10 charges of chocolate selections. You can use the following effects:', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'Bug:  Cone of Cold part does not seem to deal any damage.']}.items())
                        or meta.get("quests") != ["DDO Store"]
                        or item.get("url_source") != 'wiki_receipt_path:996482ce04245a3f2212ebbc9d77da67746f77fc7fb6c544a660cec3c9d6a99a'
                        or item["affixes"] != [{'name': 'Glacial Mint Bon Bon (Cone of Cold, CL', 'value': '10'}]):
                    raise ValueError(f"{name}: changed exact chocolate choice, charges, revision identity, or held fourth marker")
            if name == 'Cranium Cracker':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) not in [(723978, 7, 'Weapon', 'Clubs', 1, 0), (723978, 7, 'Weapon', 'Clubs', 3, 1)]
                        or observed.get("positions") != [[1, 0], [3, 1]]
                        or observed.get("rank_categories") != ['Minimum level 7 weapons', 'ToEE: Fire Node loot', 'Lesser Elemental Bane items', 'Hardened Spikes items', 'Clubs', 'Piercing weapons', 'Clubs (level 7)'] or o.get("rank_categories") != ['Minimum level 7 weapons', 'ToEE: Fire Node loot', 'Lesser Elemental Bane items', 'Hardened Spikes items', 'Clubs', 'Piercing weapons', 'Clubs (level 7)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Cranium_Cracker&oldid=723978'
                        or lines != ['+3 Enhancement Bonus', 'Lesser Elemental Bane', 'Vampirism', 'Hardened Spikes', 'Destruction', 'Purple\xa0Augment\xa0Slot', 'Mythic Weapon Boost +2 or +4', 'Possible Reaper bonuses (at most one of the following):']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 722365, 'prior_category_enhancement_receipt': {'item': 'Cranium Cracker', 'path': '/page/Item:Cranium_Cracker', 'category': 'Clubs', 'category_revision': '671051', 'item_revision': '722365', 'ml': '7', 'line': '+3 Enhancement Bonus'}, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 3], ['Lesser Elemental Bane', 'Bool', 1]], 'revid': 722365}, 'prior_affix_carrier': 'partial:category:0:0:9b7c1cacd7e7d3d7b5694e4eead1a9f340e7bae833225074d733ec0b03cfc2e7', 'current_affix_carrier': 'partial:category:0:0:cff49ad1f839b507bc8db14c2b2281f2fd7f0014f823ea90a1c909b13266dadf', 'printed_first_enhancement': '+3 Enhancement Bonus+3 Enhancement Bonus: +3 enhancement bonus to attack and damage rolls.', 'printed_weapon_type': 'Club / Piercing weapons', 'printed_location': "ToEE: Fire Node, Periron's chest", 'printed_damage': '[1d6] + 3 Pierce, Magic', 'printed_vampirism': " Vampirism Vampirism: This weapon drains a tiny portion of the target's life force whenever it does damage.Note: provides 1d3 hp of healing per hit.", 'printed_destruction': 'DestructionDestruction: On Hit: Your target gains a stack of Armor Destruction. (-1 penalty to Armor Class, -1% of its Fortification. 20 Second Duration. Stacks up to 15 times.) This effect may trigger once every three seconds.', 'printed_critical': '19-20 / x3', 'printed_piercing_tip': 'Though typed as a club (bludgeoning weapon), Cranium Cracker deals piercing damage and does not benefit from Pulverizor.'}.items())
                        or meta.get("quests") != ["ToEE: Fire Node"]
                        or item.get("url_source") != 'wiki_socket_path:3668f987dfbfba22fc79435b13cae9e17803fa6886bdcfb1273366dc2097588f'
                        or item.get("affix_carrier_source") != 'partial:category:0:0:cff49ad1f839b507bc8db14c2b2281f2fd7f0014f823ea90a1c909b13266dadf'):
                    raise ValueError(f"{name}: changed exact target, damage, variant, or independently rebound first enhancement")
            if name == 'Epic Cranium Cracker':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) not in [(723977, 26, 'Weapon', 'Clubs', 1, 0), (723977, 26, 'Weapon', 'Clubs', 3, 1)]
                        or observed.get("positions") != [[1, 0], [3, 1]]
                        or observed.get("rank_categories") != ['Minimum level 26 weapons', 'ToEE: Fire Node loot', 'Greater Elemental Bane items', 'Hardened Spikes items', 'Clubs', 'Piercing weapons', 'Clubs (level 26)'] or o.get("rank_categories") != ['Minimum level 26 weapons', 'ToEE: Fire Node loot', 'Greater Elemental Bane items', 'Hardened Spikes items', 'Clubs', 'Piercing weapons', 'Clubs (level 26)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Epic_Cranium_Cracker&oldid=723977'
                        or lines != ['+7 Enhancement Bonus', 'Greater Elemental Bane', 'Vampirism', 'Hardened Spikes', 'Improved Destruction', 'Purple\xa0Augment\xa0Slot', 'Mythic Weapon Boost +2 or +4', 'Possible Reaper bonuses (at most one of the following):']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 722371, 'prior_category_enhancement_receipt': {'item': 'Epic Cranium Cracker', 'path': '/page/Item:Epic_Cranium_Cracker', 'category': 'Clubs', 'category_revision': '671051', 'item_revision': '722371', 'ml': '26', 'line': '+7 Enhancement Bonus'}, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 7], ['Greater Elemental Bane', 'Bool', 1]], 'revid': 722371}, 'prior_affix_carrier': 'partial:category:0:0:1eca2d1805474ef50938653b933dcabdd5660e84dfa992899822f7b13eead7b6', 'current_affix_carrier': 'partial:category:0:0:bcdca940bc4199008115094db79db1e7bc42670c3da27f81bc5105aa2657a102', 'printed_first_enhancement': '+7 Enhancement Bonus+7 Enhancement Bonus: +7 enhancement bonus to attack and damage rolls.', 'printed_weapon_type': 'Club / Piercing weapons', 'printed_location': "ToEE: Fire Node, Periron's chest", 'printed_damage': '4.20[1d6] + 7 Pierce, Magic', 'printed_vampirism': " Vampirism Vampirism: This weapon drains a tiny portion of the target's life force whenever it does damage.Note: provides 1d3 hp of healing per hit.", 'printed_destruction': 'Improved DestructionImproved Destruction: On Hit: Your target gains a stack of Armor Destruction. (-1 penalty to Armor Class, -1% of its Fortification. 20 Second Duration. Stacks up to 15 times.) This effect may trigger once every second.', 'printed_critical': '19-20 / x3', 'printed_piercing_tip': 'Though typed as a club (bludgeoning weapon), Cranium Cracker deals piercing damage and does not benefit from Pulverizor.'}.items())
                        or meta.get("quests") != ["ToEE: Fire Node"]
                        or item.get("url_source") != 'wiki_socket_path:c58a7f6abf01b6a85a59b78e6abec37a52081f62e3e43620953f02a95127dfec'
                        or item.get("affix_carrier_source") != 'partial:category:0:0:bcdca940bc4199008115094db79db1e7bc42670c3da27f81bc5105aa2657a102'):
                    raise ValueError(f"{name}: changed exact target, damage, variant, or independently rebound first enhancement")
            if name == "Chieftain's Spear":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) not in [(742155, 4, 'Weapon', 'Quarterstaffs', 1, 0), (742155, 4, 'Weapon', 'Quarterstaffs', 3, 1)]
                        or observed.get("positions") != [[1, 0], [3, 1]]
                        or observed.get("rank_categories") != ['Minimum level 4 weapons', 'Three-Barrel Cove (heroic) loot', 'Bleed items', 'Maiming items', 'Puncturing items', 'Red augment slot items', 'Quarterstaffs', 'Quarterstaffs (level 4)'] or o.get("rank_categories") != ['Minimum level 4 weapons', 'Three-Barrel Cove (heroic) loot', 'Bleed items', 'Maiming items', 'Puncturing items', 'Red augment slot items', 'Quarterstaffs', 'Quarterstaffs (level 4)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Chieftain%27s_Spear&oldid=742155'
                        or lines != ['+2 Enhancement Bonus', 'Bleed', 'Maiming', 'Puncturing', 'Red\xa0Augment\xa0Slot']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 628963, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 2], ['Bleed', 'Bool', 1]], 'revid': 628963}, 'prior_category_enhancement_receipt': {'item': "Chieftain's Spear", 'path': '/page/Item:Chieftain%27s_Spear', 'category': 'Quarterstaffs', 'category_revision': '671052', 'item_revision': '628963', 'ml': '4', 'line': '+2 Enhancement Bonus'}, 'prior_affix_carrier': 'partial:category:0:0:6e3f1af93ecb68e25733cc93f6ae10963cf926aac25e2440329d5f1be5ad3ad3', 'current_affix_carrier': 'partial:category:0:0:a260ccfa336a5e3916bf67abbe55c086addb613a85eda8669154bacb796a45aa', 'printed_first_enhancement': '+2 Enhancement Bonus+2 Enhancement Bonus: +2 enhancement bonus to attack and damage rolls.', 'printed_maiming': 'MaimingMaiming: This weapon has a twisted haft or grip and spikes along its blade, head, or point. Whenever you score a critical hit with this weapon it deals an amount of extra untyped damage depending on its critical multiplier: x2 - 1 to 6, x3 - 2 to 12, x4 - 3 to 18.', 'printed_location': "Three-Barrel Cove (heroic), Brine's Chest (Rare Encounter)", 'printed_weapon_type': 'Quarterstaff / Bludgeoning weapons', 'printed_damage': '[1d8] + 2 Pierce, Bludgeon, Magic', 'printed_critical': '18-20 / x2', 'printed_attack_modifier': 'STR, DEX', 'printed_damage_modifier': 'STR, DEX'}.items())
                        or meta.get("quests") != ['Three-Barrel Cove (heroic)']
                        or item.get("url_source") != 'wiki_socket_path:72d5aac5cccc0b510bac1a03164a4d0607702e579d66ab8d607ab28781bdaa66'
                        or item.get("affix_carrier_source") != 'partial:category:0:0:a260ccfa336a5e3916bf67abbe55c086addb613a85eda8669154bacb796a45aa'):
                    raise ValueError(f"{name}: changed exact current field, qualifier or revision binding")
            if name == "Archivist's Goggles":
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) not in [(741882, 1, 'Goggles', 'Eye items', 0, 0), (741882, 1, 'Goggles', 'Eye items', 1, 1)]
                        or observed.get("positions") != [[0, 0], [1, 1]]
                        or observed.get("rank_categories") != ['No minimum level items', 'Sacrifices reward items', 'Concentration +3 items', 'Power I items', 'Archivist set items', 'Non-sentient food items', 'Eye items'] or o.get("rank_categories") != ['No minimum level items', 'Sacrifices reward items', 'Concentration +3 items', 'Power I items', 'Archivist set items', 'Non-sentient food items', 'Eye items']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Archivist%27s_Goggles&oldid=741882'
                        or lines != ['Concentration +3', 'Power I', 'Archivist']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 628292, 'prior_typed_affix_receipt': {'affixes': [['Concentration', 'Competence', 3]], 'revid': 628292}, 'printed_ml': 'None', 'level_category_row': "9953\tArchivist's Goggles\titems\tcatalog\t.27 catalog identity", 'printed_item_type': 'Jewelry / Goggles', 'printed_slot': 'Eye', 'printed_location': 'Sacrifices, End reward', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'Also available as part of several Veteran I and Veteran II starter equipment sets.'], 'printed_set': 'Archivist'}.items())
                        or meta.get("quests") != ['Sacrifices']
                        or item.get("url_source") != "wiki"):
                    raise ValueError(f"{name}: changed exact current field, qualifier or revision binding")
            if name == 'Moldy Longbow':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (743880, 1, 'Weapon', 'Long Bows', 0, 0)
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_categories") != ['No minimum level weapons', 'Shipwreck Shore loot', 'Non-sentient food items', 'Starter items', 'Long Bows', 'Long Bows (no minimum level)'] or o.get("rank_categories") != ['No minimum level weapons', 'Shipwreck Shore loot', 'Non-sentient food items', 'Starter items', 'Long Bows', 'Long Bows (no minimum level)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Moldy_Longbow&oldid=743880'
                        or lines != ['Starter']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 640773, 'printed_ml': 'None', 'level_category_row': '116629\tMoldy Longbow\tweapons\tcatalog\t.27 catalog identity', 'printed_weapon_type': 'Long Bow / Ranged weapons', 'printed_location': 'Shipwreck Shore, Jeets Shimis', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_damage': '[1d8] - 1 Pierce', 'printed_critical': '20 / x3', 'printed_tips': ['This item cannot be fed to sentient jewels.', "This is one of the starting weapon selection choices from the Rogue, Jeets Shimis in the game's starting area, Shipwreck Shore."], 'duplicate_raw_positions': [5799, 5800]}.items())
                        or meta.get("quests") != ["Shipwreck Shore"]
                        or item.get("url_source") != 'wiki_receipt_path:c2da6a8404ed941dc6e0267b17f974598b7e9ae86a0ac1df3ff2149de946f4d7'):
                    raise ValueError(f"{name}: changed current Starter qualification, duplicate occurrence or exact identity")
            if name == 'Jolly Roger Bomb':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (743117, 5, 'Weapon', 'Darts', 0, 0)
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_categories") != ['Minimum level 5 weapons', 'Treasure of Crystal Cove reward items', 'Darts', 'Darts (level 5)', "Euphonia's Barter Box items"] or o.get("rank_categories") != ['Minimum level 5 weapons', 'Treasure of Crystal Cove reward items', 'Darts', 'Darts (level 5)', "Euphonia's Barter Box items"]
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Jolly_Roger_Bomb&oldid=743117'
                        or lines != ['Special: Casts Slay Living at caster level 10.']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 716588, 'printed_location': "Treasure of Crystal Cove, Turn in 100\xa0 Silver Doubloon at Euphonia's Barter Box", 'printed_weapon_type': 'Dart / Thrown weapons', 'printed_damage': '[1] + 0 Bludgeon', 'printed_critical': '20 / x1', 'printed_umd': '20', 'printed_binding': 'Unbound', 'printed_description': 'A glass flask filled with a dark gas. When it breaks on impact, nearby enemies are subjected to a Slay Living effect. (Slays any living enemy or deals 12 to 18 damage on a successful Fortitude save.\nD&D Dice: Slay a living enemy of deals 3d3+9 damage on a successful Fort save.)'}.items())
                        or meta.get("quests") != ["Treasure of Crystal Cove"]
                        or item.get("url_source") != 'wiki_receipt_path:3f699c075e0afae3d85418878714cfc680d199e5c65e57775682eeb8e8763a5e'):
                    raise ValueError(f"{name}: changed exact impact effect, source conditions, or identity")
            if name == 'Greater Vial of Seafog':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (742911, 5, 'Weapon', 'Darts', 0, 0)
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("rank_categories") != ['Minimum level 5 weapons', 'Treasure of Crystal Cove reward items', 'Darts', 'Darts (level 5)', "Euphonia's Barter Box items"] or o.get("rank_categories") != ['Minimum level 5 weapons', 'Treasure of Crystal Cove reward items', 'Darts', 'Darts (level 5)', "Euphonia's Barter Box items"]
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Greater_Vial_of_Seafog&oldid=742911'
                        or lines != ['Special: Casts Solid Fog at caster level 10.']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 716582, 'printed_location': "Treasure of Crystal Cove, Turn in 25\xa0 Golden Doubloon at Euphonia's Barter Box", 'printed_weapon_type': 'Dart / Thrown weapons', 'printed_damage': '[2d6] + 0 Bludgeon', 'printed_critical': '20 / x1', 'printed_umd': '20', 'printed_binding': 'Unbound', 'printed_description': 'A glass vial filled with water and thick mist. When it breaks on impact, a bank of Solid Fog is created on the enemy it struck.'}.items())
                        or meta.get("quests") != ["Treasure of Crystal Cove"]
                        or item.get("url_source") != 'wiki_receipt_path:a7e9a9738b88238b580c578bc6051721f916fc95a9a196a83630230840bb821b'):
                    raise ValueError(f"{name}: changed exact impact effect, source conditions, or identity")
            if name == 'Runed Ogre Femur':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (744139, 12, 'Weapon', 'Clubs', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Minimum level 12 weapons', "Flesh Maker's Laboratory loot", 'Anti-Magic Runes items', 'Purple augment slot items', 'Clubs', 'Clubs (level 12)'] or o.get("rank_categories") != ['Minimum level 12 weapons', "Flesh Maker's Laboratory loot", 'Anti-Magic Runes items', 'Purple augment slot items', 'Clubs', 'Clubs (level 12)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Runed_Ogre_Femur&oldid=744139'
                        or lines != ['+5 Enhancement Bonus', 'Anti-Magic Runes', 'Purple\xa0Augment\xa0Slot', 'Mythic Weapon Boost +2 or +4', 'Possible Reaper bonuses (at most one of the following):']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 634407, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 5]], 'revid': 634407}, 'prior_category_enhancement_receipt': {'item': 'Runed Ogre Femur', 'path': '/page/Item:Runed_Ogre_Femur', 'category': 'Clubs', 'category_revision': '671051', 'item_revision': '634407', 'ml': '12', 'line': '+5 Enhancement Bonus'}, 'prior_affix_carrier': 'partial:category:0:0:09b32d1ae59703692cd5e609807d5b3d247b8f611bb4a242417825cb10a54f75', 'current_affix_carrier': 'partial:category:0:0:e5b438cd6c29d61131a3f8f8dd7304a3da5eda0c9f355afa89bc9727c52dc25c', 'printed_first_enhancement': '+5 Enhancement Bonus+5 Enhancement Bonus: +5 enhancement bonus to attack and damage rolls.', 'printed_location': "Flesh Maker's Laboratory, End chest", 'printed_weapon_type': 'Club / Bludgeoning weapons', 'printed_damage': '1.40[1d8] + 5 Bludgeon, Magic', 'printed_critical': '20 / x2'}.items())
                        or meta.get("quests") != ["Flesh Maker's Laboratory"]
                        or item.get("url_source") != 'wiki_socket_path:7063103a5722e7f5e10b39de1f1238ec5d11f1f88f37e7ade933e1fe306d2c88'
                        or item.get("pack_source") != 'wiki_quests_export:The Necropolis, Part 4'
                        or item.get("affix_carrier_source") != 'partial:category:0:0:e5b438cd6c29d61131a3f8f8dd7304a3da5eda0c9f355afa89bc9727c52dc25c'):
                    raise ValueError(f"{name}: changed exact sourced effect, target qualifier or first enhancement")
            if name == 'Savage Sword':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (744150, 4, 'Weapon', 'Bastard Swords', 1, 0)
                        or observed.get("positions") != [[1, 0]]
                        or observed.get("rank_categories") != ['Minimum level 4 weapons', "Redwillow's Ruins loot", 'Enfeebling items', 'Red augment slot items', 'Bastard Swords', 'Bastard Swords (level 4)'] or o.get("rank_categories") != ['Minimum level 4 weapons', "Redwillow's Ruins loot", 'Enfeebling items', 'Red augment slot items', 'Bastard Swords', 'Bastard Swords (level 4)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Savage_Sword&oldid=744150'
                        or lines != ['+2 Enhancement Bonus', 'Enfeebling', 'Red\xa0Augment\xa0Slot', 'Mythic Weapon Boost +2 or +4', 'Possible Reaper bonuses (at most one of the following):']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 634465, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 2]], 'revid': 634465}, 'prior_category_enhancement_receipt': {'item': 'Savage Sword', 'path': '/page/Item:Savage_Sword', 'category': 'Bastard Swords', 'category_revision': '670917', 'item_revision': '634465', 'ml': '4', 'line': '+2 Enhancement Bonus'}, 'prior_affix_carrier': 'partial:category:0:0:f80539fc3accacffcfa2b439a95d41b3feca7eadc95f9563c86e1de6f60e5b37', 'current_affix_carrier': 'partial:category:0:0:c0f070e6db7741ededbc5ef6350283e39b2a65cdea531a4d422c37404bb74f0d', 'printed_first_enhancement': '+2 Enhancement Bonus+2 Enhancement Bonus: +2 enhancement bonus to attack and damage rolls.', 'printed_location': "Redwillow's Ruins, Savage Tooth's Chest", 'printed_weapon_type': 'Bastard Sword / Slashing weapons', 'printed_damage': '[1d10] + 2 Slash, Magic', 'printed_critical': '19-20 / x2'}.items())
                        or meta.get("quests") != ["Redwillow's Ruins"]
                        or item.get("url_source") != 'wiki_socket_path:700d3574d2ead1acd7de29a5fc40da02971c2d465091e4791d56b3370697b2e5'
                        or item.get("pack_source") != None
                        or item.get("affix_carrier_source") != 'partial:category:0:0:c0f070e6db7741ededbc5ef6350283e39b2a65cdea531a4d422c37404bb74f0d'):
                    raise ValueError(f"{name}: changed exact sourced effect, target qualifier or first enhancement")
            if name == '+1 Starter Longbow':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (741913, 2, 'Weapon', 'Long Bows', 2, 0)
                        or observed.get("positions") != [[2, 0]]
                        or observed.get("rank_categories") != ['Minimum level 2 weapons', 'The Voyage reward items', 'Flaming items', 'Non-sentient food items', 'Starter items', 'Long Bows', 'Long Bows (level 2)'] or o.get("rank_categories") != ['Minimum level 2 weapons', 'The Voyage reward items', 'Flaming items', 'Non-sentient food items', 'Starter items', 'Long Bows', 'Long Bows (level 2)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:%2B1_Starter_Longbow&oldid=741913'
                        or lines != ['+1 Enhancement Bonus', 'Flaming', 'Starter']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 627674, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 1], ['Flaming', 'Bool', 1]], 'revid': 627674}, 'prior_passive_receipt': {'name': '+1 Starter Longbow', 'url': '/page/Item:%2B1_Starter_Longbow', 'ml': 2, 'slot': 'Weapon', 'type': 'Long Bows', 'item_revision': 627674, 'lines': ['+1 Enhancement Bonus', 'Flaming'], 'coordinates': [[1, 1, 1]], 'category_revision': 671066}, 'prior_affix_carrier': 'partial:category:item:passive:acd60dffce351869809435fb55e885130688a3c7ce09c6a65302175200857f76', 'current_affix_carrier': 'partial:category:item:passive:6ed6c8d0784f79ea210805f8faa6a77fafe3f7a30349ac33663cfd8abb16be54', 'printed_ml': '2', 'printed_weapon_type': 'Long Bow / Ranged weapons', 'printed_location': 'The Voyage, End reward', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_damage': '[1d8] + 1 Pierce, Magic', 'printed_critical': '20 / x3', 'printed_tips': ['This item cannot be fed to sentient jewels.'], 'duplicate_raw_positions': [11, 12], 'printed_adjacent_tooltips': ['+1 Enhancement Bonus+1 Enhancement Bonus: +1 enhancement bonus to attack and damage rolls.', 'FlamingFlaming: This weapon is sheathed in fire. A flaming weapon deals an extra 1d61 to 6 fire damage on a successful hit.'], 'prior_category_enhancement_receipt': {'item': '+1 Starter Longbow', 'path': '/page/Item:%2B1_Starter_Longbow', 'category': 'Long Bows', 'category_revision': '671066', 'item_revision': '627674', 'ml': '2', 'line': '+1 Enhancement Bonus'}}.items())
                        or meta.get("quests") != ['The Voyage']
                        or item.get("url_source") != 'wiki_receipt_path:5ddcd0118749d26e5ac1ed3607e2a8f0d081aa5abbe318ae39bad7b42d9fb974'
                        or item.get("affix_carrier_source") != 'partial:category:item:passive:6ed6c8d0784f79ea210805f8faa6a77fafe3f7a30349ac33663cfd8abb16be54'):
                    raise ValueError(f"{name}: changed exact Starter qualification, duplicate positions, or adjacent carrier")
            if name == 'Ember Longbow':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (742407, 1, 'Weapon', 'Long Bows', 2, 0)
                        or observed.get("positions") != [[2, 0]]
                        or observed.get("rank_categories") != ['No minimum level weapons', 'Fire Touch items', 'Non-sentient food items', 'Starter items', 'Long Bows', 'Long Bows (no minimum level)'] or o.get("rank_categories") != ['No minimum level weapons', 'Fire Touch items', 'Non-sentient food items', 'Starter items', 'Long Bows', 'Long Bows (no minimum level)']
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Ember_Longbow&oldid=742407'
                        or lines != ['Masterwork', 'Fire Touch', 'Starter']
                        or any(observed.get(k) != v or o.get(k) != v for k, v in {'prior_metadata_revision': 679657, 'prior_typed_affix_receipt': {'affixes': [['Masterwork', 'Bool', 1], ['Fire Touch', 'Bool', 1]], 'revid': 679657}, 'prior_passive_receipt': {'name': 'Ember Longbow', 'url': '/page/Item:Ember_Longbow', 'ml': 1, 'slot': 'Weapon', 'type': 'Long Bows', 'item_revision': 679657, 'lines': ['Masterwork', 'Fire Touch'], 'coordinates': [[0, 0, 0], [1, 1, 1]]}, 'prior_affix_carrier': 'partial:item:passive:5d52a57b5f7079e56585807871208af10344ae2860860f660bed0502f6bc59ae', 'current_affix_carrier': 'partial:item:passive:402e3632fb63dcc429e55cbe7ba2f529e2f06c5007b1897644adfbc7ad73e5fc', 'printed_ml': 'None', 'printed_weapon_type': 'Long Bow / Ranged weapons', 'printed_location': 'The Grotto', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_damage': '[1d8] + 0 Pierce', 'printed_critical': '20 / x3', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'All Barbarians, Bards, Fighters, Rangers, and Rogues get this automatically upon completing (or electing to skip) The Grotto.'], 'duplicate_raw_positions': [1767, 1768], 'printed_adjacent_tooltips': ['MasterworkMasterwork: This weapon is more finely crafted than normal, providing a +1 enhancement bonus on attack rolls.', 'Fire TouchFire Touch: This weapon gives off a faint aura of warmth. A fire touch weapon deals an additional +1 fire damage on a successful hit.'], 'level_category_row': '89381\tEmber Longbow\tweapons\tcatalog\t.27 catalog identity'}.items())
                        or meta.get("quests") != ['The Grotto']
                        or item.get("url_source") != 'wiki_receipt_path:49356ae0b20135fed527b9ebea57df97fd20212bfcd1e86c9d4cbfe1e3f15c04'
                        or item.get("affix_carrier_source") != 'partial:item:passive:402e3632fb63dcc429e55cbe7ba2f529e2f06c5007b1897644adfbc7ad73e5fc'):
                    raise ValueError(f"{name}: changed exact Starter qualification, duplicate positions, or adjacent carrier")
            if name == "Ring of Waterbreathing":
                rev, ml, quest, expected_lines, tip, fields, grant, kind, url_source = (741890, 1, 'The Grotto', ['Water Breathing — 1 Charges (Recharged/Day:1)', 'Starter'], 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.', {'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Ring_of_Waterbreathing&oldid=741890', 'prior_metadata_revision': 634273, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 634273}, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Ring', 'printed_slot': 'Finger', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': "The Grotto, Sahuagin High Priestess's chest", 'printed_description': 'This simple gold band is engraved with the image of waves.', 'printed_tips': 'This item cannot be fed to sentient jewels.', 'rank_categories': ['No minimum level items', 'Binds to character', 'Binds on acquire', 'Gold items', 'The Grotto loot', 'Water Breathing clicky items', 'Non-sentient food items', 'Starter items', 'Finger items']}, {'name': 'Starter', 'type': 'Bool', 'value': 1}, 'direct_passive', 'wiki_receipt_path:afd2f92d97367146223837ed8c7c385fddf60632dcf4a848f14297227166bf25')
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, "Ring", "Finger items", 1, 1)
                        or lines != expected_lines or o.get("tooltip") != tip
                        or observed.get("positions") != [[1, 1]]
                        or meta.get("quests") != [quest] or item.get("url_source") != url_source
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                    raise ValueError(f"{name}: changed exact Starter source or restriction")
            if name == 'Flame Blade (level 15)':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (742748, 15, "Weapon", "Scimitars", pos, pos - 4)
                        or pos not in (4, 5) or lines != ['+6 Enhancement Bonus', 'Flameblade', 'Fiery 4', 'Flaming Blast 4', 'Incineration', 'Blinding Embers']
                        or observed.get("positions") != [[4, 0], [5, 1]]
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in {'printed_location': '', 'printed_weapon_type': 'Scimitar / Slashing weapons', 'printed_damage': '2[1d6] + 6 Fire', 'printed_critical': '18-20 / x2', 'printed_binding': 'Bound to Character\xa0on Acquire, Expires in: 30 minutes, Destroyed on Exiting Adventure, Destroyed on Death, Destroyed after Logout, Not Bankable', 'printed_umd': 'No UMD needed', 'printed_description': 'A blazing beam of red hot fire that sprang forth from your hands with the casting of the Flame Blade spell. The flames respond to the willpower and intuition of the wielder. As the Flame Blade is not physical, monks may use it without becoming uncentered.', 'printed_tips': ['Does not uncenter monks.', 'Immune to durability damage.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Flame_Blade_(level_15)&oldid=742748', 'rank_categories': ['Minimum level 15 weapons', 'Binds to character', 'Binds on acquire', 'Destroyed on Leaving Adventure', 'Destroyed on Death', 'Destroyed after Logout', 'Fire items', 'Energy Weapons', 'Flameblade items', 'Fiery 4 items', 'Flaming Blast 4 items', 'Incineration items', 'Blinding Embers items', 'Weapons', 'Scimitars', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Scimitars (level 15)', 'Weapons with a WIS attack modifier', 'Weapons with a WIS damage modifier', 'Named items'], 'printed_adjacent_tooltips': ['+6 Enhancement Bonus+6 Enhancement Bonus: +6 enhancement bonus to attack and damage rolls.', 'FlamebladeFlameblade: This blade is made of pure fire and is surprisingly light to the touch. It bypasses the Incorporeal chances of Ethereal monsters innately.', 'Fiery 4Fiery 4: This effect causes the edges of this weapon to burn with enchanted flames, dealing 4d6 Fire damage on each hit.', 'Flaming Blast 4Flaming Blast 4: This weapon burns with deadly magical fire, dealing 4d64 to 24 Fire damage on a successful hit, and an additional 4d64 to 24 Fire damage on a critical hit.'], 'prior_metadata_revision': 707104, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 6], ['Flameblade', 'Bool', 1], ['Fiery', 'Bool', 1], ['Flaming Blast', 'Bool', 1]], 'revid': 707104}, 'prior_passive_receipt': {'name': 'Flame Blade (level 15)', 'url': '/page/Item:Flame_Blade_(level_15)', 'ml': 15, 'type': 'Scimitars', 'slot': 'Weapon', 'item_revision': 707104, 'category_revision': 671063, 'lines': ['+6 Enhancement Bonus', 'Flameblade', 'Fiery 4', 'Flaming Blast 4'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_category_enhancement_receipt': {'item': 'Flame Blade (level 15)', 'path': '/page/Item:Flame_Blade_(level_15)', 'category': 'Scimitars', 'category_revision': '671063', 'item_revision': '707104', 'ml': '15', 'line': '+6 Enhancement Bonus'}, 'prior_affix_carrier': 'partial:category:item:passive:8275c4df3fbc65d4edac41950280d69507be29e4a6cd2ee5b59d79e2f5aaa045', 'current_affix_carrier': 'partial:category:item:passive:023a540fc6f77e9233aa5606876042ae78bf4a654458a7e12328f94b685ac09f'}.items())
                        or meta.get("quests") != [] or item.get("url_source") != 'wiki_receipt_path:c11bb40da27227cc1304e60111ea673d0707014d57da7b92f2f89ef5c4c36581'
                        or item.get("affix_carrier_source") != 'partial:category:item:passive:023a540fc6f77e9233aa5606876042ae78bf4a654458a7e12328f94b685ac09f'):
                    raise ValueError(f"{name}: changed exact Flame Blade source, variant or carrier")
            if name == 'Flame Blade (level 20)':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (742749, 20, "Weapon", "Scimitars", pos, pos - 4)
                        or pos not in (4, 5) or lines != ['+8 Enhancement Bonus', 'Flameblade', 'Fiery 4', 'Flaming Blast 4', 'Overwhelming Incineration', 'Blinding Embers']
                        or observed.get("positions") != [[4, 0], [5, 1]]
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in {'printed_location': '', 'printed_weapon_type': 'Scimitar / Slashing weapons', 'printed_damage': '3[1d6] + 8 Fire', 'printed_critical': '18-20 / x2', 'printed_binding': 'Bound to Character\xa0on Acquire, Expires in: 30 minutes, Destroyed on Exiting Adventure, Destroyed on Death, Destroyed after Logout, Not Bankable', 'printed_umd': 'No UMD needed', 'printed_description': 'A blazing beam of red hot fire that sprang forth from your hands with the casting of the Flame Blade spell. The flames respond to the willpower and intuition of the wielder. As the Flame Blade is not physical, monks may use it without becoming uncentered.', 'printed_tips': ['Does not uncenter monks.', 'Immune to durability damage.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Flame_Blade_(level_20)&oldid=742749', 'rank_categories': ['Minimum level 20 weapons', 'Binds to character', 'Binds on acquire', 'Destroyed on Leaving Adventure', 'Destroyed on Death', 'Destroyed after Logout', 'Fire items', 'Energy Weapons', 'Flameblade items', 'Fiery 4 items', 'Flaming Blast 4 items', 'Overwhelming Incineration items', 'Blinding Embers items', 'Weapons', 'Scimitars', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Scimitars (level 20)', 'Weapons with a WIS attack modifier', 'Weapons with a WIS damage modifier', 'Named items'], 'printed_adjacent_tooltips': ['+8 Enhancement Bonus+8 Enhancement Bonus: +8 enhancement bonus to attack and damage rolls.', 'FlamebladeFlameblade: This blade is made of pure fire and is surprisingly light to the touch. It bypasses the Incorporeal chances of Ethereal monsters innately.', 'Fiery 4Fiery 4: This effect causes the edges of this weapon to burn with enchanted flames, dealing 4d6 Fire damage on each hit.', 'Flaming Blast 4Flaming Blast 4: This weapon burns with deadly magical fire, dealing 4d64 to 24 Fire damage on a successful hit, and an additional 4d64 to 24 Fire damage on a critical hit.'], 'prior_metadata_revision': 707105, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 8], ['Flameblade', 'Bool', 1], ['Fiery', 'Bool', 1], ['Flaming Blast', 'Bool', 1]], 'revid': 707105}, 'prior_passive_receipt': {'name': 'Flame Blade (level 20)', 'url': '/page/Item:Flame_Blade_(level_20)', 'ml': 20, 'type': 'Scimitars', 'slot': 'Weapon', 'item_revision': 707105, 'category_revision': 671063, 'lines': ['+8 Enhancement Bonus', 'Flameblade', 'Fiery 4', 'Flaming Blast 4'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_category_enhancement_receipt': {'item': 'Flame Blade (level 20)', 'path': '/page/Item:Flame_Blade_(level_20)', 'category': 'Scimitars', 'category_revision': '671063', 'item_revision': '707105', 'ml': '20', 'line': '+8 Enhancement Bonus'}, 'prior_affix_carrier': 'partial:category:item:passive:3aa328dd631ccd8771bb21e9c654a94f1455c4225427cc04a2156486702b35c3', 'current_affix_carrier': 'partial:category:item:passive:1d9f269aaa5904cccc9842f29c18f85687f64907ba581b34d0a9d0f5e201e106'}.items())
                        or meta.get("quests") != [] or item.get("url_source") != 'wiki_receipt_path:3c91364b7fa05721b4f694a077c421a4c68619373c6ec6906b466f36638e45b3'
                        or item.get("affix_carrier_source") != 'partial:category:item:passive:1d9f269aaa5904cccc9842f29c18f85687f64907ba581b34d0a9d0f5e201e106'):
                    raise ValueError(f"{name}: changed exact Flame Blade source, variant or carrier")
            if name == 'Flame Blade (level 25)':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (742750, 25, "Weapon", "Scimitars", pos, pos - 4)
                        or pos not in (4, 5) or lines != ['+10 Enhancement Bonus', 'Flameblade', 'Fiery 5', 'Flaming Blast 5', 'Overwhelming Incineration', 'Blinding Embers']
                        or observed.get("positions") != [[4, 0], [5, 1]]
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in {'printed_location': '', 'printed_weapon_type': 'Scimitar / Slashing weapons', 'printed_damage': '4[1d6] + 10 Fire', 'printed_critical': '18-20 / x2', 'printed_binding': 'Bound to Character\xa0on Acquire, Expires in: 30 minutes, Destroyed on Exiting Adventure, Destroyed on Death, Destroyed after Logout, Not Bankable', 'printed_umd': 'No UMD needed', 'printed_description': 'A blazing beam of red hot fire that sprang forth from your hands with the casting of the Flame Blade spell. The flames respond to the willpower and intuition of the wielder. As the Flame Blade is not physical, monks may use it without becoming uncentered.', 'printed_tips': ['Does not uncenter monks.', 'Immune to durability damage.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Flame_Blade_(level_25)&oldid=742750', 'rank_categories': ['Minimum level 25 weapons', 'Binds to character', 'Binds on acquire', 'Destroyed on Leaving Adventure', 'Destroyed on Death', 'Destroyed after Logout', 'Fire items', 'Energy Weapons', 'Flameblade items', 'Fiery 5 items', 'Flaming Blast 5 items', 'Overwhelming Incineration items', 'Blinding Embers items', 'Weapons', 'Scimitars', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Scimitars (level 25)', 'Weapons with a WIS attack modifier', 'Weapons with a WIS damage modifier', 'Named items'], 'printed_adjacent_tooltips': ['+10 Enhancement Bonus+10 Enhancement Bonus: +10 enhancement bonus to attack and damage rolls.', 'FlamebladeFlameblade: This blade is made of pure fire and is surprisingly light to the touch. It bypasses the Incorporeal chances of Ethereal monsters innately.', 'Fiery 5Fiery 5: This effect causes the edges of this weapon to burn with enchanted flames, dealing 5d6 Fire damage on each hit.', 'Flaming Blast 5Flaming Blast 5: This weapon burns with deadly magical fire, dealing 5d65 to 30 Fire damage on a successful hit, and an additional 5d65 to 30 Fire damage on a critical hit.'], 'prior_metadata_revision': 707106, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 10], ['Flameblade', 'Bool', 1], ['Fiery', 'Bool', 1], ['Flaming Blast', 'Bool', 1]], 'revid': 707106}, 'prior_passive_receipt': {'name': 'Flame Blade (level 25)', 'url': '/page/Item:Flame_Blade_(level_25)', 'ml': 25, 'type': 'Scimitars', 'slot': 'Weapon', 'item_revision': 707106, 'category_revision': 671063, 'lines': ['+10 Enhancement Bonus', 'Flameblade', 'Fiery 5', 'Flaming Blast 5'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_category_enhancement_receipt': {'item': 'Flame Blade (level 25)', 'path': '/page/Item:Flame_Blade_(level_25)', 'category': 'Scimitars', 'category_revision': '671063', 'item_revision': '707106', 'ml': '25', 'line': '+10 Enhancement Bonus'}, 'prior_affix_carrier': 'partial:category:item:passive:ce8e5e613f4a63dfc6c47ae1e0836fa7668a77a761aef34a2950ba5ad012f8b4', 'current_affix_carrier': 'partial:category:item:passive:a4623d6714ab1379aa565240b15aab08a1ead8785b62d06fda1438c432dc4f6a'}.items())
                        or meta.get("quests") != [] or item.get("url_source") != 'wiki_receipt_path:9b35f7a274bedf71d8570093fc538cce427555e60574bb9f4520fd1be7144912'
                        or item.get("affix_carrier_source") != 'partial:category:item:passive:a4623d6714ab1379aa565240b15aab08a1ead8785b62d06fda1438c432dc4f6a'):
                    raise ValueError(f"{name}: changed exact Flame Blade source, variant or carrier")
            if name == 'Flame Blade (level 30)':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (742751, 30, "Weapon", "Scimitars", pos, pos - 4)
                        or pos not in (4, 5) or lines != ['+15 Enhancement Bonus', 'Flameblade', 'Fiery 9', 'Flaming Blast 9', 'Overwhelming Incineration', 'Legendary Blinding Embers']
                        or observed.get("positions") != [[4, 0], [5, 1]]
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in {'printed_location': '', 'printed_weapon_type': 'Scimitar / Slashing weapons', 'printed_damage': '5[1d6+2] + 15 Fire', 'printed_critical': '18-20 / x2', 'printed_binding': 'Bound to Character\xa0on Acquire, Expires in: 30 minutes, Destroyed on Exiting Adventure, Destroyed on Death, Destroyed after Logout, Not Bankable', 'printed_umd': 'No UMD needed', 'printed_description': 'A blazing beam of red hot fire that sprang forth from your hands with the casting of the Flame Blade spell. The flames respond to the willpower and intuition of the wielder. As the Flame Blade is not physical, monks may use it without becoming uncentered.', 'printed_tips': ['Does not uncenter monks.', 'Immune to durability damage.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Flame_Blade_(level_30)&oldid=742751', 'rank_categories': ['Minimum level 30 weapons', 'Binds to character', 'Binds on acquire', 'Destroyed on Leaving Adventure', 'Destroyed on Death', 'Destroyed after Logout', 'Fire items', 'Energy Weapons', 'Flameblade items', 'Fiery 9 items', 'Flaming Blast 9 items', 'Overwhelming Incineration items', 'Legendary Blinding Embers items', 'Weapons', 'Scimitars', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Scimitars (level 30)', 'Weapons with a WIS attack modifier', 'Weapons with a WIS damage modifier', 'Named items'], 'printed_adjacent_tooltips': ['+15 Enhancement Bonus+15 Enhancement Bonus: +15 enhancement bonus to attack and damage rolls.', 'FlamebladeFlameblade: This blade is made of pure fire and is surprisingly light to the touch. It bypasses the Incorporeal chances of Ethereal monsters innately.', 'Fiery 9Fiery 9: This effect causes the edges of this weapon to burn with enchanted flames, dealing 9d6 Fire damage on each hit.', 'Flaming Blast 9Flaming Blast 9: This weapon burns with deadly magical fire, dealing 9d69 to 54 Fire damage on a successful hit, and an additional 9d69 to 54 Fire damage on a critical hit.'], 'prior_metadata_revision': 707107, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 15], ['Flameblade', 'Bool', 1], ['Fiery', 'Bool', 1], ['Flaming Blast', 'Bool', 1]], 'revid': 707107}, 'prior_passive_receipt': {'name': 'Flame Blade (level 30)', 'url': '/page/Item:Flame_Blade_(level_30)', 'ml': 30, 'type': 'Scimitars', 'slot': 'Weapon', 'item_revision': 707107, 'category_revision': 671063, 'lines': ['+15 Enhancement Bonus', 'Flameblade', 'Fiery 9', 'Flaming Blast 9'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_category_enhancement_receipt': {'item': 'Flame Blade (level 30)', 'path': '/page/Item:Flame_Blade_(level_30)', 'category': 'Scimitars', 'category_revision': '671063', 'item_revision': '707107', 'ml': '30', 'line': '+15 Enhancement Bonus'}, 'prior_affix_carrier': 'partial:category:item:passive:1371a51c88a7e53e995a9e631f74ab62839e25915520f3109a1b80bbbf660b00', 'current_affix_carrier': 'partial:category:item:passive:b4ea6c6c79501166321fa0554f9e63e6a89c1e8a0e465b60bbc374928b1f9087'}.items())
                        or meta.get("quests") != [] or item.get("url_source") != 'wiki_receipt_path:fafede536583a0aa6d9c37106efb6a3ec57525f7fd1429daa0593112cfbc6948'
                        or item.get("affix_carrier_source") != 'partial:category:item:passive:b4ea6c6c79501166321fa0554f9e63e6a89c1e8a0e465b60bbc374928b1f9087'):
                    raise ValueError(f"{name}: changed exact Flame Blade source, variant or carrier")
            if name == "Apprentice's Robe":
                if ((r, proof["ml"], proof["slot"], proof["type"]) != (741897, 1, 'Armor', 'Cloth armor')
                        or [pos, raw] not in [[0, 0], [2, 2]] or lines != ['Concentration +1', 'Lesser Arcane Augmentation I', 'Starter']
                        or observed.get("positions") != [[0, 0], [2, 2]]
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in {'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Apprentice%27s_Robe&oldid=741897', 'printed_ml': 'None', 'printed_armor_type': 'Clothing', 'printed_armor_bonus': '+0', 'printed_race_excluded': 'Warforged', 'printed_location': "The Grotto, Sahuagin High Priestess's chest, Alchemists, Sorcerers, Warlocks, and Wizards", 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_description': 'This slightly tattered cloth robe is said to provide assistance to those studying the arcane.', 'printed_notes': 'All new non-Veteran, non-Warforged Alchemists, Sorcerers, Wizards, or Warlocks get this automatically upon completing (or electing to skip) The Grotto.', 'printed_tips': 'This item cannot be fed to sentient jewels.', 'rank_categories': ['Binds to character', 'Binds on acquire', 'Cloth items', 'Concentration +1 items', 'Lesser Arcane Augmentation I items', 'Non-sentient food items', 'Starter items', 'The Grotto loot', 'No minimum level armor', 'Items', 'Cloth armor'], 'prior_metadata_revision': 708620, 'prior_typed_affix_receipt': {'affixes': [['Concentration', 'Competence', 1]], 'revid': 708620}, 'prior_url_source': 'wiki_receipt_path:4b10991d299f897942ae5af90ad06421f9f29fafb9230723e74e312481901046', 'current_url_source': 'wiki_receipt_path:4b10991d299f897942ae5af90ad06421f9f29fafb9230723e74e312481901046', 'held_augmentation_tooltip': 'Lesser Arcane Augmentation I Arcane Augmentation I: This item increases your caster level when casting  first level sorcerer or wizard spells by one.'}.items())
                        or meta.get("quests") != ['The Grotto'] or item.get("url_source") != 'wiki_receipt_path:4b10991d299f897942ae5af90ad06421f9f29fafb9230723e74e312481901046'
                        or item.get("affixes") != [{'name': 'Lesser Arcane Augmentation', 'type': 'Untyped', 'value': '1'}]
                        or item.get("affix_carrier_source") != None):
                    raise ValueError(f"{name}: changed exact Starter source, identity or retained qualifier")
            if name == '+1 Starter Shortbow':
                if ((r, proof["ml"], proof["slot"], proof["type"]) != (741918, 2, 'Weapon', 'Short Bows')
                        or [pos, raw] not in [[1, 0]] or lines != ['+1 Enhancement Bonus', 'Starter']
                        or observed.get("positions") != [[1, 0]]
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in {'source_revision_url': 'https://ddowiki.com/index.php?title=Item:%2B1_Starter_Shortbow&oldid=741918', 'printed_ml': '2', 'printed_weapon_type': 'Short Bow / Ranged weapons', 'printed_damage': '[1d6] + 1 Pierce, Magic', 'printed_critical': '20 / x3', 'printed_umd': 'No UMD needed', 'printed_location': 'The Voyage, End reward', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_description': 'A smaller wooden bow with a shorter firing distance.', 'printed_tips': 'This item is also a Veteran Award Starter Item for Fighter, Barbarian, Paladin, Ranger, Rogue or Bard.', 'printed_non_sentient': 'This item cannot be fed to sentient jewels.', 'rank_categories': ['Non-sentient food items', 'Minimum level 2 weapons', 'Binds to character', 'Binds on acquire', 'Wood items', 'The Voyage reward items', 'Starter items', 'Weapons', 'Short Bows', 'Ranged weapons', 'Martial weapons', 'Short Bows (level 2)'], 'prior_metadata_revision': 627679, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 1]], 'revid': 627679}, 'prior_url_source': 'wiki_receipt_path:cafe1fc9a01ee3acc502d7076ba5a621a05d77ad84254d81516347efb24c2786', 'current_url_source': 'wiki_receipt_path:a90d325e714c1c57118bebd6a2019f81cc7cc5d022b360f113bc02b04c163fce', 'prior_affix_carrier': 'partial:item:first:0f136658c02a7ef9c4084b9bae5ce68e29a29a0726d60266b703f0e26bc786ff', 'current_affix_carrier': 'partial:item:first:c648b55522a761d8335c6ea0d06f00cde643dd2cbc534ec5428700dcd12987a6', 'prior_individual_url_receipt': {'item_path': '/page/Item:%2B1_Starter_Shortbow', 'canonical_path': '/page/Item:%2B1_Starter_Shortbow', 'ml': '2', 'revision': '627679', 'metadata_revision': '627679', 'category': 'Short Bows', 'slot': 'Weapon'}, 'printed_first_enhancement': '+1 Enhancement Bonus+1 Enhancement Bonus: +1 enhancement bonus to attack and damage rolls.'}.items())
                        or meta.get("quests") != ['The Voyage'] or item.get("url_source") != 'wiki_receipt_path:a90d325e714c1c57118bebd6a2019f81cc7cc5d022b360f113bc02b04c163fce'
                        or item.get("affixes") != []
                        or item.get("affix_carrier_source") != 'partial:item:first:c648b55522a761d8335c6ea0d06f00cde643dd2cbc534ec5428700dcd12987a6'):
                    raise ValueError(f"{name}: changed exact Starter source, identity or retained qualifier")
            if name == 'Battleworn Shield':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (741895, 1, 'Offhand', 'Small shields', 1, 0)
                        or lines != ['Masterwork', 'Starter'] or observed.get("positions") != [[1, 0]]
                        or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in {'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Battleworn_Shield&oldid=741895', 'printed_ml': 'None', 'printed_shield_type': 'Small Shield', 'printed_shield_bonus': '+2', 'printed_damage_reduction': '2', 'printed_damage': '[1d6] + 0 Bludgeon', 'printed_critical': '20 / x2', 'printed_location': "The Grotto, Sahuagin High Priestess's chest, Non-Warforged Clerics, Favored Souls, Fighters, and Paladins", 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_description': 'This light steel shield appears to be of exceptional quality despite years of use.', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'All new non-Veteran Clerics, Favored Souls, Fighters, and Paladins get this automatically upon completing (or electing to skip) The Grotto.'], 'rank_categories': ['No minimum level small shields', 'Binds to character', 'Binds on acquire', 'Steel items', 'The Grotto loot', 'Non-sentient food items', 'Starter items', 'Named shields', 'Small shields'], 'prior_metadata_revision': 628498, 'prior_typed_affix_receipt': {'affixes': [['Masterwork', 'Bool', 1]], 'revid': 628498}, 'prior_passive_receipt': {'name': 'Battleworn Shield', 'url': '/page/Item:Battleworn_Shield', 'ml': 1, 'slot': 'Offhand', 'type': 'Small shields', 'item_revision': 628498, 'shield_bonus': 2, 'printed_ml': 'None', 'lines': ['Masterwork'], 'coordinates': [[0, 0, 0]]}, 'prior_affix_carrier': 'partial:item:passive:3f068524d3c658e3d52f114828844f6134c49727e69637115ef7c6c5fed74b8b', 'current_affix_carrier': 'partial:item:passive:61754de664d1b161e8ca745d3ff51d3c1000e525bda4a700c930ceb140869ae3', 'printed_adjacent_tooltips': ['MasterworkMasterwork: This armor is more finely crafted than normal, reducing the Armom Check Penalty by 1.']}.items())
                        or meta.get("quests") != ['The Grotto'] or item.get("url_source") != 'wiki_receipt_path:e8a115ccc7cef540365849ec2e5adcf9f187c4b0b9f95807ffc17c0b84eb6dac'
                        or item.get("affix_carrier_source") != 'partial:item:passive:61754de664d1b161e8ca745d3ff51d3c1000e525bda4a700c930ceb140869ae3'):
                    raise ValueError(f"{name}: changed exact Starter shield source or carrier")
            if name in ("Claws of Phinorae", "Legendary Claws of Phinorae"):
                # Two exact printed ranks, not inferred bonus magnitudes. The
                # existing Dragon's Edge splitter owns the explicit bypass.
                categories = {
                    "Claws of Phinorae": ["Corroding 7 items", "Dragon's Edge 3 items", "Armor-Piercing - 9% items"],
                    "Legendary Claws of Phinorae": ["Corroding 16 items", "Dragon's Edge 7 items", "Armor-Piercing - 23% items"],
                }[name]
                if (observed.get("rank_categories") != categories or o.get("rank_categories") != categories
                        or [pos, raw] not in observed["positions"]):
                    raise ValueError(f"{name}: changed exact rank categories or occurrence")
            if (name, pos) == ("Arcane Goggles", 1):
                # Direct item revision prints None; the already-reviewed category
                # census names this exact existing catalog identity.
                category_row = '9664\tArcane Goggles\titems\tcatalog\t.27 catalog identity'
                if (observed.get("wiki_minimum_level_literal") != "None"
                        or o.get("wiki_minimum_level_literal") != "None"
                        or observed.get("level_category_row") != category_row
                        or o.get("level_category_row") != category_row
                        or not observed.get("source_revision_url", "").endswith("&oldid=628287")):
                    raise ValueError(f"{name}: exact direct passive minimum-level receipt changed")
            if name in ("Epic Robe of Insight", "Robe of Insight"):
                # The item page itself explicitly resolves the misleading armor-type tooltip.
                note = 'Minor bug: Description reads armor bonus to AC, but item gives quality bonus to AC. Categorized as "Misc" in Armor Class breakdown in character sheet.'
                if observed.get("quality_correction_note") != note or o.get("quality_correction_note") != note:
                    raise ValueError(f"{name}: changed source quality correction")
            if name == "Giantcraft Docent":
                # Keep the separately printed body-specific AC values distinct from the enchantment.
                cells = ['Armor Bonus', 'Adamantine Body:\t+12\nMithral Body:\t+5\nComposite Plating:\t+1']
                if observed.get("body_armor_cells") != cells or o.get("body_armor_cells") != cells:
                    raise ValueError("Giantcraft Docent: changed body armor context")
            if name == "Molb's Fist":
                # Exact direct item tooltip supplies 13% Equipment Cold critical chance.
                # Reuse the signed same-revision typed harvest and archived Roman
                # membership to preserve the original rank carrier (not a new value).
                from src.wiki_affix_carriers import lore_rank_carrier, _lore_members
                lore_path = SHARD / "roman_element_lore.json"
                members = _lore_members(lore_path, lore_path.stat().st_mtime_ns)[name]
                member = {'stat': 'Ice Lore', 'numeral': 'III', 'from': '3', 'to': '13', 'category': 'Category:Ice Lore III items'}
                typed = _rows(SHARD / "wiki_item_affixes.json")[name]
                identity = [path, proof["ml"], proof["type"], proof["slot"], r]
                token, grants = lore_rank_carrier(name, typed, members, identity)
                if (members != [member] or o.get("lore_member") != member
                        or observed.get("lore_member") != member
                        or token != 'lore:a7473f43db4d65915c6b81885e90ed660cf91f33fd1cc310af5a9582aa1d0140' or o.get("lore_receipt") != token
                        or observed.get("lore_receipt") != token
                        or grants[1] != expected[4]):
                    raise ValueError(f"{name}: changed exact Roman Lore source or rank")
            if name == "Witchdoctor's Mantle":
                # The existing same-revision armor receipt already pins literal None
                # to the catalog's ML1 representation; retain that evidence verbatim.
                level_owner = _rows(SHARD / "armor_effect_prefixes.json")[name]
                expected_level_owner = '13a7ebc704a861c6b49f4c32634baf95fa7e6bafb1dc37fa9e2c6a6a6df1c1ed'
                if (observed.get("wiki_minimum_level_literal") != "None" or o.get("wiki_minimum_level_literal") != "None"
                        or observed.get("level_identity_receipt") != expected_level_owner
                        or o.get("level_identity_receipt") != expected_level_owner
                        or digest(level_owner) != expected_level_owner):
                    raise ValueError(f"{name}: exact direct passive minimum-level receipt changed")
            grant = dict(expected[4])
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] in ("direct_magi_class", "direct_starter_presence"):
            # Preserve the two independent exact printed requirements/flags.
            if o["kind"] == "direct_magi_class":
                identity = ("Robe of the Magi", 708657, 14, "Armor", "Cloth armor", 0, 0)
                label = "Class Required: Wizard, Sorcerer, Bard (UMD: 0)"
                tip = label
                grant = dict(name="Class Required: Wizard, Sorcerer, Bard (UMD", value="0")
            else:
                identity = ("+1 Starter Heavy Mace", 627668, 2, "Weapon", "Heavy Maces", 3, 1)
                label = "Starter"
                tip = "StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels."
                if o.get("category") != "Starter items" or observed.get("category") != "Starter items":
                    raise ValueError(f"{name}: changed exact starter category")
                grant = dict(name="Starter", type="Bool", value=1)
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, raw]]
                    or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                raise ValueError(f"{name}: changed exact class or starter field")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_poison_stance_presence":
            # Preserve complete critical-hit and centered stance qualifiers,
            # not unconditional stat grants or inferred damage.
            exact = {
                'Ivy Wraps (level 15)': (672364, 15, 'Weapon', 'Handwraps', 'Constitution Poison, Lesser', 'Constitution Poison, Lesser', 'Constitution Poison, LesserConstitution Poison, Lesser:  The deadly poison coating this weapon deals an extra 1d61 to 6 constitution damage when you score a critical hit on an enemy. Some creatures may be immune or resistant to ability damage.', 'https://ddowiki.com/index.php?title=Item:Item:Ivy_Wraps_(level_15)&oldid=672364', 'Constitution Poison, Lesser items'),
                "Epic Jidz-Tet'ka": (696587, 20, 'Bracers', 'Wrist items', 'Tet-zik, The Enlightened Change', 'Tet-zik, The Enlightened Change\nKos-zik, The Air-Change\nRiik-zik, The Fire-Change\nThok-zik, The Earth-Change\nSed-zik, The Water-Change', 'Tet-zik, The Enlightened ChangeWhile you are centered, this item grants you a bonus depending on your current monk stance.\nKos-zik, The Air-Change+10 Insight bonus to Jump.\nRiik-zik, The Fire-Change+50 Insight bonus to Healing Amplification.\nThok-zik, The Earth-ChangeReinforced Fists: This item surrounds your fists with kinetic energy. Your unarmed damage is boosted by one half die.\nSed-zik, The Water-ChangeOn unarmed vorpal: helpless paralysis poison (DC 17 fortitude save negates), then 1d61 to 6 DEX damage.', 'https://ddowiki.com/index.php?title=Item:Item:Epic_Jidz-Tet%27ka&oldid=696587', 'Tet-zik, the Enlightened Change items'),
                'Ivy Wraps (level 16)': (672365, 16, 'Weapon', 'Handwraps', 'Constitution Poison, Lesser', 'Constitution Poison, Lesser', 'Constitution Poison, LesserConstitution Poison, Lesser:  The deadly poison coating this weapon deals an extra 1d61 to 6 constitution damage when you score a critical hit on an enemy. Some creatures may be immune or resistant to ability damage.', 'https://ddowiki.com/index.php?title=Item:Ivy_Wraps_(level_16)&oldid=672365', 'Constitution Poison, Lesser items'),
                "Legendary Jidz-Tet'ka": (632500, 30, 'Bracers', 'Wrist items', 'Legendary Tet-zik, The Enlightened Change', 'Legendary Tet-zik, The Enlightened Change\nKos-zik, The Air-Change\nRiik-zik, The Fire-Change\nThok-zik, The Earth-Change\nSed-zik, The Water-Change', 'Legendary Tet-zik, The Enlightened ChangeWhile you are centered, this item grants you a bonus depending on your current monk stance.\nKos-zik, The Air-Change+20 Insight Bonus to Jump and Tumble, +5 Insight Bonus to Sneak Attack and Damage\nRiik-zik, The Fire-ChangeGrants Superior Reinforced Fists\nThok-zik, The Earth-Change+10 PRR, +5 to critical confirmation rolls\nSed-zik, The Water-Change+10 MRR cap, +5 Luck bonus to Attacks and Saves', 'https://ddowiki.com/index.php?title=Item:Legendary_Jidz-Tet%27ka&oldid=632500', 'Legendary Tet-zik, the Enlightened Change items'),
                'Ivy Wraps (level 17)': (672366, 17, 'Weapon', 'Handwraps', 'Constitution Poison, Greater', 'Constitution Poison, Greater', 'Constitution Poison, GreaterConstitution Poison, Greater:  The deadly poison coating this weapon deals one point of constitution damage every time it strikes an enemy. Some creatures may be immune or resistant to ability damage.', 'https://ddowiki.com/index.php?title=Item:Ivy_Wraps_(level_17)&oldid=672366', 'Constitution Poison, Greater items'),
                "Perfected Jidz-Tet'ka": (633923, 30, 'Bracers', 'Wrist items', 'Legendary Tet-zik, The Enlightened Change', 'Legendary Tet-zik, The Enlightened Change\nKos-zik, The Air-Change\nRiik-zik, The Fire-Change\nThok-zik, The Earth-Change\nSed-zik, The Water-Change', 'Legendary Tet-zik, The Enlightened ChangeWhile you are centered, this item grants you a bonus depending on your current monk stance.\nKos-zik, The Air-Change+20 Insight Bonus to Jump and Tumble, +5 Insight Bonus to Sneak Attack and Damage\nRiik-zik, The Fire-ChangeGrants Superior Reinforced Fists\nThok-zik, The Earth-Change+10 PRR, +5 to critical confirmation rolls\nSed-zik, The Water-Change+10 MRR cap, +5 Luck bonus to Attacks and Saves', 'https://ddowiki.com/index.php?title=Item:Perfected_Jidz-Tet%27ka&oldid=633923', 'Legendary Tet-zik, the Enlightened Change items'),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported poison or stance flag")
            rev, ml, slot, typ, effect, label, tip, permalink, category = exact
            position = 5 if name == "Perfected Jidz-Tet'ka" else 4
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, slot, typ, position, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(position)) != tip
                    or observed.get("positions") != [[position, 0]]
                    or observed.get("source_revision_url") != permalink
                    or o.get("category") != category or observed.get("category") != category):
                raise ValueError(f"{name}: changed exact poison or stance flag")
            grant = dict(name=effect, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_reinforced_fists":
            label = "Greater Reinforced Fists"
            tip = "Greater Reinforced FistsReinforced Fists: This item surrounds your fists with kinetic energy. Your unarmed damage is boosted by one die."
            category = "Greater Reinforced Fists items"
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Epic Scraps of Enlightenment", 672348, 28, "Weapon", "Handwraps", 4, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("4") != tip
                    or observed.get("positions") != [[4, 0]]
                    or observed.get("source_revision_url") != "https://ddowiki.com/index.php?title=Item:Epic_Scraps_of_Enlightenment&oldid=672348"
                    or o.get("category") != category or observed.get("category") != category):
                raise ValueError(f"{name}: changed exact reinforced fists presence")
            grant = dict(name=label, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_material_stance_presence":
            # Direct enchantment placement, not an inferred material-based
            # bonus or an unconditional +54 fire spell power.
            exact = {
                'Epic Weathered Targe': (630590, 20, 'Offhand', 'Small shields', 5, 'Densewood', 'DensewoodDensewood: Densewood is a particularly hardy type of wood often used for shields. It is heavier than normal wood, but has much higher hardness.', 'https://ddowiki.com/index.php?title=Item:Epic_Weathered_Targe&oldid=630590', 'Densewood items'),
                'Fernian Wraps': (672353, 8, 'Weapon', 'Handwraps', 3, 'Path of the Fire Dragon', 'Path of the Fire DragonPath of the Fire Dragon: While wearing this item and in sun stance, you gain a +54 Equipment bonus to Fire Spell Power , which increases damage from spells and fire finishing moves such as Breath of the Fire Dragon.', 'https://ddowiki.com/index.php?title=Item:Fernian_Wraps&oldid=672353', 'Path of the Fire Dragon items'),
                'Legendary Weathered Targe': (633177, 30, 'Offhand', 'Small shields', 5, 'Densewood', 'DensewoodDensewood: Densewood is a particularly hardy type of wood often used for shields. It is heavier than normal wood, but has much higher hardness.', 'https://ddowiki.com/index.php?title=Item:Legendary_Weathered_Targe&oldid=633177', 'Densewood items'),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported material or stance flag")
            rev, ml, slot, typ, position, effect, tip, permalink, category = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, slot, typ, position, 0)
                    or lines[pos] != effect or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != permalink
                    or o.get("category") != category or observed.get("category") != category):
                raise ValueError(f"{name}: changed material or stance flag")
            grant = dict(name=effect, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_insightful_faith":
            # Existing Insightful Faith -> Faith presence mapping, with all
            # three turning bonuses and the eligible wearer qualifier retained.
            exact = {
                "Dawn's Herald-Charm": (629324, 10, "Necklace", "Neck items", 1, "https://ddowiki.com/index.php?title=Item:Dawn%27s_Herald-Charm&oldid=629324", [[1, 0], [2, 1]]),
                "Drowned Priest's Torch": (629663, 24, "Weapon", "Clubs", 3, "https://ddowiki.com/index.php?title=Item:Drowned_Priest%27s_Torch&oldid=629663", [[3, 0]]),
            }.get(name)
            later = {"Legendary Dawn's Herald-Charm": (632037, 29, 'Necklace', 'Neck items', 1, 'https://ddowiki.com/index.php?title=Item:Legendary_Dawn%27s_Herald-Charm&oldid=632037', [[1, 0], [2, 1]], 'c32384d83aec7a26fa0038a52fa1d3d5e6465737f7e0005f8b5367942418e499'), "Legendary Storna's Pendant": (685433, 33, 'Necklace', 'Neck items', 1, 'https://ddowiki.com/index.php?title=Item:Legendary_Storna%27s_Pendant&oldid=685433', [[1, 0]], '56c0955412ac84e126d0406b95781e374ba2e1504a5089aa89ef2f202a1337da')}.get(name)
            if later is not None:
                exact = later[:-1]
                fields = observed.get("direct_fields", {})
                if (digest(fields) != later[-1] or o.get("source_evidence_sha") != later[-1]
                        or lines != fields["lines"] or fields["old_grant"] != dict(name="Faith", type="Bool", value=1)
                        or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                        or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_receipt"]
                        or _rows(SHARD / "armor_effect_prefixes.json").get(name) != fields["armor_receipt"]
                        or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                    raise ValueError(f"{name}: changed exact Insightful Faith source")
                if fields["prior_literal_receipt"] is not None and proof["occurrences"][1:] != fields["prior_literal_receipt"]["occurrences"]:
                    raise ValueError(f"{name}: changed separate Sacred source field or qualifier")
            if exact is None:
                raise ValueError(f"{name}: unsupported exact Insightful Faith")
            rev, ml, slot, typ, position, permalink, positions = exact
            tip = "Insightful FaithInsightful Faith: An item with this quality assists only wearers who have the ability to turn undead. Insightful Faith items provide Insight Bonuses to the owner's effective level for the turning check by +2, their maximum Hit Dice turned by +2, and their total Hit Dice turned by +4."
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, slot, typ, position, 0)
                    or lines[pos] != "Insightful Faith" or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(position)) != tip
                    or observed.get("positions") != positions
                    or observed.get("source_revision_url") != permalink
                    or o.get("category") != "Insightful Faith items" or observed.get("category") != "Insightful Faith items"):
                raise ValueError(f"{name}: changed exact Insightful Faith source")
            grant = dict(name="Faith", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_curse_presence":
            # Retain the actual penalty and lowered-ML text, without changing
            # the existing named presence or the separate armor/level owner.
            exact = {
                'Epic Linen Wraps': (630207, 25, 'Gloves', 'Hand items', 4, 'Curse of Clumsiness', 'Curse of ClumsinessCurse of Clumsiness: Passive -1 Penalty to Dexterity. (The minimum level required to equip this item is lower than normal due to this curse.)', 'https://ddowiki.com/index.php?title=Item:Epic_Linen_Wraps&oldid=630207', 'Curse of Clumsiness items'),
                "Epic Stinkpelt's Hide": (630478, 20, 'Armor', 'Medium armor', 6, 'Curse of Repulsiveness', 'Curse of RepulsivenessCurse of Repulsiveness: Passive -1 Penalty to Charisma. (The minimum level required to equip this item is lower than normal due to this curse.)', 'https://ddowiki.com/index.php?title=Item:Epic_Stinkpelt%27s_Hide&oldid=630478', 'Curse of Repulsiveness items'),
                "Girdle of Giants' Brawn (level 14)": (649423, 14, 'Belt', 'Waist items', 1, 'Curse of Dullness', 'Curse of DullnessCurse of Dullness: Passive -1 Penalty to Intelligence. (The minimum level required to equip this item is lower than normal due to this curse.)', 'https://ddowiki.com/index.php?title=Item:Girdle_of_Giants%27_Brawn_(level_14)&oldid=649423', 'Curse of Dullness items'),
                'Linen Wraps': (633260, 7, 'Gloves', 'Hand items', 2, 'Curse of Clumsiness', 'Curse of ClumsinessCurse of Clumsiness: Passive -1 Penalty to Dexterity. (The minimum level required to equip this item is lower than normal due to this curse.)', 'https://ddowiki.com/index.php?title=Item:Linen_Wraps&oldid=633260', 'Curse of Clumsiness items'),
                '-1 Quarterstaff of Lesser Halfling Bane': (682638, 1, 'Weapon', 'Quarterstaffs', 2, 'Curse of Weakness', 'Curse of WeaknessCurse of Weakness: Passive -1 Penalty to Strength. (The minimum level required to equip this item is lower than normal due to this curse.)', 'https://ddowiki.com/index.php?title=Item:-1_Quarterstaff_of_Lesser_Halfling_Bane&oldid=682638', 'Curse of Weakness items'),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported exact curse")
            rev, ml, slot, typ, position, effect, tip, permalink, category = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, slot, typ, position, 0)
                    or lines[pos] != effect or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != permalink
                    or o.get("category") != category or observed.get("category") != category):
                raise ValueError(f"{name}: changed exact curse presence")
            if name == "-1 Quarterstaff of Lesser Halfling Bane" and any(o.get(k) != v or observed.get(k) != v for k, v in {"printed_ml": "None", "ml_category": "No minimum level weapons"}.items()):
                raise ValueError(f"{name}: changed exact curse presence")
            grant = dict(name=effect, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_philter_presence":
            # Preserve the exact special line and impact description. No separate
            # damage or negative level score is inferred from this presence.
            effect = 'Special: Deals 10 to 60 Negative Energy Damage to nearby enemies, and possibly inflicting a negative level.'
            description = 'Doubly-enchanted glass containing pure water from a Shadowfell spring. Breaks on impact, dealing 10 to 60 Negative Energy Damage to nearby enemies, and possibly inflicting a negative level on them.\nCaution: Do Not Drink.'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ('Gloaming Philter', 668211, 27, 'Weapon', 'Darts', 1, 0)
                    or lines[pos] != effect or o.get("tooltip") != effect
                    or observed["tooltips"].get("1") != effect
                    or o.get("description") != description or observed.get("description") != description
                    or observed.get("positions") != [[1, 0]]
                    or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Gloaming_Philter&oldid=668211'
                    or o.get("category") != "Darts" or observed.get("category") != "Darts"):
                raise ValueError(f"{name}: changed exact philter presence")
            grant = dict(name=effect, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_seafog_special":
            # Preserve each literal cast-on-impact marker and variant identity;
            # no inferred hit, damage, duration, or area behavior is added.
            variants = {'Lesser Vial of Seafog': ((716580, 5, 'Weapon', 'Darts', 0, 0), 'Special: Casts Obscuring Mist at caster level 10.', 'https://ddowiki.com/index.php?title=Item:Lesser_Vial_of_Seafog&oldid=716580', {'description': 'A glass vial filled with water and thick mist. When it breaks on impact, a bank of Obscuring Mist is created on the enemy it struck.', 'category': 'Darts', 'page_heading': 'Item:Lesser Vial of Seafog', 'item_table_heading': 'Vial of Seafog', 'damage': '[1d4] + 0 Bludgeon'}), 'Vial of Seafog': ((716581, 5, 'Weapon', 'Darts', 0, 0), 'Special: Casts Fog Cloud at caster level 10.', 'https://ddowiki.com/index.php?title=Item:Vial_of_Seafog&oldid=716581', {'description': 'A glass vial filled with water and thick mist. When it breaks on impact, a Fog Cloud is created on the enemy it struck.', 'category': 'Darts', 'page_heading': 'Item:Vial of Seafog', 'item_table_heading': 'Vial of Seafog', 'damage': '[1d8] + 0 Bludgeon'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact Seafog special")
            identity, effect, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != effect or o.get("tooltip") != effect
                    or observed["tooltips"].get(str(pos)) != effect
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Seafog special")
            grant = dict(name=effect, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_breeze_quarantine":
            # Exact proc presence; preserve rune-arm scope and base weapon text.
            variants = {'Coronach': ((682849, 7, 'Offhand', 'Rune Arms', 3, 0), 'Coronach', 'CoronachCoronach: While wearing this item, your melee and ranged weapons gain Critical Hit Effect: Critical hit with this weapon will fascinate an undead opponent. (Will DC: 20 Negates)', 'https://ddowiki.com/index.php?title=Item:Coronach&oldid=682849', {'category': 'Coronach items', 'required_trait': 'Required Trait\tArtificer Rune Arm Use'}), 'Breeze': ((691302, 14, 'Weapon', 'Quarterstaffs', 4, 0), 'Slicing Winds', ' Slicing Winds Slicing Winds: This weapon stores the cyclonic might of a windstorm within. When this weapon is used, this power can come to the surface as a series of rushing, cutting winds that deal slashing damage to the target over several seconds.', 'https://ddowiki.com/index.php?title=Item:Breeze&oldid=691302', {'category': 'Slicing Winds items', 'required_trait': 'Required Trait\tNone'}), 'Quarantine': ((690554, 14, 'Offhand', 'Rune Arms', 5, 0), 'Occasional Overcooling', 'Occasional OvercoolingOccasional Overcooling: Your shots from this Rune Arm have a 15% chance of freezing your target solid for six seconds. (Fortitude Save negates, DC is equal to your Rune Arm shots, +2 per Charge Tier the shot was fired at).', 'https://ddowiki.com/index.php?title=Item:Quarantine&oldid=690554', {'category': 'Occasional Overcooling items', 'required_trait': 'Required Trait\tArtificer Rune Arm Use'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact proc")
            identity, effect, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != effect or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact proc presence")
            grant = dict(name=effect, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_proc_presence":
            # Exact proc presence only; preserve whitespace, all qualifiers, and
            # item/weapon distinction without adding any scored or inferred values.
            exact = {
                'Epic Crocodile Maw': (672344, 20, 'Weapon', 'Handwraps', 'Lifedrinker', 'Lifedrinker', 'LifedrinkerLifedrinker: This weapon uses the power of water to draw out the life essence of its targets. On an attack roll of 20 which is confirmed as a critical hit, this power comes to the surface, granting 25 temporary hit points to the wielder and dealing 5d5+2025 to 45 damage to the target. Creatures with the Fire trait take double this damage instead.', 'https://ddowiki.com/index.php?title=Item:Epic_Crocodile_Maw&oldid=672344', 'Lifedrinker items'),
                'Epic Cloak of Ice': (684809, 27, 'Cloak', 'Back items', 'Freezing Ice', 'Freezing Ice ', ' Freezing Ice  Freezing Ice : On items: While you are wearing this item, your melee, ranged, and unarmed attacks gain the  Freezing Ice ability. (When the weapon is used, an icy power occasionally comes to the surface, attempting to freeze an enemy solid and encase them in ice.) - (duration: 9 seconds)On weapons: This Weapon stores the pitiless immovable power of the ice deep within. When this weapon is used, this power occasionally comes to the surface, attempting to freeze an enemy solid and encase them in ice.', 'https://ddowiki.com/index.php?title=Item:Epic_Cloak_of_Ice&oldid=684809', 'Freezing Ice items'),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported exact proc presence")
            rev, ml, slot, typ, effect, label, tip, permalink, category = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, slot, typ, 3, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("3") != tip
                    or observed.get("positions") != [[3, 0]]
                    or observed.get("source_revision_url") != permalink
                    or o.get("category") != category or observed.get("category") != category):
                raise ValueError(f"{name}: changed exact proc presence")
            grant = dict(name=effect, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_enhanced_bloodrage":
            # Existing Enhanced Bloodrage -> Bloodrage presence mapping. No
            # magnitudes, chance or uptime are inferred from this tooltip.
            tip = 'Enhanced BloodrageEnhanced Bloodrage: This weapon is enhanced by blood - your blood! Each time you take damage or kill an enemy, there is a small chance that you will fall into an unholy bloodrage, greatly increasing your Melee Power, Constitution, and Damage. However, this rage will leave you more vulnerable to Physical attacks, slightly reducing your Armor Class.'
            hosts = {'Legendary The Blood of Demons': (699724, 35, 'Necklace', 'Neck items', 1, 0, 'https://ddowiki.com/index.php?title=Item:Legendary_The_Blood_of_Demons&oldid=699724'), 'Legendary Chains of Yeenoghu': (700046, 35, 'Necklace', 'Neck items', 1, 0, 'https://ddowiki.com/index.php?title=Item:Legendary_Chains_of_Yeenoghu&oldid=700046'), 'Legendary Goggles of the Berserker': (685337, 33, 'Goggles', 'Eye items', 0, 0, 'https://ddowiki.com/index.php?title=Item:Legendary_Goggles_of_the_Berserker&oldid=685337'), "Legendary The Baron's Bandolier": (685437, 34, 'Belt', 'Waist items', 0, 0, 'https://ddowiki.com/index.php?title=Item:Legendary_The_Baron%27s_Bandolier&oldid=685437'), "Legendary Blood-Stained Doctor's Gloves": (685273, 34, 'Gloves', 'Hand items', 3, 0, 'https://ddowiki.com/index.php?title=Item:Legendary_Blood-Stained_Doctor%27s_Gloves&oldid=685273'), 'Legendary Raptor Teeth Necklace': (632725, 29, 'Necklace', 'Neck items', 0, 0, 'https://ddowiki.com/index.php?title=Item:Legendary_Raptor_Teeth_Necklace&oldid=632725'), 'The Labrythine Edge': (722370, 29, 'Weapon', 'Kukris', 7, 0, 'https://ddowiki.com/index.php?title=Item:The_Labrythine_Edge&oldid=722370'), 'Legendary Dagger of the Liturgist': (687362, 29, 'Weapon', 'Daggers', 2, 0, 'https://ddowiki.com/index.php?title=Item:Legendary_Dagger_of_the_Liturgist&oldid=687362')}
            exact = hosts.get(name)
            if (exact != (r, proof["ml"], proof["slot"], proof["type"], pos, raw, observed.get("source_revision_url"))
                    or lines[pos] != "Enhanced Bloodrage" or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != ([[2, 0], [3, 1]] if name == "Legendary Dagger of the Liturgist" else [[pos, raw]])
                    or (name == "Legendary Dagger of the Liturgist" and (
                        lines[2:4] != ["Enhanced Bloodrage", "Blood Rage"]
                        or proof["occurrences"][1:] != [dict(table=DIRECT_FLAGS, position=3, raw=1, kind="presence", printed="Blood Rage", tooltip="Blood RageBlood Rage: Anytime you are hit there is a chance that you will fall into a Blood Rage. Blood Rage gives up to a +8 bonus to Strength and Constitution but will also cause short periods of lethargy when your lust for blood becomes sated.")]))
                    or o.get("category") != "Enhanced Bloodrage items"
                    or observed.get("category") != "Enhanced Bloodrage items"):
                raise ValueError(f"{name}: changed exact enhanced bloodrage source")
            grant = dict(name="Bloodrage", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_lawful_trait":
            exact = {"Chaosgarde": (628940, "Bracers", "Wrist items"),
                     "Remlin's Step": (634183, "Boots", "Feet items")}.get(name)
            label = "Required Trait: Lawful (UMD: 20)"
            if (exact != (r, proof["slot"], proof["type"]) or (proof["ml"], pos, raw) != (9, 0, 0)
                    or lines[pos] != label or o.get("tooltip") != label
                    or observed["tooltips"].get("0") != label
                    or observed.get("positions") != [[0, 0]]
                    or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                raise ValueError(f"{name}: changed exact lawful trait")
            grant = dict(name="Required Trait: Lawful (UMD", value="20")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_docent_chaotic_trait":
            # Capture both exact item variants independently; UMD 0 is a literal requirement.
            exact = {"Entropic Heartstone": (629812, 15),
                     "Legendary Entropic Heartstone": (632167, 28)}.get(name)
            label = "Required Trait: Chaotic (UMD: 0)"
            if (exact != (r, proof["ml"]) or (proof["slot"], proof["type"], pos, raw) != ("Armor", "Docents", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != label
                    or observed["tooltips"].get("0") != label
                    or observed.get("positions") != [[0, 0]]
                    or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                raise ValueError(f"{name}: changed exact docent trait")
            grant = dict(name="Required Trait: Chaotic (UMD", value="0")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_required_class":
            # The printed class and UMD requirement is not a positive stat or a bonus type.
            exact = {"Adherent's Pendant": (628161, 11, "0"),
                     "Epic Adherent's Pendant": (629817, 20, "16")}.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported exact class requirement")
            revision, ml, umd = exact
            label = f"Required Class: Paladin (UMD: {umd})"
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != (revision, ml, "Necklace", "Neck items", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != label
                    or observed["tooltips"].get("0") != label
                    or observed.get("positions") != [[0, 0]]
                    or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                raise ValueError(f"{name}: changed direct class requirement")
            grant = dict(name="Required Class: Paladin (UMD", value=umd)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_holy_starter_good":
            # Presence only; exact printed qualifier, without inferring score or damage.
            fields = {'printed_ml': '10', 'printed_weapon_type': 'Club / Bludgeoning weapons', 'printed_damage': '[1d6] - 1 Bludgeon, Good', 'printed_critical': '20 / x2', 'printed_required_trait': 'Good', 'printed_umd': '26', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'Stone of Experience', 'printed_description': 'This club glows faintly and is inscribed with religious markings.', 'printed_tips': 'Equipment granted from use of Stone of Experience.\nThis weapon does not make monks uncentered.', 'rank_categories': ['Minimum level 10 weapons', 'Binds to character', 'Binds on acquire', 'Wood items', 'Non-sentient food items', 'Starter items', 'Greater Good items', 'Potency 44 items', 'Weapons', 'Clubs', 'Bludgeoning weapons', 'One-handed weapons', 'Simple weapons', 'Clubs (level 10)'], 'printed_adjacent_tooltips': ['-1 Enhancement Bonus-1 Enhancement Bonus: This weapon is less well-made than normal, giving a -1 penalty to attack and damage rolls.', 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.', 'Potency +44Potency +44: Passive: +44 Equipment bonus to each Spell Power.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Club_of_the_Holy_Flame_(starter)&oldid=742180', 'prior_metadata_revision': 640746, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Penalty', -1], ['Potency', 'Equipment', 44]], 'revid': 640746}, 'prior_passive_row': {'name': 'Club of the Holy Flame (starter)', 'url': '/page/Item:Club_of_the_Holy_Flame_(starter)', 'ml': 10, 'slot': 'Weapon', 'type': 'Clubs', 'item_revision': 640746, 'lines': ['-1 Enhancement Bonus', 'Starter', 'Greater Good', 'Potency +44'], 'coordinates': [[0, 0, 0], [3, 1, 3]]}, 'current_passive_row': {'name': 'Club of the Holy Flame (starter)', 'url': '/page/Item:Club_of_the_Holy_Flame_(starter)', 'ml': 10, 'slot': 'Weapon', 'type': 'Clubs', 'item_revision': 742180, 'lines': ['-1 Enhancement Bonus', 'Starter', 'Greater Good', 'Potency +44'], 'coordinates': [[0, 0, 0], [3, 1, 3]]}, 'prior_carrier': 'partial:item:passive:0ac724c1202106007ddebd5280ba78e0f62aec422925822e3d0b598c97655c7b', 'current_carrier': 'partial:item:passive:75cde44bd5965be39f24b0092455f8fe0739886155dae950daf83a000c2e2d07'}
            tip = 'Greater GoodGreater Good: This weapon is infused with the ultimate power of Good. It does an additional 2d62 to 12 damage to non-good targets and can only be wielded by Good-aligned characters.'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Club of the Holy Flame (starter)", 742180, 10, "Weapon", "Clubs", 2, 1)
                    or lines != ['-1 Enhancement Bonus', 'Starter', 'Greater Good', 'Potency +44'] or observed.get("positions") != [[2, 1]]
                    or observed["tooltips"].get("2") != tip or o.get("tooltip") != tip
                    or item.get("affix_carrier_source") != fields["current_carrier"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["current_passive_row"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Greater Good field or carrier")
            grant = dict(name="Greater Good", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_everbright_presence":
            # Presence only. The literal tooltip describes a shield although the host
            # is a club; do not generate immunity or infer a second activation.
            fields = {'printed_ml': '25', 'printed_weapon_type': 'Club / Bludgeoning weapons', 'printed_damage': '4[1d6] + 7 Bludgeon, Magic', 'printed_critical': '20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'Anniversary Party, Turn in 80 ', 'printed_description': 'As everyone knows, Oozes hate broccoli.', 'printed_tips': 'Introduced with the celebration of the 10th Anniversary.', 'rank_categories': ['Sentience accepting weapons', 'Minimum level 25 weapons', 'Binds to account', 'Binds on acquire', 'Blueshine items', 'Anniversary Party reward items', 'Ooze Bane 5 items', 'Bludgeoning 5 items', 'Smashing 12 items', 'Everbright items', 'Blinding Flash clicky items', 'Purple augment slot items', 'Weapons', 'Clubs', 'Bludgeoning weapons', 'One-handed weapons', 'Simple weapons', 'Clubs (level 25)', 'Update 30 named items'], 'printed_adjacent_tooltips': ['+7 Enhancement Bonus+7 Enhancement Bonus: +7 enhancement bonus to attack and damage rolls.', 'Ooze Bane 5Ooze Bane 5: This weapon is attuned specifically to disrupt Oozes, dealing an additional 5d10 bane damage vs. Oozes.', 'Bludgeoning 5Bludgeoning 5: The edges of this weapon are blunted, dealing an additional 5d6 bludgeon damage on each hit.', 'Smashing 12Smashing 12: The edges of this weapon are blunted, dealing an additional 12d6 bludgeoning damage on each critical hit.', 'Blinding FlashBlinding FlashCaster level: 5Charges: 3 (3/day) — 3 Charges'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Broccoli_Bashers&oldid=742052', 'prior_metadata_revision': 628795, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 7], ['Ooze Bane', 'Bool', 1], ['Bludgeoning', 'Bool', 1], ['Smashing', 'Bool', 1]], 'revid': 628795}, 'prior_passive_row': {'name': 'Broccoli Bashers', 'url': '/page/Item:Broccoli_Bashers', 'type': 'Clubs', 'slot': 'Weapon', 'item_revision': 628795, 'ml': 25, 'category_revision': 671051, 'damage_bonus': 7, 'lines': ['+7 Enhancement Bonus', 'Ooze Bane 5', 'Bludgeoning 5', 'Smashing 12'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'current_passive_row': {'name': 'Broccoli Bashers', 'url': '/page/Item:Broccoli_Bashers', 'type': 'Clubs', 'slot': 'Weapon', 'item_revision': 742052, 'ml': 25, 'category_revision': 671051, 'damage_bonus': 7, 'lines': ['+7 Enhancement Bonus', 'Ooze Bane 5', 'Bludgeoning 5', 'Smashing 12'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_carrier': 'partial:category:item:passive:020473cbaf0ec27bc5d2a72adf33dbc38b145aad41f239eefa66b4d711e46c08', 'current_carrier': 'partial:category:item:passive:8c70883b0a8f2d57c4c0f122df6dfff58f917699506b0177d5297585e10eac0d'}
            tip = 'EverbrightEverbright: Flecks of marble and pearl shimmer across this shield, set within images of bursting stars and beaming suns. An everbright shield will never take damage from rust or acid and can emit a Blinding Flash 3/rest.'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Broccoli Bashers", 742052, 25, "Weapon", "Clubs", 4, 0)
                    or lines != ['+7 Enhancement Bonus', 'Ooze Bane 5', 'Bludgeoning 5', 'Smashing 12', 'Everbright', 'Blinding Flash — 3 Charges', 'Purple\xa0Augment\xa0Slot'] or observed.get("positions") != [[4, 0]]
                    or observed["tooltips"].get("4") != tip or o.get("tooltip") != tip
                    or item.get("affix_carrier_source") != fields["current_carrier"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["current_passive_row"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Everbright marker or adjacent proof")
            grant = dict(name="Everbright", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_named_weapon_marker":
            # Preserve direct presence only, including the exact shield wording
            # on the hammer and the two stated Nightmares thresholds on the sword.
            exact = {'Brussel Sprout Beater': (742054, 25, 'Light Hammers', 'Everbright', ['+7 Enhancement Bonus', 'Ooze Bane 5', 'Bludgeoning 5', 'Smashing 12', 'Everbright', 'Blinding Flash — 3 Charges', 'Purple\xa0Augment\xa0Slot'], 'EverbrightEverbright: Flecks of marble and pearl shimmer across this shield, set within images of bursting stars and beaming suns. An everbright shield will never take damage from rust or acid and can emit a Blinding Flash 3/rest.', {'printed_ml': '25', 'printed_weapon_type': 'Light Hammer / Bludgeoning weapons', 'printed_damage': '4[1d4] + 7 Bludgeon, Magic', 'printed_critical': '20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'Anniversary Party, Turn in 80 ', 'printed_description': 'As everyone knows, Oozes mildly dislike brussel sprouts.', 'printed_tips': 'Introduced with the celebration of the 14th Anniversary (February 2020).', 'rank_categories': ['Sentience accepting weapons', 'Minimum level 25 weapons', 'Binds to account', 'Binds on acquire', 'Blueshine items', 'Anniversary Party reward items', 'Ooze Bane 5 items', 'Bludgeoning 5 items', 'Smashing 12 items', 'Everbright items', 'Blinding Flash clicky items', 'Purple augment slot items', 'Weapons', 'Light Hammers', 'Bludgeoning weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Light Hammers (level 25)', 'Update 30 named items', 'Update 76 revamped named items'], 'printed_adjacent_tooltips': ['+7 Enhancement Bonus+7 Enhancement Bonus: +7 enhancement bonus to attack and damage rolls.', 'Ooze Bane 5Ooze Bane 5: This weapon is attuned specifically to disrupt Oozes, dealing an additional 5d10 bane damage vs. Oozes.', 'Bludgeoning 5Bludgeoning 5: The edges of this weapon are blunted, dealing an additional 5d6 bludgeon damage on each hit.', 'Smashing 12Smashing 12: The edges of this weapon are blunted, dealing an additional 12d6 bludgeoning damage on each critical hit.', 'Blinding FlashBlinding FlashCaster level: 5Charges: 3 (3/day) — 3 Charges'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Brussel_Sprout_Beater&oldid=742054', 'prior_metadata_revision': 672542, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 7], ['Ooze Bane', 'Bool', 1], ['Bludgeoning', 'Bool', 1], ['Smashing', 'Bool', 1]], 'revid': 672542}, 'prior_passive_row': {'name': 'Brussel Sprout Beater', 'url': '/page/Item:Brussel_Sprout_Beater', 'type': 'Light Hammers', 'ml': 25, 'slot': 'Weapon', 'item_revision': 672542, 'lines': ['+7 Enhancement Bonus', 'Ooze Bane 5', 'Bludgeoning 5', 'Smashing 12'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]], 'category_revision': 670922}, 'current_passive_row': {'name': 'Brussel Sprout Beater', 'url': '/page/Item:Brussel_Sprout_Beater', 'type': 'Light Hammers', 'ml': 25, 'slot': 'Weapon', 'item_revision': 742054, 'lines': ['+7 Enhancement Bonus', 'Ooze Bane 5', 'Bludgeoning 5', 'Smashing 12'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]], 'category_revision': 670922}, 'prior_carrier': 'partial:category:item:passive:f6b603d74fa19dd7df6272f1ecb4c60c503adeb6a34ed7f5e942a45cb453f870', 'current_carrier': 'partial:category:item:passive:9ba7e099dd3c348d440531a6afa31f5e523a754ca93efa249afc9e74825ffb5a'}), 'Shadowblade (level 10)': (744183, 10, 'Short Swords', 'Nightmares', ['+4 Enhancement Bonus', 'Shadowblade', 'Impactful 3', 'Force Blast 3', 'Nightmares'], 'NightmaresNightmares: On Vorpal Hit: If your target has below 500 Hit Points, a burst of pure terror emanates from this weapon, snuffing out its life as if it were the subject of a Phantasmal Killer spell. If your target has above 500 Hit Points, they instead take significant Force damage.', {'printed_ml': '10', 'printed_weapon_type': 'Shortsword / Piercing weapons', 'printed_damage': '1.5[1d6] + 4 Force', 'printed_critical': '19-20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Character\xa0on Acquire, Expires in: 30 minutes, Destroyed on Exiting Adventure, Destroyed on Death, Destroyed after Logout, Not Bankable', 'printed_location': '', 'printed_description': 'This manifestation of Illusion Magic is made real by your touch. As you increase in level, this weapon will also increase in power. Because it is a manifestation of pure magic rather than a physical weapon, it will dissipate if unequipped.', 'printed_tips': 'Does not uncenter monks.\n\nImmune to durability damage.', 'rank_categories': ['Minimum level 10 weapons', 'Binds to character', 'Binds on acquire', 'Destroyed on Leaving Adventure', 'Destroyed on Death', 'Destroyed after Logout', 'Force items', 'Energy Weapons', 'Shadowblade items', 'Impactful +3 items', 'Force Blast 3 items', 'Nightmares items', 'Weapons', 'Short Swords', 'Piercing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Short Swords (level 10)', 'Weapons with a CHA attack modifier', 'Weapons with a CHA damage modifier', 'Named items'], 'printed_adjacent_tooltips': ['+4 Enhancement Bonus+4 Enhancement Bonus: +4 enhancement bonus to attack and damage rolls.', 'ShadowbladeShadowblade: This blade is made of pure force and is surprisingly light to the touch. It bypasses the Incorporeal chances of Ethereal monsters innately.', 'Impactful 3Impactful 3: This effect causes the edges of this weapon to ripple with force, dealing 3d63 to 18 force on each hit.', 'Force Blast 3Force Blast 3: This weapon ripples with intense force, dealing 3d63 to 18 Force damage on a successful hit, and an additional 3d63 to 18 Force damage on a critical hit.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Shadowblade_(level_10)&oldid=744183', 'prior_metadata_revision': 707117, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 4], ['Shadowblade', 'Bool', 1], ['Impactful', 'Bool', 1], ['Force Blast', 'Bool', 1]], 'revid': 707117}, 'prior_passive_row': {'name': 'Shadowblade (level 10)', 'url': '/page/Item:Shadowblade_(level_10)', 'ml': 10, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 707117, 'category_revision': 706056, 'lines': ['+4 Enhancement Bonus', 'Shadowblade', 'Impactful 3', 'Force Blast 3'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'current_passive_row': {'name': 'Shadowblade (level 10)', 'url': '/page/Item:Shadowblade_(level_10)', 'ml': 10, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 744183, 'category_revision': 706056, 'lines': ['+4 Enhancement Bonus', 'Shadowblade', 'Impactful 3', 'Force Blast 3'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_carrier': 'partial:category:item:passive:e0c569f59b93c3742ca7de6e80020f6455e27d789d2cb2cff6ec71bb9dc1326f', 'current_carrier': 'partial:category:item:passive:b9e168d341a4b7af84ca1cf621eec0ad8c11456f4e22f5fbf93f0a582cde9125', 'printed_upgrade': 'Spell Casting to Shadowblade (level 15)', 'url_source': 'wiki_receipt_path:dd7dca44cdb1d08a169e089b9005106876cad66e862be8cea5080d2746a3a790'}), 'Shadowblade (level 15)': (744184, 15, 'Short Swords', 'Greater Nightmares', ['+6 Enhancement Bonus', 'Shadowblade', 'Impactful 4', 'Force Blast 4', 'Greater Nightmares'], 'Greater NightmaresGreater Nightmares: On Vorpal Hit: If your target has below 1,500 Hit Points, a burst of pure terror emanates from this weapon, snuffing out its life as if it were the subject of a Phantasmal Killer spell. If your target has above 1,500 Hit Points, they instead take significant Force damage.', {'printed_ml': '15', 'printed_weapon_type': 'Shortsword / Piercing weapons', 'printed_damage': '2[1d6] + 6 Force', 'printed_critical': '19-20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Character\xa0on Acquire, Expires in: 30 minutes, Destroyed on Exiting Adventure, Destroyed on Death, Destroyed after Logout, Not Bankable', 'printed_location': '', 'printed_description': 'This manifestation of Illusion Magic is made real by your touch. As you increase in level, this weapon will also increase in power. Because it is a manifestation of pure magic rather than a physical weapon, it will dissipate if unequipped.', 'printed_tips': 'Does not uncenter monks.\n\nImmune to durability damage.', 'rank_categories': ['Minimum level 15 weapons', 'Binds to character', 'Binds on acquire', 'Destroyed on Leaving Adventure', 'Destroyed on Death', 'Destroyed after Logout', 'Force items', 'Energy Weapons', 'Shadowblade items', 'Impactful +4 items', 'Force Blast 4 items', 'Greater Nightmares items', 'Weapons', 'Short Swords', 'Piercing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Short Swords (level 15)', 'Weapons with a CHA attack modifier', 'Weapons with a CHA damage modifier', 'Named items'], 'printed_adjacent_tooltips': ['+6 Enhancement Bonus+6 Enhancement Bonus: +6 enhancement bonus to attack and damage rolls.', 'ShadowbladeShadowblade: This blade is made of pure force and is surprisingly light to the touch. It bypasses the Incorporeal chances of Ethereal monsters innately.', 'Impactful 4Impactful 4: This effect causes the edges of this weapon to ripple with force, dealing 4d64 to 24 force on each hit.', 'Force Blast 4Force Blast 4: This weapon ripples with intense force, dealing 4d64 to 24 Force damage on a successful hit, and an additional 4d64 to 24 Force damage on a critical hit.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Shadowblade_(level_15)&oldid=744184', 'prior_metadata_revision': 707118, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 6], ['Shadowblade', 'Bool', 1], ['Impactful', 'Bool', 1], ['Force Blast', 'Bool', 1]], 'revid': 707118}, 'prior_passive_row': {'name': 'Shadowblade (level 15)', 'url': '/page/Item:Shadowblade_(level_15)', 'ml': 15, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 707118, 'category_revision': 706056, 'lines': ['+6 Enhancement Bonus', 'Shadowblade', 'Impactful 4', 'Force Blast 4'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'current_passive_row': {'name': 'Shadowblade (level 15)', 'url': '/page/Item:Shadowblade_(level_15)', 'ml': 15, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 744184, 'category_revision': 706056, 'lines': ['+6 Enhancement Bonus', 'Shadowblade', 'Impactful 4', 'Force Blast 4'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_carrier': 'partial:category:item:passive:679aadabbb8510c6abe2426308839e5fc378a4c711fad18840269277a8675197', 'current_carrier': 'partial:category:item:passive:26458e4ce4db778256e74b7fa2271d1f68f30cbd664d41fc3a1bb7a68ae0f667', 'printed_upgrade': 'Spell Casting to Shadowblade (level 20)', 'url_source': 'wiki_receipt_path:a4d166c94d6fac153d3d19de93d85d14393b503e87c0b8abb284e3f0b2677922'}), 'Shadowblade (level 20)': (744185, 20, 'Short Swords', 'Improved Nightmares', ['+8 Enhancement Bonus', 'Shadowblade', 'Impactful 4', 'Force Blast 4', 'Improved Nightmares'], 'Improved NightmaresImproved Nightmares: On Vorpal Hit: If your target has below 1,000 Hit Points, a burst of pure terror emanates from this weapon, snuffing out its life as if it were the subject of a Phantasmal Killer spell. If your target has above 1,000 Hit Points, they instead take significant Force damage.', {'printed_ml': '20', 'printed_weapon_type': 'Shortsword / Piercing weapons', 'printed_damage': '3[1d6] + 8 Force', 'printed_critical': '19-20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Character\xa0on Acquire, Expires in: 30 minutes, Destroyed on Exiting Adventure, Destroyed on Death, Destroyed after Logout, Not Bankable', 'printed_location': '', 'printed_description': 'This manifestation of Illusion Magic is made real by your touch. As you increase in level, this weapon will also increase in power. Because it is a manifestation of pure magic rather than a physical weapon, it will dissipate if unequipped.', 'printed_tips': 'Does not uncenter monks.\n\nImmune to durability damage.', 'rank_categories': ['Minimum level 20 weapons', 'Binds to character', 'Binds on acquire', 'Destroyed on Leaving Adventure', 'Destroyed on Death', 'Destroyed after Logout', 'Force items', 'Energy Weapons', 'Shadowblade items', 'Impactful +4 items', 'Force Blast 4 items', 'Improved Nightmares items', 'Weapons', 'Short Swords', 'Piercing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Short Swords (level 20)', 'Weapons with a CHA attack modifier', 'Weapons with a CHA damage modifier', 'Named items'], 'printed_adjacent_tooltips': ['+8 Enhancement Bonus+8 Enhancement Bonus: +8 enhancement bonus to attack and damage rolls.', 'ShadowbladeShadowblade: This blade is made of pure force and is surprisingly light to the touch. It bypasses the Incorporeal chances of Ethereal monsters innately.', 'Impactful 4Impactful 4: This effect causes the edges of this weapon to ripple with force, dealing 4d64 to 24 force on each hit.', 'Force Blast 4Force Blast 4: This weapon ripples with intense force, dealing 4d64 to 24 Force damage on a successful hit, and an additional 4d64 to 24 Force damage on a critical hit.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Shadowblade_(level_20)&oldid=744185', 'prior_metadata_revision': 707119, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 8], ['Shadowblade', 'Bool', 1], ['Impactful', 'Bool', 1], ['Force Blast', 'Bool', 1]], 'revid': 707119}, 'prior_passive_row': {'name': 'Shadowblade (level 20)', 'url': '/page/Item:Shadowblade_(level_20)', 'ml': 20, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 707119, 'category_revision': 706056, 'lines': ['+8 Enhancement Bonus', 'Shadowblade', 'Impactful 4', 'Force Blast 4'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'current_passive_row': {'name': 'Shadowblade (level 20)', 'url': '/page/Item:Shadowblade_(level_20)', 'ml': 20, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 744185, 'category_revision': 706056, 'lines': ['+8 Enhancement Bonus', 'Shadowblade', 'Impactful 4', 'Force Blast 4'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_carrier': 'partial:category:item:passive:ff7c8860e629d66ad4f76fe1da09f5068e424ebb5afba3de3eb08694a53e8620', 'current_carrier': 'partial:category:item:passive:99e4bb00f5f1bfc24ccfc7fa93ff1e91260871bb9a94c36c65172c014ba295ad', 'printed_upgrade': 'Spell Casting to Shadowblade (level 25)', 'url_source': 'wiki_receipt_path:05ae4c95bb20e69c0c7155e3b97576675a5d5310a158432675e1794e15cc1a88'}), 'Shadowblade (level 25)': (744186, 25, 'Short Swords', 'Superior Nightmares', ['+10 Enhancement Bonus', 'Shadowblade', 'Impactful 5', 'Force Blast 5', 'Superior Nightmares'], 'Superior NightmaresSuperior Nightmares: On Vorpal Hit: If your target has below 2,500 Hit Points, a burst of pure terror emanates from this weapon, snuffing out its life as if it were the subject of a Phantasmal Killer spell. If your target has above 2,500 Hit Points, they instead take significant Force damage.', {'printed_ml': '25', 'printed_weapon_type': 'Shortsword / Piercing weapons', 'printed_damage': '4[1d6] + 10 Force', 'printed_critical': '19-20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Character\xa0on Acquire, Expires in: 30 minutes, Destroyed on Exiting Adventure, Destroyed on Death, Destroyed after Logout, Not Bankable', 'printed_location': '', 'printed_description': 'This manifestation of Illusion Magic is made real by your touch. As you increase in level, this weapon will also increase in power. Because it is a manifestation of pure magic rather than a physical weapon, it will dissipate if unequipped.', 'printed_tips': 'Does not uncenter monks.\n\nImmune to durability damage.', 'rank_categories': ['Minimum level 25 weapons', 'Binds to character', 'Binds on acquire', 'Destroyed on Leaving Adventure', 'Destroyed on Death', 'Destroyed after Logout', 'Force items', 'Energy Weapons', 'Shadowblade items', 'Impactful +5 items', 'Force Blast 5 items', 'Superior Nightmares items', 'Weapons', 'Short Swords', 'Piercing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Short Swords (level 25)', 'Weapons with a CHA attack modifier', 'Weapons with a CHA damage modifier', 'Named items'], 'printed_adjacent_tooltips': ['+10 Enhancement Bonus+10 Enhancement Bonus: +10 enhancement bonus to attack and damage rolls.', 'ShadowbladeShadowblade: This blade is made of pure force and is surprisingly light to the touch. It bypasses the Incorporeal chances of Ethereal monsters innately.', 'Impactful 5Impactful 5: This effect causes the edges of this weapon to ripple with force, dealing 5d65 to 30 force on each hit.', 'Force Blast 5Force Blast 5: This weapon ripples with intense force, dealing 5d65 to 30 Force damage on a successful hit, and an additional 5d65 to 30 Force damage on a critical hit.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Shadowblade_(level_25)&oldid=744186', 'prior_metadata_revision': 707120, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 10], ['Shadowblade', 'Bool', 1], ['Impactful', 'Bool', 1], ['Force Blast', 'Bool', 1]], 'revid': 707120}, 'prior_passive_row': {'name': 'Shadowblade (level 25)', 'url': '/page/Item:Shadowblade_(level_25)', 'ml': 25, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 707120, 'category_revision': 706056, 'lines': ['+10 Enhancement Bonus', 'Shadowblade', 'Impactful 5', 'Force Blast 5'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'current_passive_row': {'name': 'Shadowblade (level 25)', 'url': '/page/Item:Shadowblade_(level_25)', 'ml': 25, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 744186, 'category_revision': 706056, 'lines': ['+10 Enhancement Bonus', 'Shadowblade', 'Impactful 5', 'Force Blast 5'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_carrier': 'partial:category:item:passive:b17fdaac3a37b6f2516f4b3dd0e70dee4a00dd7b0a41b2d73605e8b9731a52b9', 'current_carrier': 'partial:category:item:passive:66bc103bebd78bc3c2b23324b63c68d580ee9f624289dbc1b9acd577e9c865ab', 'printed_upgrade': 'Spell Casting to Shadowblade (level 30)', 'url_source': 'wiki_receipt_path:23bb1eff41dbc9f17256d9f96414437337a0cff89a64fb878e049a55657ad598'}), 'Shadowblade (level 30)': (744187, 30, 'Short Swords', 'Sovereign Nightmares', ['+15 Enhancement Bonus', 'Shadowblade', 'Impactful 6', 'Force Blast 6', 'Sovereign Nightmares'], 'Sovereign NightmaresSovereign Nightmares: On Vorpal Hit: If your target has below 5,000 Hit Points, a burst of pure terror emanates from this weapon, snuffing out its life as if it were the subject of a Phantasmal Killer spell. If your target has above 5,000 Hit Points, they instead take significant Force damage.', {'printed_ml': '30', 'printed_weapon_type': 'Shortsword / Piercing weapons', 'printed_damage': '5[1d6+2] + 15 Force', 'printed_critical': '19-20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Character\xa0on Acquire, Expires in: 30 minutes, Destroyed on Exiting Adventure, Destroyed on Death, Destroyed after Logout, Not Bankable', 'printed_location': '', 'printed_description': 'This manifestation of Illusion Magic is made real by your touch. As you increase in level, this weapon will also increase in power. Because it is a manifestation of pure magic rather than a physical weapon, it will dissipate if unequipped.', 'printed_tips': 'Does not uncenter monks.\n\nImmune to durability damage.', 'rank_categories': ['Minimum level 30 weapons', 'Binds to character', 'Binds on acquire', 'Destroyed on Leaving Adventure', 'Destroyed on Death', 'Destroyed after Logout', 'Force items', 'Energy Weapons', 'Shadowblade items', 'Impactful +6 items', 'Force Blast 6 items', 'Sovereign Nightmares items', 'Weapons', 'Short Swords', 'Piercing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Short Swords (level 30)', 'Weapons with a CHA attack modifier', 'Weapons with a CHA damage modifier', 'Named items'], 'printed_adjacent_tooltips': ['+15 Enhancement Bonus+15 Enhancement Bonus: +15 enhancement bonus to attack and damage rolls.', 'ShadowbladeShadowblade: This blade is made of pure force and is surprisingly light to the touch. It bypasses the Incorporeal chances of Ethereal monsters innately.', 'Impactful 6Impactful 6: This effect causes the edges of this weapon to ripple with force, dealing 6d66 to 36 force on each hit.', 'Force Blast 6Force Blast 6: This weapon ripples with intense force, dealing 6d66 to 36 Force damage on a successful hit, and an additional 6d66 to 36 Force damage on a critical hit.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Shadowblade_(level_30)&oldid=744187', 'prior_metadata_revision': 707121, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 15], ['Shadowblade', 'Bool', 1], ['Impactful', 'Bool', 1], ['Force Blast', 'Bool', 1]], 'revid': 707121}, 'prior_passive_row': {'name': 'Shadowblade (level 30)', 'url': '/page/Item:Shadowblade_(level_30)', 'ml': 30, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 707121, 'category_revision': 706056, 'lines': ['+15 Enhancement Bonus', 'Shadowblade', 'Impactful 6', 'Force Blast 6'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'current_passive_row': {'name': 'Shadowblade (level 30)', 'url': '/page/Item:Shadowblade_(level_30)', 'ml': 30, 'type': 'Short Swords', 'slot': 'Weapon', 'item_revision': 744187, 'category_revision': 706056, 'lines': ['+15 Enhancement Bonus', 'Shadowblade', 'Impactful 6', 'Force Blast 6'], 'coordinates': [[1, 1, 1], [2, 2, 2], [3, 3, 3]]}, 'prior_carrier': 'partial:category:item:passive:3364626c707eafcb80a1bf1f7387abf2a04dc3de36262ab842b624145c43d69f', 'current_carrier': 'partial:category:item:passive:91b12efd7e932bae9a71cd31fb1dc56a69e5a996d553573c56dbfb7a70c9d992', 'printed_upgrade': '', 'url_source': 'wiki_receipt_path:8063e96daec82de9df95bed8e2ebd1dccd6dc13b9d3a7671b0b31b53fb97359d'})}.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported named weapon occurrence")
            rev, ml, typ, effect, printed, tip, fields = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != (rev, ml, "Weapon", typ, 4, 0)
                    or lines != printed or observed.get("positions") != [[4, 0]]
                    or observed["tooltips"].get("4") != tip or o.get("tooltip") != tip
                    or item.get("affix_carrier_source") != fields["current_carrier"]
                    or ("url_source" in fields and item.get("url_source") != fields["url_source"])
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["current_passive_row"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact named weapon marker or carrier")
            grant = dict(name=effect, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_epic_slice_membership":
            # This is a membership sentinel consumed by the existing exact
            # Slice/Dice correction, not a scored stat or a set-definition edit.
            fields = {'printed_ml': '28', 'printed_weapon_type': 'Dagger / Piercing weapons', 'printed_damage': '4.60[1d4] + 12 Pierce, Magic', 'printed_critical': '19-20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'Multitude of Menace, End chest', 'printed_description': 'It slices.', 'printed_tips': '', 'rank_categories': ['Sentience accepting weapons', 'Minimum level 28 weapons', 'Binds to account', 'Binds on acquire', 'Steel items', 'Multitude of Menace loot', 'Greater Bleeding items', 'Heartseeker VI items', 'Insightful Seeker +6 items', 'Improved Destruction items', "Epic Slice 'n Dice Set set items", "Epic The Devil's Handiwork set items", 'Purple augment slot items', 'Mythic Weapon Boost items', 'Generic Reaper Bonus items', 'Weapons', 'Daggers', 'Piercing weapons', 'One-handed weapons', 'Simple weapons', 'Light weapons', 'Daggers (level 28)', 'Update 28 named items', 'Update 76 revamped named items'], 'printed_adjacent_tooltips': ['Greater BleedingGreater Bleeding: This weapon is precisely sharp and will do an additional 5d85 to 40 damage to targets that are vulnerable to bleeding.', 'Heartseeker VIHeartseeker VI: On Critical Hit: 13d613 to 78 Piercing damage from weapons with a x2 Critical Multiplier, 13d813 to 104 Piercing damage from weapons with a x3 Critical Multiplier, and 13d1013 to 130 Piercing damage from weapons with a x4 or greater Critical Multiplier.', 'Insightful Seeker +6Insightful Seeker +6: Provides a +6 Insight bonus to confirm critical hits, and a +6 Insight bonus to critical hit damage (before multipliers are applied).', 'Improved DestructionImproved Destruction: On Hit: Your target gains a stack of Armor Destruction. (-1 penalty to Armor Class, -1% of its Fortification. 20 Second Duration. Stacks up to 15 times.) This effect may trigger once every second.', '+12 Enhancement Bonus+12 Enhancement Bonus: +12 enhancement bonus to attack and damage rolls.', "Epic The Devil's HandiworkEpic The Devil's Handiwork: While wearing any five items from the Epic The Devil's Handiwork, you gain: +3 Quality bonus to all Ability stats", 'Purple\xa0Augment\xa0Slot', 'Mythic Weapon Boost +2 or +4Mythic Weapon Boost +2 or +4: +2 or +4 Mythic bonus to Melee, Ranged, and Universal Spell Power.(This is a rare enchantment that does not show up on all drops of this item.)', 'Possible Reaper bonuses (at most one of the following):'], 'printed_conditional_reaper': ['Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Epic_Slice&oldid=671208', 'affix_carrier_source': 'partial:item:passive:52875cc42947620e766217bfb39b242b5a547920307f72eab88897e53565bce3', 'typed_item_receipt': {'affixes': [['Heartseeker', 'Bool', 1], ['Seeker', 'Insight', 6], ['Enhancement Bonus (Weapon)', 'Enhancement', 12]], 'revid': 671208}, 'passive_row': {'name': 'Epic Slice', 'url': '/page/Item:Epic_Slice', 'type': 'Daggers', 'slot': 'Weapon', 'item_revision': 671208, 'ml': 28, 'lines': ['Greater Bleeding', 'Heartseeker VI', 'Insightful Seeker +6', 'Improved Destruction', '+12 Enhancement Bonus'], 'coordinates': [[1, 0, 0], [2, 1, 1], [4, 2, 2]]}}
            tip = "Epic Slice 'n Dice SetEpic Slice 'n Dice Set: While wearing both items from the Epic Slice 'n Dice Set, you gain:+2 Quality bonus to Seeker+2 Quality bonus to Sneak AttackThey make julienne fries."
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Epic Slice", 671208, 28, "Weapon", "Daggers", 5, 0)
                    or lines != ['Greater Bleeding', 'Heartseeker VI', 'Insightful Seeker +6', 'Improved Destruction', '+12 Enhancement Bonus', "Epic Slice 'n Dice Set", "Epic The Devil's Handiwork", 'Purple\xa0Augment\xa0Slot', 'Mythic Weapon Boost +2 or +4', 'Possible Reaper bonuses (at most one of the following):'] or observed.get("positions") != [[5, 0]]
                    or observed["tooltips"].get("5") != tip or o.get("tooltip") != tip
                    or item.get("affix_carrier_source") != fields["affix_carrier_source"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_row"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_item_receipt"]
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Epic Slice membership or adjacent qualifiers")
            grant = dict(name="Epic Slice 'n Dice Set", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_compound_finesse":
            # Exact compound field. The existing Finesse marker has no bonus-type
            # key; the item explicitly specifies the *Dexterity* Enhancement
            # and Weapon Finesse effect. Do not split or score new grants.
            fields = {'printed_ml': '20', 'printed_weapon_type': 'Kukri / Slashing weapons', 'printed_damage': '3[1d6] + 6 to 10 Slash, Magic', 'printed_critical': '18-20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'Epic version of Midnight Greetings', 'printed_description': 'A fine blade often used by assassins, Midnight Greetings deals significant damage when wielded by a combatant with a sharp mind. Monks may use this weapon without becoming uncentered.', 'printed_tips': 'Enhancement bonus is equal to Int modifier (min 6, max 10). It will use the higher of Strength or Dexterity for to-hit and damage.', 'printed_upgrade': 'Legendary Crafting to Legendary Midnight Greetings', 'rank_categories': ['Sentience accepting weapons', 'Minimum level 20 weapons', 'Epic weapons', 'Epic items', 'Binds to account', 'Binds on acquire', 'Steel items', 'Improved Deception +17 items', 'Disintegration items', 'Improved Paralyzing items', 'Assassinate +11 items', 'Finesse +9 items', 'Clever Strike items', 'Red augment slot items', 'Weapons', 'Kukris', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Kukris (level 20)', 'Update 76 revamped named items', 'Sentinels of Stormreach epic items'], 'printed_adjacent_tooltips': ['+6 Enhancement Bonus+6 Enhancement Bonus: +6 enhancement bonus to attack and damage rolls.', 'Improved Deception +17Improved Deception: This item makes your weapons hard to focus upon and thus provides a +17 enhancement bonus to Bluff checks. In addition, while using this item your weapons have a chance to envelop the target in darkness, making them vulnerable to sneak attacks for a short time.', 'DisintegrationDisintegration: This weapon has a dark, insidious power deep within. Occasionally, this power lashes out violently at enemies and attempts to disintegrate them.', 'Improved Paralyzing Improved Paralyzing : Any creature struck by this weapon must succeed on a DC 28 Will save or be paralyzed. The target may attempt a new save to end the effect every several seconds; otherwise the paralysis lasts for 1 minute.', " Assassinate +11 Assassinate +11: +11 Enhancement bonus to the DC of character's Assassinate attempts.", 'Clever StrikeClever Strike: This item changes its enhancement bonus if your Intelligence is high enough. The enhancement bonus will be equal to your Intelligence modifier while the item is equipped (minimum 6, maximum 10).', 'Red\xa0Augment\xa0Slot'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Epic_Midnight_Greetings&oldid=742535', 'prior_metadata_revision': 672501, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 6], ['Improved Deception', 'Enhancement', 17]], 'revid': 672501}, 'prior_passive_row': {'name': 'Epic Midnight Greetings', 'url': '/page/Item:Epic_Midnight_Greetings', 'ml': 20, 'type': 'Kukris', 'slot': 'Weapon', 'item_revision': 672501, 'lines': ['+6 Enhancement Bonus', 'Improved Deception +17'], 'coordinates': [[0, 0, 0], [1, 1, 1]]}, 'current_passive_row': {'name': 'Epic Midnight Greetings', 'url': '/page/Item:Epic_Midnight_Greetings', 'ml': 20, 'type': 'Kukris', 'slot': 'Weapon', 'item_revision': 742535, 'lines': ['+6 Enhancement Bonus', 'Improved Deception +17'], 'coordinates': [[0, 0, 0], [1, 1, 1]]}, 'prior_armor_row': {'name': 'Epic Midnight Greetings', 'url': '/page/Item:Epic_Midnight_Greetings', 'ml': 20, 'revision': 672501, 'slot': 'Weapon', 'type': 'Kukris', 'wiki_type': 'Kukri', 'race': 'None', 'required_trait': 'None', 'prefix': ['+6 Enhancement Bonus', 'Improved Deception +17', 'Disintegration', 'Improved Paralyzing', 'Assassinate +11', 'Finesse +9', 'Clever Strike'], 'positions': [[6, 1]], 'tooltips': {'Clever Strike': 'While equipped, enhancement bonus equals Intelligence modifier, minimum 6 and maximum 10.'}}, 'current_armor_row': {'name': 'Epic Midnight Greetings', 'url': '/page/Item:Epic_Midnight_Greetings', 'ml': 20, 'revision': 742535, 'slot': 'Weapon', 'type': 'Kukris', 'wiki_type': 'Kukri', 'race': 'None', 'required_trait': 'None', 'prefix': ['+6 Enhancement Bonus', 'Improved Deception +17', 'Disintegration', 'Improved Paralyzing', 'Assassinate +11', 'Finesse +9', 'Clever Strike'], 'positions': [[6, 1]], 'tooltips': {'Clever Strike': 'While equipped, enhancement bonus equals Intelligence modifier, minimum 6 and maximum 10.'}}, 'prior_fixed_category_procs.csv': ['Disintegration,671060,/page/Item:Epic_Midnight_Greetings,Disintegration,Bool,20,Weapon,Kukris,Epic Midnight Greetings,672501,2,1', 'Improved Paralyzing,671060,/page/Item:Epic_Midnight_Greetings,Improved Paralyzing,Bool,20,Weapon,Kukris,Epic Midnight Greetings,672501,3,1'], 'current_fixed_category_procs.csv': ['Disintegration,671060,/page/Item:Epic_Midnight_Greetings,Disintegration,Bool,20,Weapon,Kukris,Epic Midnight Greetings,742535,2,1', 'Improved Paralyzing,671060,/page/Item:Epic_Midnight_Greetings,Improved Paralyzing,Bool,20,Weapon,Kukris,Epic Midnight Greetings,742535,3,1'], 'prior_fixed_combat_ranks.csv': ['Assassinate,612642,/page/Item:Epic_Midnight_Greetings,11,Enhancement,20,Weapon,Kukris,Epic Midnight Greetings,672501,4,1'], 'current_fixed_combat_ranks.csv': ['Assassinate,612642,/page/Item:Epic_Midnight_Greetings,11,Enhancement,20,Weapon,Kukris,Epic Midnight Greetings,742535,4,1'], 'prior_carrier': 'partial:item:passive:c41ac47762e60076a70627fd7e1b5b45c0c64eaa74b17b0494fb9f10cfbe1f3f', 'current_carrier': 'partial:item:passive:be6e2913db130817426f8b9b79518ca95908cc0d04376857d2981f42cb027ed2', 'prior_armor_source': 'ed80ef33cb93e0a4feeab2d9df3d96df23822db20cdb1381b08d7e30be6c31ee', 'current_armor_source': '41a4209c643b252b1e24e633885cf827678d1041646959d74cd3cec3777ec1be', 'explicit_feat': 'Weapon Finesse', 'explicit_dex_bonus': 9, 'explicit_dex_bonus_type': 'Enhancement'}
            tip = "Finesse +9Finesse +9: This weapon has a Small air elemental bound to it.  The wielder can use a finesse weapon as if he had the Weapon Finesse feat.  In addition, the weapon grants a +9 enhancement bonus to the wielder's Dexterity score."
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Epic Midnight Greetings", 742535, 20, "Weapon", "Kukris", 5, 0)
                    or lines != ['+6 Enhancement Bonus', 'Improved Deception +17', 'Disintegration', 'Improved Paralyzing ', 'Assassinate +11', 'Finesse +9', 'Clever Strike', 'Red\xa0Augment\xa0Slot'] or observed.get("positions") != [[5, 0]]
                    or observed["tooltips"].get("5") != tip or o.get("tooltip") != tip
                    or item.get("affix_carrier_source") != fields["current_carrier"]
                    or item.get("armor_effect_source") != fields["current_armor_source"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["current_passive_row"]
                    or _rows(SHARD / "armor_effect_prefixes.json")[name] != fields["current_armor_row"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Finesse compound field or adjacent owner")
            for filename in ("fixed_category_procs.csv", "fixed_combat_ranks.csv"):
                if any(line not in (SHARD / filename).read_text().splitlines() for line in fields["current_"+filename]):
                    raise ValueError(f"{name}: changed adjacent fixed owner")
            grant = dict(name="Finesse", value="9")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_legendary_finesse_or_will_penalty":
            # Preserve the explicit compound marker or hidden signed penalty.
            # Adjacent damage, armor, sockets and conditional effects stay separate.
            exact = {'Legendary Midnight Greetings': (743659, 30, 'Weapon', 'Kukris', 5, ['+15 Enhancement Bonus', 'Improved Deception +20', 'Utter Disintegration', 'Legendary Paralysis', 'Assassinate +15', 'Finesse +13', 'Red\xa0Augment\xa0Slot', 'Orange\xa0Augment\xa0Slot'], "Finesse +13Finesse +13: This weapon has a Small air elemental bound to it.  The wielder can use a finesse weapon as if he had the Weapon Finesse feat.  In addition, the weapon grants a +13 enhancement bonus to the wielder's Dexterity score.", {'name': 'Finesse', 'value': '13'}, {'printed_ml': '30', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'Legendary version of Epic Midnight Greetings', 'printed_description': 'A fine blade often used by assassins, Midnight Greetings deals significant damage when wielded by a combatant with a sharp mind. Monks may use this weapon without becoming uncentered.', 'printed_tips': '', 'printed_upgrade': '', 'rank_categories': ['Sentience accepting weapons', 'Minimum level 30 weapons', 'Legendary weapons', 'Legendary items', 'Binds to account', 'Binds on acquire', 'Steel items', 'Improved Deception +20 items', 'Utter Disintegration items', 'Legendary Paralysis items', 'Assassinate +15 items', 'Finesse +13 items', 'Red augment slot items', 'Orange augment slot items', 'Weapons', 'Kukris', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Kukris (level 30)', 'Update 50 named items', 'Update 76 revamped named items'], 'printed_adjacent_tooltips': ['+15 Enhancement Bonus+15 Enhancement Bonus: +15 enhancement bonus to attack and damage rolls.', 'Improved Deception +20Improved Deception: This item makes your weapons hard to focus upon and thus provides a +20 enhancement bonus to Bluff checks. In addition, while using this item your weapons have a chance to envelop the target in darkness, making them vulnerable to sneak attacks for a short time.', 'Utter DisintegrationUtter Disintegration: This weapon has a dark, insidious power deep within. Occasionally, this power lashes out violently at enemies and attempts to disintegrate them. This disintegrate is incredibly powerful, and will utterly destroy weaker foes.', 'Legendary ParalysisLegendary Paralysis: On hit, this has a chance of paralyzing your enemies. Struck enemies must make a DC 100 Fortitude save or be paralyzed.', " Assassinate +15 Assassinate +15: +15 Enhancement bonus to the DC of character's Assassinate attempts.", 'Red\xa0Augment\xa0Slot', 'Orange\xa0Augment\xa0Slot'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Legendary_Midnight_Greetings&oldid=743659', 'prior_metadata_revision': 672523, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 15], ['Improved Deception', 'Enhancement', 20], ['Legendary Paralysis', 'Bool', 1]], 'revid': 672523}, 'prior_passive_row': {'name': 'Legendary Midnight Greetings', 'url': '/page/Item:Legendary_Midnight_Greetings', 'type': 'Kukris', 'ml': 30, 'slot': 'Weapon', 'item_revision': 672523, 'lines': ['+15 Enhancement Bonus', 'Improved Deception +20', 'Utter Disintegration', 'Legendary Paralysis'], 'coordinates': [[0, 0, 0], [1, 1, 1], [3, 2, 3]]}, 'current_passive_row': {'name': 'Legendary Midnight Greetings', 'url': '/page/Item:Legendary_Midnight_Greetings', 'type': 'Kukris', 'ml': 30, 'slot': 'Weapon', 'item_revision': 743659, 'lines': ['+15 Enhancement Bonus', 'Improved Deception +20', 'Utter Disintegration', 'Legendary Paralysis'], 'coordinates': [[0, 0, 0], [1, 1, 1], [3, 2, 3]]}, 'prior_armor_row': {'name': 'Legendary Midnight Greetings', 'url': '/page/Item:Legendary_Midnight_Greetings', 'ml': 30, 'revision': 672523, 'slot': 'Weapon', 'type': 'Kukris', 'wiki_type': 'Kukri', 'race': 'None', 'required_trait': 'None', 'prefix': ['+15 Enhancement Bonus', 'Improved Deception +20', 'Utter Disintegration'], 'positions': [[2, 0]], 'tooltips': {'Utter Disintegration': 'Weapon power occasionally lashes at enemies, attempting disintegration and destroying weaker foes.'}}, 'current_armor_row': {'name': 'Legendary Midnight Greetings', 'url': '/page/Item:Legendary_Midnight_Greetings', 'ml': 30, 'revision': 743659, 'slot': 'Weapon', 'type': 'Kukris', 'wiki_type': 'Kukri', 'race': 'None', 'required_trait': 'None', 'prefix': ['+15 Enhancement Bonus', 'Improved Deception +20', 'Utter Disintegration'], 'positions': [[2, 0]], 'tooltips': {'Utter Disintegration': 'Weapon power occasionally lashes at enemies, attempting disintegration and destroying weaker foes.'}}, 'prior_fixed_combat_ranks.csv': ['Assassinate,612642,/page/Item:Legendary_Midnight_Greetings,15,Enhancement,30,Weapon,Kukris,Legendary Midnight Greetings,672523,4,1'], 'current_fixed_combat_ranks.csv': ['Assassinate,612642,/page/Item:Legendary_Midnight_Greetings,15,Enhancement,30,Weapon,Kukris,Legendary Midnight Greetings,743659,4,1'], 'prior_carrier': 'partial:item:passive:f5c04186ca00e10e6e842d0585cacdc91a8cc55f5f6fe7982467c6bb9c001ece', 'current_carrier': 'partial:item:passive:ce08f0207efe666b598aaf450aba47f674d3333c29668da38446c8dd21462201', 'printed_weapon_type': 'Kukri / Slashing weapons', 'printed_damage': '5[1d4+2] + 15 Slash, Magic', 'printed_critical': '18-20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'explicit_feat': 'Weapon Finesse', 'explicit_dex_bonus': 13, 'explicit_dex_bonus_type': 'Enhancement', 'prior_armor_source': '7128fd7fb5b95139dd5a4b418eece6db6025837935784743fd46105aae81bf9b', 'current_armor_source': 'c3800269bd4d5195d192cf27735e2f7f3efd2fbb56955770d5567f210f07a355'}), "Jinx's Vexation": (745047, 10, 'Armor', 'Medium armor', 3, ['+5 Enhancement Bonus', 'Mithral', 'Devotion +60', 'Hidden effect: Will Save -3', 'Blue\xa0Augment\xa0Slot', 'Mythic Armor Boost +2 or +4', 'Possible Reaper bonuses (at most one of the following):'], 'Hidden effect:  Will Save -3 Will Save -3: This item gives a -3 penalty to your Will saves.', {'name': 'Will Save', 'type': 'Penalty', 'value': '-3'}, {'printed_ml': '10', 'printed_binding': 'Bound to Character\xa0on Equip', 'printed_location': 'The Cursed Crypt, End chest', 'printed_description': "Maldetto's servant never grasped how to get the full power out of this mystical plate mail and never wondered why he always seemed to obey Maldetto's merest whim.", 'printed_tips': '', 'printed_upgrade': '', 'rank_categories': ['Binds to character', 'Binds on equip', 'Mithral items', 'Devotion 60 items', 'Will Save -3 items', 'Blue augment slot items', 'Mythic Armor Boost items', 'Generic Reaper Bonus items', 'Reaper Armor Enchantment items', 'The Cursed Crypt loot', 'Minimum level 10 armor', 'Items', 'Medium armor'], 'printed_adjacent_tooltips': ['+5 Enhancement Bonus+5 Enhancement Bonus: +5 enhancement bonus to Armor Class.', 'MithralMithral: Mithral armor is one type lighter then normal. Arcane Spell Failure decreased by 10%. Maximum dexterity bonus increased by 2. Armor check penalty reduced by 3.', 'Devotion +60Devotion +60: Passive: +60 Equipment bonus to Positive (Healing) Spell Power.', 'Blue\xa0Augment\xa0Slot', 'Mythic Armor Boost +2 or +4Mythic Armor Boost +2 or +4: +2 or +4 Mythic bonus to Physical and Magical Resistance Ratings.(This is a rare enchantment that does not show up on all drops of this item.)', 'Possible Reaper bonuses (at most one of the following):'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Jinx%27s_Vexation&oldid=745047', 'prior_metadata_revision': 708385, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Armor)', 'Enhancement', 5], ['Positive Spell Power', 'Equipment', 60]], 'revid': 708385}, 'prior_passive_row': {'name': "Jinx's Vexation", 'url': '/page/Item:Jinx%27s_Vexation', 'ml': 10, 'slot': 'Armor', 'type': 'Medium armor', 'item_revision': 708385, 'lines': ['+5 Enhancement Bonus', 'Mithral', 'Devotion +60'], 'coordinates': [[2, 1, 1]], 'category_revision': 412492}, 'current_passive_row': {'name': "Jinx's Vexation", 'url': '/page/Item:Jinx%27s_Vexation', 'ml': 10, 'slot': 'Armor', 'type': 'Medium armor', 'item_revision': 745047, 'lines': ['+5 Enhancement Bonus', 'Mithral', 'Devotion +60'], 'coordinates': [[2, 1, 1]], 'category_revision': 412492}, 'prior_category_first_enhancements.csv': ["Jinx's Vexation,/page/Item:Jinx%27s_Vexation,Medium armor,412492,708385,10,+5 Enhancement Bonus"], 'current_category_first_enhancements.csv': ["Jinx's Vexation,/page/Item:Jinx%27s_Vexation,Medium armor,412492,745047,10,+5 Enhancement Bonus"], 'prior_fixed_material_labels.csv': ["Mithral,412492,/page/Item:Jinx%27s_Vexation,Mithral,Bool,10,Armor,Medium armor,Jinx's Vexation,708385,1,1"], 'current_fixed_material_labels.csv': ["Mithral,412492,/page/Item:Jinx%27s_Vexation,Mithral,Bool,10,Armor,Medium armor,Jinx's Vexation,745047,1,1"], 'prior_carrier': 'partial:category:item:passive:86fe1a6a539834141b2cdce2dde8bcc4471ae43476a5a787d8e0c2b0f6f47cab', 'current_carrier': 'partial:category:item:passive:1b86e3e4df2ec12224a8b32700e28b313f566e087c7d81d83bf988fa885934f6', 'printed_armor_type': 'Medium Armor', 'printed_armor_bonus': '+17', 'printed_race_excluded': 'Warforged', 'printed_notes': '', 'printed_conditional_reaper': ['Reaper Armor EnchantmentReaper Armor Enchantment: +5% Reaper Bonus to AC and +3 PRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'explicit_penalty': -3, 'explicit_target': 'Will saves'})}.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported exact compound or penalty occurrence")
            rev, ml, slot, typ, position, printed, tip, grant, fields = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != (rev, ml, slot, typ, position, 0)
                    or lines != printed or observed.get("positions") != [[position, 0]]
                    or observed["tooltips"].get(str(pos)) != tip or o.get("tooltip") != tip
                    or item.get("affix_carrier_source") != fields["current_carrier"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["current_passive_row"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact compound or penalty receipt")
            if "current_armor_source" in fields and (
                    item.get("armor_effect_source") != fields["current_armor_source"]
                    or _rows(SHARD / "armor_effect_prefixes.json")[name] != fields["current_armor_row"]):
                raise ValueError(f"{name}: changed separate armor-effect owner")
            for k, receipts in fields.items():
                if k.startswith("current_") and k.endswith(".csv"):
                    if any(line not in (SHARD / k[8:]).read_text().splitlines() for line in receipts):
                        raise ValueError(f"{name}: changed independent fixed owner")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_glass_cannon_penalty":
            # Exact item page order differs from the retained Rune Arms category
            # ordering; keep the category's independent coordinate contract.
            fields = {'printed_ml': '24', 'printed_trait': 'Artificer Rune Arm Use', 'printed_umd': '', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': "Treasure of Crystal Cove, Turn in 1250\xa0 500\xa0 40\xa0 800\xa0 at Euphonia's Barter Box", 'printed_description': 'Made of hardened volcanic glass, this rune arm fires conjured stones which explode violently upon impact.', 'printed_upgrade': 'Not upgradeable', 'printed_notes': 'See also Glass Cannon for other versions of this item.', 'rank_categories': ['Minimum level 24 weapons', 'Exploding Cannon Shot items', 'Binds to account', 'Binds on acquire', 'Glass items', 'Treasure of Crystal Cove reward items', 'Impulse 125 items', 'Kinetic Lore +18 items', 'Intelligence +11 items', 'Green augment slot items', 'Rune Arms', 'Treasure of Crystal Cove epic items', "Euphonia's Barter Box items"], 'printed_adjacent_tooltips': ['Maximum Charge Tier: V', 'Exploding Cannon Shot', 'Impulse +125Impulse +125: Passive: +125 Equipment bonus to Force, Untyped, Slashing, Piercing, and Bludgeoning Spell Power.', 'Kinetic Lore +18%Kinetic Lore +18: Passive: Your Force, Physical and Untyped spells gain a 18% Equipment bonus to their chance to critical hit.', " Intelligence +11 Intelligence +11: This item focuses the power of the wearer's mind, granting a +11 Enhancement bonus to Intelligence.", 'Green\xa0Augment\xa0Slot', 'Rune Arm Imbue: Bludgeon V, Fire VRune Arm Imbue: Bludgeon V, Fire V: Wearing this Rune Arm will imbue any weapon you wield, dealing 2d8 + 2d10 points of bludgeon/fire damage per hit.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Glass_Cannon&oldid=742853', 'prior_metadata_revision': 716589, 'prior_typed_affix_receipt': {'affixes': [['Force Spell Power', 'Equipment', 125], ['Kinetic Lore', 'Equipment', 18], ['Intelligence', 'Enhancement', 11]], 'revid': 716589}, 'prior_category_row': {'name': 'Glass Cannon', 'url': '/page/Item:Glass_Cannon', 'ml': 24, 'type': 'Rune Arms', 'slot': 'Offhand', 'category_revision': 622595, 'item_revision': 716589, 'lines': [['Maximum Charge Tier', 'V'], ['Rune Arm Imbue', 'Bludgeon V, Fire V'], 'Exploding Cannon Shot', 'Impulse +125', 'Kinetic Lore +18%', 'Intelligence +11'], 'positions': [0, 1, 2], 'printed_positions': [3, 4, 5]}, 'current_category_row': {'name': 'Glass Cannon', 'url': '/page/Item:Glass_Cannon', 'ml': 24, 'type': 'Rune Arms', 'slot': 'Offhand', 'category_revision': 622595, 'item_revision': 742853, 'lines': [['Maximum Charge Tier', 'V'], ['Rune Arm Imbue', 'Bludgeon V, Fire V'], 'Exploding Cannon Shot', 'Impulse +125', 'Kinetic Lore +18%', 'Intelligence +11'], 'positions': [0, 1, 2], 'printed_positions': [3, 4, 5]}, 'prior_fixed_rune_arm_grant': '/page/Item:Glass_Cannon,24,"Bludgeon V, Fire V",Exploding Cannon Shot,Glass Cannon,Offhand,716589,0,1', 'current_fixed_rune_arm_grant': '/page/Item:Glass_Cannon,24,"Bludgeon V, Fire V",Exploding Cannon Shot,Glass Cannon,Offhand,742853,0,1', 'prior_carrier': 'partial:lines:ffc6070708ce73c50bf893bd5f960398b280d80503095941f7fbc4ecd725a806', 'current_carrier': 'partial:lines:23a68c0968c6a56de1463a538d54c5bac08004f50d34b9829ca4ae4efdee78df', 'explicit_penalty_percent': -25, 'explicit_scope': 'While equipped', 'current_item_typed_positions': [2, 3, 4], 'current_item_imbue_position': 7}
            tip = 'Fortification Penalty (-25%)Fortification Penalty (-25%): While equipped, this item reduces your fortification by 25%.'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Glass Cannon", 742853, 24, "Offhand", "Rune Arms", 5, 0)
                    or lines != ['Maximum Charge Tier: V', 'Exploding Cannon Shot', 'Impulse +125', 'Kinetic Lore +18%', 'Intelligence +11', 'Fortification Penalty (-25%)', 'Green\xa0Augment\xa0Slot', 'Rune Arm Imbue: Bludgeon V, Fire V'] or observed.get("positions") != [[5, 0]]
                    or observed["tooltips"].get("5") != tip or o.get("tooltip") != tip
                    or item.get("affix_carrier_source") != fields["current_carrier"]
                    or _rows(SHARD / "ordered_numeric_category_rows.json")[name] != fields["current_category_row"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or fields["current_fixed_rune_arm_grant"] not in (SHARD / "fixed_rune_arm_grants.csv").read_text().splitlines()
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact equipped penalty or adjacent Rune Arm owner")
            grant = dict(name="Fortification", type="Penalty", value="-25")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_rock_shattering":
            from src import wiki_affix_carriers as carriers
            fields = {'printed_ml': '16', 'printed_weapon_type': 'War Hammer / Bludgeoning weapons', 'printed_damage': '2.20[1d8] + 5 Bludgeon, Adamantine, Magic', 'printed_critical': '20 / x3', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'The Lord of Stone, End chest', 'printed_description': 'A tremendous blunt weapon infused with the power of Orlassk, the daelkyr Lord of Stone. It can trap enemies in stone, then shatter that stone forcefully with adamantine-reinforced blows.', 'printed_upgrade': '', 'printed_tips': ['Monsters slain by the Rock Shattering effect will be credited to Misadventure instead of the player.', 'You can remove the Unwieldy penalty with a Sustaining Symbiont.'], 'rank_categories': ['Minimum level 16 weapons', 'Binds to account', 'Binds on acquire', 'Adamantine items', 'The Lord of Stone loot', 'Greater Stone Prison items', 'Rock Shattering items', 'Maiming items', 'Unwieldy items', 'Mythic Weapon Boost items', 'Generic Reaper Bonus items', 'Weapons', 'War Hammers', 'Bludgeoning weapons', 'One-handed weapons', 'Martial weapons', 'War Hammers (level 16)', 'Eleven Year Old Cake items'], 'printed_adjacent_tooltips': ['+5 Enhancement Bonus+5 Enhancement Bonus: +5 enhancement bonus to attack and damage rolls.', 'AdamantineAdamantine: Found only in meteorites and the rarest of veins in magical areas, this ultrahard metal adds to the quality of a weapon or suit of armor. Weapons made of adamantine have the ability to bypass the protective damage reduction of certain monsters.', 'Greater Stone PrisonGreater Stone Prison: This weapon is invested with the power of the earth. On an attack roll of 20 which is confirmed as a critical hit it will attempt to turn the target to stone, as the Flesh to Stone spell. A successful Fortitude save (DC 33) negates this effect.', 'MaimingMaiming: This weapon has a twisted haft or grip and spikes along its blade, head, or point. Whenever you score a critical hit with this weapon it deals an amount of extra untyped damage depending on its critical multiplier: x2 - 1 to 6, x3 - 2 to 12, x4 - 3 to 18.', 'UnwieldyUnwieldy: This weapon is very large and makes you clumsier as you wield it, causing a -2 Dexterity penalty.', 'Mythic Weapon Boost +2 or +4Mythic Weapon Boost +2 or +4: +2 or +4 Mythic bonus to Melee, Ranged, and Universal Spell Power.(This is a rare enchantment that does not show up on all drops of this item.)', 'Possible Reaper bonuses (at most one of the following):'], 'printed_conditional_reaper': ['Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Earthshatter_Warhammer&oldid=742379', 'prior_metadata_revision': 629699, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 5]], 'revid': 629699}, 'prior_first_grant': ['Earthshatter_Warhammer', 16, 'War Hammers', 629699, '+5 Enhancement Bonus', 5], 'current_first_grant': ['Earthshatter_Warhammer', 16, 'War Hammers', 742379, '+5 Enhancement Bonus', 5], 'prior_fixed_weapon_labels': ['Greater Stone Prison,670923,/page/Item:Earthshatter_Warhammer,Greater Stone Prison,Bool,16,Weapon,War Hammers,Earthshatter Warhammer,629699,1,1', 'Unwieldy,670923,/page/Item:Earthshatter_Warhammer,Unwieldy,Bool,16,Weapon,War Hammers,Earthshatter Warhammer,629699,3,1'], 'current_fixed_weapon_labels': ['Greater Stone Prison,670923,/page/Item:Earthshatter_Warhammer,Greater Stone Prison,Bool,16,Weapon,War Hammers,Earthshatter Warhammer,742379,1,1', 'Unwieldy,670923,/page/Item:Earthshatter_Warhammer,Unwieldy,Bool,16,Weapon,War Hammers,Earthshatter Warhammer,742379,3,1'], 'separate_fixed_weapon_effects': ['War_Hammers,/page/Item:Earthshatter_Warhammer,16,Adamantine,Earthshatter Warhammer,1,1', 'War_Hammers,/page/Item:Earthshatter_Warhammer,16,Maiming,Earthshatter Warhammer,4,1'], 'prior_carrier': 'partial:item:first:e503b0df5b5356a4333ce87b59b825ff9558f8288fe298ec74064de9baddf7e0', 'current_carrier': 'partial:item:first:5cac78d186c1830709d0f08b34a5467a816184428377915994954650b2adbb4a', 'explicit_trigger': 'When striking stone-like creatures (such as gargoyles and earth elementals) or creatures that have been turned to stone', 'explicit_outcome': 'there is a chance this weapon will instantly shatter and destroy the target', 'chance_unspecified': True}
            tip = 'Rock ShatteringRock Shattering: When striking stone-like creatures (such as gargoyles and earth elementals) or creatures that have been turned to stone, there is a chance this weapon will instantly shatter and destroy the target.'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Earthshatter Warhammer", 742379, 16, "Weapon", "War Hammers", 3, 0)
                    or lines != ['+5 Enhancement Bonus', 'Adamantine', 'Greater Stone Prison', 'Rock Shattering', 'Maiming', 'Unwieldy', 'Mythic Weapon Boost +2 or +4', 'Possible Reaper bonuses (at most one of the following):'] or observed.get("positions") != [[3, 0]]
                    or observed["tooltips"].get("3") != tip or o.get("tooltip") != tip
                    or item.get("affix_carrier_source") != fields["current_carrier"]
                    or list(carriers.ITEM_FIRST_GRANTS[name]) != fields["current_first_grant"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or any(line not in (SHARD / "fixed_weapon_effect_labels.csv").read_text().splitlines() for line in fields["current_fixed_weapon_labels"])
                    or any(line not in (SHARD / "fixed_weapon_effects.csv").read_text().splitlines() for line in fields["separate_fixed_weapon_effects"])
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact conditional shatter or adjacent owners")
            grant = dict(name="Rock Shattering", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_holy_flame_or_sinister":
            exact = {'Club of the Holy Flame': (742179, 1, 'Clubs', 0, ['-1 Enhancement Bonus'], '-1 Enhancement Bonus-1 Enhancement Bonus: This weapon is less well-made than normal, giving a -1 penalty to attack and damage rolls.', {'name': 'Enhancement Bonus (Weapon)', 'type': 'Penalty', 'value': '-1'}, {'printed_ml': 'None', 'printed_weapon_type': 'Club / Bludgeoning weapons', 'printed_damage': '[1d6] - 1 Bludgeon, Good', 'printed_critical': '20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Unbound', 'printed_location': 'Colam Mersein', 'printed_description': 'This club glows faintly and is inscribed with religious markings.', 'printed_upgrade': '', 'printed_tips': ["This item cannot be fed to sentient jewels.\nGiven by Colam Mersein after completion of Part 1 of story arc of Delera's Tomb", 'This weapon is considered a Ki weapon, and can be used by Monks or those with Grandmaster of Flowers without penalty', "Since the Update 81.4 monster DR updates, having a weapon with the Good damage bypass is no longer nearly as important when confronting Ghostly Skeletons as DR now reduces incoming damage by a percentage multiplier rather than flat-out subtracting damage. This has dramatically decreased the value of the Club of the Holy Flame when running the Delera's Tomb pack in Heroic levels without a suitable weapon."], 'rank_categories': ['No minimum level weapons', 'Unbound', 'Wood items', 'Non-sentient food items', 'Weapons', 'Clubs', 'Bludgeoning weapons', 'One-handed weapons', 'Simple weapons', 'Clubs (no minimum level)', 'Quest items'], 'printed_adjacent_tooltips': [], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Club_of_the_Holy_Flame&oldid=742179', 'prior_metadata_revision': 640745, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 640745}, 'retained_url_source': 'wiki_receipt_path:287b205f78e474e04ed93de23cc330cf18c86b7f23db793234374404bc819308', 'explicit_penalty': -1, 'explicit_scope': 'attack and damage rolls', 'printed_enhancement_label': '-1 Enhancement Bonus'}), 'Sinister Handaxe': (724198, 10, 'Hand Axes', 4, ['+5 Enhancement Bonus', 'Bleed', 'Keen', 'Maiming', 'Better Offhanded', 'Orange\xa0Augment\xa0Slot', 'Mythic Weapon Boost +2 or +4', 'Possible Reaper bonuses (at most one of the following):'], 'Better OffhandedBetter Offhanded: While this item is in your offhand, it gains +2[W].', {'name': 'Better Offhanded', 'type': 'Bool', 'value': 1}, {'printed_ml': '10', 'printed_weapon_type': 'Hand Axe / Slashing weapons', 'printed_damage': '[1d6] + 5 Slash, Magic', 'printed_critical': '19-20 / x3', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': "Ravens' Bane, end chest", 'printed_description': 'Something about this axe makes you uneasy. On the other hand, it fits so snugly into your off-hand.', 'printed_upgrade': '', 'printed_tips': '', 'rank_categories': ['Minimum level 10 weapons', 'Binds to account', 'Binds on acquire', 'Steel items', "Ravens' Bane loot", 'Bleed items', 'Keen items', 'Maiming items', 'Better Offhanded items', 'Orange augment slot items', 'Mythic Weapon Boost items', 'Generic Reaper Bonus items', 'Weapons', 'Hand Axes', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Hand Axes (level 10)', 'Weapons with non-standard crit profiles', 'Update 37 named items', 'Update 76 revamped named items'], 'printed_adjacent_tooltips': ['+5 Enhancement Bonus+5 Enhancement Bonus: +5 enhancement bonus to attack and damage rolls.', 'BleedBleed: This weapon is cruelly sharp and will do an additional 1d81 to 8 damage to targets that are vulnerable to bleeding.', 'KeenKeen: Passive: The base critical threat range of this weapon is doubled. This does not stack with Improved Critical feat. Vorpal Strikes by this weapon also bypass all Fortification.', 'MaimingMaiming: This weapon has a twisted haft or grip and spikes along its blade, head, or point. Whenever you score a critical hit with this weapon it deals an amount of extra untyped damage depending on its critical multiplier: x2 - 1 to 6, x3 - 2 to 12, x4 - 3 to 18.', 'Orange\xa0Augment\xa0Slot', 'Mythic Weapon Boost +2 or +4Mythic Weapon Boost +2 or +4: +2 or +4 Mythic bonus to Melee, Ranged, and Universal Spell Power.(This is a rare enchantment that does not show up on all drops of this item.)', 'Possible Reaper bonuses (at most one of the following):'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Sinister_Handaxe&oldid=724198', 'prior_metadata_revision': 671282, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 5], ['Bleed', 'Bool', 1], ['Keen', 'Bool', 1]], 'revid': 671282}, 'retained_url_source': 'wiki_socket_path:0fc0b560a4fbb82eddbbcf343e91f33c761f898f844ebdf75c6b04405a7bdba9', 'printed_conditional_reaper': ['Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'explicit_scope': 'While this item is in your offhand', 'explicit_amount': '+2[W]', 'prior_armor_row': {'name': 'Sinister Handaxe', 'url': '/page/Item:Sinister_Handaxe', 'ml': 10, 'slot': 'Weapon', 'type': 'Hand Axes', 'wiki_type': 'Hand Axe', 'revision': 724198, 'prefix': ['+5 Enhancement Bonus', 'Bleed', 'Keen', 'Maiming', 'Better Offhanded'], 'positions': [[0, 0], [1, 1], [2, 2]], 'tooltips': {'+5 Enhancement Bonus': '+5 Enhancement to weapon attack and damage.', 'Bleed': 'Extra 1–8 damage against targets vulnerable to bleeding.', 'Keen': 'Doubles base threat range, does not stack with Improved Critical, and this weapon ignores Fortification on a vorpal strike.', 'Maiming': 'Confirmed weapon critical deals extra untyped damage: ×2 1–6, ×3 2–12, ×4 3–18.', 'Better Offhanded': 'Only while in the off hand, this weapon gains +2[W].'}, 'identity_revision': 671282}, 'current_armor_row': {'name': 'Sinister Handaxe', 'url': '/page/Item:Sinister_Handaxe', 'ml': 10, 'slot': 'Weapon', 'type': 'Hand Axes', 'wiki_type': 'Hand Axe', 'revision': 724198, 'prefix': ['+5 Enhancement Bonus', 'Bleed', 'Keen', 'Maiming', 'Better Offhanded'], 'positions': [[0, 0], [1, 1], [2, 2]], 'tooltips': {'+5 Enhancement Bonus': '+5 Enhancement to weapon attack and damage.', 'Bleed': 'Extra 1–8 damage against targets vulnerable to bleeding.', 'Keen': 'Doubles base threat range, does not stack with Improved Critical, and this weapon ignores Fortification on a vorpal strike.', 'Maiming': 'Confirmed weapon critical deals extra untyped damage: ×2 1–6, ×3 2–12, ×4 3–18.', 'Better Offhanded': 'Only while in the off hand, this weapon gains +2[W].'}, 'identity_revision': 724198}, 'prior_armor_source': 'ac20687563c8dd01dac71967adcaa799cd6ec8f3e68f4467d9512a3dca510cf0', 'current_armor_source': '0de89ad14a42b10b3f8cd5e8f3060a817ae9daaba319a27d1b8c185da7bca01b', 'separate_fixed_weapon_effects': ['Hand_Axes,/page/Item:Sinister_Handaxe,10,Maiming,Sinister Handaxe,3,1']})}.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported exact weapon field")
            rev, ml, typ, position, printed, tip, grant, fields = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != (rev, ml, "Weapon", typ, position, 0)
                    or lines != printed or observed.get("positions") != [[position, 0]]
                    or observed["tooltips"].get(str(pos)) != tip or o.get("tooltip") != tip
                    or item.get("url_source") != fields["retained_url_source"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact weapon penalty or offhand scope")
            if name == "Sinister Handaxe" and (
                    item.get("armor_effect_source") != fields["current_armor_source"]
                    or _rows(SHARD / "armor_effect_prefixes.json")[name] != fields["current_armor_row"]
                    or any(line not in (SHARD / "fixed_weapon_effects.csv").read_text().splitlines() for line in fields["separate_fixed_weapon_effects"])):
                raise ValueError(f"{name}: changed adjacent weapon owners")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_unravel_or_stench":
            from src import wiki_affix_carriers as carriers
            exact = {'Filthy Kukri': (672505, 5, 'Kukris', 2, ['+1 Enhancement Bonus', 'Deception', 'Unraveling Enchantments', 'Mythic Weapon Boost +2 or +4', 'Possible Reaper bonuses (at most one of the following):'], "Unraveling EnchantmentsUnraveling Enchantments: The enchantments on this item have become unstable and weakened with time, but those serving House Deneith may be able to restore it. Combine this item in Visbane's Folly atop Sentinel's Tower in House Deneith Enclave with a Sigil of the Goat, a Sigil of the Lion, and a Sigil of the Dragon to restore its original enchantments.", 'Unraveling Enchantments', {'printed_ml': '5', 'printed_weapon_type': 'Kukri / Slashing weapons', 'printed_damage': '[1d4] + 1 Slash, Magic', 'printed_critical': '19-20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Equip', 'printed_location': 'The Tide Turns, Any End chest', 'printed_description': "From the muck caked on the blade, it appears that this kukri was left in a swamp for a few decades. There's something extremely strange about the balance of it.", 'printed_upgrade': 'Unraveling Enchantments to Midnight Greetings', 'printed_tips': '', 'historical_notice': 'This page is about an item that no longer drops in-game.', 'rank_categories': ['History', 'Historical items', 'Minimum level 5 weapons', 'Binds to account', 'Binds on equip', 'Steel items', 'The Tide Turns loot', 'Deception items', 'Unraveling Enchantments items', 'Mythic Weapon Boost items', 'Generic Reaper Bonus items', 'Weapons', 'Kukris', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Light weapons', 'Kukris (level 5)', 'Weapons with non-standard crit profiles', 'Update 76 revamped named items'], 'printed_adjacent_tooltips': ['+1 Enhancement Bonus+1 Enhancement Bonus: +1 enhancement bonus to attack and damage rolls.', 'DeceptionDeception: This weapon is hard to focus upon and thus provides a +3 enhancement bonus to Bluff checks. In addition, Deception weapons have a small chance to envelop the target in darkness, making them vulnerable to sneak attacks for a short time.', 'Mythic Weapon Boost +2 or +4Mythic Weapon Boost +2 or +4: +2 or +4 Mythic bonus to Melee, Ranged, and Universal Spell Power.(This is a rare enchantment that does not show up on all drops of this item.)', 'Possible Reaper bonuses (at most one of the following):'], 'printed_conditional_reaper': ['Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Filthy_Kukri&oldid=672505', 'prior_metadata_revision': 672505, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 1], ['Deception', 'Bool', 1]], 'revid': 672505}, 'retained_url_source': 'wiki_receipt_path:9328782c6b4a57ebd41709cf4beb4ed46ac8318ef511fb02aed0fff5646d1408', 'prior_carrier': 'partial:item:passive:1437894aae527be56503c38a004ef7ef8f51688c00f1453d02c2efb68d01ecdd', 'retained_passive_row': {'name': 'Filthy Kukri', 'url': '/page/Item:Filthy_Kukri', 'ml': 5, 'type': 'Kukris', 'slot': 'Weapon', 'item_revision': 672505, 'lines': ['+1 Enhancement Bonus', 'Deception'], 'coordinates': [[0, 0, 0], [1, 1, 1]]}, 'current_carrier': 'partial:item:passive:1437894aae527be56503c38a004ef7ef8f51688c00f1453d02c2efb68d01ecdd'}), 'Gnashtooth Sickle': (742879, 2, 'Sickles', 1, ['+2 Enhancement Bonus', 'Stench', 'Red\xa0Augment\xa0Slot'], 'StenchStench: This weapon creates a near paralyzing stench. On critical hits the target becomes nauseous, severely slowing its movement rate.', 'Stench', {'printed_ml': '2', 'printed_weapon_type': 'Sickle / Slashing weapons', 'printed_damage': '[1d6] + 2 Slash, Magic', 'printed_critical': '20 / x2', 'printed_required_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'The Lost Seekers, End reward', 'printed_description': 'The Gnashtooth Kobolds routinely use these weapons in battle versus Troglodytes. The Troglodyte stench seeps into the metal and may make some enemies nauseous.', 'printed_upgrade': '', 'printed_tips': '', 'rank_categories': ['Minimum level 2 weapons', 'Binds to account', 'Binds on acquire', 'Steel items', 'The Lost Seekers reward items', 'Stench items', 'Red augment slot items', 'Weapons', 'Sickles', 'Slashing weapons', 'One-handed weapons', 'Simple weapons', 'Light weapons', 'Sickles (level 2)', 'Update 76 revamped named items'], 'printed_adjacent_tooltips': ['+2 Enhancement Bonus+2 Enhancement Bonus: +2 enhancement bonus to attack and damage rolls.', 'Red\xa0Augment\xa0Slot'], 'explicit_trigger': 'On critical hits', 'explicit_outcome': 'the target becomes nauseous, severely slowing its movement rate.', 'no_numeric_slow_or_duration': True, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Gnashtooth_Sickle&oldid=742879', 'prior_metadata_revision': 672926, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 2]], 'revid': 672926}, 'retained_url_source': 'wiki_socket_path:2645174987105b32135521d95732d3a502d1385176e95d870b21c4a29ca4f84a', 'prior_carrier': 'partial:item:first:180d03afcf8d8e995e1330e7299ceb3e981382f21962308b4966c3843d53128f', 'prior_first_grant': ['Gnashtooth_Sickle', 2, 'Sickles', 672926, '+2 Enhancement Bonus', 2], 'current_first_grant': ['Gnashtooth_Sickle', 2, 'Sickles', 742879, '+2 Enhancement Bonus', 2], 'current_carrier': 'partial:item:first:8c166539fabbd78072435406c7076ab7458b4cd387ccee35e4518f77de54656f'})}.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported exact weapon marker")
            rev, ml, typ, position, printed, tip, label, fields = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != (rev, ml, "Weapon", typ, position, 0)
                    or lines != printed or observed.get("positions") != [[position, 0]]
                    or observed["tooltips"].get(str(pos)) != tip or o.get("tooltip") != tip
                    or item.get("url_source") != fields["retained_url_source"]
                    or item.get("affix_carrier_source") != fields["current_carrier"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k,v in fields.items())):
                raise ValueError(f"{name}: changed explicit weapon marker or scope")
            if name == "Gnashtooth Sickle" and list(carriers.ITEM_FIRST_GRANTS[name]) != fields["current_first_grant"]:
                raise ValueError(f"{name}: changed adjacent enhancement owner")
            if name == "Filthy Kukri" and _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["retained_passive_row"]:
                raise ValueError(f"{name}: changed adjacent passive owner")
            grant = dict(name=label, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_stability":
            fields = {'printed_ml': '11', 'printed_item_type': 'Jewelry / Ring', 'printed_slot': 'Finger', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'Invasion Tokens, Turn in 25 Outsider Tokens', 'printed_description': 'This gold ring is engraved with the symbol of Balinor.', 'printed_upgrade': '', 'printed_tips': ['Turn in 25 Outsider Tokens from Invaders! end chest to Phinnian Barkow'], 'rank_categories': ['Minimum level 11 items', 'Binds to character', 'Binds on acquire', 'Gold items', 'Invasion Tokens reward items', 'Dismissal clicky items', 'Balance +13 items', 'Stability items', 'Green augment slot items', 'Generic Reaper Bonus items', 'Reaper Ring Enchantment items', 'Finger items'], 'printed_adjacent_tooltips': ['DismissalDismissalCaster level: 7Charges: 3 (3/day) — 3 Charges (Recharged/Day:3)', 'Balance +13Balance +13: Passive: +13 Competence bonus to the Balance skill.', 'Green\xa0Augment\xa0Slot', 'Possible Reaper bonuses (at most one of the following):'], 'printed_conditional_reaper': ['Reaper Ring BoostReaper Ring Boost: One of the following:+1 Reaper Bonus to Spell, Tactical, and Assassinate DCs+10 Reaper Bonus to Universal Spell Power+5 Reaper Bonus to Melee / Ranged Power+3% Reaper Bonus to Spell Cost Reduction, +3 MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Ring_of_Balance&oldid=731230', 'prior_metadata_revision': 634226, 'prior_typed_affix_receipt': {'affixes': [['Balance', 'Competence', 13]], 'revid': 634226}, 'prior_armor_row': {'name': 'Ring of Balance', 'url': '/page/Item:Ring_of_Balance', 'ml': 11, 'slot': 'Ring', 'type': 'Finger items', 'wiki_type': 'Jewelry/Ring', 'revision': 731230, 'identity_revision': 634226, 'prefix': ['Dismissal', 'Balance +13', 'Stability'], 'positions': [[0, 0], [1, 1]], 'tooltips': {'Dismissal': 'Caster level 7; three charges, three recharged per day.', 'Balance +13': '+13 Competence to Balance.', 'Stability': 'Only for True Neutral wearers: +2 Deflection Armor Class and +2 Resistance to saves.'}, 'sockets': ['Green']}, 'current_armor_row': {'name': 'Ring of Balance', 'url': '/page/Item:Ring_of_Balance', 'ml': 11, 'slot': 'Ring', 'type': 'Finger items', 'wiki_type': 'Jewelry/Ring', 'revision': 731230, 'identity_revision': 731230, 'prefix': ['Dismissal', 'Balance +13', 'Stability'], 'positions': [[0, 0], [1, 1]], 'tooltips': {'Dismissal': 'Caster level 7; three charges, three recharged per day.', 'Balance +13': '+13 Competence to Balance.', 'Stability': 'Only for True Neutral wearers: +2 Deflection Armor Class and +2 Resistance to saves.'}, 'sockets': ['Green']}, 'prior_armor_source': '843fde925c1e4a5ab4e13b4a940a1d7be64fa8fb5bf3697f3ba22c3b64716325', 'current_armor_source': '563b987e10bcc5517dfcf1636ec014d71f356ad9831a5fe11fdd5d4dd5442039', 'retained_url_source': 'wiki_socket_path:d1f6e2b10b760013eb2f65e6fb2f5116b9b50866e3a0e47cc79d46ce803a0872', 'explicit_alignment': 'True Neutral', 'explicit_ac_bonus': ['Deflection', 2], 'explicit_saves_bonus': ['Resistance', 2]}
            tip = 'StabilityStability: This item grants a +2 deflection bonus to AC and a +2 resistance bonus to saving throws for characters of True Neutral alignment.'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Ring of Balance", 731230, 11, "Ring", "Finger items", 2, 0)
                    or lines != ['Dismissal — 3 Charges (Recharged/Day:3)', 'Balance +13', 'Stability', 'Green\xa0Augment\xa0Slot', 'Possible Reaper bonuses (at most one of the following):'] or observed.get("positions") != [[2, 0]]
                    or observed["tooltips"].get("2") != tip or o.get("tooltip") != tip
                    or item.get("url_source") != fields["retained_url_source"]
                    or item.get("armor_effect_source") != fields["current_armor_source"]
                    or _rows(SHARD / "armor_effect_prefixes.json")[name] != fields["current_armor_row"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != dict(fields["prior_typed_affix_receipt"], revid=r)
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k,v in fields.items())):
                raise ValueError(f"{name}: changed exact True Neutral Stability field")
            grant = dict(name="Stability", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_disrupting_or_sovereign":
            # These item pages explicitly identify conditional weapon effects. Preserve
            # only the previous presence grant, not a new damage or activation model.
            exact = {'Hand of the Tombs': (741627, 9, 'Offhand', 'Rune Arms', 2, 'Disrupting Weapons', '0ffc48089ed8e11805b87a8fbe1369fbd046ea707f73130446c1e28c5c363a97'), 'Repeating Light Crossbow of the Undying Age': (744112, 33, 'Weapon', 'Repeating Light Crossbows', 3, 'Sovereign Vorpal', '3ec55061355ac33f62ac5a1e2708c3661a42ae07097abc18f03986798652d8c2')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], proof["slot"], proof["type"], pos, o["printed"],
                    o.get("source_evidence_sha")) != expected or raw != 0
                    or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["current_typed_receipt"]
                    or item.get("url_source") != fields["current_url_token"]):
                raise ValueError(f"{name}: changed exact weapon effect or item identity")
            if name == "Hand of the Tombs":
                if (fields["current_independent_csv"] not in (SHARD / "fixed_rune_arm_grants.csv").read_text().splitlines()
                        or item.get("rune_arm_essence_source") != fields["rune_arm_craftability_token"]):
                    raise ValueError(f"{name}: changed independent Rune Arm source")
            else:
                if (fields["current_independent_csv"] not in (SHARD / "weapon_proc_rosters.csv").read_text().splitlines()
                        or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["current_passive_receipt"]
                        or item.get("affix_carrier_source") != fields["current_affix_carrier"]
                        or item.get("seal_source") != fields["seal_source"] or item.get("socket_source") != fields["socket_source"]):
                    raise ValueError(f"{name}: changed independent crossbow sources")
            grant = dict(name=o["printed"], type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_wild_magic_or_invisibility":
            # Preserve exact printed presence and scope only. Nova's literal tooltip
            # describes a Tarokka deck, not weapon attack mechanics. The cloak's
            # truncated legacy grant key is retained for unchanged catalog bytes;
            # the actual source field explicitly states +2 Deflection to AC.
            exact = {'Nova, the Wild Star': (668754, 33, 'Weapon', 'Shurikens', [[2, 0]], '70a880eed23dc014e98bda27c403f96d53a0119112ebd5b45ad7aa2319cdfb84'), 'Cloak of Invisibility': (731572, 9, 'Cloak', 'Back items', [[1, 0], [2, 1]], 'a60546bcf454a789bbf22db49b735027e255d33a5ed499f5f0e50f4188207a49')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], proof["slot"], proof["type"]) != expected[:4]
                    or observed.get("positions") != expected[4] or [pos, raw] not in expected[4]
                    or o.get("source_evidence_sha") != expected[-1] or digest(fields) != expected[-1]
                    or lines != fields["lines"] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != o.get("tooltip")
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed exact direct source or existing owners")
            if name == "Nova, the Wild Star":
                if (o["tooltip"] != fields["tooltip"]
                        or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_receipt"]
                        or _rows(SHARD / "armor_effect_prefixes.json")[name] != fields["armor_receipt"]):
                    raise ValueError(f"{name}: changed literal marker or nested weapon sources")
            else:
                if (o["tooltip"] != fields["tooltips"][str(pos)]
                        or fields["independent_clicky_csv"] not in (SHARD / "fixed_activated_effects.csv").read_text().splitlines()):
                    raise ValueError(f"{name}: changed separate exact protection, Ghostly or clicky")
            grant = fields["old_grants"][raw]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_thorn_guard_rank":
            # The item page prints a conditional damage dice rank, not a stacking type.
            # Keep the original type-absent grant and retain every stated qualifier.
            exact = {'Knife Toed Boots': (741850, 13, 4, '0fcba094c7fa38fc8946fc07d672923b829631715d7259f2750b6595f5ed42a2'), 'Legendary Knife Toed Boots': (741842, 28, 6, '7f6f6f0e7c4a48287642e1cad8559243c9012e0c05a12589dbcfafe91a76e77d')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], fields.get("explicit_rank"), o.get("source_evidence_sha")) != expected
                    or proof["slot"] != "Boots" or proof["type"] != "Feet items" or (pos, raw) != (0, 0)
                    or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[0, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get("0") != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or fields["old_grant"] != dict(name="Thorn Guard", value=str(expected[2]))
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_receipt"]
                    or fields["current_fixed_combat_csv"] not in (SHARD / "fixed_enhancement_combat.csv").read_text().splitlines()
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed Thorn Guard source, rank or adjacent owner")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_hidden_threat_or_enchanting_death":
            # Direct page: all generated threat, or caster level for the two named
            # spell schools. Preserve the type-absent existing raw representation.
            exact = {"Rahl's Might": (744072, 18, 'Weapon', 'Quarterstaffs', 5, '678f41e3047186fea69ec6b206651f7ccf45f7e98efb74de6f750d6d5bea3d5d'), 'Pendant of Bottled Moonlight': (744751, 29, 'Necklace', 'Neck items', 1, 'cedccff604637d5033dad50860515d0028d88e8b60692ed9f482cd8a4f835431')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], proof["slot"], proof["type"], pos, o.get("source_evidence_sha")) != expected
                    or raw != 0 or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[pos, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or fields["stated_bonus_type"] is not None or "type" in fields["old_grant"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())
                    or any(pair[1] not in (SHARD / f).read_text().splitlines() for f, pair in fields["csv_rows"].items())
                    or (name == "Rahl's Might" and _rows(SHARD / "armor_effect_prefixes.json")[name] != fields["armor_receipt"])):
                raise ValueError(f"{name}: changed exact source scope, type or adjacent occurrence")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_iron_wolf_diversion":
            # Exact printed Insight diversion is limited to threat from melee damage.
            # The adjacent Seeker is restored independently before this Boolean.
            fields = observed.get("direct_fields", {})
            expected_sha = 'c86100f33ecec883c70e550eedc44b55d5d8daea9b935385d6b8e737ed84d4c8'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) !=
                    ("Iron Cloak of the Wolf", 631587, 16, "Cloak", "Back items", 3, 1)
                    or o.get("source_evidence_sha") != expected_sha or digest(fields) != expected_sha
                    or lines != fields["lines"] or observed.get("positions") != [[3, 1]]
                    or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or _rows(SHARD / "item_occurrence_prefixes.json")[name] != fields["adjacent_occurrence"]
                    or _rows(SHARD / "armor_effect_prefixes.json")[name] != fields["adjacent_armor"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())
                    or out != [fields["held_seeker"]]):
                raise ValueError(f"{name}: changed exact Iron Wolf Diversion or adjacent occurrence")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_improved_bashing_rank_x":
            # X is the printed rank, not the 20% automatic-bash chance or +5d4
            # shield bash damage; preserve the old rank only and the full tooltip.
            exact = {'Purple Dragon Shield': (634074, 3, 'b86d6fe099349126e7bab53a09aa58398a6eb3d65bf68e97eb5e6afaacca9860'), 'Ultimatum': (713836, 2, 'a3210a39124a55529eb54d471d07909a3d73a25e333e1ddae918ed7eb74371be')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, pos, o.get("source_evidence_sha")) != expected
                    or proof["ml"] != 26 or proof["slot"] != "Offhand" or proof["type"] != "Tower shields" or raw != 0
                    or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[pos, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or o["printed"] != "Improved Bashing X" or fields["old_grant"] != dict(name="Improved Bashing", value="10")
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())
                    or any(any(line not in (SHARD / f).read_text().splitlines() for line in rows) for f, rows in fields["csv_rows"].items())):
                raise ValueError(f"{name}: changed exact Bashing rank, scope or adjacent source")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_artifact_bones_compound_absorption":
            # Exact compound named grant, explicitly Enhancement and two channels.
            # Preserve the legacy carrier without introducing separate scored effects.
            exact = {'The Heart of Suulomades': (678557, "Devil's Bones", '4dd73597327b8b68b4da323236ded7055b4ddcf9a31f0b1278f3ec6675035a42'), 'The Fang of Xyzzy': (635341, "Hound's Bones", 'f7a2e38aa395fe09c58f0c322473f879294a6833f522d5127857f19c17b1f37c')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, fields.get("old_grant", {}).get("name"), o.get("source_evidence_sha")) != expected
                    or proof["ml"] != 29 or proof["slot"] != "Trinket" or proof["type"] != "Trinket items" or (pos, raw) != (3, 0)
                    or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[3, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get("3") != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or o["printed"] != expected[1] + " +23%" or fields["old_grant"] != dict(name=expected[1], type="Enhancement", value="23")
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / "ordered_numeric_category_rows.json")[name] != fields["ordered_receipt"]
                    or fields["named_blood_csv"] not in (SHARD / "fixed_named_effect_families.csv").read_text().splitlines()
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed exact compound absorption or adjacent source")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_good_luck_base_rank":
            # Top-level +2 Luck to all saves and skill checks; nested +3 is an upgrade.
            exact = {'Idol of Fortune': (631520, 25, 1, 'c76b9177ee62fa6e2e2336334865df7a4885c15627c9178203508402e4c53747'), 'Manual of Stealthy Pilfering': (633424, 26, 0, '6fbdc65680378d6d49894464859b110b42889c232c37073039323701e264ed62')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], pos, o.get("source_evidence_sha")) != expected
                    or proof["slot"] != "Trinket" or proof["type"] != "Trinket items" or raw != 0
                    or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[pos, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or o["printed"] != "Good Luck +2" or fields["old_grant"] != dict(name="Good Luck", type="Luck", value="2")
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / fields["receipt_file"])[name] != fields["adjacent_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed exact Good Luck rank, scope or adjacent owner")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_orb_elemental_absorption":
            # Preserve the existing compound carrier. These variants explicitly grant passive
            # Enhancement absorption in five channels after resistance; do not add new scores.
            exact = {'Golden Orb of Death (level 26)': (700642, 26, 20, '5eec119e55df44d66d75cbd49a1c1fe7c0a53d1d6c99d6a1763dd621f7c24e69'), 'Golden Orb of Death (level 7)': (700643, 7, 10, '893b1e060a398d4413a921ab5ba1cba8856429b866f4f65d1b9fd5320b5f451d')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], fields.get("explicit_absorption_percent"), o.get("source_evidence_sha")) != expected
                    or proof["slot"] != "Offhand" or proof["type"] != "Orbs" or (pos, raw) != (1, 0)
                    or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[1, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get("1") != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or o["printed"] != f"Elemental Absorption +{expected[2]}%" or fields["old_grant"] != dict(name="Elemental Absorption", type="Enhancement", value=str(expected[2]))
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed exact elemental absorption, scope or adjacent owner")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_named_marker_1159":
            # Exact distinct named occurrences, not new scores; preserve prior source owners.
            exact = {'Resplendant Fury': (634196, 15, 5, 1, 'Coalesced Flame', 'd8f809e4b8eb7d9302304cc9ac808459b81f2a1f1db09f717e664dc274b538e0'), 'Reflection of the Warblade': (744106, 33, 1, 0, 'Legendary Mineral', '36ae64358512b95b8843e8e7627c3583042df270372636d5a60a5f00dcbccf7a')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], pos, raw, o["printed"], o.get("source_evidence_sha")) != expected
                    or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[pos, raw]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or fields["old_grant"] != dict(name=expected[4], type="Bool", value=1)
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed exact named effect, scope or adjacent owner")
            if name == "Resplendant Fury":
                if (proof["slot"] != "Offhand" or proof["type"] != "Orbs"
                        or proof["occurrences"][:1] != fields["prior_literal_receipt"]["occurrences"]
                        or _rows(SHARD / "ordered_numeric_category_rows.json")[name] != fields["ordered_receipt"]
                        or fields["lore_csv"] not in (SHARD / "fixed_wards_lore.csv").read_text().splitlines()):
                    raise ValueError(f"{name}: changed separate Radiance ownership")
            elif name == "Reflection of the Warblade":
                from src import acquisition_filters as AC
                if (proof["slot"] != "Weapon" or proof["type"] != "Long Swords"
                        or meta != fields["current_metadata"]
                        or _rows(SHARD / "armor_effect_prefixes.json")[name] != fields["armor_receipt"]
                        or AC.WARBLADE_SIGIL_RECIPES[name] != r
                        or any(v["current"] not in (SHARD / f).read_text().splitlines() for f, v in fields["csv_rows"].items())):
                    raise ValueError(f"{name}: changed independently verified Warblade revision or recipe")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "exact_shining_silver_scales":
            # Explicit +35% Enhancement Cold absorption, existing named carrier only.
            fields = observed.get("direct_fields", {})
            exact = "2508a0f9a9eda46dbf0b8104d9894c4155abe9667d0217649c57ef5da8e75749"
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ("Silver Dragonscale Capelet", 634771, 29, "Cloak", "Back items", 3, 0)
                    or digest(fields) != exact or o.get("source_evidence_sha") != exact or lines != fields["lines"]
                    or observed.get("positions") != [[3, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get("3") != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or o["printed"] != "Shining Silver Scales +35%" or fields["old_grant"] != dict(name="Shining Silver Scales", type="Enhancement", value="35")
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed exact Cold absorption or adjacent owner")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_luck_nimble_variant":
            # Explicit Reflex-only Luck and the legacy tier-one Greater Nimbleness,
            # separate from the nested tier-three Superior Nimbleness upgrade.
            exact = {'Festival Luck Charms': (742728, 1, 'Trinket', 'Trinket items', 0, '202793c66c249966528fd8ea5edae19eefabc0dc96721f5e3c6cf9fa7b8a9bfa'), "Duelist's Leathers (legacy) (level 8)": (744872, 8, 'Armor', 'Light armor', 4, '663d6d21aa81d42bf6117dcef14a54688da8fc2a73ee6fdbd53ae4f0a863e9ac')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], proof["slot"], proof["type"], pos, o.get("source_evidence_sha")) != expected
                    or raw != 0 or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[pos, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or meta != fields["current_metadata"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())
                    or any(v["current"] not in (SHARD / f).read_text().splitlines() for f, v in fields["csv_rows"].items())):
                raise ValueError(f"{name}: changed exact Luck or Nimbleness variant/qualifier")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_wild_frenzy_dc":
            # The number is the explicit Will save DC, not a typed bonus.
            fields = observed.get("direct_fields", {})
            exact = 'c001ac96fab3da2022196fd6f3309842ac983a20c23484282393217ed2daabd4'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ("Madness of the Demon Lords", 743834, 11, "Weapon", "Great Swords", 1, 0)
                    or digest(fields) != exact or o.get("source_evidence_sha") != exact or lines != fields["lines"]
                    or observed.get("positions") != [[1, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get("1") != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or o["printed"] != "Wild Frenzy +50" or fields["old_grant"] != dict(name="Wild Frenzy", value="50")
                    or meta != fields["current_metadata"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["passive_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())
                    or any(v["current"] not in (SHARD / f).read_text().splitlines() for f, v in fields["csv_rows"].items())):
                raise ValueError(f"{name}: changed exact Wild Frenzy save DC, trigger, duration or adjacent source")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_protection_evil_accessory":
            # Preserve the existing compound carrier without making additional scores.
            # The tooltip states Deflection AC and Resistance saves vs Evil Monsters.
            exact = {'Legendary Book of Spirits': (730987, 29, 'Trinket', 'Trinket items', 6, 'f285c32ed9af39423f0c6849e98813c5230cf357eba418fc0b093378e47a5d14'), 'Sworn Silver Helm': (635172, 21, 'Helm', 'Head items', 4, '4e30e5eed8d0c82105b487fc1c8beff24f6edf14e56915aeba295fc5ac0e0ce4')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], proof["slot"], proof["type"], fields.get("explicit_deflection_ac"), o.get("source_evidence_sha")) != expected
                    or (pos, raw) != (3, 0) or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[3, 0]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get("3") != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or o["printed"] != f"Protection from Evil +{expected[4]}" or fields["old_grant"] != dict(name="Protection from Evil", type="Deflection", value=str(expected[4]))
                    or meta != fields["current_metadata"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / fields["receipt_file"])[name] != fields["adjacent_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())
                    or any(v["current"] not in (SHARD / f).read_text().splitlines() for f, v in fields["csv_rows"].items())):
                raise ValueError(f"{name}: changed exact Protection from Evil rank, scope or adjacent source")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_deific_focus":
            # Exact per-school on-cast Sacred stack cap; another school clears stacks.
            # Keep the established rank carrier and never score the cap as unconditional.
            exact = {'Morion of the Undying': (691048, 29, 3, 0, 3, 'b7df890fd80ddbad9914b10207efffe54901c4ee1a40598c1b9eba3a6d009789'), 'Epic Deific Diadem': (690645, 26, 1, 1, 2, '8e86a7192a5a5effbd9b8a6050e3b05a0288b1ce383fbd9190bb156c62a57dad')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], pos, raw, fields.get("rank"), o.get("source_evidence_sha")) != expected
                    or proof["slot"] != "Helm" or proof["type"] != "Head items"
                    or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[pos, raw]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or fields["old_grant"] != dict(name="Deific Focus", type="Sacred", value=str(expected[4]))
                    or meta != fields["metadata"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or _rows(SHARD / fields["receipt_file"])[name] != fields["adjacent_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())
                    or (raw == 1 and proof["occurrences"][:1] != fields["prior_literal_receipt"]["occurrences"])):
                raise ValueError(f"{name}: changed exact Deific Focus casting scope, stack cap, duration or adjacent owner")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_summon_no_effect_marker":
            # Preserve the separately printed no-effect marker, not a second activation.
            fields = observed.get("direct_fields", {})
            tip = 'Summon Legendary WerewolfSummon Legendary Werewolf: This item can call to a Werewolf to fight for you for a brief time.(On its own, this enchantment has no effect.)'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Legendary Wolf Whistle", 633192, 30, "Necklace", "Neck items", 5, 1)
                    or digest(fields) != '0b0cc66be2a983803848df555fe204e06b56baf85b2128fe6f11fea6e0ca9cc3' or o.get("source_evidence_sha") != '0b0cc66be2a983803848df555fe204e06b56baf85b2128fe6f11fea6e0ca9cc3'
                    or lines != fields["lines"] or observed.get("positions") != [[5,1]]
                    or observed.get("source_revision_url") != fields["revision_url"]
                    or observed.get("tooltips") != {"5":tip} or o.get("tooltip") != tip
                    or fields["old_grant"] != dict(name="Summon Legendary Werewolf",type="Bool",value=1)
                    or proof["occurrences"][:1] != fields["prior_literal_receipt"]["occurrences"]
                    or _rows(SHARD / "activated_prefix_rows.json")[name] != fields["activation_receipt"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or meta != fields["metadata"] or any(item.get(k) != v for k,v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed separate summon marker or activation")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_cormyrian_challenge_marker":
            # This is only the explicit acquisition/enchantment cross-reference.
            # Random item enchantments and other available MLs are not fixed grants.
            exact = {'Cormyrian Breastplate': (744767, 'Medium armor', '3119e1b860759864f6e04874cad9f4dbad59779798e03804d31d2202f0283b1c'), 'Cormyrian Breeches': (744768, 'Cloth armor', 'b2b002a5199b41dd386b531358a9d96a0c775a7a91f6b39ed25399387496d6ed'), 'Cormyrian Chainmail Shirt': (744769, 'Light armor', '514271b961a905fc14fde463c94fe264ebed34c77ceac98f3aaa731eb9c15242'), 'Cormyrian Docent': (744770, 'Docents', '7fff838610a076715b1c661e932fafbdbae8402b8d333261d9891937268c29fa'), 'Cormyrian Full Plate': (744771, 'Heavy armor', '1221b9def04d442238485324cffdaf151c1271c089aa6b021efb6a731da7b8f8'), 'Cormyrian Leather Armor': (744777, 'Light armor', '764e0b9d02f11811e6c73094609d32f890ba6dafdd1db0db558661a45e2d7f05'), 'Cormyrian Light Plate': (744778, 'Heavy armor', '481a13c29fa2a920f76b44f018ce4c3f0dd1c27532471220103fc563c2187385'), 'Cormyrian Robes': (744784, 'Cloth armor', 'b776c727d87e6ab5046616ac2be96079352d3dabc7f49ce67eac71abd813e6c4'), 'Cormyrian Scalemail': (744785, 'Medium armor', 'eec695e5d40ec93c86460d7db7f0dce1a0dca7b83c951e3d44e9f61c5442b82c')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            label = "See: Eveningstar Challenge Pack"
            if (expected is None or (r, proof["type"], o.get("source_evidence_sha")) != expected
                    or (proof["ml"], proof["slot"], pos, raw) != (16, "Armor", 0, 0)
                    or digest(fields) != expected[-1] or lines != [label] or fields["lines"] != lines
                    or o["printed"] != label or observed.get("positions") != [[0,0]]
                    or observed.get("source_revision_url") != fields["url"] or observed.get("tooltips") != {}
                    or fields["printed_ml"] != "16" or fields["marker_link"] != "/page/Eveningstar_Challenge_Pack"
                    or fields["notes"] != ["Minimum Levels available are 16, 20 and 24.", "Cormyrian / Cormyrean items spawn with random prefix in their name.", "The item description image shows one of many possible enchantment combinations."]
                    or fields["old_grant"] != dict(name=label,type="Bool",value=1)
                    or fields["identity_row"] not in (SHARD / fields["identity_table"]).read_text().splitlines()
                    or meta != fields["metadata"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed exact Cormyrian parent marker or random-item qualifiers")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_cove_hat_marker":
            # The explicit parent marker is not a claim that nested options are
            # automatically active or that the crafted item remains ML1.
            exact = {"Admiral's Tricorne": (718657, '4a3dbef86e3bb3da12590f17c92991210f11cc12fb2326a213ce167b06c22b9c'), "Captain's Chapeau": (718660, '79b3ec64f7643b5e90d8c2574ee76435a791073f2353b263a56734644d07dc5c'), "Corsair's Skullcap": (718654, '0bc6bdf3a542a345a857622fcbd561cb645703a40e622e03c4c5d28c2f33479b'), "Dread Admiral's Tricorne": (718656, 'c9f5b8cd3aa0976263b67c0dba2e1c3446496c294f0969126235e9da56d305d2'), "Freebooter's Bandana": (718653, '866ce7632e57e6e633d47c4a1ecb9c058b56a1cd8457d3237505f4796c237c3a'), "Swabby's Kerchief": (718652, 'da2ad565ce91eaed7fbda82738825e6e1371eafa9ecb4e2b36c3e6d69d4d320f'), 'The Admiral of Bling': (718658, '679728857f47e2e755cdd67cc8a3e5649a608d6645bccebc90bf9fd4a01ceaff')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            label = "Treasure of Crystal Cove Hat Upgrades"
            if (expected is None or (r, o.get("source_evidence_sha")) != expected
                    or (proof["ml"], proof["slot"], proof["type"], pos, raw) != (1, "Helm", "Head items", 0, 0)
                    or digest(fields) != expected[-1] or lines != fields["lines"]
                    or o["printed"] != label or observed.get("positions") != [[0,0]]
                    or observed.get("source_revision_url") != fields["url"] or observed.get("tooltips") != {}
                    or fields["printed_ml"] != "None" or fields["printed_slot"] != "Head"
                    or fields["marker"] != label or fields["link"] != ("/page/Treasure_of_Crystal_Cove_loot#Hats" if name in {"Corsair's Skullcap", "Dread Admiral's Tricorne", "Freebooter's Bandana", "Swabby's Kerchief", 'The Admiral of Bling'} else "/page/Treasure_of_Crystal_Cove_loot")
                    or fields["old_grant"] != dict(name=label,type="Bool",value=1)
                    or fields["identity_csv_row"] not in (SHARD / "head_identity_rows.csv").read_text().splitlines()
                    or meta != fields["metadata"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())):
                raise ValueError(f"{name}: changed exact Cove hat parent marker or nested options")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS and o["kind"] == "direct_exact_upgrade_marker":
            # Only the existing literal Upgrades presence is restored; recipes,
            # set activation, costs and conditional order are not new score claims.
            exact = {'Ancient Gemstone': (628258, 20, 'Docents', 4, 'b22220ec02c95ac874f761054e765d377a346c8f7fb1a2d4a66458fa7e9f4e90'), 'Terrorweb Chitin Breastplate': (708257, 22, 'Medium armor', 6, '2972cd86d832236c9fdce3a318155ee06e71a0db39788a9bfc73134a43837a86'), 'Embrace of the Spider Queen': (708426, 22, 'Heavy armor', 7, 'e08dcf265902736d610e13de62eac9d1299cf5f6adc0fef4e9115417c516ca41'), 'Hide of the Goristro': (708590, 22, 'Light armor', 6, '46d87ca01354f79148568665ac8a9f2a97bb2232f5ca56ed5cb12daceeea3af1'), 'Spider-spun Caparison': (708531, 22, 'Cloth armor', 7, '277a4f39da1c521a080363111878017ef12af2140f5b5ed6c45af1f0a68041f3'), 'Spidersilk Robes': (713833, 22, 'Cloth armor', 7, '7e222cf359c06881c0b1b98ccc29745bfa29d98bb184a34add6a99b6c2193f27')}
            expected = exact.get(name)
            fields = observed.get("direct_fields", {})
            if (expected is None or (r, proof["ml"], proof["type"], pos, o.get("source_evidence_sha")) != expected
                    or proof["slot"] != "Armor" or raw != fields.get("raw_position", 0) or digest(fields) != expected[-1] or lines != fields["lines"]
                    or observed.get("positions") != [[pos, raw]] or observed.get("source_revision_url") != fields["url"]
                    or observed["tooltips"].get(str(pos)) != fields["tooltip"] or o.get("tooltip") != fields["tooltip"]
                    or not o["printed"].startswith(("Upgrade" if name in {"Embrace of the Spider Queen", "Hide of the Goristro", "Spider-spun Caparison", "Spidersilk Robes"} else "Upgrades")+":\n")
                    or fields["old_grant"] != dict(name="Upgrade" if name in {"Embrace of the Spider Queen", "Hide of the Goristro", "Spider-spun Caparison", "Spidersilk Robes"} else "Upgrades", type="Bool", value=1)
                    or meta != fields["metadata"]
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_receipt"]
                    or any(_rows(SHARD / f)[name] != row for f, row in fields["adjacent_receipts"].items())
                    or any(item.get(k) != v for k, v in fields["owner_tokens"].items())
                    or any(row not in (SHARD / f).read_text().splitlines() for f, row in fields["csv_rows"].items())):
                raise ValueError(f"{name}: changed exact Upgrades marker, option detail or adjacent owner")
            if name in {"Terrorweb Chitin Breastplate", "Embrace of the Spider Queen", "Hide of the Goristro", "Spidersilk Robes"}:
                rolls = json.loads((SHARD / "ordered_roll_receipts.json").read_bytes())
                if fields["roll_host"] not in rolls["hosts"] or rolls["layouts"][name.replace(" ", "_")] != fields["roll_layout"]:
                    raise ValueError(f"{name}: changed independent ability roll options")
            if name in {"Spider-spun Caparison", "Spidersilk Robes"}:
                prior = fields["prior_literal_receipt"]
                if (item["affixes"] != fields["residual"]
                        or proof["occurrences"][:-1] != (prior["occurrences"] if prior else [])):
                    raise ValueError(f"{name}: changed prior exact receipt or unverified Ki residual")
                if name == "Spider-spun Caparison":
                    abilities = json.loads((SHARD / "ability_roll_hosts.json").read_bytes())
                    if fields["ability_roll_host"] not in abilities:
                        raise ValueError(f"{name}: changed independent ability roll options")
            grant = fields["old_grant"]
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS:
            tip = observed["tooltips"].get(str(pos))
            if (o["kind"] not in {"presence", "direct_ranked_bane_presence"} or [pos, raw] not in observed["positions"]
                    or not isinstance(tip, str) or not tip or o.get("tooltip") != tip
                    or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                raise ValueError(f"{name}: changed direct literal flag source or qualifier")
            if name == 'Epic Ring of Spell Storing':
                if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (630325, 20, 'Ring', 'Finger items', 0, 0)
                        or lines[pos] != 'Major Mnemonic Aid (CL:15, 3/day)' or tip != 'Major  Mnemonic AidRestores 105-600 spell points.Caster level: 15 ~ - ~ ~ - ~ ~ - ~ ~ - ~  Charges: 3 (3/day) (CL:15, 3/day)'
                        or observed.get("positions") != [[0, 0]]
                        or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Epic_Ring_of_Spell_Storing&oldid=630325'
                        or observed.get("source_notes") != ["This ring is capable of storing the magical energy necessary to cast spells. When the ring is activated the wearer's store of power is replenished enough to cast a Level 4 Spell."] or o.get("source_note") != "This ring is capable of storing the magical energy necessary to cast spells. When the ring is activated the wearer's store of power is replenished enough to cast a Level 4 Spell."
                        or observed.get("rank_categories") != ['Minimum level 20 items', 'Mnemonic Aid items', 'Finger items'] or o.get("rank_categories") != ['Minimum level 20 items', 'Mnemonic Aid items', 'Finger items']):
                    raise ValueError(f"{name}: changed exact Mnemonic Aid field")
            if o["kind"] == "direct_ranked_bane_presence":
                # Preserve the exact printed rank and target in evidence; the existing
                # Template:Bane representation stores only the named presence.
                label = "Monstrous Humanoid Bane 3"
                tooltip = 'Monstrous Humanoid Bane 3Monstrous Humanoid Bane 3: This weapon is attuned specifically to hunt those who are descended from monsters dealing an additional 3d10 bane damage vs. Monstrous Humanoids.'
                if (name, r, pos, raw, lines[pos], tip) != ("Bloody War Bow", 628632, 3, 1, label, tooltip):
                    raise ValueError(f"{name}: changed exact ranked Bane item or tooltip")
                from src.wiki_enchantments import m_bane
                (effect, category, value), = m_bane(["Monstrous Humanoid", "3"], {})
                grant = dict(name=effect, type=category, value=value)
                if grant in out:
                    raise ValueError(f"{name}: duplicate literal source effect")
                out.insert(raw, grant)
                before = raw
                continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_robe_aid":
            # No separate recharge line is printed; preserve only explicit daily uses.
            exact = {
                ("Alchemical Apprentice's Robe", 1): (741887, 1, 'Armor', 'Cloth armor', 'The Grotto', ['Concentration +1', 'Mage Armor — 1 Charges', 'Starter'], 'Mage ArmorMage ArmorCaster level: 1Charges: 1 (1/day) — 1 Charges', {'printed_ml': 'None', 'ml_category': 'No minimum level armor', 'printed_armor_type': 'Clothing', 'printed_armor_bonus': '+0', 'printed_race_exclusion': 'Warforged', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': "The Grotto, Sahuagin High Priestess's chest, Non-Warforged Alchemists", 'printed_description': 'This slightly tattered cloth robe is said to provide assistance to those learning Alchemy.', 'printed_notes': 'All new non-Veteran, non-Warforged Alchemists get this automatically upon completing (or electing to skip) The Grotto.', 'printed_tips': 'This item cannot be fed to sentient jewels.', 'rank_categories': ['Binds to character', 'Binds on acquire', 'Cloth items', 'Concentration +1 items', 'Mage Armor clicky items', 'Non-sentient food items', 'Starter items', 'The Grotto loot', 'No minimum level armor', 'Items', 'Cloth armor', 'Update 45 named items'], 'printed_adjacent_tooltips': ['Concentration +1Concentration +1: Passive: +1 Competence bonus to the Concentration skill.', 'StarterStarter: Starter equipment cannot be traded, sold or crafted.This item cannot be fed to sentient jewels.'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Alchemical_Apprentice%27s_Robe&oldid=741887', 'prior_metadata_revision': 708618, 'prior_typed_affix_receipt': {'affixes': [['Concentration', 'Competence', 1]], 'revid': 708618}, 'category': 'Mage Armor clicky items', 'caster_level': 1, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'prior_armor_receipt': {'name': "Alchemical Apprentice's Robe", 'url': '/page/Item:Alchemical_Apprentice%27s_Robe', 'ml': 1, 'printed_minimum_level': 'None', 'revision': 708618, 'slot': 'Armor', 'type': 'Cloth armor', 'wiki_type': 'Clothing', 'body_infobox': {'armor_bonus': 0, 'race_absolutely_excluded': 'Warforged'}, 'prefix': ['Concentration +1', 'Mage Armor', 'Starter'], 'positions': [[0, 0], [2, 2]], 'tooltips': {'Concentration +1': '+1 Competence to Concentration.', 'Mage Armor': 'Caster level 1, one charge, one recharge per day.', 'Starter': 'Cannot trade, sell, craft, or feed to sentient jewels.'}}, 'current_armor_receipt': {'name': "Alchemical Apprentice's Robe", 'url': '/page/Item:Alchemical_Apprentice%27s_Robe', 'ml': 1, 'printed_minimum_level': 'None', 'revision': 741887, 'slot': 'Armor', 'type': 'Cloth armor', 'wiki_type': 'Clothing', 'body_infobox': {'armor_bonus': 0, 'race_absolutely_excluded': 'Warforged'}, 'prefix': ['Concentration +1', 'Mage Armor', 'Starter'], 'positions': [[0, 0], [2, 2]], 'tooltips': {'Concentration +1': '+1 Competence to Concentration.', 'Mage Armor': 'Mage ArmorMage ArmorCaster level: 1Charges: 1 (1/day) — 1 Charges', 'Starter': 'Cannot trade, sell, craft, or feed to sentient jewels.'}}, 'prior_armor_source': '05fcf5ff72fcfd70cf622f14ec02204c640748447249b5a7bdb8b71fda09fa24', 'current_armor_source': 'f983457d7512e1a8469365b6b703d708f3c6cfb525bd51d44c9d28040531c7cc', 'affix_carrier_source': 'partial:item:armor'}, {'name': 'Mage Armor clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:9840f92b457a0c2aa2e354b095d5a3bde44d880830091c36fe0de0884ab70236', 'f983457d7512e1a8469365b6b703d708f3c6cfb525bd51d44c9d28040531c7cc', 'partial:item:armor'),
                ('Bracers of Assistance', 0): (741877, 1, 'Bracers', 'Wrist items', 'The Cannith Crystal', ['Aid — 1 Charges'], 'AidAidCaster level: 3Charges: 1 (1/day) — 1 Charges', {'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Bracers', 'printed_slot': 'Wrist', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'The Cannith Crystal, End reward', 'printed_description': 'This pair of simple leather bracers glow faintly of magic.', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'These are Caster Level 3, so always add 11 temporary hit points. These can be used to revive an unconscious party member.'], 'rank_categories': ['No minimum level items', 'Binds to character', 'Binds on acquire', 'Leather items', 'The Cannith Crystal reward items', 'Aid clicky items', 'Non-sentient food items', 'Wrist items'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Bracers_of_Assistance&oldid=741877', 'prior_metadata_revision': 628715, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 628715}, 'category': 'Aid clicky items', 'caster_level': 3, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None}, {'name': 'Aid clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:c266512e87d740c58848951f1b4c5dc0211a2f5af789b480c3f07d21c75cc39d', None, None),
            }.get((name, pos))
            if exact is None:
                raise ValueError(f"{name}: unsupported exact current activation")
            rev, ml, slot, typ, quest, printed, tip, fields, grant, url_source, armor_source, carrier = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], raw) != (rev, ml, slot, typ, 0)
                    or lines != printed or observed.get("positions") != [[pos, 0]]
                    or observed["tooltips"].get(str(pos)) != tip or o.get("tooltip") != tip
                    or meta.get("quests") != [quest] or item.get("url_source") != url_source
                    or item.get("armor_effect_source") != armor_source or item.get("affix_carrier_source") != carrier
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())
                    or grant in out):
                raise ValueError(f"{name}: changed exact activation or armor carrier")
            out.insert(raw, dict(grant))
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_talisman_epic_ruby":
            # Exact charged spell and existing independent numeric carrier.
            exact = {
                'Emerald Claw Talisman': (629778, 11, 'Necklace', 'Neck items', ['The Cursed Crypt'], ['Symbol of Fear  — 3 Charges', 'Diplomacy +11', 'Intimidate +11', 'Fearsome', 'Possible Reaper bonuses (at most one of the following):'], 'Symbol of Fear Symbol of Fear Caster level: 11Charges: 3 (3/day) — 3 Charges', {'printed_ml': '11', 'ml_category': 'Minimum level 11 items', 'printed_item_type': 'Jewelry / Necklace', 'printed_slot': 'Neck', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'The Cursed Crypt, Altar; upgraded from Emerald Claw Pendant', 'printed_upgrade': 'Accursed Ascension', 'printed_description': 'This Talisman of the Emerald Claw has been transformed by the altars of blood, darkness and damnation.', 'printed_tips': 'This is the third and final upgrade to the Emerald Claw Nugget which you can get from Pok Tranh in the Necropolis.\nIf you have any upgraded version of the Emerald Claw Nugget (amulet, pendant or talisman), talking and accepting the Silver Flame Nugget from Jakob Izakanos will delete the Emerald Claw nugget and replace it with an un-upgraded Silver Flame nugget.', 'rank_categories': ['Minimum level 11 items', 'Binds to character', 'Binds on acquire', 'Gold items', 'The Cursed Crypt loot', 'Symbol of Fear clicky items', 'Diplomacy +11 items', 'Intimidate +11 items', 'Fearsome items', 'Generic Reaper Bonus items', 'Reaper Necklace Enchantment items', 'Neck items'], 'printed_adjacent_tooltips': ['Diplomacy +11Diplomacy +11: Passive: +11 Competence bonus to the Diplomacy skill.', 'Intimidate +11Intimidate +11: Passive: +11 Competence bonus to the Intimidate skill.', 'FearsomeFearsome: This item causes those who strike the user to be overcome with terror, as from the Fear spell.'], 'printed_conditional_reaper': ['Reaper Necklace EnchantmentReaper Necklace Enchantment: +2 Reaper Bonus to melee, ranged and spell power and +2 PRR/MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Emerald_Claw_Talisman&oldid=629778', 'prior_metadata_revision': 629778, 'prior_typed_affix_receipt': {'affixes': [['Diplomacy', 'Competence', 11], ['Intimidate', 'Competence', 11], ['Fearsome', 'Bool', 1]], 'revid': 629778}, 'category': 'Symbol of Fear clicky items', 'caster_level': 11, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'prior_activated_row': {'name': 'Emerald Claw Talisman', 'url': '/page/Item:Emerald_Claw_Talisman', 'ml': 11, 'slot': 'Necklace', 'type': 'Neck items', 'item_revision': 629778, 'source_kind': 'individual item', 'activation': 'Symbol of Fear — 3 Charges', 'lines': ['Symbol of Fear — 3 Charges', 'Diplomacy +11', 'Intimidate +11'], 'coordinates': [[1, 0, 1], [2, 1, 2]]}, 'current_activated_row': {'name': 'Emerald Claw Talisman', 'url': '/page/Item:Emerald_Claw_Talisman', 'ml': 11, 'slot': 'Necklace', 'type': 'Neck items', 'item_revision': 629778, 'source_kind': 'individual item', 'activation': 'Symbol of Fear — 3 Charges', 'lines': ['Symbol of Fear — 3 Charges', 'Diplomacy +11', 'Intimidate +11'], 'coordinates': [[1, 0, 1], [2, 1, 2]]}, 'prior_carrier': 'partial:item:activated:b843a56324f670e40e7c4aa16a4b2220eea60c687473704745e2a6d4422f3e2e', 'current_carrier': 'partial:item:activated:b843a56324f670e40e7c4aa16a4b2220eea60c687473704745e2a6d4422f3e2e'}, {'name': 'Symbol of Fear clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:878026fbc5a20cc85d7f54bc1f6b30e97c4b6adf1f2e89f47c4ea08e7e92b0e3'),
                'Epic Ruby Encrusted Gauntlets': (739970, 20, 'Gloves', 'Hand items', [], ['Meteor Swarm — 5 Charges (Recharged/Day:5)', 'Fire Lore +16%', 'Radiance Lore +16%', 'Combustion +111', 'Radiance +111', 'Green\xa0Augment\xa0Slot', 'Colorless\xa0Augment\xa0Slot', 'Possible Reaper bonuses (at most one of the following):'], 'Meteor SwarmMeteor SwarmCaster level: 17Charges: 5 (5/day) — 5 Charges (Recharged/Day:5)', {'printed_ml': '20', 'ml_category': 'Minimum level 20 items', 'printed_item_type': 'Clothing / Gloves', 'printed_slot': 'Hand', 'printed_binding': 'Bound to Character\xa0on Acquire, Exclusive', 'printed_location': 'Epic version of Ruby Encrusted Gauntlets', 'printed_upgrade': 'Legendary Crafting to Legendary Ruby Encrusted Gauntlets', 'printed_description': 'These ruby-encrusted gauntlets shine with a feverish glow.', 'printed_tips': None, 'rank_categories': ['Minimum level 20 items', 'Epic items', 'Binds to character', 'Binds on acquire', 'Exclusive', 'Leather items', 'Meteor Swarm clicky items', 'Fire Lore +16 items', 'Radiance Lore +16 items', 'Combustion 111 items', 'Radiance 111 items', 'Green augment slot items', 'Colorless augment slot items', 'Generic Reaper Bonus items', 'Reaper Gloves Enchantment items', 'Hand items', 'Update 50 revamped named items', 'The Vault of Night epic items'], 'printed_adjacent_tooltips': ['Fire Lore +16%Fire Lore +16: Passive: Your Fire spells gain a +16% Equipment bonus to their chance to critical hit.', 'Radiance Lore +16%Radiance Lore +16: Passive: Your Light and Aligned spells gain a +16% Equipment bonus to their chance to critical hit.', 'Combustion +111Combustion +111: Passive: +111 Equipment bonus to Fire Spell Power.', 'Radiance +111Radiance +111: Passive: +111 Equipment bonus to Light and Alignment Spell Power.'], 'printed_conditional_reaper': ['Reaper Gloves EnchantmentReaper Gloves Enchantment: +1 Reaper Bonus to all skills and +3 PRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Epic_Ruby_Encrusted_Gauntlets&oldid=739970', 'prior_metadata_revision': 630349, 'prior_typed_affix_receipt': {'affixes': [['Fire Lore', 'Equipment', 16], ['Radiance Lore', 'Equipment', 16], ['Fire Spell Power', 'Equipment', 111], ['Radiance', 'Equipment', 111]], 'revid': 630349}, 'category': 'Meteor Swarm clicky items', 'caster_level': 17, 'charges': 5, 'uses_per_day': 5, 'printed_recharge_per_day': 5, 'prior_activated_row': {'name': 'Epic Ruby Encrusted Gauntlets', 'url': '/page/Item:Epic_Ruby_Encrusted_Gauntlets', 'ml': 20, 'slot': 'Gloves', 'type': 'Hand items', 'item_revision': 630349, 'source_kind': 'individual item', 'activation': 'Meteor Swarm — 5 Charges', 'lines': ['Meteor Swarm — 5 Charges', 'Fire Lore +16%', 'Radiance Lore +16%', 'Combustion +111', 'Radiance +111'], 'coordinates': [[1, 0, 1], [2, 1, 2], [3, 2, 3], [4, 3, 4]]}, 'current_activated_row': {'name': 'Epic Ruby Encrusted Gauntlets', 'url': '/page/Item:Epic_Ruby_Encrusted_Gauntlets', 'ml': 20, 'slot': 'Gloves', 'type': 'Hand items', 'item_revision': 739970, 'source_kind': 'individual item', 'activation': 'Meteor Swarm — 5 Charges (Recharged/Day:5)', 'lines': ['Meteor Swarm — 5 Charges (Recharged/Day:5)', 'Fire Lore +16%', 'Radiance Lore +16%', 'Combustion +111', 'Radiance +111'], 'coordinates': [[1, 0, 1], [2, 1, 2], [3, 2, 3], [4, 3, 4]]}, 'prior_carrier': 'partial:item:activated:365c5e423552d1c18970a923e98d0947c4781d3f414f958a941a3d05f242e745', 'current_carrier': 'partial:item:activated:3d2f46c537e4434cc44e63f0cfc4b47a4949390a3d702b65bcffce10ccca59f2'}, {'name': 'Meteor Swarm clicky', 'type': 'Bool', 'value': 1}, 'wiki_socket_path:b034df31e2060d8d1ea67d665e3e87d3224f08503d59b557ddd8efc0fe497700'),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported exact charged activation")
            rev, ml, slot, typ, quests, printed, tip, fields, grant, url_source = exact
            row = _rows(SHARD / "activated_prefix_rows.json")[name]
            typed = _rows(SHARD / "wiki_item_affixes.json")[name]
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, slot, typ, 0, 0)
                    or lines != printed or observed.get("positions") != [[0, 0]]
                    or observed["tooltips"].get("0") != tip or o.get("tooltip") != tip
                    or meta.get("quests") != quests or item.get("url_source") != url_source
                    or row != fields["current_activated_row"]
                    or typed != dict(fields["prior_typed_affix_receipt"], revid=rev)
                    or item.get("affix_carrier_source") != fields["current_carrier"]
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())
                    or grant in out):
                raise ValueError(f"{name}: changed exact charged activation or carrier identity")
            out.insert(raw, dict(grant))
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_rage_shield":
            # Named items with explicitly charged spells and exact level.
            exact = {
                'Ring of Rage': (731223, 1, 'Ring', 'Finger items', 'Retrieve the Stolen Goods', ['Rage — 1 Charges (Recharged/Day:1)', 'Possible Reaper bonuses (at most one of the following):'], 'RageRageCaster level: 5Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)', {'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Ring', 'printed_slot': 'Finger', 'printed_binding': 'Unbound', 'printed_location': "Retrieve the Stolen Goods, Churnak's chest", 'printed_description': 'Arcane sparks appear deep in the ruby gem of this ring.', 'printed_tips': 'This item cannot be fed to sentient jewels.\nComes as a Veteran Status II starter item on a Barbarian and is Bound to Character\xa0on Acquire.', 'rank_categories': ['No minimum level items', 'Unbound', 'Gold items', 'Retrieve the Stolen Goods loot', 'Rage clicky items', 'Generic Reaper Bonus items', 'Reaper Ring Enchantment items', 'Non-sentient food items', 'Binds to character', 'Binds on acquire', 'Finger items'], 'printed_conditional_reaper': ['Reaper Ring BoostReaper Ring Boost: One of the following:+1 Reaper Bonus to Spell, Tactical, and Assassinate DCs+10 Reaper Bonus to Universal Spell Power+5 Reaper Bonus to Melee / Ranged Power+3% Reaper Bonus to Spell Cost Reduction, +3 MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Ring_of_Rage&oldid=731223', 'prior_metadata_revision': 634254, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 634254}, 'category': 'Rage clicky items', 'caster_level': 5, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1}, {'name': 'Rage clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:f9b77791af62234537095a43fdebdd1a8da9e375a50ab6a0ab18b1eea33f756b'),
                'Protective Gloves': (741868, 1, 'Gloves', 'Hand items', "Necromancer's Doom", ['Shield — 1 Charges (Recharged/Day:1)'], 'ShieldShieldCaster level: 1Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)', {'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Clothing / Gloves', 'printed_slot': 'Hand', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': "Necromancer's Doom, Chest behind locked door", 'printed_description': 'These gloves will cast a protective shield when their magic is called upon.', 'printed_tips': ['This item cannot be fed to sentient jewels.', "Not to be confused with Protector's Gloves."], 'rank_categories': ['No minimum level items', 'Binds to character', 'Binds on acquire', 'Leather items', "Necromancer's Doom loot", 'Shield clicky items', 'Non-sentient food items', 'Hand items'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Protective_Gloves&oldid=741868', 'prior_metadata_revision': 634055, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 634055}, 'category': 'Shield clicky items', 'caster_level': 1, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1}, {'name': 'Shield clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:75e4dc0608482fb97616030eda15c51d029f014f5f5ad8e43ab8ebce4a95a3fe'),
                "Ring of Dragon's Breath": (731221, 1, 'Ring', 'Finger items', 'The Seal of Shan-To-Kor', ['Burning Hands — 3 Charges (Recharged/Day:3)', 'Possible Reaper bonuses (at most one of the following):'], 'Burning HandsBurning HandsCaster level: 1Charges: 3 (3/day) — 3 Charges (Recharged/Day:3)', {'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Ring', 'printed_slot': 'Finger', 'printed_race_required': 'None', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'The Seal of Shan-To-Kor, End reward', 'printed_description': 'A Kobold Slave in the Caverns of Shaagh claimed this ring was given to him by a mighty red dragon.', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'This item also exists as part of Veteran II Starter equipments.'], 'rank_categories': ['No minimum level items', 'Binds to account', 'Binds on acquire', 'Gold items', 'The Seal of Shan-To-Kor reward items', 'Burning Hands clicky items', 'Generic Reaper Bonus items', 'Reaper Ring Enchantment items', 'Non-sentient food items', 'Finger items'], 'printed_conditional_reaper': ['Reaper Ring BoostReaper Ring Boost: One of the following:+1 Reaper Bonus to Spell, Tactical, and Assassinate DCs+10 Reaper Bonus to Universal Spell Power+5 Reaper Bonus to Melee / Ranged Power+3% Reaper Bonus to Spell Cost Reduction, +3 MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Ring_of_Dragon%27s_Breath&oldid=731221', 'prior_metadata_revision': 634234, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 634234}, 'category': 'Burning Hands clicky items', 'caster_level': 1, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': 3}, {'name': 'Burning Hands clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:99538bbdeef316535182b8d44c80077e5eacee3d2d6898a498133a7332036673'),
                'Ring of Time': (731226, 5, 'Ring', 'Finger items', "Walk the Butcher's Path", ['Slow — 1 Charges (Recharged/Day:1)', 'Possible Reaper bonuses (at most one of the following):'], 'SlowSlowCaster level: 5Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)', {'printed_ml': '5', 'ml_category': 'Minimum level 5 items', 'printed_item_type': 'Jewelry / Ring', 'printed_slot': 'Finger', 'printed_race_required': 'None', 'printed_binding': 'Unbound', 'printed_location': "Walk the Butcher's Path, Warlock Cyressy's chest", 'printed_description': 'A golden ring inscribed with an hourglass.', 'printed_tips': None, 'rank_categories': ['Minimum level 5 items', 'Unbound', 'Gold items', "Walk the Butcher's Path loot", 'Slow clicky items', 'Generic Reaper Bonus items', 'Reaper Ring Enchantment items', 'Finger items'], 'printed_conditional_reaper': ['Reaper Ring BoostReaper Ring Boost: One of the following:+1 Reaper Bonus to Spell, Tactical, and Assassinate DCs+10 Reaper Bonus to Universal Spell Power+5 Reaper Bonus to Melee / Ranged Power+3% Reaper Bonus to Spell Cost Reduction, +3 MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Ring_of_Time&oldid=731226', 'prior_metadata_revision': 634269, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 634269}, 'category': 'Slow clicky items', 'caster_level': 5, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1}, {'name': 'Slow clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:aaf5238e756848bf8708cde7cdba07cc06703b5066d678e3bb6588ab2e817bbb'),
                'Feather Cloak': (741872, 1, 'Cloak', 'Back items', 'Redemption (quest)', ['Feather Fall — 1 Charges (Recharged/Day:1)'], 'Feather FallFeather FallCaster level: 1Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)', {'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Clothing / Cloak', 'printed_slot': 'Back', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'Redemption (quest), End reward', 'printed_description': 'This curious cloak is said to protect the wearer from a great fall.', 'printed_tips': 'This item cannot be fed to sentient jewels.', 'rank_categories': ['No minimum level items', 'Binds to character', 'Binds on acquire', 'Leather items', 'Redemption (quest) reward items', 'Feather Fall clicky items', 'Non-sentient food items', 'Back items'], 'printed_conditional_reaper': [], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Feather_Cloak&oldid=741872', 'prior_metadata_revision': 630745, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 630745}, 'category': 'Feather Fall clicky items', 'caster_level': 1, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1}, {'name': 'Feather Fall clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:6dbcb4d03db3cf53594adf55d7d7574637f592311c4fc0995b235128d7a399f9'),
                'Charming Festival Mask': (628945, 1, 'Helm', 'Head items', 'DDO Store', ['Charm Person — 8 Charges', 'Possible Reaper bonuses (at most one of the following):'], 'Charm PersonCharm PersonCaster level: 8Charges: 8 — 8 Charges', {'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Clothing / Helm', 'printed_slot': 'Head', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'DDO Store', 'printed_description': 'Wear this to charm both your friends and enemies! Thismask has a whimsical look that partially covers your face and gives you 8 charges of the Charm Person spell to cast on enemies. These charges do not re charge after resting.', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'Listed in the DDO Store as "Charming Mask".'], 'rank_categories': ['No minimum level items', 'Binds to account', 'Binds on acquire', 'Leather items', 'Charm Person clicky items', 'Generic Reaper Bonus items', 'Reaper Helmet Enchantment items', 'Non-sentient food items', 'Head items', 'Named items', 'DDO Store items'], 'printed_conditional_reaper': ['Reaper Helmet EnchantmentReaper Helmet Enchantment: +2 Reaper Bonus to all Ability Scores', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Charming_Festival_Mask&oldid=628945', 'prior_metadata_revision': 628945, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 628945}, 'category': 'Charm Person clicky items', 'caster_level': 8, 'charges': 8, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_rest_recharge': False}, {'name': 'Charm Person clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:e3fbeaf0de4f348260c65241b99427ba3613407a7c32524589f87b37e056cf24'),
                'Ring of Spell Storing': (731229, 11, 'Ring', 'Finger items', 'Sands of Menechtarun', ['Spell Store  — 3 Charges (Recharged/Day:3)', "The Desert's Biting Sands", 'Possible Reaper bonuses (at most one of the following):'], 'Spell Store Spell Store Caster level: 4Charges: 3 (3/day) — 3 Charges (Recharged/Day:3)', {'printed_ml': '11', 'ml_category': 'Minimum level 11 items', 'printed_item_type': 'Jewelry / Ring', 'printed_slot': 'Finger', 'printed_binding': 'Bound to Account\xa0on Acquire, Exclusive', 'printed_location': "Sands of Menechtarun, Undead Area: General Tanankh's chest (Rare Encounter)\xa0;\nMasei Mkembe sells for 625 Antique Bronze Tokens", 'printed_upgrade': 'Epic Crafting to Epic Ring of Spell Storing', 'printed_description': "This ring is capable of storing the magical energy necessary to cast spells. When the ring is activated the wearer's store of power is replenished enough to cast a Level 4 Spell.", 'printed_tips': 'Spell Store restores 5sp + 5sp per caster level of item.\nFor most classes this means you can get back 25 spell points per click.\nArtificers receive an additional +5 for each stack of Artificer Knowledge - Wondrous items.\nArcanotechnicians with capstone use the item at caster level 20, recovering 105 spell points per click.\nPre-U17 versions remain ML11. Newly looted ones are ML9. Back to ML11 as of U50.', 'rank_categories': ['Minimum level 11 items', 'Binds to account', 'Binds on acquire', 'Exclusive', 'Gold items', 'Sands of Menechtarun loot', 'Spell Store clicky items', "The Desert's Biting Sands set items", 'Generic Reaper Bonus items', 'Reaper Ring Enchantment items', 'Finger items'], 'printed_adjacent_tooltips': ["The Desert's Biting SandsThe Desert's Biting Sands: 2 Pieces Equipped:+2% Artifact bonus to Force Spellcrit Chance+10 Artifact bonus to Force Spellpower+10 Artifact bonus to Magical Resistance Rating Cap"], 'printed_conditional_reaper': ['Reaper Ring BoostReaper Ring Boost: One of the following:+1 Reaper Bonus to Spell, Tactical, and Assassinate DCs+10 Reaper Bonus to Universal Spell Power+5 Reaper Bonus to Melee / Ranged Power+3% Reaper Bonus to Spell Cost Reduction, +3 MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Ring_of_Spell_Storing&oldid=731229', 'prior_metadata_revision': 634263, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 634263}, 'category': 'Spell Store clicky items', 'caster_level': 4, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': 3}, {'name': 'Spell Store clicky', 'type': 'Bool', 'value': 1}, 'wiki'),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unsupported exact current activation")
            rev, ml, slot, typ, quest, printed, tip, fields, grant, url_source = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, slot, typ, 0, 0)
                    or lines != printed or observed.get("positions") != [[0, 0]]
                    or observed["tooltips"].get("0") != tip or o.get("tooltip") != tip
                    or meta.get("quests") != [quest] or item.get("url_source") != url_source
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())
                    or grant in out):
                raise ValueError(f"{name}: changed exact no-minimum-level activation or identity")
            out.insert(raw, dict(grant))
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_royal_lorikk":
            # Exact direct current item activation, with existing independent carriers retained.
            exact = {
                ('Royal Guard Mask', 0): (730996, 11, 'Helm', 'Head items', 'Bring Me the Head of Ghola-Fan!', ['Teleport — 1 Charges (Recharged/Day:1)', 'Possible Reaper bonuses (at most one of the following):'], 'TeleportTeleportCaster level: 9Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)', {'printed_ml': '11', 'printed_item_type': 'Clothing / Helm', 'printed_slot': 'Head', 'printed_binding': 'Unbound', 'printed_location': 'Bring Me the Head of Ghola-Fan!, treasure room end chest', 'printed_description': "These masks were given to Ghola-Fan's most trusted guards. With a simple command word, they would be able to join him at a moment's notice in the event of trouble.", 'printed_tips': 'Note that this teleportation item can suffer failure, similar to the spell (approximately 3%). Having some form of Feather Fall ready (item, spell, potion, something) is recommended as an emergency option, to avoid a long, hard fall.', 'printed_upgrade': ['Catalyst Crafting to', "Drow Captain's Mask", "Legendary Drow Captain's Mask"], 'rank_categories': ['Minimum level 11 items', 'Unbound', 'Cloth items', 'Bring Me the Head of Ghola-Fan! loot', 'Teleport clicky items', 'Generic Reaper Bonus items', 'Reaper Helmet Enchantment items', 'Head items'], 'printed_conditional_reaper': ['Reaper Helmet EnchantmentReaper Helmet Enchantment: +2 Reaper Bonus to all Ability Scores', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Royal_Guard_Mask&oldid=730996', 'prior_metadata_revision': 693826, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 693826}, 'category': 'Teleport clicky items', 'caster_level': 9, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1}, {'name': 'Teleport clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:dda9c07f877755b192ef13a9e28fc300f847b584d3fb08e662a36427d66e27df', None),
                ("Lorikk's Champion", 1): (740884, 14, 'Offhand', 'Large shields', 'Hound of Xoriat', ['+5 Enhancement Bonus', 'Panacea — 2 Charges (Recharged/Day:2)', 'Eternal Faith', "Lorikk's Champion", 'Possible Reaper bonuses (at most one of the following):'], 'PanaceaPanaceaCaster level: 9Charges: 2 (2/day) — 2 Charges (Recharged/Day:2)', {'printed_ml': '14', 'printed_shield_type': 'Large Shield', 'printed_shield_bonus': '+10', 'printed_armor_check_penalty': '-1', 'printed_arcane_spell_failure': '15%', 'printed_damage': '[1d8] + 5 Bludgeon, Magic', 'printed_critical': '20 / x2', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'Hound of Xoriat, Warded chest (All difficulties)', 'printed_description': 'This relic of the Silver Flame was supposedly once worn by the powerful cleric Lorikk. Lorikk and his brother Levik disappeared many years ago while investigating tales of an ancient creature residing beneath Stormreach.', 'printed_tips': ['Bug: Although this shield is made of Mithral , players do not benefit from the normal qualities of this material.', '"Mithral" enchantment is missing.', 'Players still suffer -15% Arcane spell failure', '-1 Armor check penalty'], 'rank_categories': ['Minimum level 14 large shields', 'Binds to character', 'Binds on acquire', 'Mithral items', 'Hound of Xoriat loot', 'Panacea clicky items', 'Eternal Faith items', 'Nonstandard Spell Power items', "Lorikk's Champion set items", 'Generic Reaper Bonus items', 'Reaper Shield Enchantment items', 'Game bugs', 'Named shields', 'Large shields'], 'printed_adjacent_tooltips': ['+5 Enhancement Bonus+5 Enhancement Bonus: +5 enhancement bonus to Armor Class.', "Eternal FaithEternal Faith: An item with this quality assists only wearers who have the ability to turn undead. Eternal Faith increase the owner's effective level for the turning check by +2, his maximum Hit Dice turned by +2, and his total Hit Dice turned by +4.", "Lorikk's ChampionLorikk's Champion: With 2 items equipped - Provides a +72 Equipment bonus to healing spell power. With 3 items equipped - Provides a +78 Equipment bonus to healing spell power."], 'printed_conditional_reaper': ['Reaper Shield EnchantmentReaper Shield Enchantment: +25% Reaper Bonus to Fortification and +3 PRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Lorikk%27s_Champion&oldid=740884', 'prior_metadata_revision': 633290, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Armor)', 'Enhancement', 5]], 'revid': 633290}, 'category': 'Panacea clicky items', 'caster_level': 9, 'charges': 2, 'uses_per_day': 2, 'printed_recharge_per_day': 2, 'prior_category_enhancement_receipt': {'item': "Lorikk's Champion", 'path': '/page/Item:Lorikk%27s_Champion', 'category': 'Large shields', 'category_revision': '326875', 'item_revision': '633290', 'ml': '14', 'line': '+5 Enhancement Bonus'}, 'prior_affix_carrier': 'partial:category:0:0:9e99c65caeba0eab8465753c11df8712b4b687abff0318c80652eb3bc8cc1426', 'current_affix_carrier': 'partial:category:0:0:8cca2ebffe9e9be135ffe8da83f6ee429b8b6740d655c393fe6107f0b684a557'}, {'name': 'Panacea clicky', 'type': 'Bool', 'value': 1}, 'wiki', 'partial:category:0:0:8cca2ebffe9e9be135ffe8da83f6ee429b8b6740d655c393fe6107f0b684a557'),
            }.get((name, pos))
            if exact is None:
                raise ValueError(f"{name}: unsupported exact current activation")
            rev, ml, slot, typ, quest, printed, tip, fields, grant, url_source, carrier = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], raw) != (rev, ml, slot, typ, 0)
                    or lines != printed or observed.get("positions") != [[pos, 0]]
                    or observed["tooltips"].get(str(pos)) != tip or o.get("tooltip") != tip
                    or meta.get("quests") != [quest] or item.get("url_source") != url_source
                    or item.get("affix_carrier_source") != carrier
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items())
                    or grant in out):
                raise ValueError(f"{name}: changed exact activation, identity or carrier")
            out.insert(raw, dict(grant))
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_angers_retreat":
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ("Anger's Step", 741880, 1, 'Boots', 'Feet items', 0, 0)
                    or lines != ['Expeditious Retreat — 2 Charges', "Anger's Wrath", 'Jump +3'] or observed.get("positions") != [[0, 0]]
                    or observed["tooltips"].get(str(pos)) != 'Expeditious RetreatExpeditious RetreatCaster level: 1Charges: 2 (2/day) — 2 Charges' or o.get("tooltip") != 'Expeditious RetreatExpeditious RetreatCaster level: 1Charges: 2 (2/day) — 2 Charges'
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in {'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Anger%27s_Step&oldid=741880', 'printed_ml': 'None', 'printed_item_type': 'Clothing / Boots', 'printed_slot': 'Feet', 'printed_location': 'Sacrifices, End reward', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_description': 'This pair of boots is said to give speed to hearty warriors when they are called upon.', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'Very useful at early levels, even if not taken as a set, because of its Expeditious Retreat ability.', 'Also available as part of Veteran I and Veteran II starter equipment sets for Barbarians.'], 'rank_categories': ['No minimum level items', 'Binds to character', 'Binds on acquire', 'Leather items', 'Sacrifices reward items', 'Expeditious Retreat clicky items', "Anger's Wrath set items", 'Jump +3 items', 'Non-sentient food items', 'Feet items'], 'prior_metadata_revision': 628265, 'prior_typed_affix_receipt': {'affixes': [['Jump', 'Competence', 3]], 'revid': 628265}, 'prior_passive_receipt': {'name': "Anger's Step", 'url': '/page/Item:Anger%27s_Step', 'ml': 1, 'type': 'Feet items', 'slot': 'Boots', 'item_revision': 628265, 'lines': ['Expeditious Retreat — 2 Charges', "Anger's Wrath", 'Jump +3'], 'coordinates': [[2, 0, 1]]}, 'prior_affix_carrier': 'partial:item:passive:8db7f89ed060e0ea91570e28726b0079dded0947f3c1d61e1b1dcba85519c303', 'current_affix_carrier': 'partial:item:passive:6d81bad20f9675b62500d4bda19de50b366ac9da5029dbe7afe34f647b9e8160', 'printed_adjacent_tooltips': ["Anger's WrathAnger's Wrath: To-Hit Bonus +2 (Untyped, stacks with competence)", 'Jump +3Jump +3: Passive: +3 Competence bonus to the Jump skill.'], 'category': 'Expeditious Retreat clicky items', 'caster_level': 1, 'charges': 2, 'uses_per_day': 2, 'printed_recharge_per_day': None}.items())
                    or meta.get("quests") != ['Sacrifices'] or item.get("url_source") != 'wiki'
                    or item.get("affix_carrier_source") != 'partial:item:passive:6d81bad20f9675b62500d4bda19de50b366ac9da5029dbe7afe34f647b9e8160'):
                raise ValueError(f"{name}: changed exact Expeditious Retreat source or carrier")
            grant = {'name': 'Expeditious Retreat clicky', 'type': 'Bool', 'value': 1}
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] in ("direct_exact_ring_clicky", "direct_exact_ancestor_trait"):
            exact = {
                ('Ring of Waterbreathing', 0): (741890, 1, 'The Grotto', ['Water Breathing — 1 Charges (Recharged/Day:1)', 'Starter'], 'Water BreathingWater BreathingCaster level: 5Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)', {'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Ring_of_Waterbreathing&oldid=741890', 'prior_metadata_revision': 634273, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 634273}, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Ring', 'printed_slot': 'Finger', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': "The Grotto, Sahuagin High Priestess's chest", 'printed_description': 'This simple gold band is engraved with the image of waves.', 'printed_tips': 'This item cannot be fed to sentient jewels.', 'rank_categories': ['No minimum level items', 'Binds to character', 'Binds on acquire', 'Gold items', 'The Grotto loot', 'Water Breathing clicky items', 'Non-sentient food items', 'Starter items', 'Finger items'], 'category': 'Water Breathing clicky items', 'caster_level': 5, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1}, {'name': 'Water Breathing clicky', 'type': 'Bool', 'value': 1}, 'direct_exact_ring_clicky', 'wiki_receipt_path:afd2f92d97367146223837ed8c7c385fddf60632dcf4a848f14297227166bf25'),
                ('Ring of the Ancestors', 0): (731231, 11, 'Slavers of the Shrieking Mines', ['Required Trait: Good (UMD: 0)', 'Raise Dead  — 1 Charges (Recharged/Day:1)', 'Possible Reaper bonuses (at most one of the following):'], 'Required Trait: Good (UMD: 0)', {'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Ring_of_the_Ancestors&oldid=731231', 'prior_metadata_revision': 634276, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 634276}, 'printed_ml': '11', 'ml_category': 'Minimum level 11 items', 'printed_item_type': 'Jewelry / Ring', 'printed_slot': 'Finger', 'printed_binding': 'Unbound', 'printed_location': "Slavers of the Shrieking Mines, Lord Ythrixid's chest", 'printed_description': 'Wildman lore dictates that this ancient ring was created by an incredibly intelligent elder. They say it has the power to bring one back from the dead. Fearing it could be used by their quori slavers, he forged the ring such that only one pure of heart could utilize its power.', 'printed_tips': 'The (UMD: 0) remark refers to the fact you cannot equip this ring at all if your alignment is not good, no matter how high your UMD is.', 'rank_categories': ['Minimum level 11 items', 'Unbound', 'Silver items', 'Slavers of the Shrieking Mines loot', 'Raise Dead clicky items', 'Generic Reaper Bonus items', 'Reaper Ring Enchantment items', 'Finger items'], 'printed_conditional_reaper': ['Reaper Ring BoostReaper Ring Boost: One of the following:+1 Reaper Bonus to Spell, Tactical, and Assassinate DCs+10 Reaper Bonus to Universal Spell Power+5 Reaper Bonus to Melee / Ranged Power+3% Reaper Bonus to Spell Cost Reduction, +3 MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'category': None}, {'name': 'Required Trait: Good (UMD', 'value': '0'}, 'direct_exact_ancestor_trait', 'wiki_receipt_path:72f621f7e1e627a24a55bbf3757171f6b2bf528e49e1cd823ef61ce97ad870df'),
                ('Ring of the Ancestors', 1): (731231, 11, 'Slavers of the Shrieking Mines', ['Required Trait: Good (UMD: 0)', 'Raise Dead  — 1 Charges (Recharged/Day:1)', 'Possible Reaper bonuses (at most one of the following):'], 'Raise Dead Raise Dead Caster level: 9Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)', {'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Ring_of_the_Ancestors&oldid=731231', 'prior_metadata_revision': 634276, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 634276}, 'printed_ml': '11', 'ml_category': 'Minimum level 11 items', 'printed_item_type': 'Jewelry / Ring', 'printed_slot': 'Finger', 'printed_binding': 'Unbound', 'printed_location': "Slavers of the Shrieking Mines, Lord Ythrixid's chest", 'printed_description': 'Wildman lore dictates that this ancient ring was created by an incredibly intelligent elder. They say it has the power to bring one back from the dead. Fearing it could be used by their quori slavers, he forged the ring such that only one pure of heart could utilize its power.', 'printed_tips': 'The (UMD: 0) remark refers to the fact you cannot equip this ring at all if your alignment is not good, no matter how high your UMD is.', 'rank_categories': ['Minimum level 11 items', 'Unbound', 'Silver items', 'Slavers of the Shrieking Mines loot', 'Raise Dead clicky items', 'Generic Reaper Bonus items', 'Reaper Ring Enchantment items', 'Finger items'], 'printed_conditional_reaper': ['Reaper Ring BoostReaper Ring Boost: One of the following:+1 Reaper Bonus to Spell, Tactical, and Assassinate DCs+10 Reaper Bonus to Universal Spell Power+5 Reaper Bonus to Melee / Ranged Power+3% Reaper Bonus to Spell Cost Reduction, +3 MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'category': 'Raise Dead clicky items', 'caster_level': 9, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1}, {'name': 'Raise Dead clicky', 'type': 'Bool', 'value': 1}, 'direct_exact_ring_clicky', 'wiki_receipt_path:72f621f7e1e627a24a55bbf3757171f6b2bf528e49e1cd823ef61ce97ad870df'),
            }.get((name, pos))
            if exact is None:
                raise ValueError(f"{name}: unknown ring activation or requirement")
            rev, ml, quest, expected_lines, tip, fields, grant, kind, url_source = exact
            category = fields["category"]
            positions = [[0, 0]] if name == "Ring of Waterbreathing" else [[0, 0], [1, 1]]
            source_category = observed.get("category") if name == "Ring of Waterbreathing" else observed.get("categories", {}).get(str(pos))
            if ((r, proof["ml"], proof["slot"], proof["type"], raw, o["kind"]) != (rev, ml, "Ring", "Finger items", pos, kind)
                    or lines != expected_lines or observed.get("positions") != positions
                    or observed["tooltips"].get(str(pos)) != tip or o.get("tooltip") != tip
                    or source_category != category or o.get("category") != category
                    or meta.get("quests") != [quest] or item.get("url_source") != url_source
                    or any(k not in observed or k not in o or observed[k] != v or o[k] != v for k, v in fields.items() if k != "category")
                    or grant in out):
                raise ValueError(f"{name}: changed exact ring activation, identity or trait requirement")
            out.insert(raw, dict(grant))
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] in ("direct_required_trait", "direct_exact_shout"):
            # Exact separate item requirement and manual clicky fields, both from the same revision.
            exact = {
                "direct_required_trait": (0, "Required Trait: Chaotic (UMD: 20)",
                    "Required Trait: Chaotic (UMD: 20)", None,
                    dict(name="Required Trait: Chaotic (UMD", value="20")),
                "direct_exact_shout": (1, "Shout  — 3 Charges",
                    "Shout Shout Caster level: 7Charges: 3 (3/day) — 3 Charges",
                    "Shout clicky items", dict(name="Shout clicky", type="Bool", value=1)),
            }[o["kind"]]
            at, label, full, category, grant = exact
            if ((name, r, pos, raw) != ("Sign of Xoriat", 634749, at, at)
                    or lines[pos] != label or observed["tooltips"].get(str(pos)) != full
                    or o.get("tooltip") != full or o.get("category") != category
                    or observed.get("categories", {}).get(str(pos)) != category
                    or observed.get("source_revision_url") != "https://ddowiki.com/index.php?title=Item:Sign_of_Xoriat&oldid=634749"):
                raise ValueError(f"{name}: exact trait or activation source changed")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_shadow_walk":
            label = "Shadow Walk — 3 Charges"
            tip = "Shadow WalkShadow WalkCaster level: 14Charges: 3 (3/day) — 3 Charges"
            fields = {"category": "Shadow Walk clicky items", "caster_level": 14, "charges": 3,
                      "uses_per_day": 3, "printed_recharge_per_day": None}
            exact = {
                "Hooves of Orcus": (699691, 11, "Boots", "Feet items", 0, 0),
                "Legendary Hooves of Orcus": (699693, 35, "Boots", "Feet items", 0, 0),
            }.get(name)
            if (exact is None or (r, proof["ml"], proof["slot"], proof["type"], pos, raw) != exact
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != {"Hooves of Orcus": "https://ddowiki.com/index.php?title=Item:Hooves_of_Orcus&oldid=699691", "Legendary Hooves of Orcus": "https://ddowiki.com/index.php?title=Item:Legendary_Hooves_of_Orcus&oldid=699693"}.get(name)
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v
                           for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Shadow Walk activation")
            grant = dict(name="Shadow Walk clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_blade_barrier":
            # Each variant prints a different caster level. Do not inherit it
            # from the other item or infer it from minimum level.
            exact = {
                "Echo of the Warblade": (678603, 13, 13, "https://ddowiki.com/index.php?title=Item:Echo_of_the_Warblade&oldid=678603"),
                "Legendary Echo of the Warblade": (678637, 33, 15, "https://ddowiki.com/index.php?title=Item:Legendary_Echo_of_the_Warblade&oldid=678637"),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unknown exact Blade Barrier activation")
            revision, ml, cl, permalink = exact
            label = "Blade Barrier — 3 Charges (Recharged/Day:3)"
            tip = f"Blade BarrierBlade BarrierCaster level: {cl}Charges: 3 (3/day) — 3 Charges (Recharged/Day:3)"
            fields = dict(category="Blade Barrier clicky items", caster_level=cl, charges=3, uses_per_day=3, printed_recharge_per_day=3)
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (revision, ml, "Weapon", "Long Swords", 5, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("5") != tip
                    or observed.get("positions") != [[5, 0]]
                    or observed.get("source_revision_url") != permalink
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Blade Barrier activation")
            grant = dict(name="Blade Barrier clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_crownblade_healing":
            # The heroic and legendary variants have distinct spells and levels.
            exact = {
                "Echo of the Crownblade": (678602, 13, "Cure Moderate Wounds", 13, "https://ddowiki.com/index.php?title=Item:Echo_of_the_Crownblade&oldid=678602"),
                "Legendary Echo of the Crownblade": (678636, 33, "Heal", 15, "https://ddowiki.com/index.php?title=Item:Legendary_Echo_of_the_Crownblade&oldid=678636"),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unknown exact Crownblade healing activation")
            revision, ml, spell, cl, permalink = exact
            label = f"{spell} — 3 Charges (Recharged/Day:3)"
            tip = f"{spell}{spell}Caster level: {cl}Charges: 3 (3/day) — 3 Charges (Recharged/Day:3)"
            fields = dict(category=spell+" clicky items", caster_level=cl, charges=3, uses_per_day=3, printed_recharge_per_day=3)
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (revision, ml, "Weapon", "Long Swords", 6, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("6") != tip
                    or observed.get("positions") != [[6, 0]]
                    or observed.get("source_revision_url") != permalink
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Crownblade healing activation")
            grant = dict(name=spell+" clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_mass_heal":
            # Charge capacity and daily recharge differ; preserve both and the
            # variant-specific effect position rather than treating them as 3/day.
            exact = {
                "Epic Hammer of Life": (640358, 20, 5, "https://ddowiki.com/index.php?title=Item:Epic_Hammer_of_Life&oldid=640358"),
                "Legendary Hammer of Life": (632426, 30, 0, "https://ddowiki.com/index.php?title=Item:Legendary_Hammer_of_Life&oldid=632426"),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unknown exact Mass Heal activation")
            revision, ml, position, permalink = exact
            label = "Heal, Mass — 3 Charges (Recharged/Day:1)"
            tip = "Heal, MassHeal, MassCaster level: 17Charges: 3 (1/day) — 3 Charges (Recharged/Day:1)"
            fields = dict(category="Heal, Mass clicky items", caster_level=17, charges=3, uses_per_day=1, printed_recharge_per_day=1)
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (revision, ml, "Weapon", "Mauls", position, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(position)) != tip
                    or observed.get("positions") != [[position, 0]]
                    or observed.get("source_revision_url") != permalink
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Mass Heal activation")
            grant = dict(name="Heal, Mass clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_solid_fog":
            # The two exact ring revisions explicitly state different caster levels.
            exact = {
                "Ring of the Dread Seas": (634294, 6, 5, "https://ddowiki.com/index.php?title=Item:Ring_of_the_Dread_Seas&oldid=634294"),
                "Legendary Ring of the Dread Seas": (632771, 29, 30, "https://ddowiki.com/index.php?title=Item:Legendary_Ring_of_the_Dread_Seas&oldid=632771"),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unknown exact Solid Fog activation")
            revision, ml, cl, permalink = exact
            label = "Solid Fog — 3 Charges (Recharged/Day:3)"
            tip = f"Solid FogSolid FogCaster level: {cl}Charges: 3 (3/day) — 3 Charges (Recharged/Day:3)"
            fields = dict(category="Solid Fog clicky items", caster_level=cl, charges=3, uses_per_day=3, printed_recharge_per_day=3)
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (revision, ml, "Ring", "Finger items", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != permalink
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Solid Fog activation")
            grant = dict(name="Solid Fog clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_water_breathing":
            # Retain no-minimum-level and the printed tavern/shrine recharge note.
            label = "Water Breathing — 1 Charges (Recharged/Day:1)"
            tip = "Water BreathingWater BreathingCaster level: 5Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)"
            fields = dict(category="Water Breathing clicky items", caster_level=5, charges=1, uses_per_day=1, printed_recharge_per_day=1, printed_ml="None", ml_category="No minimum level items", description="This enchanted brooch can be recharged by spending time in a tavern or using a Rest Shrine.")
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ("Brooch of Waterbreathing", 628814, 1, "Trinket", "Trinket items", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != "https://ddowiki.com/index.php?title=Item:Brooch_of_Waterbreathing&oldid=628814"
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Water Breathing activation")
            grant = dict(name="Water Breathing clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_giyar_retreat":
            # Direct no-minimum-level activation; no inferred recharge line.
            label = 'Expeditious Retreat — 3 Charges'
            tip = 'Expeditious RetreatExpeditious RetreatCaster level: 1Charges: 3 (3/day) — 3 Charges'
            fields = {'category': 'Expeditious Retreat clicky items', 'caster_level': 1, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'These will help you acquire some additional, necessary velocity.'}
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ("Giyar's Boots of Dashing", 631095, 1, "Boots", "Feet items", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Giyar%27s_Boots_of_Dashing&oldid=631095'
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Giyar Expeditious Retreat activation")
            grant = dict(name="Expeditious Retreat clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_boot_onyx":
            # Preserve separate printed qualifiers, including unknown recharge/uses per day.
            exact = {
                'Expeditious Boots': (713827, 1, 'Boots', 'Feet items', 'Expeditious Retreat', 'Expeditious Retreat — 1 Charges', 'Expeditious RetreatExpeditious RetreatCaster level: 1Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Expeditious_Boots&oldid=713827', {'category': 'Expeditious Retreat clicky items', 'caster_level': 1, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'These magical boots are said to make a person capable of amazing boosts of speed.'}),
                'Onyx of the Twelve': (633815, 13, 'Trinket', 'Trinket items', 'Raise Dead', 'Raise Dead  — 1 Charges', 'Raise Dead Raise Dead Caster level: 9Charges: 1 — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Onyx_of_the_Twelve&oldid=633815', {'category': 'Raise Dead clicky items', 'caster_level': 9, 'charges': 1, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': '13', 'ml_category': 'Minimum level 13 items', 'description': 'This fragment of a gemstone is infused with the power from The Twelve.'}),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unknown exact boot or Onyx activation")
            rev, ml, slot, typ, spell, label, tip, permalink, fields = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, slot, typ, 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != permalink
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact boot or Onyx activation")
            grant = dict(name=spell+" clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_scepter_cone_cold":
            # Exact position and qualifiers, unrelated weapon-mechanics notes not used.
            label = 'Cone of Cold  — 3 Charges'
            tip = 'Cone of Cold Cone of Cold Caster level: 9Charges: 3 (3/day) — 3 Charges'
            fields = {'category': 'Cone of Cold clicky items', 'caster_level': 9, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '12', 'ml_category': 'Minimum level 12 weapons'}
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ('Scepter of the Ogre Magi', 634493, 12, "Weapon", "Clubs", 6, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("6") != tip
                    or observed.get("positions") != [[6, 0]]
                    or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Scepter_of_the_Ogre_Magi&oldid=634493'
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Scepter Cone of Cold activation")
            grant = dict(name="Cone of Cold clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_twelve_healing":
            # Distinct spells, caster levels and capacity; recharge unspecified.
            exact = {
                'Diamond of the Twelve': (629471, 'Cure Serious Wounds, Mass', 'Cure Serious Wounds, Mass  — 5 Charges', 'Cure Serious Wounds, Mass Cure Serious Wounds, Mass Caster level: 14Charges: 5 — 5 Charges', 'https://ddowiki.com/index.php?title=Item:Diamond_of_the_Twelve&oldid=629471', {'category': 'Cure Serious Wounds, Mass clicky items', 'caster_level': 14, 'charges': 5, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': '13', 'ml_category': 'Minimum level 13 items', 'description': 'This fragment of a gemstone is infused with the power from The Twelve.'}),
                'Jade of the Twelve': (631611, 'Panacea', 'Panacea  — 2 Charges', 'Panacea Panacea Caster level: 9Charges: 2 — 2 Charges', 'https://ddowiki.com/index.php?title=Item:Jade_of_the_Twelve&oldid=631611', {'category': 'Panacea clicky items', 'caster_level': 9, 'charges': 2, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': '13', 'ml_category': 'Minimum level 13 items', 'description': 'This fragment of a gemstone is infused with the power from The Twelve.'}),
                'Sapphire of the Twelve': (634464, 'Cure Critical Wounds, Mass', 'Cure Critical Wounds, Mass  — 5 Charges', 'Cure Critical Wounds, Mass Cure Critical Wounds, Mass Caster level: 16Charges: 5 — 5 Charges', 'https://ddowiki.com/index.php?title=Item:Sapphire_of_the_Twelve&oldid=634464', {'category': 'Cure Critical Wounds, Mass clicky items', 'caster_level': 16, 'charges': 5, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': '13', 'ml_category': 'Minimum level 13 items', 'description': 'This fragment of a gemstone is infused with the power from The Twelve.'}),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unknown exact Twelve healing activation")
            rev, spell, label, tip, permalink, fields = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, 13, "Trinket", "Trinket items", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != permalink
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Twelve healing activation")
            grant = dict(name=spell+" clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_barbarian_rage":
            # Explicit spell activation, not the barbarian's class ability.
            label = 'Rage — 1 Charges (Recharged/Day:1)'
            tip = 'RageRageCaster level: 5Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)'
            fields = {'category': 'Rage clicky items', 'caster_level': 5, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1, 'printed_ml': '5', 'ml_category': 'Minimum level 5 items', 'description': "These bracers allow their user to periodically mimic a barbarian's frenzy."}
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ("Barbarian's Spirit", 628426, 5, "Bracers", "Wrist items", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Barbarian%27s_Spirit&oldid=628426'
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Barbarian's Spirit Rage activation")
            grant = dict(name="Rage clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_mystic_shield":
            label = 'Shield — 2 Charges'
            tip = 'ShieldShieldCaster level: 1Charges: 2 (2/day) — 2 Charges'
            fields = {'category': 'Shield clicky items', 'caster_level': 1, 'charges': 2, 'uses_per_day': 2, 'printed_recharge_per_day': None, 'printed_ml': '9', 'ml_category': 'Minimum level 9 items'}
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ("Mystic Belt", 633650, 9, "Belt", "Waist items", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Mystic_Belt&oldid=633650'
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Mystic Belt Shield activation")
            grant = dict(name="Shield clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_searing_light":
            variants = {'Minor Circlet of Blasting': ((633497, 5, 'Helm', 'Head items', 0, 0), 'Searing Light  — 1 Charges', 'Searing Light Searing Light Caster level: 5Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Minor_Circlet_of_Blasting&oldid=633497', {'category': 'Searing Light clicky items', 'caster_level': 5, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': '5', 'ml_category': 'Minimum level 5 items'}), 'Pillar of Light': ((633965, 2, 'Weapon', 'Quarterstaffs', 6, 0), 'Searing Light — 1 Charges (Recharged/Day:1)', 'Searing LightSearing LightCaster level: 5Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)', 'https://ddowiki.com/index.php?title=Item:Pillar_of_Light&oldid=633965', {'category': 'Searing Light clicky items', 'caster_level': 5, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1, 'printed_ml': '2', 'ml_category': 'Minimum level 2 weapons'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown Searing Light host")
            identity, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Searing Light activation")
            grant = dict(name="Searing Light clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_shard_trinket":
            variants = {'Shard Trinket of Greater Restoration': (634618, 'Greater Restoration', 'Greater Restoration  — 20 Charges', 'Greater Restoration Greater Restoration Caster level: 15Charges: 20 — 20 Charges', 'https://ddowiki.com/index.php?title=Item:Shard_Trinket_of_Greater_Restoration&oldid=634618', {'category': 'Greater Restoration clicky items', 'caster_level': 15, 'charges': 20, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This trinket periodically casts greater restoration.'}), 'Shard Trinket of Mass Hold Person': (634619, 'Hold Person, Mass', 'Hold Person, Mass  — 10 Charges', 'Hold Person, Mass Hold Person, Mass Caster level: 15Charges: 10 — 10 Charges', 'https://ddowiki.com/index.php?title=Item:Shard_Trinket_of_Mass_Hold_Person&oldid=634619', {'category': 'Hold Person, Mass clicky items', 'caster_level': 15, 'charges': 10, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This trinket periodically casts mass hold person.'}), 'Shard Trinket of Mass Protection Elements': (634620, 'Protection from Elements, Mass', 'Protection from Elements, Mass  — 20 Charges', 'Protection from Elements, Mass Protection from Elements, Mass Caster level: 15Charges: 20 — 20 Charges', 'https://ddowiki.com/index.php?title=Item:Shard_Trinket_of_Mass_Protection_Elements&oldid=634620', {'category': 'Protection from Elements, Mass clicky items', 'caster_level': 15, 'charges': 20, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This trinket periodically casts mass protection elements.'}), 'Shard Trinket of Summon Monster VII': (634622, 'Summon Monster VII', 'Summon Monster VII — 20 Charges', 'Summon Monster VIISummon Monster VIICaster level: 15Charges: 20 — 20 Charges', 'https://ddowiki.com/index.php?title=Item:Shard_Trinket_of_Summon_Monster_VII&oldid=634622', {'category': 'Summon Monster VII clicky items', 'caster_level': 15, 'charges': 20, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This trinket periodically casts summon monster VII.'}), 'Shard Trinket of Sunburst': (714703, 'Sunburst', 'Sunburst — 20 Charges', 'SunburstSunburstCaster level: 13Charges: 20 — 20 Charges', 'https://ddowiki.com/index.php?title=Item:Shard_Trinket_of_Sunburst&oldid=714703', {'category': 'Sunburst clicky items', 'caster_level': 13, 'charges': 20, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This trinket periodically casts sunburst.'}), 'Medium Shard Trinket': (714702, 'Cure Critical Wounds, Mass', 'Cure Critical Wounds, Mass  — 20 Charges', 'Cure Critical Wounds, Mass Cure Critical Wounds, Mass Caster level: 16Charges: 20 — 20 Charges', 'https://ddowiki.com/index.php?title=Item:Medium_Shard_Trinket&oldid=714702', {'category': 'Cure Critical Wounds, Mass clicky items', 'caster_level': 16, 'charges': 20, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This trinket periodically casts mass cure critical wounds.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown shard trinket")
            rev, spell, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, 1, "Trinket", "Trinket items", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact shard trinket activation")
            grant = dict(name=spell+" clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_lost_seekers_activations":
            # The staff has three charges but explicitly recharges one per day.
            variants = {'Goggles of Grabbing': ((631179, 3, 'Goggles', 'Eye items', 0, 0), 'Hold Person', 'Hold Person — 1 Charges', 'Hold PersonHold PersonCaster level: 3Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Goggles_of_Grabbing&oldid=631179', {'category': 'Hold Person clicky items', 'caster_level': 3, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': '3', 'ml_category': 'Minimum level 3 items', 'description': 'The Clan Tunnelworm Warden would sometimes use these goggles to halt a potential prisoner in their tracks, simply by staring them down.'}), 'Melt Wood Staff': ((633476, 2, 'Weapon', 'Quarterstaffs', 1, 0), "Melf's Acid Arrow", "Melf's Acid Arrow — 3 Charges (Recharged/Day:1)", "Melf's Acid ArrowMelf's Acid ArrowCaster level: 3Charges: 3 (1/day) — 3 Charges (Recharged/Day:1)", 'https://ddowiki.com/index.php?title=Item:Melt_Wood_Staff&oldid=633476', {'category': "Melf's Acid Arrow clicky items", 'caster_level': 3, 'charges': 3, 'uses_per_day': 1, 'printed_recharge_per_day': 1, 'printed_ml': '2', 'ml_category': 'Minimum level 2 weapons', 'description': 'The hollowed out gem embedded in this staff houses a small reservoir of acid, which refills very slowly. It was the favorite weapon of a notable Gnashtooth Kobold Shaman.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown Lost Seekers activation")
            identity, spell, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Lost Seekers activation")
            grant = dict(name=spell+" clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_web_jump":
            variants = {"Misery's Web": ((633504, 3, 'Trinket', 'Trinket items', 0, 0), 'Web', 'Web  — 1 Charges', 'Web Web Caster level: 3Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Misery%27s_Web&oldid=633504', {'category': 'Web clicky items', 'caster_level': 3, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': '3', 'ml_category': 'Minimum level 3 items', 'description': 'Created from fine silk of the great Black Widow queen, Misery. This trinket projects thick strands of spider silk at a target.'}), "Morah's Belt": ((633529, 18, 'Belt', 'Waist items', 0, 0), 'Jump', 'Jump — 3 Charges', 'JumpJumpCaster level: 15Charges: 3 (3/day) — 3 Charges', 'https://ddowiki.com/index.php?title=Item:Morah%27s_Belt&oldid=633529', {'category': 'Jump clicky items', 'caster_level': 15, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '18', 'ml_category': 'Minimum level 18 items', 'description': 'This thin leather belt is braided with scarves of many different colors. It was worn by the famous street performer Morah when she disappeared through a portal to Shavarath.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown Web or Jump activation")
            identity, spell, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Web or Jump activation")
            grant = dict(name=spell+" clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_doom_fireball":
            # Preserve the necklace's explicit depletion description; never infer a daily recharge.
            variants = {'Morningstar of the Heretic': ((633584, 2, 'Weapon', 'Morningstars', 2, 0), 'Doom', 'Doom — 3 Charges', 'DoomDoomCaster level: 1Charges: 3 (3/day) — 3 Charges', 'https://ddowiki.com/index.php?title=Item:Morningstar_of_the_Heretic&oldid=633584', {'category': 'Doom clicky items', 'caster_level': 1, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '2', 'ml_category': 'Minimum level 2 weapons', 'description': 'This morningstar was wielded by a once-great Cardinal of the Silver Flame, who was disgraced after his dealings with the Lords of Dust were exposed.'}), 'Necklace of Fireballs': ((633666, 5, 'Necklace', 'Neck items', 0, 0), 'Fireball', 'Fireball — 5 Charges', 'FireballFireballCaster level: 5Charges: 5 — 5 Charges', 'https://ddowiki.com/index.php?title=Item:Necklace_of_Fireballs&oldid=633666', {'category': 'Fireball clicky items', 'caster_level': 5, 'charges': 5, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': '5', 'ml_category': 'Minimum level 5 items', 'description': 'A golden Necklace with a number of fiery red gems. The necklace will crumble into dust when the last charge is expended.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown Doom or Fireball activation")
            identity, spell, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Doom or Fireball activation")
            grant = dict(name=spell+" clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_slumber_protection":
            # These are explicit manual activations, not passive guards.
            variants = {"Night Hag's Heartstone": ((633716, 12, 'Trinket', 'Trinket items', 0, 0), 'Deep Slumber', 'Deep Slumber — 5 Charges', 'Deep SlumberDeep SlumberCaster level: 5Charges: 5 (5/day) — 5 Charges', 'https://ddowiki.com/index.php?title=Item:Night_Hag%27s_Heartstone&oldid=633716', {'category': 'Deep Slumber clicky items', 'caster_level': 5, 'charges': 5, 'uses_per_day': 5, 'printed_recharge_per_day': None, 'printed_ml': '12', 'ml_category': 'Minimum level 12 items', 'description': "The night hags of Droaam carry these vile gems with them wherever they go, which allow them to enter the dreams of others. This particular specimen can exhaust the wearer's foes, putting them to sleep or damaging their minds with terrible nightmares."}), 'Nightforge Darkhelm': ((633722, 9, 'Helm', 'Head items', 0, 0), 'Protection from Evil', 'Protection from Evil  — 3 Charges', 'Protection from Evil Protection from Evil Caster level: 1Charges: 3 (3/day) — 3 Charges', 'https://ddowiki.com/index.php?title=Item:Nightforge_Darkhelm&oldid=633722', {'category': 'Protection from Evil clicky items', 'caster_level': 1, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '9', 'ml_category': 'Minimum level 9 items', 'description': 'The final piece of the armor worn by the most celebrated of the Duergar, the Darkhelm protects its wearer from mental attack.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown Slumber or Protection activation")
            identity, spell, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Slumber or Protection activation")
            grant = dict(name=spell+" clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_penny_whistle":
            label = 'Summon Monster III — 5 Charges'
            tip = 'Summon Monster IIISummon Monster IIICaster level: 5Charges: 5 (5/day) — 5 Charges'
            fields = {'category': 'Summon Monster III clicky items', 'caster_level': 5, 'charges': 5, 'uses_per_day': 5, 'printed_recharge_per_day': None, 'printed_ml': '9', 'ml_category': 'Minimum level 9 items', 'description': 'A pennywhistle stamped out of cheap tin.'}
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ('Penny Whistle', 633912, 9, 'Trinket', 'Trinket items', 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != 'https://ddowiki.com/index.php?title=Item:Penny_Whistle&oldid=633912'
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Penny Whistle activation")
            grant = dict(name="Summon Monster III clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_dagger24_staff_activation":
            # The Dagger's nested upgrades and Staff's time regeneration are
            # explicit printed context; no new passive score is introduced.
            variants = {'Epic Ornamented Dagger (legacy) (level 24)': ({'ml': 24, 'slot': 'Weapon', 'type': 'Daggers', 'url': '/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_24)', 'revision': 742545}, ['Upgradeable - Tier 1', 'Spellcasting Implement +18', '+6 Enhancement Bonus', 'Concentration +17', 'Potency +72', 'Efficient Metamagic - Maximize II', 'Spell Lore VII', 'Lesser Maximize — 3 Charges'], 7, 0, 'Lesser MaximizeLesser MaximizeCaster level: 12Charges: 3 (3/day) — 3 Charges', {'name': 'Lesser Maximize clicky', 'type': 'Bool', 'value': 1}, {'printed_ml': '24', 'printed_weapon_type': 'Dagger / Piercing weapons', 'printed_damage': '2.50[1d4] + 5 Pierce, Magic', 'printed_critical': '19-20 / x2', 'printed_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Acquire, Exclusive', 'printed_location': 'Treasure of Crystal Cove, Turn in at Dusty Old Treasure of Crystal Cove', 'printed_description': 'A dagger set with precious gems, each of which are enchanted with spell-enhancing magic. Most likely it was seized from nobles by a band of pirates as part of their pillaging.', 'printed_tips': 'See also: Ornamented Dagger - Full table of the Ornamented Dagger line.\n\nTier 2\nTier 3', 'printed_adjacent_tooltips': ['Spellcasting Implement +18Spellcasting Implement +18: Passive: +18 Implement bonus to Universal Spell Power.', '+6 Enhancement Bonus+6 Enhancement Bonus: +6 enhancement bonus to attack and damage rolls.', 'Concentration +17Concentration +17: Passive: +17 Competence bonus to the Concentration skill.', 'Potency +72Potency +72: Passive: +72 Equipment bonus to each Spell Power.', 'Efficient Metamagic - Maximize IIEfficient Metamagic - Maximize II: The additional spell point cost for using the Maximize Metamagic feat is reduced by Expression error: Unrecognized punctuation character "[". SP.', 'Spell Lore VIISpell Lore VII: Passive: All of your spells gain a 7% Equipment bonus to their chance to critical hit.', 'Spell Lore VIISpell Lore VII: Passive: All of your spells gain a 7% Equipment bonus to their chance to critical hit. → Spell Lore VIIISpell Lore VIII: Passive: All of your spells gain a 8% Equipment bonus to their chance to critical hit.', 'Potency +72Potency +72: Passive: +72 Equipment bonus to each Spell Power. → Potency +76Potency +76: Passive: +76 Equipment bonus to each Spell Power.'], 'rank_categories': ['Minimum level 24 weapons', 'Binds to account', 'Binds on acquire', 'Exclusive', 'Steel items', 'Treasure of Crystal Cove reward items', 'Concentration +17 items', 'Potency 72 items', 'Efficient Metamagic - Maximize II items', 'Spell Lore VII items', 'Lesser Maximize clicky items', 'Spell Lore VIII items', 'Potency 76 items', 'Orange augment slot items', 'Weapons', 'Daggers', 'Piercing weapons', 'One-handed weapons', 'Simple weapons', 'Light weapons', 'Daggers (level 24)', 'Update 23 named items', 'Update 76 revamped named items', 'Treasure of Crystal Cove legacy reward items', 'Treasure of Crystal Cove epic items'], 'category': 'Lesser Maximize clicky items', 'caster_level': 12, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Epic_Ornamented_Dagger_(legacy)_(level_24)&oldid=742545', 'prior_metadata_revision': 671196, 'prior_typed_affix_receipt': {'affixes': [['Universal Spell Power', 'Implement', 18], ['Enhancement Bonus (Weapon)', 'Enhancement', 6], ['Concentration', 'Competence', 17], ['Potency', 'Equipment', 72], ['Spell Lore', 'Equipment', 7]], 'revid': 671196}, 'current_typed_affix_receipt': {'affixes': [['Universal Spell Power', 'Implement', 18], ['Enhancement Bonus (Weapon)', 'Enhancement', 6], ['Concentration', 'Competence', 17], ['Potency', 'Equipment', 72], ['Spell Lore', 'Equipment', 7]], 'revid': 742545}, 'prior_passive_receipt': {'name': 'Epic Ornamented Dagger (legacy) (level 24)', 'url': '/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_24)', 'ml': 24, 'slot': 'Weapon', 'type': 'Daggers', 'item_revision': 671196, 'lines': ['Upgradeable - Tier 1', 'Spellcasting Implement +18', '+6 Enhancement Bonus', 'Concentration +17', 'Potency +72', 'Efficient Metamagic - Maximize II', 'Spell Lore VII'], 'coordinates': [[1, 0, 0], [2, 1, 1], [3, 2, 2], [4, 3, 3], [5, 4, 4], [6, 5, 5]], 'metamagic_receipt': {'position': 5, 'rank': 2, 'discount_sp': 4, 'rules_revision': 741329, 'stated_bonus_type': None, 'separate_clicky_charges': 3}}, 'current_passive_receipt': {'name': 'Epic Ornamented Dagger (legacy) (level 24)', 'url': '/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_24)', 'ml': 24, 'slot': 'Weapon', 'type': 'Daggers', 'item_revision': 742545, 'lines': ['Upgradeable - Tier 1', 'Spellcasting Implement +18', '+6 Enhancement Bonus', 'Concentration +17', 'Potency +72', 'Efficient Metamagic - Maximize II', 'Spell Lore VII'], 'coordinates': [[1, 0, 0], [2, 1, 1], [3, 2, 2], [4, 3, 3], [5, 4, 4], [6, 5, 5]], 'metamagic_receipt': {'position': 5, 'rank': 2, 'discount_sp': 4, 'rules_revision': 741329, 'stated_bonus_type': None, 'separate_clicky_charges': 3}}, 'prior_affix_carrier_source': 'partial:item:passive:29d9f6f56d60e998992bf1b4e5a58d9970da28a205340cfdc6417682bdc514f0', 'current_affix_carrier_source': 'partial:item:passive:313c4c931088fb1e033be1dec6a3c4e0413c87613060ed2f419bed746bd97273', 'printed_upgrade_lines': ['Upgradeable - Tier 2', 'Spell Lore VII → Spell Lore VIII', 'Upgradeable - Tier 3', 'Potency +72 → Potency +76', 'Adds Orange\xa0Augment\xa0Slot'], 'metamagic_receipt': {'position': 5, 'rank': 2, 'discount_sp': 4, 'rules_revision': 741329, 'stated_bonus_type': None, 'separate_clicky_charges': 3}, 'prior_tier_receipt': 'Upgradeable - Tier,671196,/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_24),1,Untyped,24,Weapon,Daggers,Epic Ornamented Dagger (legacy) (level 24),671196,0,1,24,Daggers', 'current_tier_receipt': 'Upgradeable - Tier,742545,/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_24),1,Untyped,24,Weapon,Daggers,Epic Ornamented Dagger (legacy) (level 24),742545,0,1,24,Daggers'}), "Alarphon's Staff": ({'ml': 20, 'slot': 'Weapon', 'type': 'Quarterstaffs', 'url': '/page/Item:Alarphon%27s_Staff', 'revision': 741975}, ['Spellcasting Implement +18', '+6 Enhancement Bonus', 'Elemental Manipulation', 'Spell Lore VI', "Alarphon's Staff: Spell Selection — 25 Charges"], 4, 1, "Alarphon's Staff: Spell SelectionAlarphon's Staff: Spell SelectionCaster level: 20Charges: 25 (0/day) — 25 Charges", {'name': "Alarphon's Staff: Spell Selection clicky", 'type': 'Bool', 'value': 1}, {'printed_ml': '20', 'printed_weapon_type': 'Quarterstaff / Bludgeoning weapons', 'printed_damage': '3[1d6] + 6 Bludgeon, Magic', 'printed_critical': '20 / x2', 'printed_trait': 'Class Required: Wizard, Sorcerer, Bard', 'printed_umd': '0', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'Eveningstar, Turn in 15 Commendations: War Wizards', 'printed_description': 'This metal staff hums with power. Arcane runes are inscribed along its length. In the hands of an arcane caster, this staff is capable of casting a diverse array of offensive spells. Although this staff does not regain charges when you rest, it recharges automatically as time passes.', 'printed_tips': ['Class Required cannot be satisfied with UMD.', 'Spellcasting Implement does not display on Relton Traplo (War Wizard Trader) item description. Only after the item is created will it have an Spellcasting Implement shown.', 'The charges on this item recharge over time, not with rest.', 'In-quest, the spells regen at a rate of one charge every thirty seconds exactly, whilst not in use. This generally makes it possible, except in very intensive use, to use this spell selection variation of the spell exclusively and not bother taking the spell in a normal spell slot.', 'In each instance the damage done by this variation of the spell is 50% to 100% more powerful than the base damage of the normal spell. This can be further increased by any enhancements, feats & abilities that impact on wand damage.'], 'printed_adjacent_tooltips': ['Spellcasting Implement +18Spellcasting Implement +18: Passive: +18 Implement bonus to Universal Spell Power.', '+6 Enhancement Bonus+6 Enhancement Bonus: +6 enhancement bonus to attack and damage rolls.', 'Elemental ManipulationElemental Manipulation: This item provides a +90 Equipment bonus to your Acid, Cold, Electric, and Fire Spell Power.', 'Spell Lore VISpell Lore VI: Passive: All of your spells gain a 6% Equipment bonus to their chance to critical hit.'], 'rank_categories': ['Sentience accepting weapons', 'Minimum level 20 weapons', 'Binds to character', 'Binds on acquire', 'Magesteel items', 'Commendation: War Wizards reward items', 'Eveningstar reward items', 'Elemental Manipulation items', 'Spell Lore VI items', "Alarphon's Staff: Spell Selection clicky items", 'Weapons', 'Quarterstaffs', 'Bludgeoning weapons', 'Two-handed weapons', 'Simple weapons', 'Quarterstaffs (level 20)'], 'category': "Alarphon's Staff: Spell Selection clicky items", 'caster_level': 20, 'charges': 25, 'uses_per_day': 0, 'printed_recharge_per_day': None, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Alarphon%27s_Staff&oldid=741975', 'prior_metadata_revision': 688154, 'prior_typed_affix_receipt': {'affixes': [['Universal Spell Power', 'Implement', 18], ['Enhancement Bonus (Weapon)', 'Enhancement', 6], ['Spell Lore', 'Equipment', 6]], 'revid': 688154}, 'current_typed_affix_receipt': {'affixes': [['Universal Spell Power', 'Implement', 18], ['Enhancement Bonus (Weapon)', 'Enhancement', 6], ['Spell Lore', 'Equipment', 6]], 'revid': 741975}, 'prior_passive_receipt': {'name': "Alarphon's Staff", 'url': '/page/Item:Alarphon%27s_Staff', 'ml': 20, 'type': 'Quarterstaffs', 'slot': 'Weapon', 'item_revision': 688154, 'lines': ['Spellcasting Implement +18', '+6 Enhancement Bonus', 'Elemental Manipulation +90', 'Spell Lore VI'], 'damage_bonus': 6, 'coordinates': [[0, 0, 0], [1, 1, 1], [3, 2, 3]]}, 'current_passive_receipt': {'name': "Alarphon's Staff", 'url': '/page/Item:Alarphon%27s_Staff', 'ml': 20, 'type': 'Quarterstaffs', 'slot': 'Weapon', 'item_revision': 741975, 'lines': ['Spellcasting Implement +18', '+6 Enhancement Bonus', 'Elemental Manipulation', 'Spell Lore VI'], 'damage_bonus': 6, 'coordinates': [[0, 0, 0], [1, 1, 1], [3, 2, 3]]}, 'prior_affix_carrier_source': 'partial:item:passive:388c591d883e4c75b852646eba9ca99e05110cdc56ac0a99a8956d22240b1930', 'current_affix_carrier_source': 'partial:item:passive:a26c1f6e1cc6450d2a8ac7b768c16cbaaa09b9091c66b0f49f15306f22d189af', 'prior_elemental_occurrence': {'table': 'direct_item_literal_flags', 'position': 2, 'raw': 0, 'kind': 'presence', 'printed': 'Elemental Manipulation', 'tooltip': 'Elemental ManipulationElemental Manipulation: This item provides a +90 Equipment bonus to your Acid, Cold, Electric, and Fire Spell Power.'}, 'prior_flag_receipt': {'ml': 20, 'slot': 'Weapon', 'type': 'Quarterstaffs', 'revision': 688154, 'url': '/page/Item:Alarphon%27s_Staff', 'lines': [None, None, 'Elemental Manipulation'], 'tooltips': {'2': 'Elemental ManipulationElemental Manipulation: This item provides a +90 Equipment bonus to your Acid, Cold, Electric, and Fire Spell Power.'}, 'positions': [[2, 0]], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Alarphon%27s_Staff&oldid=688154'}, 'current_flag_receipt': {'ml': 20, 'slot': 'Weapon', 'type': 'Quarterstaffs', 'revision': 741975, 'url': '/page/Item:Alarphon%27s_Staff', 'lines': [None, None, 'Elemental Manipulation'], 'tooltips': {'2': 'Elemental ManipulationElemental Manipulation: This item provides a +90 Equipment bonus to your Acid, Cold, Electric, and Fire Spell Power.'}, 'positions': [[2, 0]], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Alarphon%27s_Staff&oldid=741975'}, 'prior_reward_pack_receipt': {'path': '/page/Item:Alarphon%27s_Staff', 'ml': 20, 'slot': 'Weapon', 'type': 'Quarterstaffs', 'metadata_revision': 688154, 'item_revision': 688154, 'group': 'War Wizards', 'group_revision': 730016, 'location': 'Eveningstar', 'commendations': 15}, 'current_reward_pack_receipt': {'path': '/page/Item:Alarphon%27s_Staff', 'ml': 20, 'slot': 'Weapon', 'type': 'Quarterstaffs', 'metadata_revision': 741975, 'item_revision': 741975, 'group': 'War Wizards', 'group_revision': 730016, 'location': 'Eveningstar', 'commendations': 15}, 'prior_reward_pack_source': '3d84d268674107ddd6bacda11511c531e0675e61695820793862eb769a61da08', 'current_reward_pack_source': '7518fe712754477c18a3a5e305b5c562b3f0dc8822aa615d97b5e793ee564a4a', 'url_source': 'wiki_receipt_path:21c392dcd4cb4f0d252c9caff3a1b250aaf7c6ee6f5ed8053ce3234134d97d54', 'printed_recharge_context': ['This metal staff hums with power. Arcane runes are inscribed along its length. In the hands of an arcane caster, this staff is capable of casting a diverse array of offensive spells. Although this staff does not regain charges when you rest, it recharges automatically as time passes.', 'The charges on this item recharge over time, not with rest.', 'In-quest, the spells regen at a rate of one charge every thirty seconds exactly, whilst not in use. This generally makes it possible, except in very intensive use, to use this spell selection variation of the spell exclusively and not bother taking the spell in a normal spell slot.']})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unexpected weapon activation")
            identity, exact_lines, position, raw_position, tooltip, grant, fields = expected
            if (any(proof[k] != v for k,v in identity.items())
                    or (pos, raw) != (position, raw_position) or lines != exact_lines
                    or observed.get("positions") != [[position, raw_position]]
                    or observed.get("tooltips") != {str(position): tooltip} or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["current_typed_affix_receipt"]
                    or item.get("affix_carrier_source") != fields["current_affix_carrier_source"]
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k,v in fields.items())):
                raise ValueError(f"{name}: changed exact legacy Dagger or Staff activation")
            if name == "Alarphon's Staff":
                reward = json.loads((SHARD/"reward_pack_hosts.json").read_text())[name]
                if (proof["occurrences"][:1] != [fields["prior_elemental_occurrence"]]
                        or _rows(SHARD/(DIRECT_FLAGS+".json"))[name] != fields["current_flag_receipt"]
                        or reward != fields["current_reward_pack_receipt"]
                        or item.get("reward_pack_source") != fields["current_reward_pack_source"]
                        or item.get("url_source") != fields["url_source"]):
                    raise ValueError(f"{name}: changed separate Elemental Manipulation or reward owner")
            elif fields["current_tier_receipt"] not in (SHARD / "cove_tier_labels.csv").read_text().splitlines():
                raise ValueError(f"{name}: changed separate legacy tier receipt")
            from src import wiki_affix_carriers as C
            passive = _rows(SHARD / "passive_item_prefix_rows.json")[name]
            if passive != fields["current_passive_receipt"]:
                raise ValueError(f"{name}: changed separate passive prefix")
            supplied = dict(item, affixes=[*out, grant])
            token, _ = C.passive_item_carrier(supplied, fields["current_typed_affix_receipt"], passive)
            if token != item["affix_carrier_source"] or grant in out:
                raise ValueError(f"{name}: duplicate or changed separate carrier")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_crown_dagger_activation":
            # Keep Crownblade Radiance and seal separate; legacy dagger's
            # clicky is distinct from the passive rank and nested upgrade stages.
            variants = {'Reflection of the Crownblade': ({'ml': 33, 'slot': 'Weapon', 'type': 'Long Swords', 'url': '/page/Item:Reflection_of_the_Crownblade', 'revision': 744104}, ['Spellcasting Implement +33', '+15 Enhancement Bonus', 'Felling the Oak', 'Legendary Radiance', 'Quality Devotion +40', 'Sealed in Fire', "The Crownblade's Blessing — 1 Charges (Recharged/Day:1)", 'Orange\xa0Augment\xa0Slot', 'Purple\xa0Augment\xa0Slot'], 1, "The Crownblade's BlessingThe Crownblade's BlessingCaster level: 30Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)", {'name': "The Crownblade's Blessing clicky", 'type': 'Bool', 'value': 1}, {'printed_ml': '33', 'printed_weapon_type': 'Long Sword / Slashing weapons', 'printed_damage': '5.60[1d8+3] + 15 Slash, Magic', 'printed_critical': '19-20 / x2', 'printed_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Character\xa0on Acquire, Exclusive', 'printed_location': 'Ritual Table, Turn in\nLegendary Echo of the Crownblade\n120 Barrier Fragments\nSigil of the Crownblade', 'printed_description': "This reflection of the legendary Crownblade has been imbued with the Ritual's power, but refutes its corruption, turning it to its own purposes.", 'printed_tips': '', 'printed_adjacent_tooltips': ['Spellcasting Implement +33Spellcasting Implement +33: Passive: +33 Implement bonus to Universal Spell Power.', '+15 Enhancement Bonus+15 Enhancement Bonus: +15 enhancement bonus to attack and damage rolls.', 'Felling the OakFelling the Oak: On a natural 20 that is confirmed as a critical hit, this weapon will trip your opponent, forcing them to fall prone. There is no save against this effect.', 'Legendary RadianceLegendary Radiance: Attacks and offensive spells have a chance to blind enemies with Light damage.', 'Quality Devotion +40Quality Devotion +40: Passive: +40 Quality bonus to Positive (Healing) Spell Power.', 'Sealed in FireSealed in Fire: This weapon burns with a sealed power. It can have its power unsealed at the Ritual Table, adding one effect. Attempting to add another will remove the original.Effect options: Legendary AffirmationLegendary Affirmation: Your attacks and offensive spells have a chance to grant you 1,000 Temporary HP. •\xa0Legendary AshLegendary Ash: Your attacks and offensive spells have a chance to reduce enemy Magical Resistance Rating and Universal Spell Power. •\xa0Legendary DustLegendary Dust: Your attacks and offensive spells have a chance to reduce enemy Physical Resistance Rating and Positive Healing Amplification. •\xa0Legendary OozeLegendary Ooze: Your attacks and offensive spells have a chance to reduce enemy Physical and Magical Resistance Rating and summon oozes to your aid.(Note: Exactly which sort of ooze is summoned depends on what item this enchantment is found on.) •\xa0Legendary SaltLegendary Salt: Your attacks and offensive spells have a chance to significantly slow your enemies. •\xa0Legendary VacuumLegendary Vacuum: Your Attacks and offensive spells have a chance to inflict multiple stacks of Vulnerable.'], 'rank_categories': ['Sentience accepting weapons', 'Minimum level 33 weapons', 'Binds to character', 'Binds on acquire', 'Exclusive', 'Steel items', 'Ritual Table reward items', 'Felling the Oak items', 'Legendary Radiance items', 'Quality Devotion 40 items', 'Legendary Affirmation items', 'Legendary Ash items', 'Legendary Dust items', 'Legendary Ooze items', 'Legendary Salt items', 'Legendary Vacuum items', 'Sealed in Fire items', "The Crownblade's Blessing clicky items", 'Orange augment slot items', 'Purple augment slot items', 'Weapons', 'Long Swords', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Long Swords (level 33)', 'Update 69 named items', 'Reflections of the Blades items'], 'category': "The Crownblade's Blessing clicky items", 'caster_level': 30, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1, 'printed_upgrade': 'Ritual Table', 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Reflection_of_the_Crownblade&oldid=744104', 'prior_metadata_revision': 634178, 'prior_typed_affix_receipt': {'affixes': [['Universal Spell Power', 'Implement', 33], ['Enhancement Bonus (Weapon)', 'Enhancement', 15], ['Felling the Oak', 'Bool', 1], ['Positive Spell Power', 'Quality', 40]], 'revid': 634178}, 'current_typed_affix_receipt': {'affixes': [['Universal Spell Power', 'Implement', 33], ['Enhancement Bonus (Weapon)', 'Enhancement', 15], ['Felling the Oak', 'Bool', 1], ['Positive Spell Power', 'Quality', 40]], 'revid': 744104}, 'prior_passive_receipt': {'name': 'Reflection of the Crownblade', 'url': '/page/Item:Reflection_of_the_Crownblade', 'ml': 33, 'slot': 'Weapon', 'type': 'Long Swords', 'item_revision': 634178, 'lines': ['Spellcasting Implement +33', '+15 Enhancement Bonus', 'Felling the Oak', 'Legendary Radiance', 'Quality Devotion +40'], 'coordinates': [[0, 0, 0], [1, 1, 1], [2, 2, 2], [4, 3, 4]]}, 'current_passive_receipt': {'name': 'Reflection of the Crownblade', 'url': '/page/Item:Reflection_of_the_Crownblade', 'ml': 33, 'slot': 'Weapon', 'type': 'Long Swords', 'item_revision': 744104, 'lines': ['Spellcasting Implement +33', '+15 Enhancement Bonus', 'Felling the Oak', 'Legendary Radiance', 'Quality Devotion +40'], 'coordinates': [[0, 0, 0], [1, 1, 1], [2, 2, 2], [4, 3, 4]]}, 'prior_affix_carrier_source': 'partial:item:passive:8b761000f02c1bb8f2abe03f1d26fdd39fab65b742be691f7a2f117afd28a423', 'current_affix_carrier_source': 'partial:item:passive:998d7ae6409c14df96f07cd1ed8f022801fb47214c6604245c096125ad459d28', 'prior_radiance_occurrence': {'raw': 0, 'table': 'passive_item_prefix_rows', 'position': 3, 'printed': 'Legendary Radiance', 'kind': 'presence'}, 'seal_source': 601290, 'socket_source': 'wiki_tail', 'url_source': 'wiki_receipt_path:74bee7185dad8a3dc9fa30cf51a7604be49d1e64ecb7da0e0527dda623ab9f60'}), 'Epic Ornamented Dagger (legacy) (level 20)': ({'ml': 20, 'slot': 'Weapon', 'type': 'Daggers', 'url': '/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_20)', 'revision': 742544}, ['Upgradeable - Tier 1', 'Spellcasting Implement +15', '+5 Enhancement Bonus', 'Concentration +15', 'Potency +48', 'Efficient Metamagic - Maximize II', 'Lesser Maximize — 3 Charges'], 0, 'Lesser MaximizeLesser MaximizeCaster level: 12Charges: 3 (3/day) — 3 Charges', {'name': 'Lesser Maximize clicky', 'type': 'Bool', 'value': 1}, {'printed_ml': '20', 'printed_weapon_type': 'Dagger / Piercing weapons', 'printed_damage': '2[1d4] + 5 Pierce, Magic', 'printed_critical': '19-20 / x2', 'printed_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Bound to Account\xa0on Acquire, Exclusive', 'printed_location': 'Treasure of Crystal Cove, Turn in at Dusty Old Treasure of Crystal Cove', 'printed_description': 'A dagger set with precious gems, each of which are enchanted with spell-enhancing magic. Most likely it was seized from nobles by a band of pirates as part of their pillaging.', 'printed_tips': 'See also: Ornamented Dagger - Full table of the Ornamented Dagger line.\n\nTier 2\nTier 3', 'printed_adjacent_tooltips': ['Spellcasting Implement +15Spellcasting Implement +15: Passive: +15 Implement bonus to Universal Spell Power.', '+5 Enhancement Bonus+5 Enhancement Bonus: +5 enhancement bonus to attack and damage rolls.', 'Concentration +15Concentration +15: Passive: +15 Competence bonus to the Concentration skill.', 'Potency +48Potency +48: Passive: +48 Equipment bonus to each Spell Power.', 'Efficient Metamagic - Maximize IIEfficient Metamagic - Maximize II: The additional spell point cost for using the Maximize Metamagic feat is reduced by Expression error: Unrecognized punctuation character "[". SP.', 'Adds Spell Lore IIISpell Lore III: Passive: All of your spells gain a 3% Equipment bonus to their chance to critical hit.', 'Potency +48Potency +48: Passive: +48 Equipment bonus to each Spell Power. becomes Potency +52Potency +52: Passive: +52 Equipment bonus to each Spell Power.'], 'rank_categories': ['Minimum level 20 weapons', 'Binds to account', 'Binds on acquire', 'Exclusive', 'Steel items', 'Treasure of Crystal Cove reward items', 'Concentration +15 items', 'Potency 48 items', 'Efficient Metamagic - Maximize II items', 'Lesser Maximize clicky items', 'Spell Lore III items', 'Yellow augment slot items', 'Potency 52 items', 'Weapons', 'Daggers', 'Piercing weapons', 'One-handed weapons', 'Simple weapons', 'Light weapons', 'Daggers (level 20)', 'Update 9 named items', 'Update 76 revamped named items', 'Treasure of Crystal Cove legacy reward items', 'Treasure of Crystal Cove epic items'], 'category': 'Lesser Maximize clicky items', 'caster_level': 12, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_upgrade': 'Treasure of Crystal Cove', 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Epic_Ornamented_Dagger_(legacy)_(level_20)&oldid=742544', 'prior_metadata_revision': 671181, 'prior_typed_affix_receipt': {'affixes': [['Universal Spell Power', 'Implement', 15], ['Enhancement Bonus (Weapon)', 'Enhancement', 5], ['Concentration', 'Competence', 15], ['Potency', 'Equipment', 48]], 'revid': 671181}, 'current_typed_affix_receipt': {'affixes': [['Universal Spell Power', 'Implement', 15], ['Enhancement Bonus (Weapon)', 'Enhancement', 5], ['Concentration', 'Competence', 15], ['Potency', 'Equipment', 48]], 'revid': 742544}, 'prior_passive_receipt': {'name': 'Epic Ornamented Dagger (legacy) (level 20)', 'url': '/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_20)', 'ml': 20, 'slot': 'Weapon', 'type': 'Daggers', 'item_revision': 671181, 'lines': ['Upgradeable - Tier 1', 'Spellcasting Implement +15', '+5 Enhancement Bonus', 'Concentration +15', 'Potency +48', 'Efficient Metamagic - Maximize II'], 'coordinates': [[1, 0, 0], [2, 1, 1], [3, 2, 2], [4, 3, 3], [5, 4, 4]], 'metamagic_receipt': {'position': 5, 'rank': 2, 'discount_sp': 4, 'rules_revision': 741329, 'stated_bonus_type': None, 'separate_clicky_charges': 3}}, 'current_passive_receipt': {'name': 'Epic Ornamented Dagger (legacy) (level 20)', 'url': '/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_20)', 'ml': 20, 'slot': 'Weapon', 'type': 'Daggers', 'item_revision': 742544, 'lines': ['Upgradeable - Tier 1', 'Spellcasting Implement +15', '+5 Enhancement Bonus', 'Concentration +15', 'Potency +48', 'Efficient Metamagic - Maximize II'], 'coordinates': [[1, 0, 0], [2, 1, 1], [3, 2, 2], [4, 3, 3], [5, 4, 4]], 'metamagic_receipt': {'position': 5, 'rank': 2, 'discount_sp': 4, 'rules_revision': 741329, 'stated_bonus_type': None, 'separate_clicky_charges': 3}}, 'prior_affix_carrier_source': 'partial:item:passive:2389b123315f2e924f507590fba309c109886df5ef3b0a329dc9f3e1ee44f977', 'current_affix_carrier_source': 'partial:item:passive:a4bb0b671d1635fa959a32ad13ab513534c10ec83e575eda8ce4f55677380570', 'printed_upgrade_lines': ['Upgradeable - Tier 2', 'Adds Spell Lore III', 'Upgradeable - Tier 3', 'Adds Yellow\xa0Augment\xa0Slot', 'Potency +48 becomes Potency +52'], 'metamagic_receipt': {'position': 5, 'rank': 2, 'discount_sp': 4, 'rules_revision': 741329, 'stated_bonus_type': None, 'separate_clicky_charges': 3}, 'prior_tier_receipt': 'Upgradeable - Tier,671181,/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_20),1,Untyped,20,Weapon,Daggers,Epic Ornamented Dagger (legacy) (level 20),671181,0,1,20,Daggers', 'current_tier_receipt': 'Upgradeable - Tier,742544,/page/Item:Epic_Ornamented_Dagger_(legacy)_(level_20),1,Untyped,20,Weapon,Daggers,Epic Ornamented Dagger (legacy) (level 20),742544,0,1,20,Daggers'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unexpected weapon activation")
            identity, exact_lines, raw_position, tooltip, grant, fields = expected
            if (any(proof[k] != v for k,v in identity.items())
                    or (pos, raw) != (6, raw_position) or lines != exact_lines
                    or observed.get("positions") != [[6, raw_position]] or observed.get("tooltips") != {"6": tooltip}
                    or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["current_typed_affix_receipt"]
                    or item.get("affix_carrier_source") != fields["current_affix_carrier_source"]
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k,v in fields.items())):
                raise ValueError(f"{name}: changed exact separate Crownblade or dagger activation")
            if name == "Reflection of the Crownblade":
                if (proof["occurrences"][:1] != [fields["prior_radiance_occurrence"]]
                        or any(item.get(k) != fields[k] for k in ("seal_source", "socket_source", "url_source"))):
                    raise ValueError(f"{name}: changed separate Radiance, seal or sockets")
            elif fields["current_tier_receipt"] not in (SHARD / "cove_tier_labels.csv").read_text().splitlines():
                raise ValueError(f"{name}: changed separate legacy tier receipt")
            from src import wiki_affix_carriers as C
            passive = _rows(SHARD / "passive_item_prefix_rows.json")[name]
            if passive != fields["current_passive_receipt"]:
                raise ValueError(f"{name}: changed separate passive prefix")
            supplied = dict(item, affixes=[*out, grant])
            token, _ = C.passive_item_carrier(supplied, fields["current_typed_affix_receipt"], passive)
            if token != item["affix_carrier_source"] or grant in out:
                raise ValueError(f"{name}: duplicate or changed separate carrier")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_epic_unkor_jerky":
            # Independently rebind the previous passive, Vorpal and Bleeding owners.
            identity, exact_lines, tooltip, grant, fields = ({'ml': 20, 'slot': 'Weapon', 'type': 'Battle Axes', 'url': '/page/Item:Epic_Unkor%27s_Cleaver', 'revision': 741929}, ['+6 Enhancement Bonus', 'Keen', 'Improved Vorpal', 'Bleeding 4', 'Fracturing 4', 'Limb Chopper', 'Jerky — 1 Charges', 'Red\xa0Augment\xa0Slot', "Epic Windlasher's Ferocity"], 'JerkyJerkyCaster level: 10Charges: 1 (1/day) — 1 Charges', {'name': 'Jerky clicky', 'type': 'Bool', 'value': 1}, {'printed_ml': '20', 'printed_weapon_type': 'Battle Axe / Slashing weapons', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': "Epic version of Unkor's Cleaver", 'printed_damage': '3.50[1d8] + 6 Slash, Magic', 'printed_critical': '19-20 / x3', 'printed_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_adjacent_tooltips': ['+6 Enhancement Bonus+6 Enhancement Bonus: +6 enhancement bonus to attack and damage rolls.', 'KeenKeen: Passive: The base critical threat range of this weapon is doubled. This does not stack with Improved Critical feat. Vorpal Strikes by this weapon also bypass all Fortification.', ' Improved Vorpal Improved Vorpal: Passive: +0.5[W] damage dice.On Vorpal Hit: If your target has fewer than 1500 Hit Points, they are instantly slain. If your target has above 1500 Hit Points, they take 150 damage.', 'Bleeding 4Bleeding 4: This weapon is wickedly curved, with spines and hooks meant to cause damage to those with flesh. This weapon does 4d84 to 32 bleeding damage to those that are vulnerable to it.', 'Fracturing 4Fracturing 4: This weapon is ideal for breaking bones and does 4d84 to 32 damage to targets that have skeletons or are made of bone.', "Limb ChopperLimb Chopper: This potent and feared ability allows the weapon to sever the limbs of those it strikes. On an attack roll of 20 which is confirmed as a critical hit, the weapon severs an opponent's limb from its body. Some creatures, including many aberrations and all oozes, have no limbs. Others, such as golems and undead creatures, are not affected by the loss of their limbs. Most other creatures, however, have their movement slowed 75% and attacks slowed by 50% when a limb is cut off.", "Epic Windlasher's FerocityEpic Windlasher's Ferocity: 2 Pieces Equipped:+10% Artifact bonus to Doublestrike and Doubleshot+10 Artifact bonus to Melee and Ranged Power"], 'printed_description': 'The blade on this enormous meat cleaver is pitted and scarred by use. Chunks of meat occasionally get stuck on the blade.', 'printed_tips': 'Loses its nonstandard damage mods when Epic Crafted.', 'rank_categories': ['Sentience accepting weapons', 'Minimum level 20 weapons', 'Epic weapons', 'Epic items', 'Binds to account', 'Binds on acquire', 'Steel items', 'Keen items', 'Improved Vorpal items', 'Bleeding 4 items', 'Fracturing 4 items', 'Limb Chopper items', 'Jerky clicky items', 'Red augment slot items', "Epic Windlasher's Ferocity set items", 'Weapons', 'Battle Axes', 'Slashing weapons', 'One-handed weapons', 'Martial weapons', 'Battle Axes (level 20)', 'Weapons with non-standard crit profiles', 'Sands of Menechtarun epic items'], 'category': 'Jerky clicky items', 'caster_level': 10, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Epic_Unkor%27s_Cleaver&oldid=741929', 'prior_metadata_revision': 645951, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 6], ['Keen', 'Bool', 1], ['Fracturing', 'Bool', 1], ['Limb Chopper', 'Bool', 1]], 'revid': 645951}, 'current_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 6], ['Keen', 'Bool', 1], ['Fracturing', 'Bool', 1], ['Limb Chopper', 'Bool', 1]], 'revid': 741929}, 'prior_passive_receipt': {'name': "Epic Unkor's Cleaver", 'url': '/page/Item:Epic_Unkor%27s_Cleaver', 'ml': 20, 'type': 'Battle Axes', 'slot': 'Weapon', 'item_revision': 645951, 'lines': ['+6 Enhancement Bonus', 'Keen'], 'coordinates': [[0, 0, 0], [1, 1, 1]]}, 'current_passive_receipt': {'name': "Epic Unkor's Cleaver", 'url': '/page/Item:Epic_Unkor%27s_Cleaver', 'ml': 20, 'type': 'Battle Axes', 'slot': 'Weapon', 'item_revision': 741929, 'lines': ['+6 Enhancement Bonus', 'Keen'], 'coordinates': [[0, 0, 0], [1, 1, 1]]}, 'prior_occurrence_receipt': {'name': "Epic Unkor's Cleaver", 'url': '/page/Item:Epic_Unkor%27s_Cleaver', 'ml': 20, 'slot': 'Weapon', 'type': 'Battle Axes', 'revision': 645951, 'prefix': ['+6 Enhancement Bonus', 'Keen', 'Improved Vorpal', 'Bleeding 4', 'Fracturing 4', 'Limb Chopper'], 'positions': [[4, 2, 0], [5, 3, 1]]}, 'current_occurrence_receipt': {'name': "Epic Unkor's Cleaver", 'url': '/page/Item:Epic_Unkor%27s_Cleaver', 'ml': 20, 'slot': 'Weapon', 'type': 'Battle Axes', 'revision': 741929, 'prefix': ['+6 Enhancement Bonus', 'Keen', 'Improved Vorpal', 'Bleeding 4', 'Fracturing 4', 'Limb Chopper'], 'positions': [[4, 2, 0], [5, 3, 1]]}, 'prior_affix_carrier_source': 'partial:item:passive:da450934af86e3e1bc423dcefb969b12ac1bd4045bc828d657f2852f585335b7', 'current_affix_carrier_source': 'partial:item:passive:68648667e184cb50d25445e05f7b7e6ce079c2cd1e70d4eeb7fef05f8c061748', 'prior_occurrence_source': '8aafb7653da87f9a7bbdf86a166c862f322ed0545dd6fecfe108d6bdbedf909c', 'current_occurrence_source': 'cf9413d72213816e7b2c7c4de3dec639660d1eb1ed2001bc4a92060876e43bf3', 'independent_fixed_rosters': {'fixed_vorpal_insight.csv': ["Improved Vorpal,670026,/page/Item:Epic_Unkor%27s_Cleaver,1,Bool,20,Weapon,Battle Axes,Epic Unkor's Cleaver,645951,2,1", "Improved Vorpal,670026,/page/Item:Epic_Unkor%27s_Cleaver,1,Bool,20,Weapon,Battle Axes,Epic Unkor's Cleaver,741929,2,1"], 'ranked_bleeding.csv': ["Bleeding,723746,/page/Item:Epic_Unkor%27s_Cleaver,4,20,Weapon,Battle Axes,Epic Unkor's Cleaver,645951,3,1", "Bleeding,723746,/page/Item:Epic_Unkor%27s_Cleaver,4,20,Weapon,Battle Axes,Epic Unkor's Cleaver,741929,3,1"]}, 'printed_socket': 'Red\xa0Augment\xa0Slot', 'printed_set': "Epic Windlasher's Ferocity"})
            if (name != "Epic Unkor's Cleaver" or any(proof[k] != v for k,v in identity.items())
                    or (pos, raw) != (6, 0) or lines != exact_lines or observed.get("positions") != [[6, 0]]
                    or observed.get("tooltips") != {"6": tooltip} or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["current_typed_affix_receipt"]
                    or item.get("affix_carrier_source") != fields["current_affix_carrier_source"]
                    or item.get("occurrence_source") != fields["current_occurrence_source"]
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k,v in fields.items())):
                raise ValueError(f"{name}: changed exact Epic Jerky receipt")
            from src import wiki_affix_carriers as C
            passive = _rows(SHARD / "passive_item_prefix_rows.json")[name]
            occurrence = C.item_occurrence_hosts()[name]
            if passive != fields["current_passive_receipt"] or occurrence != fields["current_occurrence_receipt"]:
                raise ValueError(f"{name}: changed separate prefix owners")
            if any(new not in (SHARD / filename).read_text().splitlines() for filename, (old,new) in fields["independent_fixed_rosters"].items()):
                raise ValueError(f"{name}: changed independent Vorpal or Bleeding receipt")
            supplied = dict(item, affixes=[grant])
            restored = C.restore_item_occurrences(supplied, fields["current_typed_affix_receipt"], occurrence)
            token, _ = C.passive_item_carrier(dict(supplied, affixes=restored), fields["current_typed_affix_receipt"], passive)
            if token != item["affix_carrier_source"] or grant in out:
                raise ValueError(f"{name}: changed passive ownership or duplicate activation")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_boots_activation":
            # Printed marker only: Waders' 0-charge bug must remain explicit.
            # Madstone's reactive proc and Stormreaver upgrade are separate.
            variants = {'Madstone Boots': ({'ml': 13, 'slot': 'Boots', 'type': 'Feet items', 'url': '/page/Item:Madstone_Boots', 'revision': 633358}, ['Dexterity +4', 'Potency +48', 'Striding +20%', 'Madstone Rage — 1 Charges', 'Hidden effect: Madstone Reaction', 'Upgradeable Item (Stormreaver)\nDexterity +4 → Dexterity +6\nPotency +48 → Potency +52\nStriding +20% → Striding +30%', 'Mythic Boot Boost +1 or +3', 'Possible Reaper bonuses (at most one of the following):'], 3, 'Madstone RageMadstone RageCaster level: 5Charges: 1 (1/day) — 1 Charges', {'name': 'Madstone Rage clicky', 'type': 'Bool', 'value': 1}, {'printed_ml': '13', 'printed_item_type': 'Clothing / Boots', 'printed_slot': 'Feet', 'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': "The Reaver's Fate, Raid Warded chest", 'printed_description': "Madstone was formed when a draconic counterspell aborted the casting of the Reaver's Bane, almost 40,000 years ago. Polished orbs of madstone have been carefully worked into these boots, imbuing them with chaotic and dangerous effects.", 'printed_tips': '', 'rank_categories': ['Minimum level 13 items', 'Binds to character', 'Binds on acquire', 'Leather items', "The Reaver's Fate loot", 'Dexterity +4 items', 'Potency 48 items', 'Striding +20% items', 'Madstone Rage clicky items', 'Dexterity +6 items', 'Potency 52 items', 'Striding +30% items', 'Upgradeable items', 'Mythic Boot Boost items', 'Generic Reaper Bonus items', 'Reaper Boots Enchantment items', 'Feet items'], 'printed_adjacent_tooltips': [' Dexterity +4 Dexterity +4: This item makes the wearer more nimble and dexterous, granting a +4 Enhancement bonus to Dexterity.', 'Potency +48Potency +48: Passive: +48 Equipment bonus to each Spell Power.', 'Striding +20%Striding +20%: This item makes you more fleet of foot, giving you a 20% Enhancement bonus your movement speed.', 'Hidden effect: Madstone ReactionMadstone Reaction: Characters wearing the Madstone Boots have a 10% chance of triggering Madstone Rage each time they are hit.This effect stacks with the Madstone Rage clicky.', 'Upgradeable Item (Stormreaver)Upgradeable Item (Stormreaver): This item could be upgraded if you found a Seal of the Stormreaver to combine it with. Bring this item to the Stormreaver Monument in Gianthold and combine it with a Seal of the Stormreaver to upgrade the item to a more powerful form.\n Dexterity +4 Dexterity +4: This item makes the wearer more nimble and dexterous, granting a +4 Enhancement bonus to Dexterity. →  Dexterity +6 Dexterity +6: This item makes the wearer more nimble and dexterous, granting a +6 Enhancement bonus to Dexterity.\nPotency +48Potency +48: Passive: +48 Equipment bonus to each Spell Power. → Potency +52Potency +52: Passive: +52 Equipment bonus to each Spell Power.\nStriding +20%Striding +20%: This item makes you more fleet of foot, giving you a 20% Enhancement bonus your movement speed. → Striding +30%Striding +30%: This item makes you more fleet of foot, giving you a 30% Enhancement bonus your movement speed.'], 'printed_conditional_reaper': ['Reaper Boots EnchantmentReaper Boots Enchantment: +5 Reaper Bonus to PRR/MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'category': 'Madstone Rage clicky items', 'caster_level': 5, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Madstone_Boots&oldid=633358', 'typed_item_receipt': {'affixes': [['Dexterity', 'Enhancement', 4], ['Potency', 'Equipment', 48]], 'revid': 633358}, 'affix_carrier_source': 'partial:lines:fe90edbd8f4622293b2a3e2860da87e6608464622ed98ecfbb6676a1939ee52a', 'fixed_raid_source': '6d1f982685879d7038295b9cde08cdf6b2914e6baa03d30310cc64ea906d3e06', 'printed_upgrade': 'Stormreaver Monument', 'ordered_category_receipt': {'name': 'Madstone Boots', 'url': '/page/Item:Madstone_Boots', 'ml': 13, 'printed_ml': '13', 'type': 'Feet items', 'slot': 'Boots', 'category_revision': 206368, 'item_revision': 633358, 'lines': ['Dexterity +4', 'Potency +48', 'Striding +20%', 'Madstone Rage — 1 Charges'], 'positions': [0, 1]}}), 'Legendary Warded Sewer Waders': ({'ml': 31, 'slot': 'Boots', 'type': 'Feet items', 'url': '/page/Item:Legendary_Warded_Sewer_Waders', 'revision': 633170}, ['Longstrider — 0 Charges', 'Proof Against Poison +11', 'Proof Against Disease +11', 'Quality Fortitude Save +3', 'Speed +30%', 'Green\xa0Augment\xa0Slot', 'Colorless\xa0Augment\xa0Slot', 'Mythic Boot Boost +1 or +3', 'Possible Reaper bonuses (at most one of the following):'], 0, 'LongstriderLongstriderCaster level: 5Charges: 0 — 0 Charges', {'name': 'Longstrider clicky', 'type': 'Bool', 'value': 1}, {'printed_ml': '31', 'printed_item_type': 'Clothing / Boots', 'printed_slot': 'Feet', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'Kill Ten Rats, end chest', 'printed_description': "These boots help the user ward off sicknesses one might acquire in the sewers. Given that they were dredged up from its depths without their user, they seem less effective at warding off the sewers' inhabitants.", 'printed_tips': 'Bug: Longstrider clicky is missing charges so it does not work.', 'rank_categories': ['Minimum level 31 items', 'Binds to account', 'Binds on acquire', 'Leather items', 'Kill Ten Rats loot', 'Longstrider clicky items', 'Proof Against Poison +11 items', 'Proof Against Disease +11 items', 'Quality Fortitude Save +3 items', 'Speed 30% items', 'Green augment slot items', 'Colorless augment slot items', 'Mythic Boot Boost items', 'Generic Reaper Bonus items', 'Reaper Boots Enchantment items', 'Game bugs', 'Feet items', 'Update 58 named items', 'Update 59 revamped named items'], 'printed_adjacent_tooltips': [' Proof Against Poison +11 Proof Against Poison +11: This item grants its wearer immunity to natural poisons. This item also grants a +11 Enhancement bonus to saving throws against magical poisons, and the wearer does not fail saving throws against them on a roll of a natural 1 (this renders the wearer immune to magical poisons with a DC of less than 12 + their Fortitude save).', ' Proof Against Disease +11 Proof Against Disease +11: This item grants its wearer immunity to natural diseases. This item also grants a +11 Enhancement bonus to saving throws against magical diseases, and the wearer does not fail saving throws against them on a roll of a natural 1 (this renders the wearer immune to magical diseases with a DC of less than 12 + their Fortitude save).', 'Quality Fortitude Save +3Quality Fortitude Save +3: This item gives a +3 Quality bonus to your Fortitude saves.', ' Speed +30% Speed +30%: +30% enhancement bonus to movement speed, 15% bonus to attack speed.'], 'printed_conditional_reaper': ['Reaper Boots EnchantmentReaper Boots Enchantment: +5 Reaper Bonus to PRR/MRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'category': 'Longstrider clicky items', 'caster_level': 5, 'charges': 0, 'uses_per_day': None, 'printed_recharge_per_day': None, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Legendary_Warded_Sewer_Waders&oldid=633170', 'typed_item_receipt': {'affixes': [['Fortitude Save', 'Quality', 3], ['Speed', 'Enhancement', 30]], 'revid': 633170}, 'affix_carrier_source': 'partial:item:occurrences', 'occurrence_source': 'ba3f6507fb8c2eb7eb1bc6fc7f0777524f0212e1e46f7aa794c8dfc96ea1c1b5', 'socket_source': 'wiki', 'item_occurrence_receipt': {'name': 'Legendary Warded Sewer Waders', 'url': '/page/Item:Legendary_Warded_Sewer_Waders', 'ml': 31, 'slot': 'Boots', 'type': 'Feet items', 'revision': 633170, 'prefix': ['Longstrider — 0 Charges', 'Proof Against Poison +11', 'Proof Against Disease +11', 'Quality Fortitude Save +3', 'Speed +30%'], 'positions': [[3, 0, 1], [4, 1, 2]]}, 'printed_socket_lines': ['Green\xa0Augment\xa0Slot', 'Colorless\xa0Augment\xa0Slot']})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: invalid exact boots activation")
            identity, exact_lines, position, tooltip, grant, fields = expected
            if (any(proof[k] != v for k, v in identity.items())
                    or (pos, raw) != (position, 0) or lines != exact_lines
                    or observed.get("positions") != [[position, 0]]
                    or observed.get("tooltips") != {str(pos): tooltip} or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_item_receipt"]
                    or item.get("affix_carrier_source") != fields["affix_carrier_source"]
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k,v in fields.items())):
                raise ValueError(f"{name}: changed exact boots activation, charges or qualifiers")
            from src import wiki_affix_carriers as C
            supplied = dict(item, affixes=[grant])
            if name == "Madstone Boots":
                carrier = C.ordered_numeric_hosts()[name]
                if carrier != fields["ordered_category_receipt"] or item.get("fixed_raid_source") != fields["fixed_raid_source"]:
                    raise ValueError(f"{name}: changed separate numeric or upgrade receipt")
                token, _ = C.ordered_numeric_carrier(supplied, fields["typed_item_receipt"], carrier)
                if token != item["affix_carrier_source"]:
                    raise ValueError(f"{name}: changed numeric ownership")
            else:
                carrier = C.item_occurrence_hosts()[name]
                if (carrier != fields["item_occurrence_receipt"] or item.get("occurrence_source") != fields["occurrence_source"]
                        or item.get("socket_source") != fields["socket_source"]):
                    raise ValueError(f"{name}: changed separate occurrence or socket ownership")
                C.restore_item_occurrences(supplied, fields["typed_item_receipt"], carrier)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal activation")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_madstone_historic_axe":
            # Preserve the stated Madstone description AND the Wiki's corrective tip.
            # The historic axe's fear immunity is owned by a separate roster.
            variants = {'Madstone Rod': ({'ml': 1, 'slot': 'Weapon', 'type': 'Clubs', 'url': '/page/Item:Madstone_Rod', 'revision': 743835}, ['+1 Enhancement Bonus', 'Dispel Madstone Effects — 50 Charges'], 'Dispel Madstone EffectsDispel Madstone EffectsCaster level: 3Charges: 50 — 50 Charges', {'name': 'Dispel Madstone Effects clicky', 'type': 'Bool', 'value': 1}, {'printed_ml': 'None', 'printed_weapon_type': 'Club / Bludgeoning weapons', 'printed_damage': '[1d6] + 1 Bludgeon, Magic', 'printed_critical': '20 / x2', 'printed_trait': 'Wizard, Sorcerer, Bard', 'printed_umd': '0', 'printed_binding': 'Unbound', 'printed_location': 'Gianthold Tor, At the end of each dragon fight', 'printed_description': 'Any arcane caster can activate this Rod to remove the deleterious effects of Madstone. This rod will crumble into dust when the final charge is used.', 'printed_tips': ['This item cannot be fed to sentient jewels.', "Official description is wrong. This rod does not remove Madstone rage. What it does: Clears any and all tiers of the Stormreavers Charge, this includes both deleterious (negative) and positive effects of the charge. So you will lose the spell point regeneration, health bonus, knockdown immunity, etc. It also removes the new madstone attraction de-buff. Due to this it's generally not worth using. Since if your character is too weak to survive the negative effects of the charges, you should simply stay away from the Stormreaver and easily avoid them in the first place."], 'rank_categories': ['No minimum level weapons', 'Unbound', 'Wood items', 'Gianthold Tor loot', 'Dispel Madstone Effects clicky items', 'Non-sentient food items', 'Weapons', 'Clubs', 'Bludgeoning weapons', 'One-handed weapons', 'Simple weapons', 'Clubs (no minimum level)'], 'printed_adjacent_tooltips': ['+1 Enhancement Bonus+1 Enhancement Bonus: +1 enhancement bonus to attack and damage rolls.'], 'category': 'Dispel Madstone Effects clicky items', 'caster_level': 3, 'charges': 50, 'uses_per_day': None, 'printed_recharge_per_day': None, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Madstone_Rod&oldid=743835', 'prior_metadata_revision': 633359, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 1]], 'revid': 633359}, 'current_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 1]], 'revid': 743835}, 'prior_affix_carrier_source': 'partial:category:0:0:c65f8e4d89268a785cb2ac936758792fd456e9cc315aac3e6e844d1838d8f47c', 'current_affix_carrier_source': 'partial:category:0:0:37c9fadf9b3609aac69573903396f91e4489ccffcee247a37854a380158361ee', 'prior_category_first_receipt': {'item': 'Madstone Rod', 'path': '/page/Item:Madstone_Rod', 'category': 'Clubs', 'category_revision': '671051', 'item_revision': '633359', 'ml': '1', 'line': '+1 Enhancement Bonus'}, 'current_category_first_receipt': {'item': 'Madstone Rod', 'path': '/page/Item:Madstone_Rod', 'category': 'Clubs', 'category_revision': '671051', 'item_revision': '743835', 'ml': '1', 'line': '+1 Enhancement Bonus'}, 'printed_consumption': 'This rod will crumble into dust when the final charge is used.'}), 'Great Axe of the Chained Soldier (historic)': ({'ml': 12, 'slot': 'Weapon', 'type': 'Great Axes', 'url': '/page/Item:Great_Axe_of_the_Chained_Soldier_(historic)', 'revision': 742886}, ['+5 Enhancement Bonus', 'Break Enchantment — 1 Charges', 'Immunity to Fear'], 'Break EnchantmentBreak EnchantmentCaster level: 12Charges: 1 (1/day) — 1 Charges', {'name': 'Break Enchantment clicky', 'type': 'Bool', 'value': 1}, {'printed_ml': '12', 'printed_weapon_type': 'Great Axe / Slashing weapons', 'printed_damage': '1d12 + 5 Slash, Magic', 'printed_critical': '20 / x3', 'printed_trait': 'None', 'printed_umd': 'No UMD needed', 'printed_binding': 'Unbound', 'printed_location': 'Gianthold Tor, White Dragon Chest', 'printed_description': 'The Ancient giants commanded legions of martial drow slaves. These enchanted arms fortified courage and resolve, and dissuaded the conscripts from flight.', 'printed_tips': '', 'rank_categories': ['History', 'Minimum level 12 weapons', 'Unbound', 'Steel items', 'Gianthold Tor loot', 'Break Enchantment clicky items', 'Immunity to Fear items', 'Weapons', 'Great Axes', 'Slashing weapons', 'Two-handed weapons', 'Martial weapons', 'Great Axes (level 12)'], 'printed_adjacent_tooltips': ['+5 Enhancement Bonus+5 Enhancement Bonus: +5 enhancement bonus to attack and damage rolls.', 'Immunity to FearImmunity to Fear: The wearer of this item is immune to all fear effects.'], 'category': 'Break Enchantment clicky items', 'caster_level': 12, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Great_Axe_of_the_Chained_Soldier_(historic)&oldid=742886', 'prior_metadata_revision': 631219, 'prior_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 5]], 'revid': 631219}, 'current_typed_affix_receipt': {'affixes': [['Enhancement Bonus (Weapon)', 'Enhancement', 5]], 'revid': 742886}, 'prior_affix_carrier_source': 'partial:item:first:8320ddfdda7afaafbce6f23815f9876434e97800622e6c307a4e29cb1bae53ee', 'current_affix_carrier_source': 'partial:item:first:3c6f1e9c710db9eb0fb2ee5189086fedf2a19bff66f9cdb78900e7f77770f4d6', 'prior_fear_receipt': 'Immunity to Fear,695061,/page/Item:Great_Axe_of_the_Chained_Soldier_(historic),12,12,Weapon,Great Axes,Great Axe of the Chained Soldier (historic),631219,2,1', 'current_fear_receipt': 'Immunity to Fear,695061,/page/Item:Great_Axe_of_the_Chained_Soldier_(historic),12,12,Weapon,Great Axes,Great Axe of the Chained Soldier (historic),742886,2,1'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact rod or historic axe")
            identity, exact_lines, tooltip, grant, fields = expected
            if (any(proof[k] != v for k, v in identity.items())
                    or (pos, raw) != (1, 0) or lines != exact_lines or observed.get("positions") != [[1, 0]]
                    or observed["tooltips"].get("1") != tooltip or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["current_typed_affix_receipt"]
                    or item.get("affix_carrier_source") != fields["current_affix_carrier_source"]
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact rod or historic axe source")
            from src import wiki_affix_carriers as C
            supplied = dict(item, affixes=[grant])
            if name == "Madstone Rod":
                import csv
                with (SHARD / "category_first_enhancements.csv").open(newline="") as stream:
                    rows = [row for row in csv.DictReader(stream) if row["item"] == name]
                if rows != [fields["current_category_first_receipt"]]:
                    raise ValueError(f"{name}: changed separate category enhancement receipt")
                token, _ = C.category_first_enhancement(supplied, fields["current_typed_affix_receipt"], rows[0])
            else:
                if fields["current_fear_receipt"] not in (SHARD / "fear_metalline.csv").read_text().splitlines():
                    raise ValueError(f"{name}: changed separate fear receipt")
                token, _ = C.individual_first_grant(supplied, fields["current_typed_affix_receipt"])
            if token != fields["current_affix_carrier_source"] or grant in out:
                raise ValueError(f"{name}: duplicate literal or changed enhancement owner")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_titan_roc":
            # Existing passive and suppressed/conditional fields stay separately owned.
            # Retain the charge capacity and daily recharge independently.
            variants = {"Gloves of Titan's Grip": ({'ml': 18, 'slot': 'Gloves', 'type': 'Hand items', 'url': '/page/Item:Gloves_of_Titan%27s_Grip', 'revision': 631143}, "Titan's Grip — 3 Charges (Recharged/Day:1)", "Titan's GripTitan's GripCaster level: 18Charges: 3 (1/day) — 3 Charges (Recharged/Day:1)", {'name': "Titan's Grip clicky", 'type': 'Bool', 'value': 1}, {'printed_ml': '18', 'printed_item_type': 'Clothing / Gloves', 'printed_slot': 'Hand', 'printed_binding': 'Bound to Account\xa0on Acquire, Exclusive', 'printed_location': 'The Mindsunder, Disc locked optional end chest, End reward', 'printed_description': 'A pair of rough, oversized leather gloves.', 'printed_tips': ["Titan's Grip clickie do not stack with Power Surge since they both grant a Psionic bonus.", 'Very fast cast time.', 'Unsuppressed: '], 'printed_upgrade': 'Suppressed Power', 'rank_categories': ['Minimum level 18 items', 'Binds to account', 'Binds on acquire', 'Exclusive', 'Gold items', 'The Mindsunder loot', "Titan's Grip clicky items", 'Strength +6 items', 'Reconstruction 84 items', 'Repair Lore V items', 'Repair Systems items', 'Binds to character', 'Suppressed Power items', 'Generic Reaper Bonus items', 'Reaper Gloves Enchantment items', 'Hand items'], 'printed_adjacent_tooltips': [' Strength +6 Strength +6: This item gives the wearer the power of Ogre Strength, granting a +6 Enhancement bonus to Strength.', 'Suppressed PowerSuppressed Power: This psionic item is powerful, but you sense that it has not unlocked all of its secrets to you at this time.\nAdds Reconstruction +84Reconstruction +84: Passive: +84 Equipment bonus to Repair and Rust Spell Power.\nAdds Repair Lore VRepair Lore V: Passive: Your Repair and Rust spells gain a 15% Equipment bonus to their chance to critical hit.\nAdds Repair SystemsRepair Systems: This item gradually repairs constructs and living constructs.\nBecomes Bound to Character\xa0on Acquire, Exclusive'], 'printed_conditional_reaper': ['Reaper Gloves EnchantmentReaper Gloves Enchantment: +1 Reaper Bonus to all skills and +3 PRR', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'category': "Titan's Grip clicky items", 'caster_level': 18, 'charges': 3, 'uses_per_day': 1, 'printed_recharge_per_day': 1, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Gloves_of_Titan%27s_Grip&oldid=631143', 'typed_item_receipt': {'affixes': [['Strength', 'Enhancement', 6]], 'revid': 631143}, 'existing_strength_occurrence': {'table': 'direct_item_passive_values', 'position': 1, 'raw': 1, 'kind': 'direct_passive', 'printed': 'Strength +6', 'tooltip': 'This item gives the wearer the power of Ogre Strength, granting a +6 Enhancement bonus to Strength.'}, 'printed_other_lines': ['Strength +6', 'Suppressed Power', 'Possible Reaper bonuses (at most one of the following):']}), 'Legendary Cape of the Roc': ({'ml': 30, 'slot': 'Cloak', 'type': 'Back items', 'url': '/page/Item:Legendary_Cape_of_the_Roc', 'revision': 631910}, "Roc's Strength — 5 Charges (Recharged/Day:5)", "Roc's StrengthRoc's StrengthCaster level: 8Charges: 5 (5/day) — 5 Charges (Recharged/Day:5)", {'name': "Roc's Strength clicky", 'type': 'Bool', 'value': 1}, {'printed_ml': '30', 'printed_item_type': 'Clothing / Cloak', 'printed_slot': 'Back', 'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'Legendary version of Epic Cape of the Roc', 'printed_description': 'This elaborate garment is decorated with images of black-feathered rocs, giant birds rumored to live in far-off lands.', 'printed_tips': '', 'rank_categories': ['Minimum level 30 items', 'Legendary items', 'Binds to account', 'Binds on acquire', 'Gold items', "Roc's Strength clicky items", 'Feather Falling items', 'Strength +13 items', 'Insightful Strength +6 items', 'Speed 30% items', 'Blue augment slot items', 'Green augment slot items', "Legendary Windlasher's Ferocity set items", 'Generic Reaper Bonus items', 'Reaper Cloak Enchantment items', 'Back items', 'Update 51 named items'], 'printed_adjacent_tooltips': ['Feather FallingFeather Falling: This item is engraved with feathers and bestows a powerful magical effect. Whenever the wearer begins to fall from any height, this effect slows the descent dramatically, causing the wearer to fall like a feather.', ' Strength +13 Strength +13: This item gives the wearer the power of Ogre Strength, granting a +13 Enhancement bonus to Strength.', 'Insightful Strength +6Insightful Strength +6: This item gives the wearer the power of Ogre Strength, granting a +6 Insight bonus to Strength.', ' Speed +30% Speed +30%: +30% enhancement bonus to movement speed, 15% bonus to attack speed.', "Legendary Windlasher's FerocityLegendary Windlasher's Ferocity: 2 Pieces Equipped:+15% Artifact bonus to Doublestrike and Doubleshot+15 Artifact bonus to Melee and Ranged Power"], 'printed_sockets': ['Blue\xa0Augment\xa0Slot', 'Green\xa0Augment\xa0Slot'], 'printed_conditional_reaper': ['Reaper Cloak EnchantmentReaper Cloak Enchantment: +1 Reaper Bonus to Dodge and Dodge Cap', 'Reaper Enchantment: PowerReaper Enchantment: Power: +3 Reaper Bonus to Melee, Ranged and Spell Power', 'Reaper Enchantment: Physical Resistance RatingReaper Enchantment: Physical Resistance Rating: +3 Reaper Bonus to Physical Resistance Rating', 'Reaper Enchantment: Magical Resistance RatingReaper Enchantment: Magical Resistance Rating: +3 Reaper Bonus to Magical Resistance Rating'], 'category': "Roc's Strength clicky items", 'caster_level': 8, 'charges': 5, 'uses_per_day': 5, 'printed_recharge_per_day': 5, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Legendary_Cape_of_the_Roc&oldid=631910', 'typed_item_receipt': {'affixes': [['Feather Falling', 'Bool', 1], ['Strength', 'Enhancement', 13], ['Strength', 'Insight', 6], ['Speed', 'Enhancement', 30]], 'revid': 631910}, 'existing_passive_prefix_receipt': {'name': 'Legendary Cape of the Roc', 'url': '/page/Item:Legendary_Cape_of_the_Roc', 'ml': 30, 'slot': 'Cloak', 'type': 'Back items', 'item_revision': 631910, 'lines': ["Roc's Strength — 5 Charges", 'Feather Falling', 'Strength +13', 'Insightful Strength +6', 'Speed +30%'], 'coordinates': [[1, 0, 1], [2, 1, 2], [3, 2, 3], [4, 3, 4]]}, 'affix_carrier_source': 'partial:item:passive:de688176a19eadb037e4041249e6557a3fcb12086e39b3653bff4a6b509bc32b', 'printed_other_lines': ['Feather Falling', 'Strength +13', 'Insightful Strength +6', 'Speed +30%', 'Blue\xa0Augment\xa0Slot', 'Green\xa0Augment\xa0Slot', "Legendary Windlasher's Ferocity", 'Possible Reaper bonuses (at most one of the following):']})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact Titan or Roc activation")
            identity, label, tooltip, grant, fields = expected
            if (any(proof[k] != v for k, v in identity.items())
                    or (pos, raw) != (0, 0) or lines != [label, *fields["printed_other_lines"]]
                    or observed.get("positions") != [[0, 0]]
                    or observed["tooltips"].get("0") != tooltip or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != fields["typed_item_receipt"]
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Titan or Roc activation source")
            if name == "Gloves of Titan's Grip":
                if proof["occurrences"][1:] != [fields["existing_strength_occurrence"]]:
                    raise ValueError(f"{name}: changed separate fixed Strength receipt")
            else:
                if (_rows(SHARD / "passive_item_prefix_rows.json")[name] != fields["existing_passive_prefix_receipt"]
                        or item.get("affix_carrier_source") != fields["affix_carrier_source"]):
                    raise ValueError(f"{name}: changed separate passive carrier")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_greater_bracelet_ointment":
            # Keep public-area and destination limits, and ointment consumption after its five uses.
            # Do not infer daily restoration or grant those spells as passive bonuses.
            variants = {'Greater Bracelet of Friends': (742901, 'Summon Adventuring Party — 10 Charges', 'Summon Adventuring PartySummon Adventuring PartyCaster level: 15Charges: 10 — 10 Charges', {'name': 'Summon Adventuring Party clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:0f1497671332818b325a9c751c708b3e4f39a3a715343a9281ac0da2bf5adcdd', ['DDO Store'], {'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'DDO Store, Fast Travel', 'printed_description': 'This sparkling bracelet feels warm to the touch. The jewels seem to reach out to each other with an abstract pattern in the metal that makes you think of friendship and togetherness.', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'Can only be used in public areas. Cannot bring anyone to locations that they do not already have access to and cannot enable anyone to travel between realms (from Eberron to the Forgotten Realms or vice versa).'], 'rank_categories': ['No minimum level items', 'Binds to account', 'Binds on acquire', 'Gem items', 'DDO Store loot', 'Summon Adventuring Party clicky items', 'Non-sentient food items', 'Trinket items', 'Consumable items'], 'category': 'Summon Adventuring Party clicky items', 'caster_level': 15, 'charges': 10, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Trinket', 'printed_slot': 'Trinket', 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Greater_Bracelet_of_Friends&oldid=742901', 'prior_metadata_revision': 631233, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 631233}}, {'affixes': [], 'revid': 742901}), "Keoghtom's Ointment": (743166, "Keoghtom's Ointment — 5 Charges", "Keoghtom's OintmentKeoghtom's OintmentCaster level: 5Charges: 5 — 5 Charges", {'name': "Keoghtom's Ointment clicky", 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:5aa7fbad2f1a97656dac33bd69aa6a3d8d8395a93255c35023695031e3ce98a0', ['Random'], {'printed_binding': 'Unbound', 'printed_location': 'Random, Any chest with low loot level ~1', 'printed_description': 'A jar of unguent 3 inches in diameter and 1 inch deep. The jar disappears when all charges are expended.', 'printed_tips': ['This item cannot be fed to sentient jewels.\nNeutralizes Poisons, Cures Disease and Cures Light Wounds - casts the CL5 version of all these spells at once.'], 'rank_categories': ['No minimum level items', 'Unbound', 'Gem items', 'Random loot', "Keoghtom's Ointment clicky items", 'Non-sentient food items', 'Trinket items'], 'category': "Keoghtom's Ointment clicky items", 'caster_level': 5, 'charges': 5, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_consumption': 'The jar disappears when all charges are expended.', 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Trinket', 'printed_slot': 'Trinket', 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Keoghtom%27s_Ointment&oldid=743166', 'prior_metadata_revision': 631649, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 631649}}, {'affixes': [], 'revid': 743166})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact greater bracelet or ointment")
            revision, label, tooltip, grant, token, quests, fields, typed = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != (revision, 1, "Trinket", "Trinket items", 0, 0)
                    or lines != [label] or observed.get("positions") != [[0, 0]]
                    or observed["tooltips"].get("0") != tooltip or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != typed
                    or item.get("url_source") != token or meta.get("quests") != quests
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact greater bracelet or ointment source")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_pendant_bracelet":
            # Preserve the public-area restriction and the distinct party-travel restrictions.
            # No unconditional movement grant or daily count is inferred.
            variants = {"Phiarlan's Pendant of Time": (744022, 'Warp Time — 1 Charges', 'Warp TimeWarp TimeCaster level: 10Charges: 1 (1/day) — 1 Charges', {'name': 'Warp Time clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:dc74d887dd4838f4ab29e799f5cffe02430d91081d0249db20c301a8cdd4e856', ['Favor Rewards'], {'printed_binding': 'Bound to Character\xa0on Acquire', 'printed_location': 'Favor Rewards, 150 House Phiarlan favor (Commended)', 'printed_description': 'This intricate, clock-like pendant is able to warp the effect of time on the bearer, effectively increasing run speed. The enchantment is delicate though and is only usable while there are no hostile entities around.', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'This clicky provides a permanent +50% enhancement bonus to Run speed. Duration is unlimited, however it only usable in public areas and will be removed upon entering any quest/adventure, and (annoyingly) also upon login if you were logged out for more than 2 hours.'], 'rank_categories': ['No minimum level items', 'Binds to character', 'Binds on acquire', 'Gold items', 'Favor Rewards loot', 'Warp Time clicky items', 'Non-sentient food items', 'Trinket items'], 'category': 'Warp Time clicky items', 'caster_level': 10, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Trinket', 'printed_slot': 'Trinket', 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Phiarlan%27s_Pendant_of_Time&oldid=744022', 'prior_metadata_revision': 633952, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 633952}}, {'affixes': [], 'revid': 744022}), 'Bracelet of Friends': (742038, 'Summon Party Member — 10 Charges', 'Summon Party MemberSummon Party MemberCaster level: 15Charges: 10 — 10 Charges', {'name': 'Summon Party Member clicky', 'type': 'Bool', 'value': 1}, 'wiki_receipt_path:14981208d353e7ee4b74bd1e8b3437ad0618521fc48c976af75e4f7c73027b3b', ['DDO Store'], {'printed_binding': 'Bound to Account\xa0on Acquire', 'printed_location': 'DDO Store', 'printed_description': 'This sparkling bracelet feels warm to the touch. The jewels seem to reach out to each other with an abstract pattern in the metal that makes you think of friendship and togetherness.', 'printed_tips': ['This item cannot be fed to sentient jewels.\nCan not bring anyone to locations that they do not already have access to and cannot enable anyone to travel between realms (from Eberron to the Forgotten Realms or vice versa.', 'Was available as a turn-in for Anniversary Card Collection; Card IV: Mimic & Card V: Beholder for 7'], 'rank_categories': ['No minimum level items', 'Binds to account', 'Binds on acquire', 'No Material items', 'Summon Party Member clicky items', 'Non-sentient food items', 'Anniversary Card Collection reward items', 'Trinket items', 'Named items', 'Consumable items'], 'category': 'Summon Party Member clicky items', 'caster_level': 15, 'charges': 10, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Trinket', 'printed_slot': 'Trinket', 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Bracelet_of_Friends&oldid=742038', 'prior_metadata_revision': 628711, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 628711}}, {'affixes': [], 'revid': 742038})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact pendant or bracelet")
            revision, label, tooltip, grant, token, quests, fields, typed = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != (revision, 1, "Trinket", "Trinket items", 0, 0)
                    or lines != [label] or observed.get("positions") != [[0, 0]]
                    or observed["tooltips"].get("0") != tooltip or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != typed
                    or item.get("url_source") != token or meta.get("quests") != quests
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact pendant or bracelet source")
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_murlynd_spoon":
            # One explicit daily use; the page does not print a separate recharge count.
            fields = {'printed_ml': '5', 'ml_category': 'Minimum level 5 items', 'printed_item_type': 'Jewelry / Trinket', 'printed_slot': 'Trinket', 'printed_binding': 'Unbound', 'printed_location': 'Random, Level ~4 chests/rewards', 'printed_description': 'A simple metal spoon.', 'printed_tips': "Once per day this item will create several servings of a tasteless, sticky mush that is nevertheless quite filling. See Murlynd's Mush. ", 'rank_categories': ['Minimum level 5 items', 'Unbound', 'Gold items', 'Random loot', "Murlynd's Spoon clicky items", 'Trinket items'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Murlynd%27s_Spoon&oldid=743926', 'prior_metadata_revision': 647642, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 647642}, 'category': "Murlynd's Spoon clicky items", 'caster_level': 1, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None}
            label, tooltip = "Murlynd's Spoon — 1 Charges", "Murlynd's SpoonMurlynd's SpoonCaster level: 1Charges: 1 (1/day) — 1 Charges"
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Murlynd's Spoon", 743926, 5, "Trinket", "Trinket items", 0, 0)
                    or lines != [label] or observed.get("positions") != [[0, 0]]
                    or observed["tooltips"].get("0") != tooltip or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != {'affixes': [], 'revid': 743926}
                    or item.get("url_source") != 'wiki_receipt_path:be15b52f3d48312a817b8bae9b1386751ce81fa4acf081629f417adf6c117030' or meta.get("quests") != ["Random"]
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Murlynd spoon source")
            grant = dict(name="Murlynd's Spoon clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_archivist_mnemonic":
            # The mnemonic aid and separate set membership are printed separately.
            fields = {'printed_ml': 'None', 'ml_category': 'No minimum level items', 'printed_item_type': 'Jewelry / Necklace', 'printed_slot': 'Neck', 'printed_binding': 'Bound to Character\xa0on Acquire, Exclusive', 'printed_location': 'The Salvation of Korthos, End reward', 'printed_description': 'This necklace is infused with the spirit of a mighty sorcerer.', 'printed_tips': ['This item cannot be fed to sentient jewels.', 'This is the only equippable item that has Minor Mnemonic Aid enhancement.', 'Also available as part of several Veteran I and Veteran II starter equipment sets.'], 'rank_categories': ['No minimum level items', 'Binds to character', 'Binds on acquire', 'Exclusive', 'Steel items', 'The Salvation of Korthos reward items', 'Mnemonic Aid items', 'Archivist set items', 'Non-sentient food items', 'Neck items'], 'printed_adjacent_tooltips': ['ArchivistArchivist: Spell Points +20 (Non-stacking)'], 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Archivist%27s_Necklace&oldid=741864', 'prior_metadata_revision': 628293, 'prior_typed_affix_receipt': {'affixes': [], 'revid': 628293}, 'category': 'Mnemonic Aid items', 'caster_level': 1, 'charges': 2, 'uses_per_day': 2, 'printed_recharge_per_day': 2, 'printed_restoration': '10-35 spell points'}
            label, tooltip = 'Minor Mnemonic Aid - 2 Charges (Recharged/Day: 2)', 'Minor  Mnemonic AidRestores 10-35 spell points.Caster level: 1 ~ - ~ ~ - ~ ~ - ~ ~ - ~  Charges: 2 (2/day) - 2 Charges (Recharged/Day: 2)'
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw)
                    != ("Archivist's Necklace", 741864, 1, "Necklace", "Neck items", 0, 0)
                    or lines != [label, "Archivist"] or observed.get("positions") != [[0, 0]]
                    or observed["tooltips"].get("0") != tooltip or o.get("tooltip") != tooltip
                    or _rows(SHARD / "wiki_item_affixes.json")[name] != {'affixes': [], 'revid': 741864}
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Archivist mnemonic aid source")
            grant = dict(name="Minor Mnemonic Aid clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_scorpion_mnemonic":
            # Preserve separate source spell and exact non-recharging mnemonic activation.
            variants = {'Scorpion Staff': ((634517, 2, 'Weapon', 'Quarterstaffs', 1, 0), 'Summon Monster II clicky', 'Summon Monster II — 1 Charges', 'Summon Monster IISummon Monster IICaster level: 3Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Scorpion_Staff&oldid=634517', {'category': 'Summon Monster II clicky items', 'caster_level': 3, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': '2', 'ml_category': 'Minimum level 2 weapons', 'description': 'Intricate Carvings of insects and scorpions decorate the length of this staff. When struck on the ground, it will summon a scorpion to fight for its wielder.'}), 'Shard Trinket of Mnemonic Enhancement': ((634621, 1, 'Trinket', 'Trinket items', 0, 0), 'Major Mnemonic Enhancer , No Recharges clicky', 'Major Mnemonic Enhancer - 20 Charges, No Recharges', 'Major  Mnemonic EnhancerRestores 105-600 spell points\xa0and dispels feeblemind.Caster level: 15 ~ - ~ ~ - ~ ~ - ~ ~ - ~  Charges: 20 - 20 Charges, No Recharges', 'https://ddowiki.com/index.php?title=Item:Shard_Trinket_of_Mnemonic_Enhancement&oldid=634621', {'category': 'Mnemonic Enhancer items', 'caster_level': 15, 'charges': 20, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_no_recharges': 'No Recharges', 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This trinket periodically replenishes some of your spell points.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown scorpion or mnemonic activation")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact scorpion or mnemonic activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_transmuter_hellfire":
            # Preserve each spell's explicit caster level, charges, and printed field.
            variants = {"Master Transmuter's Staff": ((691215, 12, 'Weapon', 'Quarterstaffs', 8, 0), 'Disintegrate clicky', 'Disintegrate — 3 Charges', 'DisintegrateDisintegrateCaster level: 11Charges: 3 (3/day) — 3 Charges', 'https://ddowiki.com/index.php?title=Item:Master_Transmuter%27s_Staff&oldid=691215', {'category': 'Disintegrate clicky items', 'caster_level': 11, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '12', 'ml_category': 'Minimum level 12 weapons'}), 'Legendary Hellfire Crossbow': ((668710, 30, 'Weapon', 'Repeating Heavy Crossbows', 5, 0), 'Scorching Ray clicky', 'Scorching Ray — 3 Charges', 'Scorching RayScorching RayCaster level: 30Charges: 3 (3/day) — 3 Charges', 'https://ddowiki.com/index.php?title=Item:Legendary_Hellfire_Crossbow&oldid=668710', {'category': 'Scorching Ray clicky items', 'caster_level': 30, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '30', 'ml_category': 'Minimum level 30 weapons'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact transmuter or hellfire activation")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact transmuter or hellfire activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_blood_bellows":
            # Preserve Greater Shout's exact printed spaces and charges without modifying the shield.
            label = 'Greater Shout  — 3 Charges'
            tip = 'Greater Shout Greater Shout Caster level: 14Charges: 3 (3/day) — 3 Charges'
            fields = {'category': 'Greater Shout clicky items', 'caster_level': 14, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '16', 'ml_category': 'Minimum level 16 large shields'}
            if ((name, r, proof["ml"], proof["slot"], proof["type"], pos, raw) != ("Blood's Bellows", 628620, 16, "Offhand", "Large shields", 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != "https://ddowiki.com/index.php?title=Item:Blood%27s_Bellows&oldid=628620"
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Blood's Bellows activation")
            grant = dict(name="Greater Shout clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_teleport_rods":
            # Retain the printed difference between absent daily limit and "None/day".
            # Greater Teleport also expressly requires a private instance.
            variants = {'Rod of Greater Teleport': ((659192, 1, 'Weapon', 'Clubs', 1, 0), 'Greater Teleport clicky', 'Greater Teleport — 50 Charges', 'Greater TeleportGreater TeleportCaster level: 15Charges: 50 — 50 Charges', 'https://ddowiki.com/index.php?title=Item:Rod_of_Greater_Teleport&oldid=659192', {'category': 'Greater Teleport clicky items', 'caster_level': 15, 'charges': 50, 'uses_per_day': None, 'printed_daily': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'description': 'A sceptre containing multiple charges of Greater Teleport. This spell can instantly transport you and your party to a variety of far flung locations. You will need to enter a private instance to use this spell.', 'ml_category': 'No minimum level weapons'}), 'Rod of Teleport': ((714591, 1, 'Weapon', 'Clubs', 1, 0), 'Teleport clicky', 'Teleport — 50 Charges', 'TeleportTeleportCaster level: 9Charges: 50 (None/day) — 50 Charges', 'https://ddowiki.com/index.php?title=Item:Rod_of_Teleport&oldid=714591', {'category': 'Teleport clicky items', 'caster_level': 9, 'charges': 50, 'uses_per_day': None, 'printed_daily': 'None/day', 'printed_recharge_per_day': None, 'printed_ml': 'None', 'description': 'A sceptre containing multiple charges of Teleport. This spell can instantly transport you to a variety of locations.', 'ml_category': 'No minimum level weapons'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact teleport rod")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact teleport rod activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_healing_rods":
            # Keep each literal Heal Wounds spell, not an inferred Cure spell;
            # charging and caster level are specific to its exact item.
            variants = {'Rod of Heal Light Wounds': ((634372, 1, 'Weapon', 'Clubs', 1, 0), 'Heal Light Wounds clicky', 'Heal Light Wounds — 50 Charges', 'Heal Light WoundsHeal Light WoundsCaster level: 3Charges: 50 — 50 Charges', 'https://ddowiki.com/index.php?title=Item:Rod_of_Heal_Light_Wounds&oldid=634372', {'category': 'Heal Light Wounds clicky items', 'caster_level': 3, 'charges': 50, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level weapons', 'description': 'A sceptre containing multiple charges of Heal Light Wounds.'}), 'Rod of Heal Moderate Wounds': ((642882, 3, 'Weapon', 'Clubs', 1, 0), 'Heal Moderate Wounds clicky', 'Heal Moderate Wounds — 50 Charges', 'Heal Moderate WoundsHeal Moderate WoundsCaster level: 5Charges: 50 — 50 Charges', 'https://ddowiki.com/index.php?title=Item:Rod_of_Heal_Moderate_Wounds&oldid=642882', {'category': 'Heal Moderate Wounds clicky items', 'caster_level': 5, 'charges': 50, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': '3', 'ml_category': 'Minimum level 3 weapons', 'description': 'A sceptre containing multiple charges of Heal Moderate Wounds.'}), 'Rod of Heal Serious Wounds': ((642884, 5, 'Weapon', 'Clubs', 1, 0), 'Heal Serious Wounds clicky', 'Heal Serious Wounds — 50 Charges', 'Heal Serious WoundsHeal Serious WoundsCaster level: 7Charges: 50 — 50 Charges', 'https://ddowiki.com/index.php?title=Item:Rod_of_Heal_Serious_Wounds&oldid=642884', {'category': 'Heal Serious Wounds clicky items', 'caster_level': 7, 'charges': 50, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': '5', 'ml_category': 'Minimum level 5 weapons', 'description': 'A sceptre containing multiple charges of Heal Serious Wounds.'}), 'Rod of Heal Critical Wounds': ((642549, 8, 'Weapon', 'Clubs', 1, 0), 'Heal Critical Wounds clicky', 'Heal Critical Wounds — 50 Charges', 'Heal Critical WoundsHeal Critical WoundsCaster level: 9Charges: 50 — 50 Charges', 'https://ddowiki.com/index.php?title=Item:Rod_of_Heal_Critical_Wounds&oldid=642549', {'category': 'Heal Critical Wounds clicky items', 'caster_level': 9, 'charges': 50, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': '8', 'ml_category': 'Minimum level 8 weapons', 'description': 'A sceptre containing multiple charges of Heal Critical Wounds.'}), 'Rod of Superior Healing': ((642548, 17, 'Weapon', 'Clubs', 1, 0), 'Superior Healing clicky', 'Superior Healing — 50 Charges', ' Superior Healing Superior HealingCaster level: 9Charges: 50 — 50 Charges', 'https://ddowiki.com/index.php?title=Item:Rod_of_Superior_Healing&oldid=642548', {'category': 'Superior Healing clicky items', 'caster_level': 9, 'charges': 50, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': '17', 'ml_category': 'Minimum level 17 weapons', 'description': 'A sceptre containing multiple charges of Superior Healing.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact healing rod")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact healing rod activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_broom_activations":
            # The printed recharge is one per day, not the full charge capacity.
            variants = {'Long Broom of Mystery': ((720737, 1, 'Weapon', 'Quarterstaffs', 0, 0), 'Flaming Sphere clicky', 'Flaming Sphere — 5 Charges (Recharged/Day:1)', 'Flaming SphereFlaming SphereCaster level: 5Charges: 5 (1/day) — 5 Charges (Recharged/Day:1)', 'https://ddowiki.com/index.php?title=Item:Long_Broom_of_Mystery&oldid=720737', {'category': 'Flaming Sphere clicky items', 'caster_level': 5, 'charges': 5, 'uses_per_day': 1, 'printed_recharge_per_day': 1, 'printed_ml': 'None', 'ml_category': 'No minimum level weapons', 'description': 'The carved handle of this broom is hot to the touch; a firey power lives deep inside it.'}), 'Short Broom of Mystery': ((720798, 1, 'Weapon', 'Clubs', 0, 0), 'Purple Faerie Fire clicky', 'Purple Faerie Fire — 3 Charges (Recharged/Day:1)', 'Purple Faerie FirePurple Faerie FireCaster level: 3Charges: 3 (1/day) — 3 Charges (Recharged/Day:1)', 'https://ddowiki.com/index.php?title=Item:Short_Broom_of_Mystery&oldid=720798', {'category': 'Purple Faerie Fire clicky items', 'caster_level': 3, 'charges': 3, 'uses_per_day': 1, 'printed_recharge_per_day': 1, 'printed_ml': 'None', 'ml_category': 'No minimum level weapons', 'description': 'This short broom is home to some dark energies.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact broom activation")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact broom activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_death_lomizir":
            # Exact named event item manual activations; retain specific duration and charge details.
            variants = {"Death's Smile": ((720805, 1, 'Helm', 'Head items', 0, 0), 'Shadow Weapons clicky', 'Shadow Weapons — 1 Charges', 'Shadow WeaponsShadow WeaponsCaster level: 1Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Death%27s_Smile&oldid=720805', {'category': 'Shadow Weapons clicky items', 'caster_level': 1, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'A look that penetrates the soul.', 'binding': 'Bound to Account\xa0on Acquire, Exclusive', 'duration_note': "The buff's duration is 5 minutes.", 'sentient_note': 'This item cannot be fed to sentient jewels.'}), "Lomizir's To-Do List": ((633280, 5, 'Trinket', 'Trinket items', 0, 0), "Order's Wrath clicky", "Order's Wrath — 3 Charges", "Order's WrathOrder's WrathCaster level: 10Charges: 3 (3/day) — 3 Charges", 'https://ddowiki.com/index.php?title=Item:Lomizir%27s_To-Do_List&oldid=633280', {'category': "Order's Wrath clicky items", 'caster_level': 10, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '5', 'ml_category': 'Minimum level 5 items', 'description': 'Fear its terrible wrath!', 'binding': 'Bound to Account\xa0on Acquire', 'name_note': "(there was a typo in the item name and when the 14th Anniversary Party first came out, the item was originally called Lozimir's To-Do List, but was subsequently corrected in a later patch)", 'introduction_note': 'Introduced with the celebration of the 14th Anniversary (February 2020).'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact Death's Smile / Lomizir activation")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Death's Smile / Lomizir activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_swirl":
            # Direct item charge fields and the linked exact Wiki spell mechanics; preserve only existing Bool.
            variants = {'Echo of Wave': ((722304, 9, 'Weapon', 'Quarterstaffs', 8, 0), 'Swirling Icy Shield clicky', 'Swirling Icy Shield — 1 Charges\nDispelled if item is unequipped.🗄\u2009Old DDO Forums post\u2009🗄', 'Swirling Icy ShieldSwirling Icy ShieldCaster level: N/ACharges: 1 (1/day) — 1 Charges\nDispelled if item is unequipped.🗄\u2009Old DDO Forums post\u2009🗄Old DDO Forums post…archival of……/showthread.php?p=6131687%23post6131687', 'https://ddowiki.com/index.php?title=Item:Echo_of_Wave&oldid=722304', {'category': 'Swirling Icy Shield clicky items', 'caster_level_printed': 'N/A', 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': '9', 'ml_category': 'Minimum level 9 weapons', 'unequip_note': 'Dispelled if item is unequipped.', 'mechanic': {'source': 'https://ddowiki.com/index.php?title=Swirling_Icy_Shield&oldid=678071', 'name': 'Swirling Icy Shield', 'caster_level': 'N/A', 'charges': '1/day or 3/day', 'target': 'Self', 'duration': '1 minute', 'school': 'Abjuration', 'description': 'You are surrounded in a sphere of icy wind that reduces all damage (except for untyped damage) you take by 25% for one minute.', 'notes': 'Removed early if item source is unequipped.', 'found_on': ['Echo of Wave', 'Legendary Echo of Wave', 'Reflection of Wave'], 'category': 'Swirling Icy Shield clicky items'}}), 'Legendary Echo of Wave': ((722378, 29, 'Weapon', 'Quarterstaffs', 9, 0), 'Swirling Icy Shield clicky', 'Swirling Icy Shield — 1 Charges\nDispelled if item is unequipped.🗄\u2009Old DDO Forums post\u2009🗄', 'Swirling Icy ShieldSwirling Icy ShieldCharges: 1 (1/day) — 1 Charges\nDispelled if item is unequipped.🗄\u2009Old DDO Forums post\u2009🗄Old DDO Forums post…archival of……/showthread.php?p=6131687%23post6131687', 'https://ddowiki.com/index.php?title=Item:Legendary_Echo_of_Wave&oldid=722378', {'category': 'Swirling Icy Shield clicky items', 'caster_level_printed': None, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': '29', 'ml_category': 'Minimum level 29 weapons', 'unequip_note': 'Dispelled if item is unequipped.', 'mechanic': {'source': 'https://ddowiki.com/index.php?title=Swirling_Icy_Shield&oldid=678071', 'name': 'Swirling Icy Shield', 'caster_level': 'N/A', 'charges': '1/day or 3/day', 'target': 'Self', 'duration': '1 minute', 'school': 'Abjuration', 'description': 'You are surrounded in a sphere of icy wind that reduces all damage (except for untyped damage) you take by 25% for one minute.', 'notes': 'Removed early if item source is unequipped.', 'found_on': ['Echo of Wave', 'Legendary Echo of Wave', 'Reflection of Wave'], 'category': 'Swirling Icy Shield clicky items'}}), 'Reflection of Wave': ((654939, 29, 'Weapon', 'Quarterstaffs', 7, 0), 'Swirling Icy Shield clicky', 'Swirling Icy Shield — 3 Charges', 'Swirling Icy ShieldSwirling Icy ShieldCharges: 3 (3/day) — 3 Charges', 'https://ddowiki.com/index.php?title=Item:Reflection_of_Wave&oldid=654939', {'category': 'Swirling Icy Shield clicky items', 'caster_level_printed': None, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '29', 'ml_category': 'Minimum level 29 weapons', 'unequip_note': None, 'mechanic': {'source': 'https://ddowiki.com/index.php?title=Swirling_Icy_Shield&oldid=678071', 'name': 'Swirling Icy Shield', 'caster_level': 'N/A', 'charges': '1/day or 3/day', 'target': 'Self', 'duration': '1 minute', 'school': 'Abjuration', 'description': 'You are surrounded in a sphere of icy wind that reduces all damage (except for untyped damage) you take by 25% for one minute.', 'notes': 'Removed early if item source is unequipped.', 'found_on': ['Echo of Wave', 'Legendary Echo of Wave', 'Reflection of Wave'], 'category': 'Swirling Icy Shield clicky items'}})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact Swirling Icy Shield activation")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Swirling Icy Shield activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_night_horrors":
            # Two armor hosts, same exact activation, with distinct race eligibility.
            variants = {"Delighter's Docent": ((720822, 1, 'Armor', 'Docents', 0, 0), 'Night Horrors clicky', 'Night Horrors — 1 Charges', 'Night HorrorsNight HorrorsCaster level: 3Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Delighter%27s_Docent&oldid=720822', {'category': 'Night Horrors clicky items', 'caster_level': 3, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level docents', 'description': 'Despite being constructed from shadows and sugar, this docent radiates arcane power.', 'race_requirement': 'Warforged', 'binding': 'Bound to Account\xa0on Acquire, Exclusive'}), "Reveler's Regalia": ((720800, 1, 'Armor', 'Cloth armor', 0, 0), 'Night Horrors clicky', 'Night Horrors — 1 Charges', 'Night HorrorsNight HorrorsCaster level: 3Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Reveler%27s_Regalia&oldid=720800', {'category': 'Night Horrors clicky items', 'caster_level': 3, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level armor', 'description': 'Despite being woven from shadows and sugar, this Robe radiates arcane power.', 'race_exclusion': 'Warforged', 'binding': 'Bound to Account\xa0on Acquire, Exclusive'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact Night Horrors activation")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact Night Horrors activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_breastplate_flute":
            # Preserve exact clicky fields; the historical armor is not newly obtainable.
            variants = {'Planar Gird': ((693921, 9, 'Belt', 'Waist items', 0, 0), 'Greater Heroism clicky', 'Greater Heroism — 1 Charges', 'Greater HeroismGreater HeroismCaster level: 11Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Planar_Gird&oldid=693921', {'category': 'Greater Heroism clicky items', 'caster_level': 11, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': '9', 'ml_category': 'Minimum level 9 items', 'description': 'This belt of interlocking silver disks is emblazoned with a mark of True Law. Several pieces are bent and blistered from intense heat.'}), 'Dragoncrafted Breastplate': ((708269, 10, 'Armor', 'Medium armor', 1, 0), 'Cure Serious Wounds clicky', 'Cure Serious Wounds  — 1 Charges', 'Cure Serious Wounds Cure Serious Wounds Caster level: 7Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Dragoncrafted_Breastplate&oldid=708269', {'category': 'Cure Serious Wounds clicky items', 'caster_level': 7, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': '10', 'ml_category': 'Minimum level 10 armor', 'description': 'A Breastplate imbued with the power of the ancient dragons for the few humanoids they favored.', 'history_notice': 'This page is about an item that no longer drops in-game.', 'history_category': 'Historical items'}), 'Epic Boneshard Flute': ((708893, 25, 'Weapon', 'Clubs', 5, 0), 'Control Undead clicky', 'Control Undead — 3 Charges', 'Control UndeadControl UndeadCaster level: 14Charges: 3 (3/day) — 3 Charges', 'https://ddowiki.com/index.php?title=Item:Epic_Boneshard_Flute&oldid=708893', {'category': 'Control Undead clicky items', 'caster_level': 14, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None, 'printed_ml': '25', 'ml_category': 'Minimum level 25 weapons', 'description': 'A hollowed-out femur bone inscribed with draconic runes. Voices from beyond the grave whisper in your ear while you hold the flute.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact breastplate/flute activation")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact breastplate/flute activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_travel_page":
            # Preserve public-area-only Warp Time and the explicit Page recharge.
            variants = {'Lesser Pendant of Travel': ((682639, 1, 'Necklace', 'Neck items', 0, 0), 'Warp Time clicky', 'Warp Time — 20 Charges', 'Warp TimeWarp TimeCaster level: 10Charges: 20 — 20 Charges', 'https://ddowiki.com/index.php?title=Item:Lesser_Pendant_of_Travel&oldid=682639', {'category': 'Warp Time clicky items', 'caster_level': 10, 'charges': 20, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This intricate pendant has semi-precious stones around the border that remind you of the face of a fine clock.', 'scope_note': 'This clicky provides a permanent +50% enhancement bonus to Run speed. Duration is unlimited, however it only useable in public areas and will be removed upon entering any quest/adventure, and annoyingly upon login - if you were logged out for more than 2 hours.'}), 'Page Regalia: Unsanctioned Arcana': ((689074, 32, 'Cloak', 'Back items', 0, 0), 'Turn the Page clicky', 'Turn the Page — 5 Charges (Recharged/Day:5)', 'Turn the PageTurn the PageCaster level: 12Charges: 5 (5/day) — 5 Charges (Recharged/Day:5)', 'https://ddowiki.com/index.php?title=Item:Page_Regalia:_Unsanctioned_Arcana&oldid=689074', {'category': 'Turn the Page clicky items', 'caster_level': 12, 'charges': 5, 'uses_per_day': 5, 'printed_recharge_per_day': 5, 'printed_ml': '32', 'ml_category': 'Minimum level 32 items', 'description': 'This page, filled with knowledge and power from other tomes across Eberron, gained so much power it somehow manifested into a Cloak. It now seeks purpose.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact travel/page activation")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact travel/page activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_helm_activations":
            # Exact item-specific charge capacity, historical note and cooldown.
            variants = {'Scary Festival Mask': ((722275, 1, 'Helm', 'Head items', 0, 0), 'Scare clicky', 'Scare — 8 Charges', 'ScareScareCaster level: 3Charges: 8 — 8 Charges', 'https://ddowiki.com/index.php?title=Item:Scary_Festival_Mask&oldid=722275', {'category': 'Scare clicky items', 'caster_level': 3, 'charges': 8, 'uses_per_day': None, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This is a scary festival mask.', 'historical_charge_note': 'An earlier version of this item had three charges, but the current version as of 2026 has eight charges.'}), 'Hood of Unrest': ((720821, 1, 'Helm', 'Head items', 0, 0), 'Move like the Night clicky', 'Move like the Night — 1 Charges', 'Move like the NightMove like the NightCaster level: 3Charges: 1 (1/day) — 1 Charges', 'https://ddowiki.com/index.php?title=Item:Hood_of_Unrest&oldid=720821', {'category': 'Move like the Night clicky items', 'caster_level': 3, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': None, 'printed_ml': 'None', 'ml_category': 'No minimum level items', 'description': 'This black cowl drives even the laziest to action.', 'cooldown_note': 'As of Update 65 the clicky effect on this item has a 10 minute cooldown. According to Cordovan this was to eliminate an unspecified exploit.'})}
            expected = variants.get(name)
            if expected is None:
                raise ValueError(f"{name}: unknown exact helm activation")
            identity, grant_name, label, tip, perma, fields = expected
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != identity
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get(str(pos)) != tip
                    or observed.get("positions") != [[pos, 0]]
                    or observed.get("source_revision_url") != perma
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact helm activation")
            grant = dict(name=grant_name, type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_exact_fear":
            # Separate exact spells; no shared charge or caster-level assumption.
            exact = {
                'Emerald Claw Amulet': (629776, 5, 'Necklace', 'Neck items', 'Cause Fear', 'Cause Fear  — 3 Charges', 'Cause Fear Cause Fear Caster level: 1Charges: 3 (3/day) — 3 Charges', 'https://ddowiki.com/index.php?title=Item:Emerald_Claw_Amulet&oldid=629776', {'category': 'Cause Fear clicky items', 'caster_level': 1, 'charges': 3, 'uses_per_day': 3, 'printed_recharge_per_day': None}),
                "Headman's Hood": (631378, 7, 'Helm', 'Head items', 'Fear', 'Fear — 1 Charges (Recharged/Day:1)', 'FearFearCaster level: 7Charges: 1 (1/day) — 1 Charges (Recharged/Day:1)', 'https://ddowiki.com/index.php?title=Item:Headman%27s_Hood&oldid=631378', {'category': 'Fear clicky items', 'caster_level': 7, 'charges': 1, 'uses_per_day': 1, 'printed_recharge_per_day': 1}),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unknown exact fear activation")
            rev, ml, slot, typ, spell, label, tip, permalink, fields = exact
            if ((r, proof["ml"], proof["slot"], proof["type"], pos, raw) != (rev, ml, slot, typ, 0, 0)
                    or lines[pos] != label or o.get("tooltip") != tip
                    or observed["tooltips"].get("0") != tip
                    or observed.get("positions") != [[0, 0]]
                    or observed.get("source_revision_url") != permalink
                    or any(k not in o or k not in observed or o[k] != v or observed[k] != v
                           for k, v in fields.items())):
                raise ValueError(f"{name}: changed exact fear activation")
            grant = dict(name=spell+" clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION and o["kind"] == "direct_conjure_ice_arrow":
            label = "Conjure Ice Arrow — 1 Charges (Recharged/Day:1)"
            tip = "Conjure Ice ArrowConjure Ice ArrowCharges: 1 (1/day)"
            category = "/page/Category:Conjure_Ice_Arrow_clicky_items"
            identity = ("Void, the Endless Cold", 635734, 4, 0)
            if ((name, r, pos, raw) != identity or lines[pos] != label
                    or observed["tooltips"].get("4") != tip or o.get("tooltip") != tip
                    or [pos, raw] not in observed["positions"]
                    or observed.get("source_revision_url") != "https://ddowiki.com/index.php?title=Item:Void,_the_Endless_Cold&oldid=635734"
                    or any(o.get(k) != v or observed.get(k) != v for k, v in
                           (("category", category), ("charges", 1), ("recharge_per_day", 1)))):
                raise ValueError(f"{name}: exact Conjure Ice Arrow activation or charge fields changed")
            grant = dict(name="Conjure Ice Arrow clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_ACTIVATION:
            # Preserve the manual presence flag; never infer a passive grant.
            label = 'Greater Spark - 3 Charges (Recharged/Day: 3)'
            tooltip = 'Greater Spark: When Activated, this effect provides a +20 Alchemical bonus to your Electric Spell Power for three minutes.'
            if ((name, r, pos, raw, o["kind"]) != ("Calitomes' Sash", 628848, 0, 0, "direct_manual_activation")
                    or lines[pos] != label or o.get("tooltip") != tooltip or observed["tooltips"].get("0") != tooltip):
                raise ValueError(f"{name}: direct activation source, charges, or tooltip changed")
            grant = dict(name="Greater Spark clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "jerky_clicky":
            if name not in JERKY_CLICKIES:
                raise ValueError(f"{name}: no verified manual Jerky use")
            revision, charges, caster_level, carrier, recharge, archive_has_recharge = JERKY_CLICKIES[name]
            label = f"Jerky — {charges} Charges"
            displayed = label + (f" (Recharged/Day:{recharge})" if recharge else "")
            archived = displayed if archive_has_recharge else label
            expected = dict(category=JERKY_CATEGORY, charges=charges, uses_per_day=charges,
                            caster_level=caster_level)
            if recharge is not None:
                expected.update(recharge_per_day=recharge, displayed=displayed)
            owner_kind = "activated" if carrier == "activated_prefix_rows" else "passive"
            if (t != carrier or pos != 0 or raw != 0 or proof["revision"] != revision
                    or lines[pos] != archived
                    or (owner_kind == "activated" and observed.get("activation") != archived)
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith(f"partial:item:{owner_kind}:")):
                raise ValueError(f"{name}: changed manual Jerky source or activation fields")
        elif o["kind"] == "shadow_phase_clicky":
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or _SHADOW_PHASE_REVISIONS.get(name) != r or proof["ml"] != 26
                    or lines[pos] != _SHADOW_PHASE_TEXT
                    or observed.get("activation") != _SHADOW_PHASE_TEXT
                    or observed.get("caster_level") != 30
                    or o.get("clicky_receipt") != _SHADOW_PHASE_PROOF
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Shadow Phase activation or source identity")
            grant = dict(name="Shadow Phase clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "direct_exact_activation_clicky":
            exact = {
                'Emerald Claw Pendant': (629777, 9, 'Necklace', 'Neck items', 'Symbol of Fear', 'Symbol of Fear — 3 Charges', 'Symbol of Fear clicky items', 'Symbol of FearSymbol of FearCaster level: 11Charges: 3 (3/day)'),
                'Epic Darkstorm Helm': (699104, 20, 'Helm', 'Head items', 'Call Lightning Storm', 'Call Lightning Storm — 3 Charges', 'Call Lightning Storm clicky items', 'Call Lightning StormCall Lightning StormCaster level: 30Charges: 3 (3/day)'),
                'Perfected Darkstorm Helm': (633918, 30, 'Helm', 'Head items', 'Call Lightning Storm', 'Call Lightning Storm — 3 Charges (Recharged/Day:3)', 'Call Lightning Storm clicky items', 'Call Lightning StormCall Lightning StormCaster level: 30Charges: 3 (3/day)'),
                'Scorched Bracers': (678372, 5, 'Bracers', 'Wrist items', 'Fireball', 'Fireball — 3 Charges', 'Fireball clicky items', 'FireballFireballCaster level: 5Charges: 3 (3/day)'),
                'Legendary Scorched Bracers': (720070, 30, 'Bracers', 'Wrist items', 'Fire Storm', 'Fire Storm — 5 Charges (Recharged/Day:5)', 'Fire Storm clicky items', 'Fire StormFire StormCaster level: 17Charges: 5 (5/day)'),
                "Epic Dragon's Eye": (630002, 20, 'Trinket', 'Trinket items', 'Greater Efficacy', 'Greater Efficacy — 3 Charges (Recharged/Day:3)', 'Greater Efficacy clicky items', 'Greater EfficacyGreater EfficacyCaster level: 1Charges: 3 (3/day)'),
                "Perfected Dragon's Eye": (633919, 30, 'Trinket', 'Trinket items', 'Superior Efficacy', 'Superior Efficacy — 5 Charges (Recharged/Day:5)', 'Superior Efficacy clicky items', 'Superior EfficacySuperior EfficacyCaster level: 1Charges: 5 (5/day)'),
                'Legendary Shimmering Pendant': (632851, 30, 'Necklace', 'Neck items', 'Charm Person', 'Charm Person — 3 Charges (Recharged/Day:3)', 'Charm Person clicky items', 'Charm PersonCharm PersonCaster level: 30Charges: 3 (3/day)'),
                'Epic Big Top': (629838, 20, 'Helm', 'Head items', "Otto's Irresistible Dance", "Otto's Irresistible Dance — 3 Charges", "Otto's Irresistible Dance clicky items", "Otto's Irresistible DanceOtto's Irresistible DanceCaster level: 20Charges: 3 (3/day)"),
                'Mindfury Symbiont': (690580, 15, 'Trinket', 'Trinket items', 'Greater Efficacy', 'Greater Efficacy — 3 Charges (Recharged/Day:3)', 'Greater Efficacy clicky items', 'Greater EfficacyGreater EfficacyCaster level: 1Charges: 3 (3/day)'),
                'Rose Quartz Sigil Stone': (634382, 9, 'Necklace', 'Neck items', 'Death Ward', 'Death Ward — 1 Charges', 'Death Ward clicky items', 'Death WardDeath WardCaster level: 7Charges: 1 (1/day)'),
                'Rust-Laden Pendant': (634410, 18, 'Necklace', 'Neck items', 'Longstrider', 'Longstrider — 1 Charges', 'Longstrider clicky items', 'LongstriderLongstriderCaster level: 1Charges: 1 (1/day)'),
                'Sapphire Studded Buckles': (634463, 6, 'Belt', 'Waist items', 'Shield', 'Shield — 3 Charges (Recharged/Day:3)', 'Shield clicky items', 'ShieldShieldCaster level: 1Charges: 3 (3/day)'),
                'Scales of the Ancestors': (708477, 2, 'Armor', 'Medium armor', 'Scare', 'Scare — 3 Charges', 'Scare clicky items', 'ScareScareCaster level: 3Charges: 3 (3/day)'),
                "Diabolist's Robe": (690586, 4, 'Armor', 'Cloth armor', 'Summon Monster III', 'Summon Monster III — 1 Charges', 'Summon Monster III clicky items', 'Summon Monster IIISummon Monster IIICaster level: 5Charges: 1 (1/day)'),
                'Echo of The Tome of Strahd': (629702, 28, 'Offhand', 'Orbs', 'Dark Discorporation', 'Dark Discorporation — 3 Charges (Recharged/Day:3)', 'Dark Discorporation clicky items', 'Dark DiscorporationDark DiscorporationCaster level: 29Charges: 3 (3/day)'),
                "Legendary Master Transmuter's Staff": (688279, 31, 'Weapon', 'Quarterstaffs', 'Disintegrate', 'Disintegrate — 3 Charges', 'Disintegrate clicky items', 'DisintegrateDisintegrateCaster level: 11Charges: 3 (3/day)'),
                'Legendary Scepter of the Fleshweaver': (689643, 31, 'Weapon', 'Clubs', 'Stone to Flesh', 'Stone to Flesh — 5 Charges', 'Stone to Flesh clicky items', 'Stone to FleshStone to FleshCaster level: 5Charges: 5 (5/day)'),
                'Legendary Scepter of the Ogre Magi': (632827, 31, 'Weapon', 'Clubs', 'Cone of Cold', 'Cone of Cold — 3 Charges (Recharged/Day:3)', 'Cone of Cold clicky items', 'Cone of ColdCone of ColdCaster level: 9Charges: 3 (3/day)'),
                "Legendary Smuggler's Gear": (632955, 30, 'Armor', 'Light armor', 'Displacement', 'Displacement — 3 Charges (Recharged/Day:3)', 'Displacement clicky items', 'DisplacementDisplacementCaster level: 25Charges: 3 (3/day)'),
                'Legendary Wolf Whistle': (633192, 30, 'Necklace', 'Neck items', 'Summon Legendary Werewolf', 'Summon Legendary Werewolf — 1 Charges (Recharged/Day:1)', 'Summon Legendary Werewolf clicky items', 'Summon Legendary WerewolfSummon Legendary WerewolfCaster level: 30Charges: 1 (1/day)'),
                'Lenses of Doom': (633201, 13, 'Goggles', 'Eye items', 'Boneshatter', 'Boneshatter — 3 Charges', 'Boneshatter clicky items', 'BoneshatterBoneshatterCaster level: 14Charges: 3 (3/day)'),
                'Perfected Torc of Prince Raiyum-de II': (690213, 30, 'Necklace', 'Neck items', 'Control Undead', 'Control Undead — 3 Charges', 'Control Undead clicky items', 'Control UndeadControl UndeadCaster level: 30Charges: 3 (3/day)'),
            }.get(name)
            if exact is None:
                raise ValueError(f"{name}: unknown exact clicky activation owner")
            revision, ml, slot, item_type, spell, label, category, tooltip = exact
            expected = dict(category=category, tooltip_exact_dom_text=tooltip)
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (r, proof["ml"], proof["slot"], proof["type"]) != (revision, ml, slot, item_type)
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not (item.get("affix_carrier_source") or "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed exact activation")
            grant = dict(name=f"{spell} clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "dusk_ironweave_clicky":
            exact = {
                "Epic Dusk Heart": (630010, 20, "Trinket", "Trinket items", "Death Ward, Mass",
                                    "Death Ward, Mass — 3 Charges", 15),
                "Legendary Ironweave Robe": (632498, 30, "Armor", "Cloth armor", "Greater Spark",
                                            "Greater Spark — 3 Charges (Recharged/Day:3)", 1),
            }.get(name)
            if not exact:
                raise ValueError(f"{name}: unknown exact clicky activation owner")
            revision, ml, slot, kind, spell, label, caster_level = exact
            expected = dict(category=f"{spell} clicky items",
                            tooltip_exact_dom_text=f"{spell}{spell}Caster level: {caster_level}Charges: 3 (3/day)")
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (r, proof["ml"], proof["slot"], proof["type"]) != (revision, ml, slot, kind)
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not (item.get("affix_carrier_source") or "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed exact Dusk Heart or Ironweave activation")
            grant = dict(name=f"{spell} clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "tragedy_crushing_despair_clicky":
            revision, ml, charges, caster_level, recharge = _TRAGEDY_CLICKIES.get(name, (None,) * 5)
            label = f"Crushing Despair — {charges} Charges"
            exact_tip = f"Crushing DespairCrushing DespairCaster level: {caster_level}Charges: {charges} ({charges}/day)"
            expected = dict(category="/page/Category:Crushing_Despair_clicky_items",
                            charges=charges, uses_per_day=charges, caster_level=caster_level,
                            tooltip_exact_dom_text=exact_tip)
            if recharge is not None:
                label += f" (Recharged/Day:{recharge})"
                expected["printed_recharge_per_day"] = recharge
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (r, proof["ml"], proof["slot"], proof["type"]) != (revision, ml, "Helm", "Head items")
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Crushing Despair activation or exact qualifiers")
            grant = dict(name="Crushing Despair clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "ruby_meteor_swarm_clicky":
            label = "Meteor Swarm — 5 Charges (Recharged/Day:5)"
            expected = dict(category="/page/Category:Meteor_Swarm_clicky_items",
                            charges=5, recharge_per_day=5, caster_level=17,
                            tooltip_exact_dom_text="Meteor SwarmMeteor SwarmCaster level: 17Charges: 5 (5/day)")
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (name, r, proof["ml"], proof["slot"], proof["type"]) !=
                        ("Legendary Ruby Encrusted Gauntlets", 632799, 30, "Gloves", "Hand items")
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Meteor Swarm activation or exact qualifiers")
            grant = dict(name="Meteor Swarm clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "marshreed_camouflage_clicky":
            revision, ml, caster_level = _MARSHREED_CAMOUFLAGE.get(name, (None, None, None))
            label = "Camouflage — 3 Charges (Recharged/Day:3)"
            tip = f"CamouflageCamouflageCaster level: {caster_level}Charges: 3 (3/day)"
            expected = dict(category="/page/Category:Camouflage_clicky_items",
                            charges=3, recharge_per_day=3, caster_level=caster_level,
                            tooltip_exact_dom_text=tip)
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (r, proof["ml"], proof["slot"], proof["type"]) != (revision, ml, "Cloak", "Back items")
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Camouflage activation or exact qualifiers")
            grant = dict(name="Camouflage clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "lesser_heighten_clicky":
            revision, ml, charges = _HEIGHTEN_CLICKIES.get(name, (None, None, None))
            label = f"Lesser Heighten — {charges} Charges"
            exact_tooltip = f"Lesser HeightenLesser HeightenCaster level: 12Charges: {charges} ({charges}/day)"
            expected = dict(category="/page/Category:Lesser_Heighten_clicky_items",
                            charges=charges, uses_per_day=charges, caster_level=12,
                            tooltip_exact_dom_text=exact_tooltip)
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (r, proof["ml"], proof["slot"], proof["type"]) != (revision, ml, "Helm", "Head items")
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Lesser Heighten activation or exact qualifiers")
            grant = dict(name="Lesser Heighten clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "lesser_maximize_clicky":
            identity = (proof["revision"], proof["ml"], proof["slot"], proof["type"])
            if name == "Epic Noxious Embers":
                valid = (identity == (684823, 26, "Necklace", "Neck items")
                         and t == "activated_prefix_rows" and pos == 0
                         and observed.get("activation") == LESSER_MAXIMIZE_TEXT
                         and lines[0:2] == [LESSER_MAXIMIZE_TEXT, "Efficient Metamagic - Enlarge II"]
                         and o.get("clicky_receipt") == LESSER_MAXIMIZE_PROOF
                         and item.get("affix_carrier_source", "").startswith("partial:item:activated:"))
            elif name in LESSER_MAXIMIZE_DAGGERS:
                revision, ml, lore = LESSER_MAXIMIZE_DAGGERS[name]
                valid = (identity == (revision, ml, "Weapon", "Daggers")
                         and t == "ordered_numeric_category_rows" and pos == 5
                         and lines[4:6] == [lore, DAGGER_MAXIMIZE_TEXT]
                         and o.get("clicky_receipt") == DAGGER_MAXIMIZE_PROOF
                         and item.get("affix_carrier_source", "").startswith("partial:lines:"))
            else:
                valid = False
            if not valid or raw != 0:
                raise ValueError(f"{name}: changed Lesser Maximize activation or its separate legacy owner")
        elif t == "activated_prefix_rows":
            # A fixed printed marker on this exact carrier is adjacent to, not
            # part of, its independently retained Death Ward activation.
            separate_dusk = (
                (name, r, pos, raw, o["kind"]) == ("Epic Dusk Heart", 630010, 1, 1, "presence")
                and observed.get("activation") == "Death Ward, Mass — 3 Charges"
                and lines[:2] == ["Death Ward, Mass — 3 Charges", "Dusk"]
                and observed.get("coordinates") == [[2, 1, 2], [3, 2, 3], [4, 3, 4]]
                and item.get("affix_carrier_source") == 'partial:item:activated:7e1d7c3c4a5059d45cd9c6d4fd322b87fc60230bda1f01049ef64621aa8377d5'
                and out == [dict(name="Death Ward, Mass clicky", type="Bool", value=1)]
            )
            if not separate_dusk:
                raise ValueError(f"{name}: activated lines require explicit manual-use proof")
        grant = literal_grant(lines[pos], o["kind"])
        if grant in out:
            raise ValueError(f"{name}: duplicate literal source effect")
        out.insert(raw, grant)
        before = raw
    if name in _RECERTIFIED:
        direct = _rows(SHARD / (_RECERTIFIED[name][0] + ".json"))[name]
        _check_recertification(item, meta, proof, direct)
    result = dict(item, affixes=out)
    del result["literal_wiki_source"]
    return result


def resolve_raw(item, metadata=None):
    """Expose the same ordered grants to raw consumers and structure assembly."""
    if "literal_wiki_source" not in item:
        return item
    if metadata is None:
        metadata = _rows(SHARD / "wiki_item_meta.json")
    return restore(item, metadata.get(item["name"], {}))
