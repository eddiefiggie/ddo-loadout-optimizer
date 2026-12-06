"""#906 — the build takes item metadata from our own wiki harvest.

The overlay replaces stated fields, keeps gear-planner's value only where the page
states nothing (counted as a fallback) or a ruling says so, and refuses a vendored
dump it does not fully describe."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import harvest_meta as HM  # noqa: E402
from src import planner_items  # noqa: E402

DATASET = os.path.join(ROOT, "web", "data", "items.json")
RAW = [{"name": "A", "ml": 1, "slot": "Weapon", "type": "Daggers", "quests": ["Old"], "affixes": [{"name": "x"}]},
       {"name": "B", "ml": 7, "slot": "Belt", "type": "Waist items", "quests": None},
       {"name": "Index Page", "ml": 1, "slot": "Armor", "type": "Medium armor"}]
SHARD = {"records": {"A": {"ml": 12, "slot": "Weapon", "type": "Daggers", "quests": ["New"], "revid": 1},
                     "B": {"slot": "Necklace", "type": "Neck items", "revid": 2}},
         "excluded": {"Index Page": "not an item"}}


def test_stated_fields_replace_upstream_and_unstated_ones_fall_back():
    out, st = HM.apply(RAW, SHARD)
    a, b = out[0], out[1]
    assert (a["ml"], a["quests"]) == (12, ["New"]) and a["affixes"] == [{"name": "x"}], "affixes are untouched"
    assert b["ml"] == 7 and b["quests"] is None, "the page states no level or quest, so upstream's stays"
    assert b["slot"] == "Necklace"
    assert st["ml"] == {"wiki": 1, "changed": 1, "fallback": 1, "ruled_gp": 0}
    assert st["problems"] == [] and RAW[0]["ml"] == 1, "the input is not mutated"


def test_a_ruling_for_gear_planner_keeps_upstreams_value():
    out, st = HM.apply(RAW, SHARD, {("B", "slot"): "gp", ("B", "type"): "gp"})
    assert (out[1]["slot"], out[1]["type"]) == ("Belt", "Waist items")
    assert st["slot"]["ruled_gp"] == 1


def test_a_vendored_record_the_harvest_never_saw_is_refused():
    _, st = HM.apply(RAW + [{"name": "Brand New"}], SHARD)
    assert any("Brand New" in p and "re-harvest" in p for p in st["problems"])


def test_a_shard_record_no_longer_vendored_is_refused():
    _, st = HM.apply(RAW[:1] + RAW[2:], SHARD)
    assert any("'B'" in p and "no longer vendored" in p for p in st["problems"])


def test_a_quest_only_correction_supplies_its_quest_and_goes_stale_when_a_quest_arrives():
    corr = {"quests": ["The Night Revels"]}
    assert planner_items.apply_ml_correction({"name": "C", "ml": 4, "quests": None}, corr)["quests"] == ["The Night Revels"]
    try:
        planner_items.apply_ml_correction({"name": "C", "ml": 4, "quests": ["Joe"]}, corr)
    except ValueError as e:
        assert "stale" in str(e)
    else:
        raise AssertionError("a quest-only correction over a record with quests must fail")


def test_the_committed_shard_covers_the_vendored_dump():
    with open(planner_items.RAW_PATH, encoding="utf-8") as fh:
        raw = json.load(fh)
    _, st = HM.apply(raw, HM.load(), HM.load_rulings())
    assert st["problems"] == [], st["problems"][:3]
    assert st["records"] > 8000


def test_the_build_stamps_where_each_field_came_from():
    if not os.path.exists(DATASET):
        raise AssertionError("web/data/items.json is missing — build it first")
    with open(DATASET, encoding="utf-8") as fh:
        hm = json.load(fh)["metadata"]["planner_coverage"]["harvest_meta"]
    assert hm["ml"]["wiki"] > 8000 and hm["ml"]["fallback"] == 0
    assert hm["ml"]["changed"] == 0
    # #915 — the dual-slot items take the wiki's infobox slot; the other one is
    # `worn_slots`, so no slot or type is ruled for gear-planner any more.
    assert hm["slot"]["ruled_gp"] == 0 and hm["slot"]["changed"] == 6 and hm["type"]["changed"] == 8
    assert hm["worn_slots"]["wiki"] == 12, "both gear-planner records of each of the six dual-slot items"
    assert hm["quests"]["changed"] == 20


def test_reviewed_empty_quests_preserve_lineage_and_detect_new_direct_routes():
    from src import crafting_lineage

    shard = HM.load()
    reviewed = {name for name, row in shard["records"].items() if row.get("quests") == []}
    no_drop = {
        "+1 Starter Heavy Steel Shield", "+1 Starter Heavy Wooden Shield",
        "Cataclysmic Buckler", "Cataclysmic Large Shield", "Cataclysmic Small Shield",
        "Cataclysmic Tower Shield", "Coronach (historic)",
    }
    assert reviewed == set(crafting_lineage.load()) | no_drop | set(shard["reviewed_empty_blade_locations"])
    assert len(reviewed) == 215
    _, stats = HM.apply([{"name": "Epic Golden Guile", "quests": ["New chest"]}],
                        {"records": {"Epic Golden Guile": {"quests": []}}})
    assert any("New" in p or "upstream now records a quest" in p for p in stats["problems"])
    with open(DATASET, encoding="utf-8") as fh:
        data = json.load(fh)
    assert data["metadata"]["planner_coverage"]["harvest_meta"]["quests"] == {
        "wiki": 8220, "fallback": 1, "changed": 20, "ruled_gp": 0,
    }
    flagged = {v["source_item"] for v in data["items"] if v["source_item"] in reviewed and v.get("no_drop_source")}
    assert flagged == no_drop


def test_night_revels_labels_survive_removal_of_planner_quest_fields():
    from collections import Counter
    from src.acquisition_filters import NIGHT_REVELS_ITEMS

    shard = HM.load()
    names = (NIGHT_REVELS_ITEMS & shard["records"].keys()) - {"Bottled Fear"}
    assert len(names) == 132
    assert not planner_items.load_ml_corrections()
    with open(planner_items.RAW_PATH, encoding="utf-8") as fh:
        rows = [row for row in json.load(fh) if row["name"] in names]
    counts = Counter(row["name"] for row in rows)
    assert len(rows) == 141
    assert {n for n, count in counts.items() if count == 2} == {
        f"Spectral Longbow (level {ml})" for ml in range(4, 37, 4)
    }
    for row in rows:
        row.pop("quests", None)
    subset = {"records": {n: shard["records"][n] for n in names}}
    owned, stats = HM.apply(rows, subset)
    assert not stats["problems"]
    assert stats["quests"]["wiki"] == 141
    assert all(row["quests"] == ["The Night Revels"] for row in owned)


def test_manifestations_keep_empty_farming_and_squilliam_rejects_new_drops():
    shard = HM.load()
    pages = shard["reviewed_empty_blade_locations"]
    assert len(pages) == 28
    with open(DATASET, encoding="utf-8") as f:
        items = {row["variant_id"]: row for row in json.load(f)["items"]}
    for name, rev in pages.items():
        assert shard["records"][name]["revid"] == rev
        assert not items[name]["location_quest"]
        assert not items[name].get("no_drop_source")
        assert not items[name].get("acquisition_routes")
    name = "Sir Squilliam IV, Esq."
    subset = {"records": {name: shard["records"][name]}}
    for quests, stale in [(["Epic Crafting"], False), (["Epic Crafting", "New Chest"], True)]:
        _, stats = HM.apply([{"name": name, "quests": quests}], subset)
        assert bool(stats["problems"]) == stale
    assert not items["Sun Flask"].get("acquisition_routes")


def test_fixed_category_rosters_preserve_exact_hosts_and_copy_counts():
    import csv
    from collections import Counter

    seed = os.path.dirname(HM.SHARD_PATH)
    with open(os.path.join(seed, "fixed_category_memberships.csv"), newline="") as stream:
        rows = list(csv.DictReader(stream))
    raw = HM.load_structural_roster(os.path.join(seed, "raw", "gearplanner_items.json"))
    members = HM.category_memberships()
    receipts = {(row["item_path"], int(row["ml"]), row["category"], row["slot"]): row for row in rows}
    assert len(rows) == 1410
    assert len(receipts) == len(members) == 1386
    copies = Counter()
    for item in raw:
        identity = item["url"], item["ml"], item["type"], item["slot"]
        if identity in receipts:
            assert set(members[identity]).isdisjoint(item.get("sets", []))
            copies[identity] += 1
    assert copies == {key: int(row["copies"]) for key, row in receipts.items()}
    assert sum(count * len(members[key]) for key, count in copies.items()) == 1417
    assert Counter(row["source_revision"] for row in rows) == {
        "518799": 97, "518599": 57, "548598": 39, "548597": 65, "460396": 49, "388750": 42, "495988": 40,
        "403418": 35, "495034": 32, "509430": 30,
        "460477": 22, "460475": 20, "460474": 19, "460476": 19,
        "388770": 20, "500096": 20, "500351": 21,
        "495997": 12, "500086": 12, "504895": 14,
        "523788": 10, "523793": 10, "523789": 9, "523794": 9,
        "523791": 8, "523795": 8, "523790": 8, "523796": 8,
        "499650": 7, "499651": 7, "500092": 8, "500339": 9,
        "500341": 8, "500342": 9, "500343": 7, "500346": 7,
        "500347": 8, "500355": 6, "500363": 7, "504891": 9,
        "504897": 8, "504903": 8, "504908": 7, "509180": 8,
        "388758": 8, "388759": 8, "388760": 8, "411805": 8,
        "422902": 9, "499226": 8, "500344": 7, "500345": 7,
        "500348": 6, "500349": 6, "504900": 7, "504904": 7,
        "560263": 3, "560282": 3, "560289": 3,
        "388780": 6, "389189": 7, "389212": 8, "389213": 5,
        "389214": 6, "389215": 6, "389263": 4, "389310": 3,
        "405441": 7, "422903": 6, "422908": 5, "422910": 5,
        "422916": 6, "422917": 5, "422918": 5, "422919": 5,
        "422920": 6, "422921": 6, "422922": 5, "541566": 7,
        "569852": 5, "569993": 5,
        "388776": 7, "388778": 4, "389255": 5, "422904": 5,
        "422905": 5, "422906": 5, "422911": 4, "422912": 4,
        "422913": 4, "462995": 4, "500350": 4, "500362": 4,
        "500364": 5, "511173": 5, "512572": 5, "519612": 5,
        "519613": 5, "519614": 5, "519615": 5, "519616": 5,
        "542368": 4, "570054": 5, "570057": 5, "624090": 4,
        "628803": 1, "633900": 1, "633901": 1, "635117": 1,
        "389199": 2, "389207": 2, "389218": 2, "389226": 2,
        "389237": 2, "389250": 2, "389251": 2, "389252": 3,
        "389258": 2, "389261": 2, "389283": 2, "389304": 2,
        "463009": 3, "500088": 2, "500095": 2, "500258": 2,
        "500352": 3, "500353": 2, "500354": 2, "500356": 2,
        "500357": 2, "500358": 2, "500360": 3, "500361": 2,
        "500366": 2, "500367": 2, "500371": 2, "500372": 2,
        "500374": 2, "500375": 2, "500376": 2, "500378": 2,
        "509085": 2, "509087": 2, "509088": 2, "509090": 2,
        "509091": 2, "509092": 2, "509165": 3, "624084": 2,
        "624088": 2, "624091": 3, "629171": 1, "629173": 1,
        "629174": 1,
        "388747": 2, "388752": 2, "388753": 2, "388757": 2, "388762": 2, "388771": 2,
        "389190": 2, "389191": 2, "389192": 2, "389193": 2, "389195": 2, "389196": 2,
        "389197": 2, "389200": 2, "389201": 2, "389203": 2, "389204": 2, "389205": 2,
        "389209": 2, "389210": 2, "389217": 2, "389219": 2, "389220": 2, "389221": 2,
        "389222": 2, "389224": 2, "389225": 2, "389232": 2, "389235": 2, "389238": 2,
        "389239": 2, "389240": 2, "389242": 2, "389243": 2, "389244": 2, "389245": 2,
        "389247": 2, "389249": 2, "389253": 2, "389254": 2, "389256": 2, "389262": 2,
        "389264": 2, "413670": 1, "462996": 2, "463001": 2, "463003": 2, "463013": 2,
        "483157": 2, "500368": 2, "500369": 2, "500370": 2, "500373": 2, "500377": 2,
        "509081": 1, "509082": 1, "509083": 1, "512573": 2, "512574": 2, "601148": 1,
        "689541": 1, "630448": 1, "634056": 1, "634057": 1, "635051": 2,
    }
    assert all(not item.get("sets") for item in raw)
    ordered = {key[0]: names for key, names in members.items() if len(names) > 1}
    assert ordered == {
        "/page/Item:Steps%27_Lenses_of_Seein%27_Hidden_Hand_Secrets": ["Forbidden Knowledge", "Legendary Forbidden Knowledge"],
        "/page/Item:Champion_of_the_Twins": ["Legacy of Lorikk", "Legacy of Levikk"],
        "/page/Item:Giant%27s_Platter": ["Wayward Warrior", "Seasons of Change"],
        "/page/Item:Legendary_Giant%27s_Platter": ["Wayward Warrior (Legendary)", "Seasons of Change (Legendary)"],
        "/page/Item:Legendary_Docent_of_the_Locus": ["Echoes of the Walking Ancestors", "Deacon of the Auricular Sacrarium"],
        "/page/Item:Legendary_Firemouth%27s_Bulwark": ["Devotion of the Firemouth", "Defender of Tanaroa"],
        "/page/Item:Legendary_Firestalker_Docent": ["Dread Stalker", "Devotion of the Firemouth"],
        "/page/Item:Legendary_Katra%27s_Razor_Wit": ["Legendary Wrath of Sora Kell", "Legendary Perfected Wrath"],
        "/page/Item:Legendary_Maenya%27s_Iron_Fists": ["Legendary Wrath of Sora Kell", "Legendary Perfected Wrath"],
        "/page/Item:Legendary_Manaweave_Armor": ["Echoes of the Walking Ancestors", "Deacon of the Auricular Sacrarium"],
        "/page/Item:Legendary_Night_Hag%27s_Heartstone": ["Legendary Wrath of Sora Kell", "Legendary Perfected Wrath"],
        "/page/Item:Legendary_Robe_of_the_Locus": ["Echoes of the Walking Ancestors", "Deacon of the Auricular Sacrarium"],
        "/page/Item:Legendary_Roughcut_Armor": ["Devotion of the Firemouth", "Defender of Tanaroa"],
        "/page/Item:Legendary_Tanaroa_Sneaking_Suit": ["Dread Stalker", "Defender of Tanaroa"],
        "/page/Item:Legendary_Teraza%27s_Perfect_Sight": ["Legendary Wrath of Sora Kell", "Legendary Perfected Wrath"],
        "/page/Item:Legendary_The_Earth_and_the_Sky": ["Legendary Temple's Monolith", "Legendary Temple's Tempest"],
        "/page/Item:Legendary_The_Flame_and_the_Frost": ["Legendary Temple's Inferno", "Legendary Temple's Tide"],
        "/page/Item:The_Earth_and_the_Sky": ["Temple's Monolith", "Temple's Tempest"],
        "/page/Item:The_Flame_and_the_Frost": ["Temple's Inferno", "Temple's Tide"],
        "/page/Item:Hyrsam%27s_Fiddle": ["Eminence of Spring", "Eminence of Winter"],
        "/page/Item:Magmatic_Grasp": ["Eminence of Spring", "Eminence of Summer"],
        "/page/Item:Rosethorn_Necklace": ["Eminence of Spring", "Eminence of Autumn"],
        "/page/Item:Strap_of_Autumn_Leaves": ["Eminence of Autumn", "Eminence of Winter"],
        "/page/Item:The_Prince%27s_Gauntlet": ["Eminence of Summer", "Eminence of Winter"]}


def test_built_helix_rings_retain_both_sets_in_wiki_order():
    with open(DATASET) as stream:
        dataset = json.load(stream)
    for prefix in ("", "Epic "):
        for name in ("Ivy Helix", "Laurel Helix"):
            item, = [row for row in dataset["items"] if row["source_item"] == prefix + name]
            assert item["sets"] == [prefix + "Double Helix Set", prefix + "The Devil's Handiwork"]


def test_wiki_quest_owners_have_no_raw_payload_and_resolve_exact_order():
    with open(planner_items.RAW_PATH, encoding="utf-8") as fh:
        rows = json.load(fh)
    owned = [r for r in rows if r.get("quest_source") == "wiki"]
    assert len(owned) == 7986 and len({r["name"] for r in owned}) == 7836
    assert all("quests" not in r for r in owned)
    shard = HM.load()
    resolved = HM.resolve_quest_sources(owned, shard, HM.load_rulings())
    from src import adventure_packs
    mapping = adventure_packs.load()
    for row, result in zip(owned, resolved):
        expected = dict(row)
        del expected["quest_source"]
        quests = shard["records"][row["name"]]["quests"]
        expected["quests"] = quests
        if "pack_source" in expected:
            owner = expected.pop("pack_source")
            if owner == "wiki_dread_accessory:704041":
                assert quests == ["The Isle of Dread"]
                expected["pack"] = quests[0]
            else:
                pack, = {mapping[q]["pack"] for q in quests}
                if owner.startswith("wiki_quests_export:"):
                    assert owner == "wiki_quests_export:" + pack
                    expected["pack"] = HM._PACK_EXPORT_NAMES[pack]
                else:
                    assert owner == "wiki_quests" or owner == HM.reviewed_pack_owner(
                        row["name"], shard["records"][row["name"]], quests, [mapping[q] for q in quests])
                    expected["pack"] = pack
        assert result == expected


def test_wiki_quest_owner_requires_one_revisioned_source_and_respects_rulings():
    item = {"name": "A", "quest_source": "wiki"}
    for raw, receipt, rulings in [
        (dict(item, quests=["Old"]), {"quests": ["New"], "revid": 1}, {}),
        (item, {}, {}), (item, {"quests": ["New"]}, {}),
        (item, {"quests": [], "revid": 1}, {}),
        (item, {"quests": ["New"], "revid": 1}, {("A", "quests"): "gp"}),
    ]:
        try:
            list(HM.resolve_quest_sources([raw], {"records": {"A": receipt}}, rulings))
        except ValueError as exc:
            assert "A: invalid or duplicate Wiki quest source" in str(exc)
        else:
            raise AssertionError("an invalid owner was accepted")
