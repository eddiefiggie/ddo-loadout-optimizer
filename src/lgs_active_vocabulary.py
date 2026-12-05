"""Historical vocabulary for inactive LGS choices (Wiki Active table, revision 696751).

Only the spelling of a vocabulary entry is reconstructed. These entries do not
describe selectable options, acquisitions, solver priorities or stacking rules.
"""

def affix_names():
    by_charges = {
        1: ("Animal Growth", "Blood Feast", "Chaotic Weapons", "Dark Discorporation",
            "Evil Weapons", "Food for Thought", "Good Weapons", "Lawful Weapons",
            "Nightshield", "Radiant Forcefield", "Reincarnate", "Stormrage",
            "Tenacious Pack", "You Cannot Evade Me", "Your Flesh is Weak", "Your Will is Mine"),
        2: ("Animate Ally", "Cometfall", "Conjure Bolts", "Displacement",
            "Protection from Elements, Mass", "Restoration"),
        3: ("Greater Vigor, Mass", "Haste", "Panacea", "Polar Ray", "Quench"),
    }
    names = {f"{effect} - {charges} Charges" for charges, effects in by_charges.items()
             for effect in effects}
    for variant in ("Armor", "Dream Reaver", "Gargoyle", "Golem", "Lich", "Meteor Swarm", "Succubus"):
        names.add(f"Call Kindred Being - 1 Charges ({variant} only)")
    names.add("Flame Arrow - 1 Charges (Arrows only)")
    # Preserve the registry's existing suffixes verbatim. A charge count is
    # not evidence of a spell rank, restriction, or activation implementation.
    names.update(f"Sigil of {effect} - 3 Charges (Rank 3)" for effect in ("Energy Negation", "Warding"))
    names.add("Summon a cosmetic-only frog — 1 Charge (Recharged/Day:1)")
    return names
