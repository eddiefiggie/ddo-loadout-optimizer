"""Offline occurrence checks against retained fixed-item and roll receipts."""
import csv
import json
import re
from urllib.parse import unquote
from pathlib import Path

from src.planner_items import _slot
from src.dr_qualifiers import CONDITIONAL_QUALIFIERS
from src.vocabulary import IntegrityError

SEED = Path(__file__).resolve().parents[1] / "data/seed/compendium"


def require(condition, context):
    if not condition:
        raise IntegrityError(f"unverified projection: {context}")


def equal(actual, expected, context):
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True), context)


def _worn(stat, kind, value, via=None):
    row = {"name": stat, "type": kind, "value": str(value), "eligible": True}
    if via:
        row["via"] = via
    return row


def reviewed_projections(dataset, catalog, metadata):
    """Return verified occurrence coordinates, leaving the supplied data untouched."""
    items = {}
    for item in dataset["items"]:
        key = item["variant_id"]
        require(key not in items, key)
        items[key] = item
    decisions = {}

    def host(name, revision):
        item = items[name]
        require(item["source_item"] == name and metadata.get(name, {}).get("revid") == revision, name)
        return item

    def component(item, stat, related, expected):
        affixes = item["affixes"]
        matches = [(i, a) for i, a in enumerate(affixes) if related(a)]
        equal([a for _, a in matches], expected, item["variant_id"])
        index = next(i for i, a in matches if a["name"] == stat)
        decisions["worn", item["variant_id"], index] = stat

    # Individual Striding and ranged Speed receipts; Equipment Void Lore uses
    # Spell Lore 682774, Insightful Void Lore uses category 660731.
    for filename, effect in (("fixed_speed_riposte", "Speed"), ("fixed_equipment_lore", "Void Lore"),
                             ("fixed_ghostly_void", "Insightful Void Lore")):
        with (SEED / (filename + ".csv")).open(newline="") as stream:
            for r in csv.DictReader(stream):
                if r["effect"] != effect:
                    continue
                item = host(r["catalog_name"], int(r["item_revision"]))
                require((item["ml"], item["slot"], item["type"], item["wiki_url"]) ==
                        (int(r["ml"]), r["slot"], r["category"], "https://ddowiki.com" + r["item_path"]), r)
                kind, value = r["bonus_type"], r["printed"]
                if effect == "Speed":
                    ranged = r["template"] == "{{Speed|XV|Ranged}}"
                    require(kind == "Enhancement" and (ranged or r["template"] == "{{Striding|" + value + "}}"), r)
                    expected = [_worn("Movement Speed", kind, 30 if ranged else value, "Speed")]
                    if ranged:
                        expected.append(_worn("Ranged Alacrity", kind, 15, "Speed"))
                    component(item, "Movement Speed", lambda a: a.get("via") == "Speed" or
                              a["name"] == "Movement Speed", expected)
                else:
                    require(kind == ("Equipment" if effect == "Void Lore" else "Insight"), r)
                    component(item, "Poison Lore", lambda a: a["name"] in {"Poison Lore", "Void Lore"},
                              [_worn("Void Lore", kind, value), _worn("Poison Lore", kind, value, "Void Lore")])

    for filename in ("passive_item_prefix_rows", "ordered_numeric_category_rows"):
        records = json.loads((SEED / (filename + ".json")).read_text())["records"]
        for name, record in records.items():
            matches = [m for line in record["lines"] if isinstance(line, str)
                       if (m := re.fullmatch(r"Legendary Conditioning \+(\d+)%", line))]
            # Conditional DR retains the exact printed magnitude and bypass in
            # its presence label (#223). Material and unconditional DR use other rules.
            dr = [line for line in record["lines"] if isinstance(line, str)
                  and re.fullmatch(r"DR [1-9]\d*/[A-Za-z]+", line)
                  and line.split("/")[1] in CONDITIONAL_QUALIFIERS]
            if dr:
                item = host(name, record["item_revision"])
                require((item["ml"], item["type"], item["slot"], item["wiki_url"]) ==
                        (record["ml"], record["type"], _slot(record["slot"]), "https://ddowiki.com" + record["url"]), name)
                labels = {line for line in dr}
                actual = [(i, a) for i, a in enumerate(item["affixes"])
                          if a["name"] in labels or a["name"] == "DR"]
                equal([a for _, a in actual], [_worn(line, "Bool", 1) for line in dr], name)
                for i, row in actual:
                    decisions["worn", name, i] = row["name"]
            if not matches:
                continue
            require(len(matches) == 1, name)
            item = host(name, record["item_revision"])
            require((item["ml"], item["slot"], item["type"], item["wiki_url"]) ==
                    (record["ml"], _slot(record["slot"]), record["type"], "https://ddowiki.com" + record["url"]), name)
            component(item, "Conditioning", lambda a: a["name"] == "Conditioning",
                      [_worn("Conditioning", "Legendary", matches[0][1], "Legendary Conditioning")])

    # Named item rolls: Changestone 635308 and Skullduggery Kit VI/X.
    hosts = [("The Changestone", 635308, "One of the following", 2, 15)]
    for level, rev in ((14, 649585), (15, 649580), (16, 649788), (25, 649805), (26, 649196), (27, 649200)):
        hosts.append((f"Skullduggery Kit (level {level})", rev, "One of the following bonuses", 12,
                      6 if level < 20 else 10))
    for name, rev, pool, index, rating in hosts:
        item = host(name, rev)
        values = (("Movement Speed", 30), ("Melee Alacrity", rating), ("Ranged Alacrity", rating))
        native = {"roll_name": "Speed", "affixes": [
            {"name": n, "type": "Enhancement", "value": f"{v}%"} for n, v in values]}
        exported = {"roll_name": "Speed", "raw": pool, "affixes": [
            {"stat": n, "bonus_type": "Enhancement", "unit": "pct", "value": v} for n, v in values]}
        group = item["roll_groups"][0]
        require(group["raw"] == pool, name)
        for channel, options, expected in (("native", catalog[pool][name], native),
                                           ("shared", dataset["roll_groups_per_item"][name], exported),
                                           ("variant", group["options"], exported)):
            equal([(j, o) for j, o in enumerate(options) if o.get("roll_name") == "Speed"],
                  [(index, expected)], name)
            decisions[channel, name, pool, index, 0] = "Movement Speed"

    # Legendary Bulwark 738143, Blackstone Liturgy 736607 (#1005, named-hub-augments).
    tier, = dataset["augment_set_defs"]["Legendary Bulwark"]["tiers"]
    equal([tier["pieces_required"], tier["affixes"]], [3, [
        {"stat": "Conditioning", "bonus_type": "Legendary", "value": 10, "unit": "pct"}]], "Legendary Bulwark")
    decisions["set", "Legendary Bulwark", 3, 0] = "Conditioning"
    name = "The Blackstone Liturgy"
    options = catalog["Purple Augment Slot"]["*"]
    require([i for i, o in enumerate(options) if o.get("name") == name] == [4], name)
    option = options[4]
    require(option["ml"] == 32 and option["quests"] == ["Fire Over Morgrave"], name)
    pair = ("Negative Spell Power", "Poison Spell Power")
    equal(option["affixes"], [{"name": "item becomes a Spellcasting Implement", "type": "Bool", "value": 1},
                              *({"name": n, "type": "Equipment", "value": "153"} for n in pair)], name)
    decisions["native", "Purple Augment Slot", 4, 2] = pair[1]
    item = items[name]
    require((item["source_item"], item["ml"], item["slot"]) == (name, 32, "Purple"), name)
    component(item, pair[1], lambda a: a["name"] in {*pair, "Nullification"},
              [_worn("Nullification", "Equipment", 153), _worn(pair[1], "Equipment", 153)])
    # Named_item_sets 730838; full Dreadkeeper member lists 422920/422921,
    # and the Astute Alchemist crown and pendant at 631765/631766.
    memberships = [("Legendary Alchemist's Crown", "Astute Alchemist", 631765),
                   ("Legendary Alchemist's Pendant", "Astute Alchemist", 631766)]
    with (SEED / "fixed_category_memberships.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            name = unquote(row["item_path"].removeprefix("/page/Item:")).replace("_", " ")
            source = {"Dreadkeeper": "422920", "Legendary Dreadkeeper": "422921"}
            if row["membership"] in source:
                require(row["source_revision"] == source[row["membership"]] and row["copies"] == "1", row)
                memberships.append((name, row["membership"], metadata[name]["revid"]))
    require(len(set(memberships)) == len(memberships) == 14, "Poison set memberships")
    for name, membership, revision in memberships:
        item = host(name, revision)
        tiers = [t for t in item["parsed_set_bonuses"] if t["set"] == membership]
        require(len(tiers) == 1, name)
        tier = tiers[0]
        alchemist = membership == "Astute Alchemist"
        require(tier["pieces_required"] == (2 if alchemist else 3) and tier["wiki_url"] ==
                "https://ddowiki.com/index.php?title=Named_item_sets&oldid=730838", name)
        power, lore = (25, 5) if membership == "Dreadkeeper" else (30, 6)
        expected = {"Poison Spell Power": (power, "flat"), "Poison Lore": (lore, "pct")}
        if not alchemist:
            # Preserve the serialized independent negative-energy grants and their units.
            expected.update({"Nullification": (power, "flat"), "Void Lore": (lore, "flat")})
        channels = {"Poison Spell Power", "Poison Lore", "Nullification", "Void Lore", "Negative Spell Power", "Negative Lore"}
        actual = [a for a in tier["affixes"] if a["stat"] in channels]
        require(len(actual) == len(expected) and {a["stat"] for a in actual} == expected.keys(), name)
        for index, row in enumerate(tier["affixes"]):
            stat = row["stat"]
            if stat in expected:
                value, unit = expected[stat]
                suffix = "%" if unit == "pct" else ""
                equal(row, {"stat": stat, "value": value, "unit": unit, "bonus_type": "Artifact",
                            "raw": f"+{value}{suffix} Artifact bonus to {stat}"}, name)
                if stat.startswith("Poison "):
                    decisions["set", name, membership, index] = stat
    # Four ML27 armor receipts from the Celestial category tables, and the
    # individual Boots of Blessed Travels infobox. Speed XV mechanics: 682815.
    with (SEED / "celestial_category_lines.csv").open(newline="") as stream:
        celestial = {r["item"]: r["lines"].split("|") for r in csv.DictReader(stream)}
    boots = json.loads((SEED / "passive_item_prefix_rows.json").read_text())["records"]["Boots of Blessed Travels"]
    for name, revision in (("Breastplate of the Celestial Avenger", 628772),
                           ("Scalemail of the Celestial Avenger", 634470),
                           ("Docent of the Celestial Avenger", 647833),
                           ("Leathers of the Celestial Archer", 631721),
                           ("Boots of Blessed Travels", 628666)):
        item = host(name, revision)
        is_boots = name == boots["name"]
        lines = boots["lines"] if is_boots else celestial[name]
        require(lines.count("Speed XV") == 1 and item["ml"] == (26 if is_boots else 27), name)
        component(item, "Movement Speed", lambda a: a.get("via") == "Speed" or a["name"] == "Movement Speed",
                  [_worn(n, "Enhancement", v, "Speed") for n, v in (
                      ("Movement Speed", 30), ("Melee Alacrity", 15), ("Ranged Alacrity", 15))])

    # Gianthold origin table, 650013. Charges are shared by the ML12 base,
    # end chest and chain reward; the socket and Magnetism are origin-specific.
    cloak = "Jeweled Cloak (level 12)"
    host(cloak, 650013)
    for suffix in ("", " [End chest]", " [Chain end reward]"):
        name = cloak + suffix
        item = items[name]
        require((item["source_item"], item["ml"], item["slot"], item["type"], item["wiki_url"]) ==
                (name, 12, "Cloak", "Back items", "https://ddowiki.com/page/Item:Jeweled_Cloak_(level_12)"), name)
        component(item, "Spell Absorption", lambda a: a["name"] == "Spell Absorption",
                  [dict(_worn("Spell Absorption", "Bool", 1), charges=5, recharge_per_day=5)])
    return decisions
