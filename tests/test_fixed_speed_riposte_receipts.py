"""Guard the printed identities that determine movement and the two Riposte components."""
import csv
from pathlib import Path

from src import harvest_affixes

SEED = Path(harvest_affixes.SHARD_PATH).parent


def test_receipts_match_typed_expansion_and_normalized_levels():
    with (SEED / "fixed_speed_riposte.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len({r["item_path"] for r in rows}) == 75
    assert sum(r["effect"] == "Riposte" for r in rows) == 33
    assert {r["catalog_name"] for r in rows if r["printed_ml"] == "None"} == {
        "Boots of Minor Striding", "Boots of the Long Step", "Nimble Grasp", "Pathfinder's Boots",
    }
    for r in rows:
        assert int(r["ml"]) == (1 if r["printed_ml"] == "None" else int(r["printed_ml"]))
        assert r["copies"] == "1" and r["revision"] == r["item_revision"]
        if r["effect"] == "Speed":
            assert r["bonus_type"] == "Enhancement"
            if r["catalog_name"] == "Epic Quiver of Alacrity":
                assert r["template"] == "{{Speed|XV|Ranged}}" and r["printed"] == "15"
            else:
                assert r["template"] == "{{Striding|" + r["printed"] + "}}"
        else:
            assert r["effect"] == "Riposte" and r["bonus_type"] == "Insight"
    madstone, = [r for r in rows if r["catalog_name"] == "Madstone Boots"]
    assert (madstone["printed"], madstone["position"]) == ("20", "2")
