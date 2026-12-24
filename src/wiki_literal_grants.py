"""Revision-bound literal Wiki item fields previously retained in the fallback."""

from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote

SHARD = Path(__file__).resolve().parents[1] / "data" / "seed" / "compendium"
RECEIPTS = SHARD / "literal_item_grants.json"
DIRECT_DR = "direct_item_damage_reduction"
DIRECT_PASSIVE = "direct_item_passive_values"
DIRECT_ACTIVATION = "direct_item_manual_activations"
DIRECT_FLAGS = "direct_item_literal_flags"
CARRIERS = frozenset(("activated_prefix_rows", "armor_effect_prefixes", "item_occurrence_prefixes",
                      "ordered_numeric_category_rows", "passive_item_prefix_rows", DIRECT_DR, DIRECT_PASSIVE, DIRECT_ACTIVATION, DIRECT_FLAGS))
TYPES = {"Insightful": "Insight", "Quality": "Quality", "Exceptional": "Exceptional"}
TYPED = re.compile(r"(Insightful|Quality|Exceptional) (.+) \+([1-9][0-9]*)")
# The item-page enchantment tooltip and clicky category separately identify each
# manual use and bind all charge fields without changing the public Bool grant.
JERKY_CLICKIES = {
    "Pouch of Jerky": (634005, 3, 10, "activated_prefix_rows", None, False),
    "Epic Pouch of Jerky": (630278, 5, 30, "activated_prefix_rows", None, False),
    "Legendary Pouch of Jerky": (632707, 5, 30, "activated_prefix_rows", 5, True),
    "Legendary Unkor's Cleaver": (645952, 3, 10, "passive_item_prefix_rows", 3, False),
}
JERKY_CATEGORY = "/page/Category:Jerky_clicky_items"
LESSER_MAXIMIZE_CATEGORY = "/page/Category:Lesser_Maximize_clicky_items"
LESSER_MAXIMIZE_TEXT = "Lesser Maximize — 5 Charges"
LESSER_MAXIMIZE_PROOF = dict(category=LESSER_MAXIMIZE_CATEGORY, charges=5,
                            uses_per_day=5, caster_level=12)
LESSER_MAXIMIZE_DAGGERS = {
    "Legendary Ornamented Dagger (level 32)": (718274, 32, "Spell Lore +12"),
    "Legendary Ornamented Dagger (level 36)": (716978, 36, "Spell Lore +14"),
}
DAGGER_MAXIMIZE_TEXT = "Lesser Maximize — 3 Charges"
DAGGER_MAXIMIZE_PROOF = dict(category=LESSER_MAXIMIZE_CATEGORY, charges=3,
                            uses_per_day=3, caster_level=12)


# These reviewed item revisions print the same charge line and clicky
# category independently. The adjacent forge marker is a separate occurrence.
_SHADOW_PHASE_REVISIONS = {"Shadowscale Docent": 687524, "Shadowscale Outfit": 708532,
                           "Shadowscale Robe": 708683}
_SHADOW_PHASE_TEXT = "Shadow Phase — 3 Charges (Recharged/Day:3)"
_SHADOW_PHASE_PROOF = dict(category="/page/Category:Shadow_Phase_clicky_items",
                           charges=3, recharge_per_day=3, caster_level=30,
                           tooltip="Shadow PhaseShadow PhaseCaster level: 30Charges: 3 (3/day)")


# The base Deific Diadem's nested upgrade is not a second base effect.
_HEIGHTEN_CLICKIES = {"Deific Diadem": (690596, 13, 3),
                     "Epic Deific Diadem": (690645, 26, 5)}


_MARSHREED_CAMOUFLAGE = {"Marshreed Cloak": (633433, 3, 10),
                        "Legendary Marshreed Cloak": (632597, 30, 30)}


_TRAGEDY_CLICKIES = {"Mask of Tragedy": (633437, 4, 3, 7, None),
                    "Legendary Mask of Tragedy": (632599, 30, 5, 30, 5)}


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


@lru_cache(maxsize=None)
def _rows(path):
    return json.loads(path.read_bytes())["records"]


