"""Direct defensive-effect receipts are scoped to individual identities."""
import csv
import json
from src.harvest_meta import load_structural_roster
from collections import Counter, defaultdict
from pathlib import Path

from src import harvest_affixes as harvest, harvest_meta

SEED = Path(harvest.SHARD_PATH).parent


def test_defensive_effect_copy_counts_and_source_ranks():
    with (SEED / "defensive_effects.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    metadata = json.loads((SEED / "wiki_item_meta.json").read_text())["records"]
    hosts = defaultdict(list)
    normalized, _ = harvest_meta.apply(raw, harvest_meta.load(), harvest_meta.load_rulings())
    for item in normalized:
        hosts[item["url"], item["name"], item["ml"], item["type"], item["slot"]].append(item)
    counts = Counter()
    for row in rows:
        copies = int(row["copies"])
        if not copies:
            continue
        name, ml = row["catalog_name"], int(row["ml"])
        group = hosts[row["item_path"], name, ml, row["category"], row["slot"]]
        assert len(group) == copies and all(i == group[0] for i in group)
        m = metadata[name]
        assert (m["ml"], m["type"], m["slot"], m["revid"]) == (
            ml, row["category"], row["slot"], int(row["item_revision"]))
        assert all(a["name"] != row["effect"] for a in group[0]["affixes"])
        if row["effect"] == "Deathblock":
            assert row["revision"] == "695513" and row["printed"] == row["ml"]
        else:
            assert row["revision"] == "592302" and row["printed"] in "12345"
            assert row["item_path"] != "/page/Item:Dream_Edge"
        counts[row["effect"]] += copies
    assert counts == {"Deathblock": 74, "Good Luck": 63}
    assert all(int(r["copies"]) == 0 for r in rows if "/" in r["printed"])


def test_defensive_grants_require_exact_identity_and_reject_duplicates():
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    for name, grant in [("Thanatos Weave", {"name": "Deathblock", "type": "Bool", "value": 1}),
                        ("Memoriam", {"name": "Good Luck", "type": "Luck", "value": "4"})]:
        item = next(i for i in raw if i["name"] == name)
        controls = [dict(item, **{k: v}) for k, v in
                    [("url", "/page/Item:Control"), ("ml", 99), ("name", "Other"),
                     ("type", "Control"), ("slot", "Control")]]
        output, _ = harvest.apply([item, *controls], {}, switched=())
        assert output[0]["affixes"].count(grant) == 1
        assert all(grant not in i["affixes"] for i in output[1:])
        try:
            harvest.apply([dict(item, affixes=[*item["affixes"], grant])], {}, switched=())
        except ValueError as exc:
            assert grant["name"] in str(exc)
        else:
            raise AssertionError("duplicate fixed effect accepted")
