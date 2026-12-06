"""Join explicit station membership to the independent typed weapon table."""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote


def weapon_prefixes(directory):
    directory = Path(directory)
    identity = defaultdict(list)
    with (directory / "fixed_host_sockets.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["slot"] == "Weapon" and row["source_kind"] == "category":
                identity[row["item_path"]].append(row)

    families = {"heroic": ("657527", 8), "legendary": ("657527", 34), "cataclysmic": ("674490", 34)}
    hosts = {}
    seen = set()
    with (directory / "viktranium_weapon_members.csv").open(newline="", encoding="utf-8") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != ["item_path", "family", "membership_revision"]:
            raise ValueError("invalid Viktranium membership header")
        for path, family, revision in reader:
            if family not in families or path in seen or not path.startswith("/page/Item:"):
                raise ValueError(f"{path}: ambiguous Viktranium membership")
            seen.add(path)
            expected_revision, ml = families[family]
            rows = identity[path]
            if revision != expected_revision or len(rows) != 1 or rows[0]["ml"] != str(ml):
                raise ValueError(f"{path}: invalid Viktranium weapon identity")
            row = rows[0]
            key = (path, unquote(path[11:]).replace("_", " "), ml, row["category"], "Weapon")
            moods = ("Melancholic", "Dolorous", "Miserable")
            if ml == 34:
                moods += ("Woeful",)
            printed = tuple(f"Lamordia: {mood} Slot (Weapon)" for mood in moods)
            payload = (720728, family, revision, key, row["revision"], printed)
            digest = hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()
            hosts[key] = digest, tuple(sorted(f"{mood} (Weapon)" for mood in moods))
    return hosts
