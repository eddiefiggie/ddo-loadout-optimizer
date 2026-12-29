"""#1467 — guard the historical inputs independently of product scoring."""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from src import placeholder_labels as labels

SEED = Path(__file__).resolve().parents[1] / "data/seed/compendium"


def test_placeholder_intake_is_exact_and_kept():
    raw = json.loads((SEED / "raw/gearplanner_items.json").read_bytes())
    meta = json.loads((SEED / "wiki_item_meta.json").read_bytes())
    assert [(i, j) for i, v in enumerate(raw) for j, a in enumerate(v["affixes"])
            if a["name"] in {"", "None", "TBD"}] == [(i, 0) for i in (
                271, 3360, 3503, 5548, 5549, 5553, 5556, 6093, 6362, 7122, 7419, 7569, 8094)]
    for i, name, revision, ml, slot, label, pos in labels.HOSTS:
        raw[i].update(ml=ml, slot=slot)
        assert raw[i]["affixes"] == [dict(name=label, type="Bool", value=1)]
    labels.check_intake(raw, meta)
    for row, change in [(raw[271], dict(name="Other")), (raw[5548], dict(affixes=[])),
                        (raw[3503], dict(ml=15)), (raw[3360]["affixes"][0], dict(value=2)),
                        (meta["records"]["Pumpkin Head"], dict(revid=726247))]:
        with patch.dict(row, change), TestCase().assertRaises(ValueError):
            labels.check_intake(raw, meta)


def test_placeholder_guard_requires_complete_population_and_preserves_neighbors():
    def build():
        return [dict(source_item=n, variant_id=n,
                     affixes=([dict(stat="Armor Class", bonus_type="Armor", value=4)] if pos else [])
                     + [dict(stat=label, bonus_type="Bool", value=1)])
                for _, n, _, _, _, label, pos in labels.HOSTS if pos is not None]
    for change in ("extra", "missing", "duplicate", "position", "neighbor", "type", "variant"):
        items = build()
        if change == "extra":
            items.append(dict(items[0], source_item="Other", variant_id="Other"))
        elif change == "missing":
            items.pop()
        elif change == "duplicate":
            items.append(dict(items[0]))
        elif change == "position":
            items[3]["affixes"].reverse()
        elif change == "neighbor":
            items[3]["affixes"][0]["value"] = 6
        elif change == "type":
            items[1]["affixes"][0]["bonus_type"] = "Enhancement"
        else:
            items[1]["variant_id"] = "Other"
        with TestCase().assertRaises(ValueError):
            labels.separate(items)
    items = build()
    labels.separate(items)
    assert items[3]["affixes"] == [dict(stat="Armor Class", bonus_type="Armor", value=4)]
    assert len(items) == 12 and all("placeholder" in i["printed_effect_note"] for i in items)