# Each exact retained source licenses only this printed passive.
_DIRECT_PASSIVE_FIELDS = {
    'Black Pearl Ring': (628574, 1, 'Frozen Depths Lore +22%', 'Frozen Depths Lore +22: Passive: Your Negative, Poison and Cold spells gain a +22% Equipment bonus to their chance to critical hit.', {'name': 'Frozen Depths Lore', 'type': 'Equipment', 'value': '22'}),
    'Slice': (671155, 4, '+5 Enhancement Bonus',
        '+5 Enhancement Bonus: +5 enhancement bonus to attack and damage rolls.', {'name': 'Enhancement Bonus (Weapon)', 'type': 'Enhancement', 'value': '+5'}),
    'Vestments of the Sun Soul': (708529, 1, 'Resistance +6',
        'Resistance +6: Passive: +6 Resistance bonus to Fortitude, Reflex, and Will Saving Throws.', {'name': 'Resistance', 'type': 'Resistance', 'value': '6'}),
    'Goggles of the Inquisition': (631188, 1, 'Intimidate +5',
        'Intimidate +5: Passive: +5 Competence bonus to the Intimidate skill.', {'name': 'Intimidate', 'type': 'Competence', 'value': '5'}),
    # Preserve the printed rank; fixed_power converts it to +20 SP after assembly.
    'Necromantic Robe': (708622, 2, 'Power II',
        'Power II: Passive: +20 Enhancement Bonus to Spell Points. (If you have Sorcerer or Favored Soul levels, you gain additional spell points proportionate to the ratio of those levels to other classes)', {'name': 'Power', 'type': 'Enhancement', 'value': '2'}),
    'Faedark Faerielights': (686467, 2, 'Quality Wizardry +67',
        'Quality Wizardry +67: +67 Quality bonus to spell points.', {'name': 'Wizardry', 'type': 'Quality', 'value': '67'}),
    'Jeweled Cloak (level 12)': (650013, 0, 'Competence Elemental Resistance - 5',
        'Competence Elemental Resistance - 5: This item provides a +5 Competence bonus to your Acid, Cold, Fire, and Electrical resistances.', {'name': 'Elemental Resistance', 'type': 'Competence', 'value': '5'}),
    "Daggertooth's Belt (level 12)": (641402, 1, 'Constitution +4',
        'This item gives the wearer improved health, granting a +4 Enhancement bonus to Constitution.', {'name': 'Constitution', 'type': 'Enhancement', 'value': '4'}),
    'Fanged Gloves': (630728, 1, 'Strength +6',
        ' Strength +6: This item gives the wearer the power of Ogre Strength, granting a +6 Enhancement bonus to Strength.', {'name': 'Strength', 'type': 'Enhancement', 'value': '6'}),
    'Arcane Goggles': (628287, 0, 'Concentration +3',
        'Passive: +3 Competence bonus to the Concentration skill.', {'name': 'Concentration', 'type': 'Competence', 'value': '3'}),
    "Gloves of Titan's Grip": (631143, 1, 'Strength +6',
        'This item gives the wearer the power of Ogre Strength, granting a +6 Enhancement bonus to Strength.', {'name': 'Strength', 'type': 'Enhancement', 'value': '6'}),
    'Legendary Cavernous Chill': (707457, 2, 'Wizardry +319',
        '+319 Enhancement bonus to spell points.', {'name': 'Wizardry', 'type': 'Enhancement', 'value': '319'}),
}


def literal_grant(text, kind):
    if kind == "lesser_maximize_clicky":
        if text not in (LESSER_MAXIMIZE_TEXT, DAGGER_MAXIMIZE_TEXT):
            raise ValueError("Wiki Lesser Maximize must explicitly state the reviewed charge count")
        return dict(name="Lesser Maximize clicky", type="Bool", value=1)
    if kind == "jerky_clicky":
        if not isinstance(text, str) or not re.fullmatch(r"Jerky — [1-9][0-9]* Charges(?: \(Recharged/Day:[1-9][0-9]*\))?", text):
            raise ValueError("Wiki Jerky must explicitly state its printed charge count")
        return dict(name="Jerky clicky", type="Bool", value=1)
    if kind == "presence":
        if not isinstance(text, str) or not text or text.strip() != text:
            raise ValueError("Invalid exact presence label")
        return dict(name=text, type="Bool", value=1)
    if kind == "damage_reduction":
        match = re.fullmatch(r"DR ([1-9][0-9]*)/(-|Piercing|Chaotic|Evil|Adamantine|Bludgeoning|Lawful)",
                             text) if isinstance(text, str) else None
        if not match:
            raise ValueError("Wiki DR must explicitly state one reviewed qualifier and amount")
        amount, qualifier = match.groups()
        return dict(name="DR", type=qualifier, value=amount)
    hit = TYPED.fullmatch(text) if kind == "numeric" and isinstance(text, str) else None
    if not hit:
        raise ValueError("Wiki text must explicitly state the type and positive value")
    printed_type, stat, magnitude = hit.groups()
    return dict(name=stat, type=TYPES[printed_type], value=magnitude)


