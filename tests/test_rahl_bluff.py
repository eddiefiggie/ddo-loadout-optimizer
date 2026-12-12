from copy import deepcopy
from unittest import TestCase

from src import rahl_bluff, wiki_armor_effects


def test_rahl_rejects_changed_identity_scope_position_and_duplicate_component():
    receipt = wiki_armor_effects.armor_effect_hosts()[rahl_bluff.NAME]
    host = {k: receipt[k] for k in ("name", "url", "ml", "slot", "type")}
    host["affixes"] = [dict(name=name, type=t, value=v) for name, t, v in [
        ("Enhancement Bonus (Weapon)", "Enhancement", "+5"), ("Strength", "Enhancement", "6"),
        ("Improved Destruction", "Bool", 1), ("Deception", "Bool", 1)]]
    raises = TestCase().assertRaises
    for fields in ({"revision": 678007}, {"name": "Treason"}, {"prefix": receipt["prefix"][1:]},
                   {"tooltips": {"Deception": "+3 Enhancement qualifying sneak attack damage."}}):
        with raises(ValueError):
            rahl_bluff.restore([host], dict(receipt, **fields))
    for fields in ({"ml": 20}, {"slot": "Ring"}, {"name": "Treason"}, {"affixes": host["affixes"][1:]}):
        with raises(ValueError):
            rahl_bluff.restore([dict(host, **fields)], receipt)
    restored = deepcopy(host)
    rahl_bluff.restore([restored], receipt)
    assert restored["affixes"][:-1] == host["affixes"]
    assert restored["affixes"][-1] == dict(name="Bluff", type="Enhancement", value="3", via=rahl_bluff.VIA)
    with raises(ValueError):
        rahl_bluff.restore([restored], receipt)
