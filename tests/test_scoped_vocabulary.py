"""Offline integration against the assembled catalog and the release export."""
import json
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from src import crafting_catalog, scoped_vocabulary, vocabulary

ROOT = Path(__file__).resolve().parents[1]


def test_reviewed_vocabulary_occurrences_and_scope():
    catalog = crafting_catalog.load_catalog()
    data = json.loads((ROOT / "web/data/items.json").read_text())
    meta = json.loads((ROOT / "data/seed/compendium/wiki_item_meta.json").read_text())["records"]

    def run():
        return scoped_vocabulary.reviewed_occurrences(catalog, data, meta)

    result = run()
    assert Counter(k[0] for k in result) == {"catalog": 35, "shared": 35, "variant": 35, "set": 1}
    assert Counter(result.values())[scoped_vocabulary.TENDON] == 51

    host = "Hide of the Goristro"
    row = catalog[scoped_vocabulary.TACTICS][host][2]
    shield = data["roll_groups_per_item"]["Shield of Morning (level 17)"][0]
    tier = data["augment_set_defs"]["Subtle Blade"]["tiers"][0]
    for target, change in (
        (meta[host], {"revid": 1}),
        (catalog[scoped_vocabulary.TACTICS], {"Unknown host": [row]}),
        (catalog[scoped_vocabulary.GENERAL], {host: [row]}),
        (row, {"effect_detail": "10% chance to Hamstring."}),
        (row["affixes"][0], {"type": "Enhancement"}),
        (row["affixes"][0], {"value": "10"}),
        (shield, {"stat": "Damage Reduction"}),
        (shield, {"unit": "pct"}),
        (tier, {"pieces_required": 2}),
        (tier, {"affixes": tier["affixes"] * 2}),
        (tier["affixes"][0], {"stat": "all Tactical DCs and Assassinate"}),
    ):
        with patch.dict(target, change):
            try:
                run()
            except vocabulary.IntegrityError:
                continue
            raise AssertionError(f"accepted scoped grant mutation {change!r}")


def test_assembled_curve_uses_stat_independently_of_recipe_display_name():
    baseline = vocabulary._load(vocabulary.VOCAB_REGISTRIES_PATH)
    aliases, _ = vocabulary.load_affix_aliases()
    native = [{"name": "Strength", "type": "Enhancement", "value": 1}]
    curve = {"name": "Recipe display label", "stat": "Strength",
             "bonus_type": "Enhancement", "values_by_ml": [1, 2]}
    for payload in (curve, dict(curve, value=1)):
        assert vocabulary.check_referential_integrity(
            native, [payload], native, baseline, aliases, complete_channels=True) == 3
        for change in ({"stat": "Unknown fixture"}, {"bonus_type": "Unknown fixture"}):
            with patch.dict(payload, change):
                try:
                    vocabulary.check_referential_integrity(
                        native, [payload], native, baseline, aliases, complete_channels=True)
                except vocabulary.IntegrityError:
                    continue
                raise AssertionError(f"accepted invalid curve {change!r}")


def test_complete_channels_rejects_malformed_reference_fields():
    baseline = {"affix_names": ["Strength"], "bonus_types": ["Enhancement"]}
    channels = ("items", "crafting", "sets")
    for name, kind in (("name", "type"), ("stat", "bonus_type")):
        valid = {name: "Strength", kind: "Enhancement", "value": 2}
        for index, channel in enumerate(channels):
            populations = [[valid], [valid], [valid]]
            for field in (name, kind):
                for malformed in (None, 17, False, [], "", "  "):
                    populations[index] = [valid, {**valid, field: malformed}]
                    try:
                        vocabulary.check_referential_integrity(
                            *populations, baseline, {}, complete_channels=True)
                    except vocabulary.IntegrityError as exc:
                        assert f"invalid {field} in {channel}" in str(exc)
                    else:
                        raise AssertionError((channel, field, malformed))
            populations[index] = [{name: "Strength", "value": 2}]
            assert vocabulary.check_referential_integrity(
                *populations, baseline, {}, complete_channels=True) == 3


