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


def test_owned_acd_ranks_and_held_hosts():
    raw = json.loads((SHARD.parent / "raw/gearplanner_items.json").read_bytes())
    stat = "Arcane Casting Dexterity"
    for index, name, revision, printed, position, amount in ROWS:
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
    assert [i for i, r in enumerate(raw) if any(a["name"] == stat for a in r["affixes"])] == [2493, 5938, 6817]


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
