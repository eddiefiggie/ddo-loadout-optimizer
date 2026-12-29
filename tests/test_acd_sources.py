"""Independent historical carrier positions and source ownership for #911."""
import json
from unittest import TestCase

from src.vocabulary import _item_affixes
from src.wiki_affix_carriers import SHARD


# Raw index, item, revision, printed ordinal, reconstructed ordinal, ASF reduction.
ROWS = (
    (5970, "Nether Grasps (level 16)", 649299, 1, 1, 5),
    (5971, "Nether Grasps (level 17)", 649309, 1, 1, 5),
    (5972, "Nether Grasps (level 18)", 649290, 1, 1, 5),
    (5973, "Nether Grasps (level 23)", 649253, 1, 1, 5),
    (5974, "Nether Grasps (level 24)", 649313, 1, 1, 10),
    (5975, "Nether Grasps (level 25)", 649311, 1, 1, 10),
    (1705, "Echo of the Artblade", 678601, 4, 3, 15),
    (4168, "Legendary Echo of the Artblade", 678635, 4, 3, 15),
    (2035, "Epic Fanged Gloves", 684801, 0, 0, 10),
    (171, "Arcane Armor", 708260, 4, 4, 10),
    (1815, "Epic Arcane Armor", 665901, 4, 4, 10),
    (6825, "Seven Fingered Gloves", 634554, 3, 3, 10),
)


SEPARATE = (
    (5938, "Mythic Arcane Armor", 708601, 4, 4, 15),
    (6817, "Seeker Tap of Spellsight", 634547, 1, 1, 10),
)


def test_owned_acd_ranks_and_held_hosts():
    raw = json.loads((SHARD.parent / "raw/gearplanner_items.json").read_bytes())
    stat = "Arcane Casting Dexterity"
    for index, name, revision, printed, position, amount in ROWS + SEPARATE:
        item = raw[index]
        assert item["name"] == name and item["affixes"] == []
        grant = dict(name=stat, type="Untyped", value=str(amount))
        result = _item_affixes(item)
        assert result[position] == grant and result.count(grant) == 1
        assert item["affixes"] == []
        for field in ("affix_carrier_source", "literal_wiki_source", "armor_effect_source"):
            if field in item:
                with TestCase().assertRaises(ValueError):
                    _item_affixes(dict(item, **{field: "altered"}))
        with TestCase().assertRaises(ValueError):
            _item_affixes(dict(item, affixes=[grant]))
    assert [i for i, r in enumerate(raw) if any(a["name"] == stat for a in r["affixes"])] == []


def test_acd_receipts_reject_rank_identity_and_typed_drift():
    from src import wiki_affix_carriers as c

    raw = json.loads((SHARD.parent / "raw/gearplanner_items.json").read_bytes())
    typed = json.loads(SHARD.read_bytes())["records"]
    passive = json.loads(SHARD.with_name("passive_item_prefix_rows.json").read_bytes())["records"]
    numeric = c.ordered_numeric_hosts()
    stat = "Arcane Casting Dexterity"
    for index, name, revision, printed, _, amount in ROWS:
        item, receipt = raw[index], typed[name]
        row = passive[name] if name in passive else numeric[name]
        assert row["item_revision"] == revision == receipt["revid"]
        label = {5: "Lesser ", 10: "", 15: "Greater "}[amount] + stat
        assert row["lines"][printed] == label
        assert c._acd_tail(item, row, receipt) == [dict(name=stat, type="Untyped", value=str(amount))]
        changed = row["lines"].copy()
        changed[printed] = stat if amount != 10 else "Lesser " + stat
        for bad in (dict(row, lines=changed), dict(row, lines=[label, *row["lines"]]),
                    dict(row, name="Other"), dict(row, url="/page/Item:Other"), dict(row, slot="Ring"),
                    dict(row, ml=0), dict(row, item_revision=revision + 1)):
            with TestCase().assertRaises(ValueError):
                c._acd_tail(item, bad, receipt)
        if 5970 <= index <= 5975:
            with TestCase().assertRaises(ValueError):
                c._acd_tail(item, dict(row, effect_revision=0), receipt)
        for bad in (dict(receipt, revid=0), dict(receipt, unread=["unknown"]),
                    dict(receipt, affixes=receipt["affixes"] + [[stat, "Enhancement", amount]])):
            with TestCase().assertRaises(ValueError):
                c._acd_tail(item, row, bad)