def test_optional_audit_preserves_unresolved_export_occurrences():
    data = json.loads((ROOT / "web/data/items.json").read_text())
    baseline = vocabulary._load(vocabulary.VOCAB_REGISTRIES_PATH)
    aliases, _ = vocabulary.load_affix_aliases()

    def expect_failure(items, message):
        try:
            vocabulary.check_referential_integrity(
                items, data["roll_groups_per_item"], data["augment_set_defs"],
                baseline, aliases, complete_channels=True)
        except vocabulary.IntegrityError as exc:
            assert str(exc) == message
        else:
            raise AssertionError("untouched unresolved population passed the optional audit")

    expect_failure(data["items"],
                   "unknown affix name 'Movement Speed' in items not in the frozen registry "
                   "(new-name event — regenerate + adjudicate)")
    # #1467 — no placeholder is exported. Replay the three historical
    # malformed entries independently to keep the audit fail-closed.
    assert not any(a["name"] in ("", "None", "TBD") for item in data["items"] for a in item["affixes"])
    for name, index in [("Lousy Chain Docent?", 0), ("Lousy Chainshirt", 1), ("Lucky Hat", 0)]:
        host, = [v for v in data["items"] if v["variant_id"] == name]
        assert len(host["affixes"]) == index and "blank placeholder" in host["printed_effect_note"]
        row = {"name": "", "type": "Bool", "value": "1", "eligible": True}
        expect_failure([row], "invalid name in items: expected a nonempty string")


def test_malformed_explicit_siblings_cannot_hide_among_valid_grants():
    baseline = {"affix_names": ["Strength"], "bonus_types": ["Enhancement"]}
    native = {"name": "Strength", "type": "Enhancement", "value": 1}
    curve = {"stat": "Strength", "bonus_type": "Enhancement", "values_by_ml": [1]}
    for channel in range(3):
        for bad in ({"type": "Enhancement", "value": 1},
                    {"bonus_type": "Enhancement", "value": 1},
                    {"name": "Strength", "bonus_type": "Enhancement", "value": 1},
                    {"stat": "Strength", "type": "Corrupt type", "value": 1},
                    {**curve, "type": "Corrupt type"}, {"stat": "Strength"}, None):
            populations = [{"affixes": [native, curve]} for _ in range(3)]
            populations[channel]["affixes"].append(bad)
            try:
                vocabulary.check_referential_integrity(
                    *populations, baseline, {}, complete_channels=True)
            except vocabulary.IntegrityError as exc:
                assert str(exc) == "malformed explicit affix at index 2"
            else:
                raise AssertionError((channel, bad))


def test_direct_and_nested_grants_share_shape_validation_in_each_channel():
    baseline = {"affix_names": ["Strength"], "bonus_types": ["Enhancement"]}
    valid = [
        {"name": "Strength", "value": 1},
        {"stat": "Strength", "value": 1},
        {"name": "Strength", "type": "Enhancement", "value": 1},
        {"stat": "Strength", "bonus_type": "Enhancement", "value": 1},
        {"name": "display label", "stat": "Strength", "values_by_ml": [1]},
    ]
    malformed = [
        {**valid[0], "bonus_type": "Unexpected"},
        {**valid[1], "type": "Unexpected"},
        {**valid[2], "bonus_type": "Enhancement"},
        {**valid[3], "type": "Enhancement"},
        {**valid[4], "type": "Unexpected"},
        {"type": "Enhancement", "value": 1},
        {"bonus_type": "Enhancement", "value": 1},
    ]
    for channel in range(3):
        for nested in (False, True):
            rows = valid.copy()
            populations = [[valid[0]] for _ in range(3)]
            populations[channel] = {"affixes": rows} if nested else rows
            assert vocabulary.check_referential_integrity(
                *populations, baseline, {}, complete_channels=True) == len(valid) + 2
            for bad in malformed:
                rows.append(bad)
                try:
                    vocabulary.check_referential_integrity(
                        *populations, baseline, {}, complete_channels=True)
                except vocabulary.IntegrityError as exc:
                    expected = f"explicit affix at index {len(valid)}" if nested else "direct affix"
                    assert str(exc) == f"malformed {expected}"
                else:
                    raise AssertionError((channel, nested, bad))
                rows.pop()
