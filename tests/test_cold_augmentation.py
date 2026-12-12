from copy import deepcopy
from unittest import TestCase

from src.cold_of_night import HOST, NOTE, STAT, apply_presence


def test_orb_revision_identity_rank_and_position():
    host = dict(source_item=HOST, variant_id=HOST, ml=33, type="Orbs", slot="Off Hand",
                wiki_url="https://ddowiki.com/page/Item:Legendary_The_Cold_of_Night",
                affixes=[dict(stat=n) for n in ("Universal Spell Power", "Orb Bonus", "Glaciation", "Ice Lore",
                                                STAT, "Deathblock")])
    host["affixes"][4].update(bonus_type=None, value="9")
    meta = {HOST: {"revid": 633070}}
    case = TestCase()
    for change in [dict(source_item="The Cold of Night"), dict(ml=4), dict(slot="Main Hand"),
                   dict(printed_effect_note="Prior note"), dict(affixes=host["affixes"][::-1])]:
        with case.assertRaises(ValueError):
            apply_presence([dict(host, **change)], meta)
    for change in [dict(value=3), dict(bonus_type="Enhancement")]:
        bad = deepcopy(host)
        bad["affixes"][4].update(change)
        with case.assertRaises(ValueError):
            apply_presence([bad], meta)
    with case.assertRaises(ValueError):
        apply_presence([host], {HOST: {"revid": 635310}})
    apply_presence([host], meta)
    assert host["printed_effect_note"] == NOTE
    assert host["affixes"][4] == dict(stat=STAT, bonus_type="Bool", value=1)
