"""Ordinary ML26 weapon effects from the three Legendary Green Steel altar tables."""

REVISIONS = {1: 698273, 2: 698095, 3: 697644}
ALTARS = {1: "Invasion", 2: "Subjugation", 3: "Devastation"}


def options(tier):
    """Collapse recipes with the same ordinary grants to stable picker choices."""
    index = tier - 1
    station = "Legendary Altar of " + ALTARS[tier]
    rows = []

    def add(name, bonus_type, value):
        rows.append({"affixes": [{"name": name, "type": bonus_type, "value": value}],
                     "quests": [station]})

    for ability in ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma"):
        add(ability, ("Enhancement", "Insight", "Exceptional")[index], (12, 6, 2)[index])
    add("Magical Sheltering", ("Enhancement", "Quality", "Exceptional")[index], (35, 9, 9)[index])
    add("Healing Amplification", ("Enhancement", "Equipment", "Competence")[index], (30, 50, 70)[index])

    for element, on_hit in (("Electric", "Electrifying"), ("Acid", "Acidic"), ("Fire", "Fiery"),
                            ("Cold", "Chilling"), ("Negative", "Negativity"), ("Positive", "Holy")):
        add(element + " Spell Power", ("Equipment", "Quality", "Exceptional")[index], (139, 37, 37)[index])
        if element != "Positive":
            resist = "Negative Energy" if element == "Negative" else element
            add(resist + " Absorption", "Enhancement", (25, 30, 35)[index])
        damage = "Good" if element == "Positive" else element
        trigger = (on_hit, damage + " damage on critical hit", "12d120 " + damage + " damage on vorpal hit")[index]
        add(trigger, "Bool", 1)
        if element == "Positive":
            rows[-1]["affixes"].insert(0, {"name": "Good Aligned", "type": "Bool", "value": 1})

    # Picker order follows the element labels; saved IDs use canonical spell powers.
    rows.sort(key=lambda row: row["affixes"][0]["name"])
    spell_powers = {"Acid Spell Power": "Corrosion", "Cold Spell Power": "Glaciation",
                    "Electric Spell Power": "Magnetism", "Fire Spell Power": "Combustion",
                    "Negative Spell Power": "Nullification", "Positive Spell Power": "Devotion"}
    for row in rows:
        affix = row["affixes"][0]
        affix["name"] = spell_powers.get(affix["name"], affix["name"])
    return rows
