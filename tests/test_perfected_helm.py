from copy import deepcopy
from unittest import TestCase

from src.perfected_helm import NOTE, STAT, separate_augmentation


def test_augmentation_is_bound_to_item_revision_and_position():
    items = []
    records = {}
    for name, revision, ml, guard in [
        ("Perfected Helm of the Red Dragon", 633922, 30, "Legendary Magma Surge Guard"),
        ("Legendary Helm of the Red Dragon", 632461, 30, "Legendary Magma Surge Guard"),
        ("Epic Helm of the Red Dragon", 630161, 20, "Magma Surge Guard"),
    ]:
        prefix = [dict(stat="Fire Shield (fire version) clicky"), dict(stat="Strength")]
        if name.startswith("Perfected"):
            prefix.insert(0, dict(stat="Max Filigree Slots"))
        items.append(dict(source_item=name, variant_id=name, ml=ml, slot="Helmet", type="Head items",
                          wiki_url="https://ddowiki.com/page/Item:" + name.replace(" ", "_"),
                          affixes=prefix + [dict(stat=guard),
                                   dict(stat=STAT, bonus_type="Untyped", value="9"), dict(stat="Fortification")]))
        records[name] = {"revid": revision}
    case = TestCase()
    for index, host in enumerate(items):
        for change in [dict(ml=29), dict(slot="Armor"), dict(printed_effect_note="Existing note"),
                       dict(affixes=host["affixes"][::-1]),
                       dict(affixes=[dict(stat="Moved effect"), *host["affixes"]])]:
            bad = deepcopy(items)
            bad[index].update(change)
            with case.assertRaises(ValueError):
                separate_augmentation(bad, records)
        for change in [dict(value="3"), dict(bonus_type="Enhancement")]:
            bad = deepcopy(items)
            bad[index]["affixes"][-2].update(change)
            with case.assertRaises(ValueError):
                separate_augmentation(bad, records)
        with case.assertRaises(ValueError):
            separate_augmentation(items, {**records, host["source_item"]: records[items[(index + 1) % len(items)]["source_item"]]})
    control = dict(deepcopy(items[0]), source_item="Other helm")
    before = deepcopy(control)
    originals = deepcopy(items)
    separate_augmentation(items + [control], records)
    assert control == before
    for host, original in zip(items, originals):
        assert host["printed_effect_note"] == NOTE
        assert host["affixes"] == original["affixes"][:-2] + original["affixes"][-1:]
