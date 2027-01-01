"""#911: review every surviving intake occurrence, independently of stat parsing."""
from collections import Counter
import json
from pathlib import Path

LEDGER = Path(__file__).resolve().parents[1] / "data/seed/compendium/source_dispositions.json"
# Only these previously reviewed exceptions retain their existing treatment.
EXCEPTIONS = {3503: "index", 5553: "no_fixed", 663: "warning", 1099: "warning",
              1785: "warning", 3887: "warning", 8104: "warning"}


def apply(items, raw, records, ledger):
    """One pending occurrence blocks the entire exact variant, including shared bow rows."""
    by_id = {v["variant_id"]: v for v in items}
    if len(by_id) != len(items):
        raise ValueError("Duplicate variant in source review")
    expected = []
    pending = {}
    for i, row in enumerate(raw):
        for j, grant in enumerate(row["affixes"]):
            name = row["name"]
            if i == 3503:
                if (name != "Leaves of the Forest" or row.get("structure_source") != "excluded_index_714483"
                        or name in by_id):
                    raise ValueError("Recheck excluded family index")
                host, revision = {}, 714483
            else:
                host = by_id.get(name)
                if not host or host["source_item"] != name:
                    raise ValueError(f"Recheck source identity for {i}/{j}")
                revision = records[name]["revid"]
            decision = EXCEPTIONS.get(i, "placeholder" if grant["name"] in ("", "None") else "unresolved")
            expected.append(dict(raw=i, position=j, source=name, revision=revision, grant=grant,
                                 variant=host.get("variant_id"), ml=host.get("ml"), slot=host.get("slot"),
                                 url=host.get("wiki_url"), decision=decision))
            if decision in ("placeholder", "unresolved"):
                pending.setdefault(name, []).append(f"{i}/{j}")
    if expected != ledger or len(pending) != 225 or Counter(x["decision"] for x in expected) != {
            "unresolved": 231, "placeholder": 11, "warning": 5, "no_fixed": 1, "index": 1}:
        raise ValueError("Reconcile #911 source dispositions with the exact intake and export")
    if Counter(v["source_item"] for v in items if v["source_item"] in pending) != Counter(pending.keys()):
        raise ValueError("Recheck expanded source variants")
    for name, positions in pending.items():
        by_id[name]["source_pending"] = positions


def annotate(items, path, records):
    with open(path, encoding="utf-8") as stream:
        raw = json.load(stream)
    apply(items, raw, records, json.loads(LEDGER.read_text(encoding="utf-8")))