def test_fanged_gloves_and_marilith_exact_ownership():
    from src import wiki_armor_effects as armor, wiki_literal_grants as literal
    from copy import deepcopy

    raw = json.loads((SHARD.parent / "raw/gearplanner_items.json").read_bytes())
    meta = json.loads(SHARD.with_name("wiki_item_meta.json").read_bytes())["records"]
    gloves, chain = raw[2493], raw[5692]
    assert gloves["name"] == "Fanged Gloves" and chain["name"] == "Marilith Chain"
    assert gloves["affixes"] == chain["affixes"] == []
    assert _item_affixes(gloves) == [
        dict(name="Arcane Casting Dexterity", type="Untyped", value="5"),
        dict(name="Strength", type="Enhancement", value="6")]
    assert [a["name"] for a in _item_affixes(chain)] == [
        "Enhancement Bonus (Armor)", "Seeker", "Sheltering", "DR", "Taint of Evil"]
    assert _item_affixes(chain)[3] == dict(name="DR", type="Good", value="5")
    for host in (gloves, chain):
        with TestCase().assertRaises(ValueError):
            _item_affixes(dict(host, affixes=[_item_affixes(host)[0 if host is gloves else 3]]))

    name = gloves["name"]
    proof = literal._rows(literal.RECEIPTS)[name]
    for field, value in (("position", 1), ("raw", 1), ("printed", "Arcane Casting Dexterity"),
                         ("tooltip", "Reduces failure by 10%.")):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = value
        with TestCase().assertRaises(ValueError):
            literal.restore(dict(gloves, literal_wiki_source=literal.digest(bad)), meta[name], bad)
    for bad in (dict(meta[name], revid=630729), dict(meta[name], ml=27)):
        with TestCase().assertRaises(ValueError):
            literal.restore(gloves, bad)
    from unittest.mock import patch
    direct = literal._rows(literal.SHARD / "direct_item_passive_values.json")
    typed = literal._rows(SHARD)
    for table, bad in (
        (direct, dict(direct[name], lines=["Strength +6", "Lesser Arcane Casting Dexterity"])),
        (direct, dict(direct[name], tooltips={"0": "Reduces failure by 5%."})),
        (typed, dict(typed[name], affixes=[["Arcane Casting Dexterity", "Untyped", 5],
                                          ["Strength", "Enhancement", 6]])),
    ):
        with patch.dict(table, {name: bad}), TestCase().assertRaises(ValueError):
            literal.restore(gloves, meta[name])
    name = chain["name"]
    row = json.loads(SHARD.with_name("armor_effect_prefixes.json").read_bytes())["records"][name]
    assert row["positions"] == [[4, 0], [5, 1]]
    for bad in (dict(row, revision=708315), dict(row, url="/page/Item:Epic_Marilith_Chain"),
                dict(row, prefix=row["prefix"][:4] + ["DR 5/Good", "Taint of Evil"]),
                dict(row, positions=[[5, 1]]), dict(row, positions=[[4, 0], [4, 1]]),
                dict(row, tooltips={**row["tooltips"], "DR 5/Good or Lawful": "Good and Lawful"})):
        signed = armor.signature(bad, [], chain["affix_carrier_source"])
        with TestCase().assertRaises(ValueError):
            armor.restore(dict(chain, armor_effect_source=signed), bad, meta[name])


def test_independent_acd_receipts_pin_both_revisions_and_prior_owners():
    from src import wiki_affix_carriers as c, wiki_armor_effects as armor

    raw = json.loads((SHARD.parent / "raw/gearplanner_items.json").read_bytes())
    typed = json.loads(SHARD.read_bytes())["records"]
    proofs = json.loads(SHARD.with_name("acd_effect_receipts.json").read_bytes())["records"]
    assert set(proofs) == {entry[1] for entry in SEPARATE}
    for index, name, old, pos, _, amount in SEPARATE:
        item, proof, neighbors = raw[index], proofs[name], typed[name]
        numeric = index == 5938
        current = 745188 if numeric else 744178
        row = (c.ordered_numeric_hosts() if numeric else armor.armor_effect_hosts())[name]
        label = ("Greater " if numeric else "") + "Arcane Casting Dexterity"
        assert proof["ordered_labels"] == row["lines" if numeric else "prefix"]
        assert proof["ordered_labels"][pos] == label
        assert proof["printed_index"] == pos
        assert proof["rendered_text"] == (
            f"{label}{label}: This ability reduces the arcane spell failure chance by -{amount}%.")
        assert proof["retained_revision"] == old == neighbors["revid"]
        assert proof["revision"] == current
        assert proof["source_revision_url"] == (
            f"https://ddowiki.com/index.php?title=Item:{name.replace(' ', '_')}&oldid={current}")
        assert proof.get("base_armor_asf_percent") == (10 if numeric else None)
        tail = c._separate_acd_tail(item, proof, row, neighbors)
        assert tail == [dict(name="Arcane Casting Dexterity", type="Untyped", value=str(amount))]

        def reject(host=item, direct=proof, ordered=row, typed_row=neighbors):
            with TestCase().assertRaises(ValueError):
                c._separate_acd_tail(host, direct, ordered, typed_row)

        for key, value in (
                ("name", "Other"), ("retained_revision", current), ("revision", old),
                ("source_revision_url", "wrong"), ("printed_index", pos - 1),
                ("ordered_labels", proof["ordered_labels"][::-1]),
                ("rendered_text", proof["rendered_text"].replace(f"-{amount}%", "-5%")),
                ("rendered_text", proof["rendered_text"] + " "), ("base_armor_asf_percent", 15)):
            reject(direct=dict(proof, **{key: value}))
        for field in ("ml", "type", "url", "slot"):
            reject(host=dict(item, **{field: "Other"}))
        reject(host=dict(item, affixes=tail))
        reject(typed_row=dict(neighbors, revid=current))
        reject(typed_row=dict(neighbors, affixes=neighbors["affixes"][::-1]))
        reject(typed_row=dict(neighbors, affixes=neighbors["affixes"] + [
            ["Arcane Casting Dexterity", "Untyped", amount]]))
        reject(ordered=dict(row, positions=row["positions"][::-1]))
        # Even a valid replacement signature for the earlier owner cannot
        # authorize a change to the independent receipt.
        changed = dict(row, extra_owner=label)
        if numeric:
            def sign(r):
                return c.ordered_numeric_carrier(dict(item, affixes=tail), neighbors, r)[0]
            key = "affix_carrier_source"
        else:
            def sign(r):
                return armor.signature(r, tail, item["affix_carrier_source"])
            key = "armor_effect_source"
        assert sign(row) == item[key] and sign(changed) != item[key]
        reject(host=dict(item, **{key: sign(changed)}), ordered=changed)
