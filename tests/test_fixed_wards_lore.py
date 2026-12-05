import csv
import json
from src.harvest_meta import load_structural_roster
from collections import Counter
from pathlib import Path

from src import harvest_affixes


def test_fixed_ward_lore_receipts_and_catalog_multiplicity():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    items = load_structural_roster(seed / "raw/gearplanner_items.json")
    metadata = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    hosts = Counter((i["url"], i["ml"], i["type"], i["name"], i["slot"]) for i in items)
    for filename, expected_rows, expected_copies in (
        ("fixed_wards_lore.csv", 172, 174), ("fixed_ghostly_void.csv", 21, 21)
    ):
        with (seed / filename).open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == expected_rows
        assert sum(int(row["copies"]) for row in rows) == expected_copies
        placements = harvest_affixes._fixed_item_effects(filename)
        for row in rows:
            key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
            meta = metadata[row["catalog_name"]]
            assert (meta["ml"], meta["type"], meta["slot"], meta["revid"]) == (
                key[1], key[2], key[4], int(row["item_revision"]))
            if row["effect"] == "Enhanced Ghostly":
                # The December 2 Chrome pass saw newer versions of the two
                # Legendary Cloaks of Night. The other 16 retain their revision.
                revision = {
                    "/page/Item:Legendary_Cloak_of_Night_(level_32)": 738692,
                    "/page/Item:Legendary_Cloak_of_Night_(level_36)": 738693,
                }.get(row["item_path"], meta["revid"])
                assert int(row["revision"]) == revision
            assert hosts[key] == int(row["copies"])
            assert any(pos == int(row["position"]) for pos, _ in placements[key])
