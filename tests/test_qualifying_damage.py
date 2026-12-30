from copy import deepcopy
from unittest import TestCase

from src.qualifying_damage import CLOAK, RING, UPGRADED, GOGGLES, SWORD, SWORD_UPGRADED, restore


def test_qualifying_damage_rejects_mismatched_sources_and_upgrade():
    meta = {CLOAK: {"revid": 677098}, RING: {"revid": 677131}, SWORD: {"revid": 677097}, GOGGLES: {"revid": 677096}}
    hosts = []
    for name, source, slot, ml, kind, grants in [
        (CLOAK, CLOAK, "Cloak", 13, "Back items", [("Ghostly", "Bool", 1),
         ("Nullification", "Equipment", "72"), ("Stealth Strike", "Bool", 1), ("Deception", "Enhancement", "4")]),
        (RING, RING, "Ring", 21, "Finger items", [("Deception", "Enhancement", "5"),
         ("Deception", "Insight", "3"), ("Improved Deception", "Enhancement", "5")]),
    ]:
        hosts.append(dict(name=name, url="/page/Item:" + source.replace(" ", "_"), ml=ml, slot=slot,
                          type=kind, affixes=[dict(name=n, type=t, value=v) for n, t, v in grants]))
    upgraded = deepcopy(hosts[0])
    upgraded.update(name=UPGRADED, upgraded_from={"item": CLOAK, "upgrader": "Black Abbot"})
    upgraded["affixes"][-1]["value"] = "5"
    upgraded["affixes"].append(dict(name="Void Lore", type="Equipment", value="15"))
    hosts.append(upgraded)
    weapon = dict(name=SWORD, url="/page/Item:Treason", ml=14, slot="Weapon", type="Short Swords",
                  affixes=[dict(name=n, type=t, value=v) for n, t, v in [
                      ("Enhancement Bonus (Weapon)", "Enhancement", "+5"), ("Deception", "Bool", 1),
                      ("Deception", "Enhancement", "3"), ("Treason", "Bool", 1),
                      ("Armor-Piercing", "Enhancement", "10")]])
    twin = deepcopy(weapon)
    twin.update(name=SWORD_UPGRADED, upgraded_from={"item": SWORD, "upgrader": "Stormreaver"})
    twin["affixes"][2:4] = [twin["affixes"][3], dict(name="Deception", type="Enhancement", value="4")]
    twin["affixes"][-1]["value"] = "15"
    eyes = dict(name=GOGGLES, url="/page/Item:Tharne%27s_Goggles", ml=13, slot="Goggles", type="Eye items",
                affixes=[dict(name=n, type=t, value=v) for n, t, v in [
                    ("Deception", "Enhancement", "5"), ("True Seeing", "Bool", 1),
                    ("Search", "Competence", "15"), ("Spot", "Competence", "15")]])
    hosts.extend([weapon, twin, eyes])
    for name, ml, revision, grants in [
        ("Goggles of Intuition", 5, 677093, [("Deception", "Enhancement", "2")]),
        ("Lenses of Opportunity", 15, 677094, [("Seeker", "Enhancement", "4"),
         ("Deception", "Enhancement", "3"), ("Overfocus", "Bool", 1)]),
    ]:
        meta[name] = {"revid": revision}
        hosts.append(dict(name=name, url="/page/Item:" + name.replace(" ", "_"), ml=ml, slot="Goggles",
                          type="Eye items", affixes=[dict(name=n, type=t, value=v) for n, t, v in grants]))
    for ml, revision, armor, enhancement, hit in [
        (14, 708568, "10", "5", "2"), (13, 708564, "9", "4", "2"), (15, 708569, "10", "5", "3")
    ]:
        leathers = f"Assassin Initiate's Leathers (level {ml})"
        meta[leathers] = {"revid": revision}
        hosts.append(dict(name=leathers, url=f"/page/Item:Assassin_Initiate%27s_Leathers_(level_{ml})", ml=ml,
                          slot="Armor", type="Light armor", affixes=[dict(name=n, type=t, value=v) for n,t,v in [
                              ("Armor Class", "Armor", armor), ("Enhancement Bonus (Armor)", "Enhancement", enhancement),
                              ("Deception", "Enhancement", hit), ("Armor-Piercing", "Enhancement", "10")]]))
    for ml, revision, bluff, hit in [(12, 677087, "10", "3"), (13, 677088, "11", "4"), (14, 677089, "13", "4")]:
        name = f"Backstabber's Gloves (level {ml})"
        meta[name] = {"revid": revision}
        hosts.append(dict(name=name, url=f"/page/Item:Backstabber%27s_Gloves_(level_{ml})", ml=ml,
                          slot="Gloves", type="Hand items", affixes=[dict(name=n, type=t, value=v) for n,t,v in [
                              ("Bluff", "Competence", bluff), ("Deception", "Enhancement", hit), ("Deception", "Bool", 1)]]))
    for ml, revision, bluff, hit in [(23, 677128, "17", "1"), (24, 677124, "20", "2"), (25, 677121, "20", "3")]:
        gloves = f"Backstabber's Gloves (level {ml})"
        meta[gloves] = {"revid": revision}
        hosts.append(dict(name=gloves, url=f"/page/Item:Backstabber%27s_Gloves_(level_{ml})", ml=ml, slot="Gloves",
                          type="Hand items", affixes=[dict(name=n, type=t, value=v) for n,t,v in [
                              ("Bluff", "Competence", bluff), ("Deception", "Enhancement", "5"),
                              ("Deception", "Insight", hit), ("Improved Deception", "Enhancement", "5")]]))
    for name, ml, slot, kind, rev, grants in [
        ("Shard of the Shadowfell", 15, "Trinket", "Trinket items", 634626,
         [("Deception", "Enhancement", "4"), ("Dodge", "Enhancement", "4")]),
        ("Bravo's Sword", 10, "Weapon", "Short Swords", 677091,
         [("Enhancement Bonus (Weapon)", "Enhancement", "+3"), ("Deception", "Enhancement", "5")]),
        ("Drow Piwafwi", 20, "Cloak", "Back items", 693731, [("Hide", "Competence", "15"),
         ("Move Silently", "Competence", "15"), ("Invisibility Guard", "Bool", 1), ("Deception", "Enhancement", "5")]),
        ("Rebellion", 25, "Weapon", "Short Swords", 677095, [("Enhancement Bonus (Weapon)", "Enhancement", "+7"),
         ("Rebellion", "Bool", 1), ("Deception", "Enhancement", "5"), ("Armor-Piercing", "Enhancement", "15"),
         ("Improved Deception", "Enhancement", "5"), ("Attuned to Heroism", "Bool", 1)]),
    ]:
        meta[name] = {"revid": rev}
        hosts.append(dict(name=name, url="/page/Item:" + name.replace(" ", "_").replace("'", "%27"), ml=ml,
                          slot=slot, type=kind, affixes=[dict(name=n,type=t,value=v) for n,t,v in grants]))
    for ml, rev, third, hp, hit in [
        (16, 708310, "Ethereal", 20, 1), (17, 708309, "Ethereal", 20, 1),
        (18, 708308, "Ethereal", 30, 2), (23, 708300, "Ghostly", 40, 3),
        (24, 708298, "Ghostly", 40, 4), (25, 708297, "Ghostly", 40, 5),
    ]:
        name = f"Whisperchain (level {ml})"
        meta[name] = {"revid": rev}
        grants = [("Armor Class", "Armor", "11"), ("Enhancement Bonus (Armor)", "Enhancement", "+4"),
                  ("Blurry", "Bool", 1), (third, "Bool", 1), ("False Life", "Enhancement", str(hp)),
                  ("Deception", "Insight", str(hit)), ("Heightened Awareness", "Insight", "3")]
        hosts.append(dict(name=name, url=f"/page/Item:Whisperchain_(level_{ml})", ml=ml, slot="Armor",
                          type="Light armor", affixes=[dict(name=n, type=t, value=v) for n, t, v in grants]))
    case = TestCase()
    for idx in range(len(hosts)):
        for field, wrong in [("ml", 1), ("url", "/wrong"), ("slot", "Feet")]:
            rows = deepcopy(hosts)
            rows[idx][field] = wrong
            with case.assertRaises(ValueError):
                restore(rows, meta)
            assert all(a["name"] != "Sneak Attack Damage" for h in rows for a in h["affixes"])
    for idx, pos, key, wrong in [(0, 3, "value", "5"), (2, 3, "value", "4"),
                                 (1, 1, "type", "Enhancement"), (1, 0, "name", "Improved Deception"),
                                 (3, 2, "type", "Bool"), (4, 3, "value", "3"), (5, 0, "value", "4"),
                                 (6, 0, "type", "Insight"), (7, 1, "value", "5"), (7, 0, "name", "Deception"),
                                 (8, 2, "type", "Insight"), (8, 2, "value", "3"), (8, 1, "name", "Deception"),
                                 (9, 2, "type", "Insight"), (10, 2, "value", "2"),
                                 (11, 1, "type", "Bool"), (12, 1, "value", "3"),
                                 (13, 1, "type", "Bool"), (14, 2, "type", "Enhancement"), (14, 2, "value", "2"),
                                 (15, 2, "type", "Enhancement"), (16, 2, "value", "2"),
                                 (17, 0, "type", "Insight"), (18, 1, "value", "4"),
                                 (19, 3, "type", "Bool"), (20, 2, "name", "Improved Deception")]:
        rows = deepcopy(hosts)
        rows[idx]["affixes"][pos][key] = wrong
        with case.assertRaises(ValueError):
            restore(rows, meta)
    for source in meta:
        with case.assertRaises(ValueError):
            restore(deepcopy(hosts), {**meta, source: {"revid": 1}})
    rows = deepcopy(hosts)
    rows[2]["upgraded_from"]["upgrader"] = "Unverified"
    with case.assertRaises(ValueError):
        restore(rows, meta)
    for i in range(len(hosts) - 6, len(hosts)):
        for change in ({"type": "Enhancement"}, {"value": "99"}, {"name": "Improved Deception"}):
            rows = deepcopy(hosts)
            rows[i]["affixes"][5].update(change)
            with case.assertRaises(ValueError):
                restore(rows, meta)
    restore(hosts, meta)
    assert [[(a["type"], a["value"]) for a in h["affixes"] if a["name"] == "Sneak Attack Damage"]
            for h in hosts] == [[("Enhancement", "6")], [("Enhancement", "8"), ("Insight", "5")],
                                [("Enhancement", "8")], [("Enhancement", "5")],
                                [("Enhancement", "6")], [("Enhancement", "8")],
                                [("Enhancement", "3")], [("Enhancement", "5")], [("Enhancement", "3")],
                                [("Enhancement", "3")], [("Enhancement", "5")],
                                [("Enhancement", "5")], [("Enhancement", "6")],
                                [("Enhancement", "6")], [("Enhancement", "8"), ("Insight", "2")],
                                [("Enhancement", "8"), ("Insight", "3")], [("Enhancement", "8"), ("Insight", "5")],
                                [("Enhancement", "6")], [("Enhancement", "8")],
                                [("Enhancement", "8")], [("Enhancement", "8")],
                                [("Insight", "2")], [("Insight", "2")], [("Insight", "3")],
                                [("Insight", "5")], [("Insight", "6")], [("Insight", "8")]]


