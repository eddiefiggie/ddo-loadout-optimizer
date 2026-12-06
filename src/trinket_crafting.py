"""Complete crafting prefixes printed in Category:Trinket_items, revision 353097."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote


def host_prefixes(directory):
    melancholy = ("Melancholic", "Dolorous", "Miserable", "Woeful")
    menus = {}
    for size in (2, 3, 4):
        printed = tuple(f"Lamordia: {mood} Slot (Accessory)" for mood in melancholy[:size])
        # The serialized prefix places Dolorous first on these verified hosts.
        menus[printed] = tuple(f"{mood} (Accessory)" for mood in sorted(melancholy[:size]))
    menus[("Isle of Dread: Fang Slot (Accessory): Empty",)] = ("Fang (Accessory)",)
    for pool in ("Ability Score", "Spell Focus", "Insightful Ability Score"):
        labels = (f"Nearly Complete: {pool}",)
        menus[labels] = labels

    hosts = {}
    with (Path(directory) / "trinket_crafting_rows.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            path = row["item_path"]
            printed = tuple(row["printed_lines"].split("|"))
            if None in row or not path.startswith("/page/Item:") or printed not in menus:
                raise ValueError(f"{path}: invalid trinket menu receipt")
            key = (path, unquote(path[11:]).replace("_", " "), int(row["ml"]), "Trinket items", "Trinket")
            if key in hosts:
                raise ValueError(f"{path}: duplicate trinket menu")
            payload = json.dumps(["Category:Trinket_items", 353097, key, printed], separators=(",", ":"))
            hosts[key] = hashlib.sha256(payload.encode()).hexdigest(), menus[printed]
    return hosts