def restore(item, meta, receipt=None):
    """Restore only the pinned occurrences, before existing owners and scoring."""
    name = item["name"]
    proof = _rows(RECEIPTS).get(name) if receipt is None else receipt
    if not proof or item.get("literal_wiki_source") != digest(proof):
        raise ValueError(f"{name}: missing or changed literal Wiki receipt")
    path = proof["url"]
    if (not path.startswith("/page/Item:") or unquote(path[11:]).replace("_", " ") != name
            or proof["revision"] != meta.get("revid")
            or any(proof[k] != meta.get(k) or (k in item and item[k] != proof[k])
                   for k in ("ml", "slot", "type"))
            or ("url" in item and item["url"] != path)
            or proof["residual"] != digest(item["affixes"])):
        raise ValueError(f"{name}: mismatched literal source identity or residual order")
    out = list(item["affixes"])
    before = -1
    for o in proof["occurrences"]:
        t = o["table"]
        if t not in CARRIERS:
            raise ValueError(f"{name}: not a retained Wiki source table")
        observed = _rows(SHARD / (t + ".json"))[name]
        lines = observed.get("lines", observed.get("prefix"))
        r = observed.get("revision", observed.get("item_revision"))
        pos, raw = o["position"], o["raw"]
        if ((r, observed["url"], observed["ml"], observed["slot"], observed["type"])
                != (proof["revision"], path, proof["ml"], proof["slot"], proof["type"])
                or type(pos) is not int or not 0 <= pos < len(lines) or lines[pos] != o["printed"]
                or type(raw) is not int or not before < raw <= len(out)):
            raise ValueError(f"{name}: literal source field or position changed")
        if t == DIRECT_DR:
            if o["kind"] != "damage_reduction":
                raise ValueError(f"{name}: direct damage reduction table cannot supply another effect")
            grant = literal_grant(lines[pos], "damage_reduction")
            amount, qualifier = grant["value"], grant["type"]
            body = (f"Reduces all physical damage by {amount}." if qualifier == "-"
                    else f"Reduces  physical damage by {amount}, except from {qualifier} attacks.")
            tooltip = f"Damage Reduction {amount}/{qualifier}: {body}"
            if observed["tooltips"].get(str(pos)) != tooltip or o.get("tooltip") != tooltip:
                raise ValueError(f"{name}: exact damage reduction tooltip or qualifier changed")
        elif t == DIRECT_PASSIVE:
            expected = _DIRECT_PASSIVE_FIELDS.get(name)
            if (expected is None or o["kind"] != "direct_passive"
                    or (r, pos, lines[pos], o.get("tooltip")) != expected[:4]
                    or observed["tooltips"].get(str(pos)) != expected[3]):
                raise ValueError(f"{name}: direct passive source or tooltip changed")
            grant = dict(expected[4])
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif t == DIRECT_FLAGS:
            tip = observed["tooltips"].get(str(pos))
            if (o["kind"] != "presence" or [pos, raw] not in observed["positions"]
                    or not isinstance(tip, str) or not tip or o.get("tooltip") != tip
                    or not observed.get("source_revision_url", "").endswith(f"&oldid={r}")):
                raise ValueError(f"{name}: changed direct literal flag source or qualifier")
        elif t == DIRECT_ACTIVATION:
            # Preserve the manual presence flag; never infer a passive grant.
            label = 'Greater Spark - 3 Charges (Recharged/Day: 3)'
            tooltip = 'Greater Spark: When Activated, this effect provides a +20 Alchemical bonus to your Electric Spell Power for three minutes.'
            if ((name, r, pos, raw, o["kind"]) != ("Calitomes' Sash", 628848, 0, 0, "direct_manual_activation")
                    or lines[pos] != label or o.get("tooltip") != tooltip or observed["tooltips"].get("0") != tooltip):
                raise ValueError(f"{name}: direct activation source, charges, or tooltip changed")
            grant = dict(name="Greater Spark clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "jerky_clicky":
            if name not in JERKY_CLICKIES:
                raise ValueError(f"{name}: no verified manual Jerky use")
            revision, charges, caster_level, carrier, recharge, archive_has_recharge = JERKY_CLICKIES[name]
            label = f"Jerky — {charges} Charges"
            displayed = label + (f" (Recharged/Day:{recharge})" if recharge else "")
            archived = displayed if archive_has_recharge else label
            expected = dict(category=JERKY_CATEGORY, charges=charges, uses_per_day=charges,
                            caster_level=caster_level)
            if recharge is not None:
                expected.update(recharge_per_day=recharge, displayed=displayed)
            owner_kind = "activated" if carrier == "activated_prefix_rows" else "passive"
            if (t != carrier or pos != 0 or raw != 0 or proof["revision"] != revision
                    or lines[pos] != archived
                    or (owner_kind == "activated" and observed.get("activation") != archived)
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith(f"partial:item:{owner_kind}:")):
                raise ValueError(f"{name}: changed manual Jerky source or activation fields")
        elif o["kind"] == "shadow_phase_clicky":
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or _SHADOW_PHASE_REVISIONS.get(name) != r or proof["ml"] != 26
                    or lines[pos] != _SHADOW_PHASE_TEXT
                    or observed.get("activation") != _SHADOW_PHASE_TEXT
                    or observed.get("caster_level") != 30
                    or o.get("clicky_receipt") != _SHADOW_PHASE_PROOF
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Shadow Phase activation or source identity")
            grant = dict(name="Shadow Phase clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "dusk_ironweave_clicky":
            exact = {
                "Epic Dusk Heart": (630010, 20, "Trinket", "Trinket items", "Death Ward, Mass",
                                    "Death Ward, Mass — 3 Charges", 15),
                "Legendary Ironweave Robe": (632498, 30, "Armor", "Cloth armor", "Greater Spark",
                                            "Greater Spark — 3 Charges (Recharged/Day:3)", 1),
            }.get(name)
            if not exact:
                raise ValueError(f"{name}: unknown exact clicky activation owner")
            revision, ml, slot, kind, spell, label, caster_level = exact
            expected = dict(category=f"{spell} clicky items",
                            tooltip_exact_dom_text=f"{spell}{spell}Caster level: {caster_level}Charges: 3 (3/day)")
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (r, proof["ml"], proof["slot"], proof["type"]) != (revision, ml, slot, kind)
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not (item.get("affix_carrier_source") or "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed exact Dusk Heart or Ironweave activation")
            grant = dict(name=f"{spell} clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "tragedy_crushing_despair_clicky":
            revision, ml, charges, caster_level, recharge = _TRAGEDY_CLICKIES.get(name, (None,) * 5)
            label = f"Crushing Despair — {charges} Charges"
            exact_tip = f"Crushing DespairCrushing DespairCaster level: {caster_level}Charges: {charges} ({charges}/day)"
            expected = dict(category="/page/Category:Crushing_Despair_clicky_items",
                            charges=charges, uses_per_day=charges, caster_level=caster_level,
                            tooltip_exact_dom_text=exact_tip)
            if recharge is not None:
                label += f" (Recharged/Day:{recharge})"
                expected["printed_recharge_per_day"] = recharge
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (r, proof["ml"], proof["slot"], proof["type"]) != (revision, ml, "Helm", "Head items")
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Crushing Despair activation or exact qualifiers")
            grant = dict(name="Crushing Despair clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "ruby_meteor_swarm_clicky":
            label = "Meteor Swarm — 5 Charges (Recharged/Day:5)"
            expected = dict(category="/page/Category:Meteor_Swarm_clicky_items",
                            charges=5, recharge_per_day=5, caster_level=17,
                            tooltip_exact_dom_text="Meteor SwarmMeteor SwarmCaster level: 17Charges: 5 (5/day)")
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (name, r, proof["ml"], proof["slot"], proof["type"]) !=
                        ("Legendary Ruby Encrusted Gauntlets", 632799, 30, "Gloves", "Hand items")
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Meteor Swarm activation or exact qualifiers")
            grant = dict(name="Meteor Swarm clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "marshreed_camouflage_clicky":
            revision, ml, caster_level = _MARSHREED_CAMOUFLAGE.get(name, (None, None, None))
            label = "Camouflage — 3 Charges (Recharged/Day:3)"
            tip = f"CamouflageCamouflageCaster level: {caster_level}Charges: 3 (3/day)"
            expected = dict(category="/page/Category:Camouflage_clicky_items",
                            charges=3, recharge_per_day=3, caster_level=caster_level,
                            tooltip_exact_dom_text=tip)
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (r, proof["ml"], proof["slot"], proof["type"]) != (revision, ml, "Cloak", "Back items")
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Camouflage activation or exact qualifiers")
            grant = dict(name="Camouflage clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "lesser_heighten_clicky":
            revision, ml, charges = _HEIGHTEN_CLICKIES.get(name, (None, None, None))
            label = f"Lesser Heighten — {charges} Charges"
            exact_tooltip = f"Lesser HeightenLesser HeightenCaster level: 12Charges: {charges} ({charges}/day)"
            expected = dict(category="/page/Category:Lesser_Heighten_clicky_items",
                            charges=charges, uses_per_day=charges, caster_level=12,
                            tooltip_exact_dom_text=exact_tooltip)
            if (t != "activated_prefix_rows" or (pos, raw) != (0, 0)
                    or (r, proof["ml"], proof["slot"], proof["type"]) != (revision, ml, "Helm", "Head items")
                    or lines[pos] != label or observed.get("activation") != label
                    or o.get("clicky_receipt") != expected
                    or not item.get("affix_carrier_source", "").startswith("partial:item:activated:")):
                raise ValueError(f"{name}: changed Lesser Heighten activation or exact qualifiers")
            grant = dict(name="Lesser Heighten clicky", type="Bool", value=1)
            if grant in out:
                raise ValueError(f"{name}: duplicate literal source effect")
            out.insert(raw, grant)
            before = raw
            continue
        elif o["kind"] == "lesser_maximize_clicky":
            identity = (proof["revision"], proof["ml"], proof["slot"], proof["type"])
            if name == "Epic Noxious Embers":
                valid = (identity == (684823, 26, "Necklace", "Neck items")
                         and t == "activated_prefix_rows" and pos == 0
                         and observed.get("activation") == LESSER_MAXIMIZE_TEXT
                         and lines[0:2] == [LESSER_MAXIMIZE_TEXT, "Efficient Metamagic - Enlarge II"]
                         and o.get("clicky_receipt") == LESSER_MAXIMIZE_PROOF
                         and item.get("affix_carrier_source", "").startswith("partial:item:activated:"))
            elif name in LESSER_MAXIMIZE_DAGGERS:
                revision, ml, lore = LESSER_MAXIMIZE_DAGGERS[name]
                valid = (identity == (revision, ml, "Weapon", "Daggers")
                         and t == "ordered_numeric_category_rows" and pos == 5
                         and lines[4:6] == [lore, DAGGER_MAXIMIZE_TEXT]
                         and o.get("clicky_receipt") == DAGGER_MAXIMIZE_PROOF
                         and item.get("affix_carrier_source", "").startswith("partial:lines:"))
            else:
                valid = False
            if not valid or raw != 0:
                raise ValueError(f"{name}: changed Lesser Maximize activation or its separate legacy owner")
        elif t == "activated_prefix_rows":
            # A fixed printed marker on this exact carrier is adjacent to, not
            # part of, its independently retained Death Ward activation.
            separate_dusk = (
                (name, r, pos, raw, o["kind"]) == ("Epic Dusk Heart", 630010, 1, 1, "presence")
                and observed.get("activation") == "Death Ward, Mass — 3 Charges"
                and lines[:2] == ["Death Ward, Mass — 3 Charges", "Dusk"]
                and observed.get("coordinates") == [[2, 1, 2], [3, 2, 3], [4, 3, 4]]
                and item.get("affix_carrier_source") == 'partial:item:activated:7e1d7c3c4a5059d45cd9c6d4fd322b87fc60230bda1f01049ef64621aa8377d5'
                and out == [dict(name="Death Ward, Mass clicky", type="Bool", value=1)]
            )
            if not separate_dusk:
                raise ValueError(f"{name}: activated lines require explicit manual-use proof")
        grant = literal_grant(lines[pos], o["kind"])
        if grant in out:
            raise ValueError(f"{name}: duplicate literal source effect")
        out.insert(raw, grant)
        before = raw
    result = dict(item, affixes=out)
    del result["literal_wiki_source"]
    return result


def resolve_raw(item, metadata=None):
    """Expose the same ordered grants to raw consumers and structure assembly."""
    if "literal_wiki_source" not in item:
        return item
    if metadata is None:
        metadata = _rows(SHARD / "wiki_item_meta.json")
    return restore(item, metadata.get(item["name"], {}))