def test_whisperchain_rejects_resigned_receipt_and_residual_drift():
    import hashlib
    import json
    from src import wiki_affix_carriers as c

    raw = json.loads((c.SHARD.parent / "raw/gearplanner_items.json").read_text())
    typed = json.loads(c.SHARD.read_text())["records"]
    rows = c.item_occurrence_hosts()
    for index, ml, revision, hp, hit, damage in [
        (8138, 16, 708310, 20, 1, 2), (8139, 17, 708309, 20, 1, 2),
        (8140, 18, 708308, 30, 2, 3), (8141, 23, 708300, 40, 3, 5),
        (8142, 24, 708298, 40, 4, 6), (8143, 25, 708297, 40, 5, 8),
    ]:
        item = raw[index]
        name = f"Whisperchain (level {ml})"
        row, receipt = rows[name], typed[name]
        assert item["name"] == name and row["revision"] == revision
        assert row["qualifying_attack"]["raw_index"] == index
        assert row["qualifying_attack"]["damage"] == damage
        assert row["positions"] == [[4, 3, 1]]
        assert item["affixes"] == [dict(name="False Life", type="Enhancement", value=str(hp))]
        pair = item["affixes"] + [dict(name="Deception", type="Insight", value=str(hit))]
        assert c.restore_item_occurrences(item, receipt, row) == pair
        assert c.carrier_affixes(item)[1][3:] == pair

        def reject(source=row, host=item, grants=receipt):
            payload = [source, c.signature(host["name"], grants), host["affixes"], host["affix_carrier_source"]]
            token = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            with TestCase().assertRaises(ValueError):
                c.restore_item_occurrences(dict(host, occurrence_source=token), grants, source)

        reject(dict(row, revision=1), grants=dict(receipt, revid=1))
        reject(dict(row, name="Other"), dict(item, name="Other"))
        reject(dict(row, url="/page/Item:Other"))
        reject(dict(row, prefix=row["prefix"][::-1]))
        reject(dict(row, positions=[[5, 3, 1]]))
        reject(dict(row, positions=[[4, 3, 0]]))
        reject(host=dict(item, affixes=pair))
        reject(host=dict(item, affixes=[]))
        reject(grants=dict(receipt, affixes=receipt["affixes"] + [["Deception", "Insight", hit]]))
        for key, value in (("raw_index", 0), ("hit", 9), ("damage", 99), ("bonus", "Enhancement"),
                           ("condition", "unconditional"), ("requires_rogue", True), ("comment", 0)):
            reject(dict(row, qualifying_attack={**row["qualifying_attack"], key: value}))
