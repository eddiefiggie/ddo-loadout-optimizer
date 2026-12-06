"""Complete accessory crafting prefixes retained from rendered category tables."""
import csv
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote


def host_prefixes(directory, table="trinket"):
    if table == "viktranium_weapon":
        from src.viktranium_weapon_hosts import weapon_prefixes
        return weapon_prefixes(directory)
    category, revision, slot = {
        "trinket": ("Trinket items", 353097, "Trinket"),
        "hand": ("Hand items", 206372, "Gloves"),
        "feet": ("Feet items", 206368, "Boots"),
        "longbow": ("Long Bows", 671066, "Weapon"),
        "shortsword": ("Short Swords", 706056, "Weapon"),
        "scimitar": ("Scimitars", 671063, "Weapon"),
        "large_shield": ("Large shields", 326875, "Offhand"),
        "tower_shield": ("Tower shields", 326878, "Offhand"),
        "buckler": ("Bucklers", 326874, "Offhand"),
        "small_shield": ("Small shields", 326877, "Offhand"),
        "heavymace": ("Heavy Maces", 671054, "Weapon"),
        "greataxe": ("Great Axes", 670965, "Weapon"),
        "orb": ("Orbs", 383631, "Offhand"),
        "eye": ("Eye items", 206373, "Goggles"),
        "heavy": ("Heavy armor", 535846, "Armor"),
        "medium": ("Medium armor", 412492, "Armor"),
        "light": ("Light armor", 412487, "Armor"),
        "cloth": ("Cloth armor", 512261, "Armor"),
        "club": ("Clubs", 671051, "Weapon"),
        "docent": ("Docents", 412496, "Armor"),
        "runearm": ("Rune Arms", 622595, "Offhand"),
        "quarterstaff": ("Quarterstaffs", 671052, "Weapon"),
        "waist": ("Waist items", 206367, "Belt"),
        "wrist": ("Wrist items", 206369, "Bracers"),
        "neck": ("Neck items", 206376, "Necklace"),
        "head": ("Head items", 206374, "Helm"),
        "back": ("Back items", 206371, "Cloak"),
        "finger": ("Finger items", 650636, "Ring"),
    }[table]
    melancholy = ("Melancholic", "Dolorous", "Miserable", "Woeful")
    menus = {}
    for size in (2, 3, 4):
        printed = tuple(f"Lamordia: {mood} Slot (Accessory)" for mood in melancholy[:size])
        # The serialized prefix places Dolorous first on these verified hosts.
        menus[printed] = tuple(f"{mood} (Accessory)" for mood in sorted(melancholy[:size]))
    if table in ("wrist", "hand", "feet"):
        menus[("Isle of Dread: Scale Slot (Accessory): Empty",)] = ("Scale (Accessory)",)
    menus[("Isle of Dread: Fang Slot (Accessory): Empty",)] = ("Fang (Accessory)",)
    menus[("Isle of Dread: Claw Slot (Accessory): Empty",)] = ("Claw (Accessory)",)
    artifact_slots = ("Scale", "Fang", "Claw", "Horn")
    artifact_lines = tuple(f"Isle of Dread: {s} Slot (Accessory): Empty" for s in artifact_slots)
    menus[artifact_lines] = tuple(f"{s} (Accessory) (artifact)" for s in sorted(artifact_slots))
    for pool in ("Ability Score", "Spell Focus", "Insightful Ability Score", "Healing Amplification", "Quality Ability Score"):
        labels = (f"Nearly Complete: {pool}",)
        menus[labels] = labels

    if table == "eye":
        menus = {k: v for k, v in menus.items() if k[0].startswith("Lamordia:") or k == ("Nearly Complete: Spell Focus",)}
    if table in ("feet", "eye"):
        menus[("Nearly Complete: Skill",)] = ("Nearly Complete: Skill",)
    if table in ("quarterstaff", "club", "longbow", "shortsword", "scimitar"):
        menus = {("Isle of Dread: Scale Slot (Weapon): Empty",): ("Scale (Weapon)",)}
        if table in ("longbow", "shortsword"):
            menus = {}
        for size in (3, 4):
            printed = tuple(f"Lamordia: {mood} Slot (Weapon)" for mood in melancholy[:size])
            menus[printed] = tuple(f"{mood} (Weapon)" for mood in sorted(melancholy[:size]))

    if table in ("greataxe", "heavymace"):
        menus = {("Isle of Dread: Scale Slot (Weapon): Empty",): ("Scale (Weapon)",)}
    if table == "club":
        menus[("Nearly Complete: Spell Focus",)] = ("Nearly Complete: Spell Focus",)
    if table in ("docent", "cloth", "heavy", "medium", "light"):
        menus = {("Nearly Complete: Ability Score",): ("Nearly Complete: Ability Score",)}
        domains = ("Armor", "Armor", "Accessory", "Accessory")
        for size in (2, 3, 4):
            pairs = list(zip(melancholy, domains))[:size]
            printed = tuple(f"Lamordia: {mood} Slot ({domain})" for mood, domain in pairs)
            menus[printed] = tuple(sorted(f"{mood} ({domain})" for mood, domain in pairs))

    if table in ("large_shield", "tower_shield", "buckler", "small_shield"):
        menus = {}
        for size in (2, 4):
            printed = tuple(f"Lamordia: {mood} Slot (Weapon)" for mood in melancholy[:size])
            menus[printed] = tuple(f"{mood} (Weapon)" for mood in sorted(melancholy[:size]))
    if table == "orb":
        menus = {(f"Nearly Complete: {pool}",): (f"Nearly Complete: {pool}",)
                 for pool in ("Skill", "Healing Amplification", "Spell Focus")}
        menus[("Lamordia: Melancholic Slot (Weapon)", "Lamordia: Dolorous Slot (Weapon)")] = (
            "Dolorous (Weapon)", "Melancholic (Weapon)")

    if table == "runearm":
        weapon = ("Melancholic (Weapon)", "Dolorous (Weapon)")
        menus = {("Nearly Complete: Skill",): ("Nearly Complete: Skill",)}
        for labels in (weapon, (*weapon, "Melancholic (Armor)")):
            printed = tuple("Lamordia: " + label.replace(" (", " Slot (") for label in labels)
            menus[printed] = tuple(sorted(labels))

    hosts = {}
    with (Path(directory) / f"{table}_crafting_rows.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            path = row["item_path"]
            printed = tuple(row["printed_lines"].split("|"))
            if None in row or not path.startswith("/page/Item:") or printed not in menus:
                raise ValueError(f"{path}: invalid trinket menu receipt")
            key = (path, unquote(path[11:]).replace("_", " "), int(row["ml"]), category, slot)
            if key in hosts:
                raise ValueError(f"{path}: duplicate trinket menu")
            payload = json.dumps(["Category:" + category.replace(" ", "_"), revision, key, printed], separators=(",", ":"))
            hosts[key] = hashlib.sha256(payload.encode()).hexdigest(), menus[printed]
    return hosts
