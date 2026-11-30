"""Host-specific Nearly Finished and Almost There menus (recipe revision 689902)."""

CHA, CON, DEX, INT, STR, WIS = ("Charisma", "Constitution", "Dexterity",
                                 "Intelligence", "Strength", "Wisdom")
ALL = (CHA, CON, DEX, INT, STR, WIS)


def host_menus():
    records = {}

    def add(host, revision, stats, bonuses, pool="Nearly Finished"):
        rows = records.setdefault(host, [])
        for stat in stats:
            for bonus, value in bonuses:
                rows.append(dict(stat=stat, bonus_type=bonus, value=value, unit="flat",
                                 pool=pool, wiki_url=f"https://ddowiki.com/index.php?oldid={revision}"))

    # Each pair was verified separately, including both membership and magnitude.
    for name, heroic, legendary, stats, bonus, h, l in (
        ("Black Satin Waist", 690677, 690679, (CHA, INT, WIS), "Quality", 1, 3),
        ("Celestial Amethyst Ring", 680637, 680640, (CHA, INT, STR), "Enhancement", 8, 13),
        ("Celestial Emerald Ring", 628916, 680641, (CON, STR, WIS), "Enhancement", 8, 13),
        ("Celestial Ruby Ring", 680638, 631920, (DEX, INT, STR), "Enhancement", 8, 13),
        ("Celestial Sapphire Ring", 680639, 631921, (CON, DEX, INT), "Enhancement", 8, 13),
        ("Celestial Topaz Ring", 628921, 631922, (CHA, INT, WIS), "Enhancement", 8, 13),
        ("Cloak of Balance", 629010, 631942, (CON, DEX, STR), "Quality", 1, 3),
        ("Concentrated Chaos", 690674, 690673, (CHA, INT, WIS), "Quality", 1, 3),
        ("Resplendant Fury", 634196, 632743, (CHA, INT, WIS), "Insight", 3, 6),
        ("Stygian Wrath", 635101, 632998, (CHA, INT, WIS), "Insight", 3, 6),
        ("Solid Sound", 690682, 690681, (CHA, INT, WIS), "Quality", 1, 3),
        ("Sunken Chains", 635110, 633003, (DEX, INT, STR), "Quality", 1, 3),
        ("Sunken Slippers", 635113, 633006, (CHA, INT, WIS), "Quality", 1, 3),
    ):
        add(name, heroic, stats, [(bonus, h)])
        add("Legendary " + name, legendary, stats, [(bonus, l)])
    add("The Shattered Onyx", 635431, (CHA, INT, WIS), [("Insight", 3)])
    add("The Legendary Shattered Onyx", 635385, (CHA, INT, WIS), [("Insight", 6)])

    for host, revision, stat, enhancement in (
        ("Legendary Alchemist's Crown", 631765, WIS, 13),
        ("Legendary Alchemist's Pendant", 631766, CON, 13),
        ("Legendary Fabricator's Bracers", 706162, CON, 13),
        ("Legendary Fabricator's Gauntlets", 632184, STR, 13),
        ("Legendary Magewright's Cloak", 689657, CHA, 13),
        ("Legendary Magewright's Spectacles", 689553, INT, 13),
        ("Legendary Tinkerer's Gloves", 633093, DEX, 13),
        ("Legendary Tinkerer's Goggles", 633094, INT, 13),
        ("Titan Control Matrix", 635551, INT, 14),
    ):
        add(host, revision, (stat,), [("Enhancement", enhancement), ("Insight", 6), ("Quality", 3)])
    add("Silver Dragonscale Capelet", 634771, (DEX, INT, STR), [("Insight", 6)])
    add("Silver Dragonscale Helmet", 634772, (DEX, INT, STR), [("Insight", 6)])
    add("The Cornerstone Champion", 635312, (DEX, STR, WIS), [("Quality", 3)])
    add("Wildwood Wrists", 635822, (DEX, INT, WIS), [("Enhancement", 13)])
    for host, revision, enhancement, insight in (
        ("Collective Sight", 722357, 8, 3), ("Legendary Collective Sight", 722358, 13, 6),
    ):
        add(host, revision, ALL, [("Enhancement", enhancement)])
        add(host, revision, ALL, [("Insight", insight)], "Almost There")
    return dict(sorted(records.items()))
