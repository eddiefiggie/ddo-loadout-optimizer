# Wiki-owned Essence recipe placements

Each CSV row owns one positive placement (equipment group, menu, literal recipe name). Revision 730872 is Essence Crafting/table 1b, Chrome call_994e696531aa45a0b7223ac2688062a2. Revision 684509 is Essence Crafting enchantments, Chrome call_fe62b8d7ccd24b589631cc6a9bb41679. A vertical bar separates corroborating revisions.

The first pass covers 378 bench placements, 296 of which are offered by the solver. The pinned recipe continues to supply the payload. Its slot lists supply fallback placements and establish existing presentation order. The six historical override guards still check the frozen inputs for drift. The four solver groups have 362 covered candidate dispositions (296 offered, 66 withheld). Sixteen independently printed keys in the enchantments cross-check concern other groups.

Grouped variants, the joint Keen/Impact label, and the two melee exceptions for two-handed weapons are held. Unmatched literal keys are not added to the catalog. The source-wide provenance field continues to identify the pinned recipe payload; the CSV supplies the placement-level citation.

## Remaining twelve equipment groups

Direct table 1b revision 730872, December 3 at 23:58. Counts below are new keys and corroborations of prior enchantments receipts. Unmatched literal keys are retained here for review.

- Belts: 33 new, 3 corroborated. Unmatched: Prefix Watchful, Prefix Dodge, Extra Insightful Dodge.
- Boots: 37 new, 1 corroborated. Unmatched: Prefix Silver Flame's, Prefix Dodge, Extra Insightful Dodge.
- Bracers: 34 new, 2 corroborated. Unmatched: Prefix Illusory, Prefix Resistance (saves), Suffix Dodge.
- Cloaks: 36 new, 2 corroborated. Unmatched: Suffix Dodge.
- Gloves: 55 new, 1 corroborated. Unmatched: Prefix Arcanist's, Prefix Aiming, Prefix Artificing, Prefix Assassin's, Suffix Potency, Suffix Resistance (saves).
- Goggles: 36 new, 0 corroborated. Unmatched: Suffix True Sight.
- Headgear: 45 new, 0 corroborated. Unmatched: Suffix Resistance (saves).
- Necklaces: 47 new, 1 corroborated. Unmatched: Prefix Heart's Desire.
- Armors: 37 new, 1 corroborated. Unmatched: Prefix Silver Flame's.
- Shields: 36 new, 1 corroborated. Unmatched: Prefix Wintry's, Prefix Silver Flame.
- Ranged weapons: 50 new, 0 corroborated. Unmatched: Prefix Blaphemous, Prefix Earth Attuned, Prefix Dynamic, Prefix Night Grasp's, Prefix Wintry's.
- Orbs: 31 new, 0 corroborated. Unmatched: Prefix Spell Resistance.

Total Wiki-owned placements: 855. Remaining fallback: 610. The ambiguous dual Acid Resistance prefix on Bracers and Cloaks, Armor Twilight and ranged Ability Damaging are held separately, as are omitted grouped variants.

## Individual enchantment placements

Direct Chrome inspection of Essence Crafting enchantments revision 684509 on December 3 at 4:14 p.m. Pacific supplied individual recipe names and the three menu columns. Exact intersections add 323 placements, including 87 offered solver choices. The cumulative counts are 1,178 of 1,465 bench placements, 529 of 639 solver candidate placements and 383 of 435 offered options. The remaining 287 placements retain the pinned fallback. Generic Weapons, unspecified Orb applicability, restricted or compound identities, and differing literal names remain held. These receipts establish placement only. The generated dataset matches the merged baseline byte for byte.

## Same-value curve transfers in 12032026.13

The placement ledger continues to govern equipment group and menu. For 37 standalone recipe identities, 171 of those placements also read their 36 integer-point magnitudes from [table 3b, revision 704338](https://ddowiki.com/index.php?title=Essence_Crafting/table_3b&oldid=704338). These yield 75 offered solver options. The existing component, unit, bonus type, minimum level and value order must agree before the source tag changes. The generated build ID changes with these tags.

- Five individually matched recipes are Natural Armor, Seeker, Insightful Accuracy and both ranks of Spell Resistance. Their crafting-specific type evidence is retained in essence_bonus_type.json.
- The table 2c transclusion on [the enchantments page, revision 684509](https://ddowiki.com/index.php?title=Essence_Crafting_enchantments&oldid=684509) identifies the six abilities, their Insightful counterparts and the 18 literal Insightful skill components represented here. The previously established Insight type rule and ML10 floor apply. Insightful Listen and Insightful Spellsight remain held for component evidence. Ordinary skill vectors differ at ML31.
- [Deadly, revision 682765](https://ddowiki.com/index.php?title=Deadly&oldid=682765) corroborates five Deadly Suffix placements and three Insightful Deadly Extra placements. The shield Extra retains its previous magnitude source.
- [Accuracy, revision 682766](https://ddowiki.com/index.php?title=Accuracy&oldid=682766) states a crafting range of +2 to +23. The retained ordinary table and emitted vector reach +24. All three ordinary Accuracy placements remain held. Insightful Accuracy reaches +11 in both sources.

## Component curves in 12032026.14

[Spell Power revision 695517](https://ddowiki.com/index.php?title=Spell_Power&oldid=695517) and [individual crafting recipes revision 684509](https://ddowiki.com/index.php?title=Essence_Crafting_enchantments&oldid=684509) support 48 ordinary and 18 Insightful component placements for Combustion, Corrosion, Devotion, Glaciation, Magnetism and Resonance. The single-channel component alone takes the corresponding [table 3b curve](https://ddowiki.com/index.php?title=Essence_Crafting/table_3b&oldid=704338). The automatic Implement component retains its original position, value and source on every placement. The 44 receipted multi-channel placements remain held. The bench currently serves Force, Negative, Light and Repair components; the Wiki describes additional channels. None of those compound recipes is offered by the solver.

[Energy Resistance revision 636802](https://ddowiki.com/index.php?title=Energy_Resistance&oldid=636802) identifies flat Enhancement points of the corresponding energy resistance. Seven receipted placements per type across Acid, Cold, Electric, Fire, Light, Negative, Poison and Sonic use the ordinary Resistance curve. All 56 match at every level. The eight Orb placements retain their previous source, and Insightful variants retain theirs because their vectors differ.

[Spell Lore revision 682774](https://ddowiki.com/index.php?title=Spell_Lore&oldid=682774) gives crafted maxima of 23% for one type and 13% for all types. The current curves and catalog reach 24% and 14%. All lore transfers are held pending reconciliation.

## Host-specific placements in 12032026.15

The December 4 03:44 UTC Chrome reading of table 1b revision 730872 distinguishes Melee weapons, Ranged weapons and Orbs. Enchantments revision 684509 supplies the individual effect names for the grouped rows. Each CSV key identifies one existing bench menu placement.

| Host | Prefix | Suffix | Extra | Added |
|---|---:|---:|---:|---:|
| Melee weapons | 23 | 37 | 6 | 66 |
| Ranged weapons | 23 | 37 | 0 | 60 |
| Orbs | 26 | 24 | 7 | 57 |

The 183 receipts bring coverage to 1,361 of 1,465. The remaining 104 keys comprise 16 melee, 28 ranged, 10 orb and 50 other placements. All ten one-type lore recipes on each host remain pending a host-specific list of eligible lore types. Ranged ability damage has an explicit functionality restriction. Joint Keen/Impact, discrepant host/menu keys and differing literal names remain on fallback. The six melee ability damage receipts establish placement only. The ordered menus, all recipe components, curves and all solver dispositions retain their existing behavior.

### Subsequent host and component receipts (local)

Enchantment table revision 684509 individually lists Acid, Cold, Electricity, Fire, Force, Light, Negative, Positive, Repair and Sonic Lore under Weapons suffix. Table 1b revision 730872 identifies both melee and ranged weapon suffixes for one-type lore. Together these establish 20 placements. The Orb row remains grouped without an individually named Orb list. The Efficient Metamagic category and its five named feat rows establish ten additional Extra placements on Trinkets and Rune Arms. True Sight links to the True Seeing enchantment and appears in both Goggles and Trinkets suffix cells. None of these 32 placements conveys magnitude ownership.

The prior spellpower and energy resistance component receipts also apply to 36 newly host-verified primary spellpower components and eight Orb resistance components. Their 36 values can be read after removing the corresponding pinned modifiers. This still requires the recipe and ordered component descriptors. Spellcasting Implement revision 699463 identifies an Implement bonus to universal spell power. Automatic crafting is documented in enchantments revision 684509. All 180 existing components lack a named type and are withheld from the solver. All 110 ordinary vectors match the automatic table, while the 70 Insightful vectors have 34 at ML35 and ML36. Both populations remain on fallback.

The retained Combined Prefix recipe list spells out both ordered effects and the complete host list for Arcanist's, Artificing, Fortifying and Limber. Their first components are Charisma, Intelligence, Constitution and Dexterity respectively. All ten menu occurrences match the ordinary Enhancement ability curve from ML20 through ML36 and carry no values below ML20. The second components keep their prior sources. Four offered solver components gain magnitude provenance.

The eight ordinary elemental resistance recipes now reconstruct from the names in table 2c, the Enhancement point effect, table 3b's Resistance curve and the two placement receipts. A regression removes all eight complete records from the pinned recipe input and compares the complete bench catalog, including option ordering and coverage. This covers 64 bench records. The original vendor snapshot and attribution remain intact.

Resistance (enchantment) revision 644609 distinguishes all-save Resistance from the three individual saves. Sheltering revision 595036 identifies the ordinary Enhancement bonuses to magical and physical ratings. The host-specific ordered pair receipts from table 1b revision 730872 and separate rows in table 3b revision 704338 add 88 magnitude occurrences. These comprise 15 all-save, 12 individual-save, 18 ordinary Sheltering, nine Protected, 24 across Electric/Flame/Frost Resistant, and two each for Evasive, Swift, Slaying, Reinforced and Bulwark. The scoped checks retain ML20 for combined prefixes. Insightful Sheltering and the damage/Bane dice interpretations remain held.

### Remaining input dependencies

The serving path still uses the vendor recipe file for the 360 remaining recipe identities and their unsourced component/slot fields. The retired-combined comparison now includes independently reconstructed recipe names. Without this, physically omitting the eight records incorrectly classified Acid Resistance as retired. Source and commit on the assembled catalog still come from the vendor manifest; the solver coverage inherits those fields. Removing the manifest alone raises a missing-file error. Removing both files raises a missing-file error on the recipe file. Historical vendor attribution stays intact. The active-source assertions in test_essence_pool and the six override assertions in test_essence_source still apply to fallback data; retirement requires verifying replacement data for their consumers.

### Standalone recipe reconstruction and amplification

The explicit standalone roster contains 44 recipes, covering 216 bench placements and 95 offered options. It reconstructs the descriptor from the previously verified component/type/floor and resolves the complete current menu from the two Wiki receipt tables. Healing Amplification (682745) and Repair Amplification (688849) use the Amplification row from table 3b (704338), in rating points, with Competence and Enhancement respectively. The six bench and two offered magnitudes match at all 36 levels.

All 48 Bane placements carry a flat numeric count with no type, while the Wiki (682721) specifies creature-conditional Xd10 damage. Ordinary Spell Penetration has conflicting maxima of 10 and 11. Insightful Spell Penetration differs from the table at ML1,2,3,5,6,7,8,9,13,14,15,16,22; the ML10 craft floor does not eliminate the difference. Ordinary crafted Negative Amplification lacks a direct stacking type. These components retain their existing sources. Spell Resistance and Strength still participate in historical source override checks; Constitution and Insightful Deadly have unresolved placements, Insightful Balance has a one-handed restriction, and Natural Armor retains a source-specific type alias.

Strength adds a 45th complete recipe. Table 1b (730872) and the individual table 2c row (684509) agree on all six placements, including both Trinket menus and Belts Suffix. The all-source deletion control excludes the whole Strength record. The historical belt correction is checked against the Wiki placement receipts and the retained menu. Ordinary Spell Resistance is held: table 1b also lists Orbs Prefix, absent from the six served hosts and the individual table 2c row. Shield Insightful Deadly has a table 1b placement but no second confirming table receipt. Shield Constitution remains unsupported.

### Non-scaling turning recipes held for applicability

On the .17 dataset Eternal Faith (10 bench placements, 4 offered), Sacred (9, 3) and Silver Flame (6, 3) are rankable named presence. Their offered affixes credit Bool 1. Direct Wiki effect revisions 612679, 682735 and 595057 describe benefits conditional on Turn Undead. No such eligibility condition is stored in these recipe records. Sacred also has a historical Docent crafting restriction despite the bench's common Armors prefix. All 25 placements retain their current payload sources; the two existing menu receipts continue to establish placement. No numerical turning benefit was introduced.

Table 2b revision 682645 establishes the ML1 shard floor for the nine non-scaling named recipes reconstructed as presence. All have exact menu receipts. Direct effect revisions: Aligned 612631, Blindness Immunity 112482, Deathblock 695513, Feather Falling 669756, Ghost Touch 650368, Metalline 659984, True Seeing (enchantment) 669593, Underwater Action 615705 and Everbright 682788. The existing solver gate still determines whether each is offered. Everbright retains named presence only, without a numeric durability grant, Blinding Flash value or charge credit. Deathblock and Underwater Action are their ordinary, unranked forms. The turning and Metamagic cases remain held separately.

Three additional complete non-scaling recipes use the ML1 rule in table 2b revision 682645. Fearsome revision 682741 identifies a reactive fear effect; the Armor prefix has no offered solver option. Unbalancing revision 682730 and Vengeful revision 595262 identify named on-hit procs. Both have melee and ranged Prefix placements; the solver offers one Melee presence option for each. No activation, target AC, uptime or Rage statistic is reconstructed. Invulnerability, Lesser Arcane Spell Dexterity, Persuasion and Songblade carry explicit numeric effects missing from the named-only payload. Regeneration's strongest-item rule and healing rate are not established by its Boolean label. Those five remain held.

School focus. Item tooltip revisions by school (Equipment / Insight) are Abjuration 690512 / 690512, Conjuration 689433 / 716366, Enchantment 688904 / 707249, Evocation 690601 / 690515, Illusion 689646 / 689648, Necromancy 707256 / 707256, and Transmutation 689432 / 707238. Each grants DC points for its named school. Placement comes from tables 1b and 2c and scaling from table 3b. Insightful Enchantment Focus remains held because the current Orb suffix roster lacks it.

Striding (682702) is Enhancement movement speed. Dodge (701065) supplies Enhancement or Insight dodge. The crafting-specific table 3b (704338) supplies all 36 values. Its ML33 Dodge entries are 14% and 6%, reaching 15% and 7% at ML34–36. The older item summary ends at 14% and 6%. The legacy Striding tiers also differ from the modern crafting scale. False Life (718160) and Vitality (595269) grant HP in separate stacking buckets. Shield Bashing (612760) increases the chance of a secondary shield bash. Table 1b (730872) explicitly lists False Life and Shield Bashing as Orb suffixes, supplementing the host lists in 2c (684509).
Insightful Dodge remains on fallback. Supplying its numerical curve would turn the current no-curve Trinket disposition into an offered solver option, raising the total from 435 to 436.

Wizardry revision 617801 and item revisions 690512/628144 distinguish Enhancement and Insight spell points. Assassin’s Kiss 700648 grants Enhancement Assassinate DC. Blood-Stained Doctor’s Gloves 685039 verifies its Insight counterpart, but its crafting curve has two stored 1s versus two Wiki zeroes at ML1–2. The Insight floor is ML10; preserve all 36 serialized values by retaining its fallback. Aegis of Aosu’riel 628169 and Absorption Gauntlet 628140 separately verify Insight PRR/MRR. Seeker 682718 and Adamantine Cloak of the Wolf 628152 establish Insightful Seeker; Arm of the Aggressor 628310 specifies Insight melee threat. No new combat mechanics are introduced. Negative Amplification 612839 and item 685112 do not establish a crafting-specific type.

The physical deletion control for this release removes 102 records, leaving 266 pinned recipes and the manifest. Exact source reconstruction includes 35 more complete recipes than .18. The ordered dataset retains SHA-256 de11994feb6cf6469cd2a761d6330b23f1593d23d6dc306f1860f583fd1ac1df.

Frost Attuned, Flame Attuned and Windswept each have two explicit ML20 prefix components on Armor and Shields (combined-prefix table and table 1b revision 730872). Spell Power 695517 and the absorption tooltips 707219/699722 supply each channel, unit and stacking type. Table 3b revision 704338 gives all 17 legal values. Keep the published absorption-first order for these simultaneous grants. This transfers the two slot components only. The automatic Implement rule and its separate host applicability remain unchanged and outside this receipt. Earth Attuned lacks equivalent literal host receipts.

Ordinary Spell Focus Mastery grants Equipment DC to all seven spell schools (Spell Focus Mastery and Increasing spell DCs 719694); Headgear and Trinket Suffix are both explicit. Parrying grants Insight AC and each of the three saves (Swashbuckler item receipts for #1184). Its eight exact placement receipts are retained in the Wiki placement table. Each component reproduces the entire named table 3b vector. The existing served target names and rankability are preserved.

Sonic Absorption uses the Enhancement percentage applied after resistance (Cyran Guard ML26, item revision 649035). The crafting magnitude comes from table 3b revision 704338, all 36 levels, and the eight host/menu pairs from revisions 684509 and 730872. The existing bench encodes the percentage-point numbers as flat; this source transfer preserves its serialization and every solver option.

Insightful Spellsight uses the Insight bonus to Spellcraft documented on Eyes of the Black Earth (630699), with the Spellsight/Spellcraft link (301717, 674282), five Extra placements (684509) and the Insight Skill curve (704338). Ordinary Diversion is an Enhancement percentage decrease in melee threat (617846). The six bench placements preserve their signed values and existing solver quarantine. Insightful Diversion has mixed stored units. Insightful Spell Focus Mastery has the verified school scope (690667), but its curve differs from table 3b, including at legal levels. Both remain held.

[Combat Mastery](https://ddowiki.com/?oldid=618024) and [Legendary Bugkickers](https://ddowiki.com/?oldid=703079) specify an Enhancement bonus to Trip, Improved Trip, Sunder, Improved Sunder, Stunning Blow and Stunning Fist. The existing targets are Trip DC, Sunder DC and Stunning DC. Tables 1b (730872) and 2c (684509) establish six ordinary placements and two each for Captain's and Commander's. Table 3b (704338) supplies all 36 ordinary values and the 17 levels from ML20 for each dual prefix. The served compound order retains Dodge or Spell Resistance first.

Sapper's is a Gloves or Trinkets prefix at ML20–36. Table 1b (730872) names Shatter and Melee Alacrity. [Shatter](https://ddowiki.com/?oldid=637837) grants Enhancement DC to Sunder and Improved Sunder. [Melee Alacrity](https://ddowiki.com/?oldid=612810) grants Enhancement melee attack speed and does not stack with Haste. Both use their respective table 3b curves (704338). The bench keeps its melee speed then Sunder DC order. The existing solver excludes both placements.

Celebrated remains held. [Command](https://ddowiki.com/?oldid=554297) documents Competence bonuses to the six Charisma skills and a Hide penalty of 6, with Insight on some items. The source does not establish that the crafted component grants Insight on the Insightful Skill curve.

### Cases requiring a separate behavior decision

| Recipe family | Current output and Wiki difference | Scope |
|---|---|---|
| Ordinary skills | ML31 Competence 21; table 3b gives 20 | 20 recipes, 112 bench placements, 57 solver options |
| Insightful Spell Focus Mastery | ML13–19 gives 2 versus 1; ML25–29 gives 3 versus 2, on seven schools | Two bench placements, one solver option |
| Shatter, Stunning, Vertigo | ML1 gives 2 versus 1 | 19 bench placements, nine solver options |
| Insightful Dodge | Mixed units withhold the curve; Wiki gives 2% at ML10 and 7% at ML34–36 | Three bench placements, one potential Trinket Extra option |
| Creature Banes | Bench shows 1–7 as flat numbers; Wiki gives 1d10–7d10 against the named creature | 48 bench placements, 19 existing Boolean solver options |

Four further non-scaling shard descriptors now use the named-presence representation. Table 2b (682645) supplies the ML1 shard floor, and the existing verified placement tables own each menu. [Invulnerability](https://ddowiki.com/index.php?oldid=617793) grants DR 5/magic; [Lesser Arcane Spell Dexterity](https://ddowiki.com/index.php?oldid=270270) reduces arcane spell failure by five percentage points. [Persuasion](https://ddowiki.com/index.php?oldid=729851) grants +3 Competence to Charisma-based skills including UMD; [Songblade](https://ddowiki.com/index.php?oldid=682742) grants +2 Enhancement to Perform. The bench records the named shard in each case. Existing solver presence for Persuasion and Songblade represents owning the effect. The associated numerical character objectives remain outside these descriptors. This resolves source ownership of the four current descriptors; numerical coverage is a separate question.

The 24 individual creature Banes with exact matching names on tables 1b and 2c now use the Bane dice row of [table 3b](https://ddowiki.com/index.php?oldid=704338). [Bane](https://ddowiki.com/index.php?oldid=682721) specifies additional untyped d10 damage against the named creature. Both weapon suffix menus show the full dice string. The 19 existing solver offers retain Boolean presence; five remain withheld. Magical Beast Bane is outside this cohort.

Ordinary Shatter, Stunning and Vertigo use the same table's tactical DC row. The ML1 Enhancement bonus changes from +2 to +1. Levels 2–36 retain their values. Table 1b revision 730872 lists these weapon suffixes on melee weapons only. The generated bench excludes the former ranged suffix placements. The current optimizer has no ranged Essence host.

Bashing, Shield Spikes and Vampirism retain their already published table 3b dice curves and now reconstruct without pinned descriptors. Insightful Assassinate uses the documented ML10 Insight floor and the Insightful Assassinate row of table 3b with the Insight DC tooltip on [Blood-Stained Doctor's Gloves](https://ddowiki.com/index.php?oldid=685039). The serialized vector has empty entries below ML10. Every legal ML retains its previous DC.

[Non-scaling shard table](https://ddowiki.com/index.php?oldid=682645) and [Essence Crafting](https://ddowiki.com/index.php?oldid=739382) distinguish the shard's ML1 floor from the Extra slot's ML10 minimum. The five [Efficient Metamagic](https://ddowiki.com/index.php?oldid=682740) crafts are tier I. Empower, Empower Healing, Enlarge and Extend each reduce the respective additional cost by 1 SP; Maximize reduces it by 2 SP. The trinket and rune arm Extra entries describe the fixed costs and same-feat item overlap. No solver objective is created.

Insightful Dodge Bonus uses the legal ML10–36 percentage curve in table 3b revision 704338. The Dodge bonus effect page revision 701065 identifies the Insight bucket; its older summary ends at 6%, while the crafting-specific table gives 7% at ML34–36. Table 2c revision 684509 supplies exactly Belts, Boots and Trinkets Extra. The corrected Trinket option raises the solver pool from 435 to 436; other recipes retain their existing units.

Sixteen on-hit damage shard identities use the component names and d6 tooltips in the [U81 supplemental data](https://ddowiki.com/index.php?oldid=722515), corroborated by the main enchantment rows (684509), weapon/Orb menus (730872), and the complete 36-level Effect (dmg) curve (704338). Both weapon menus have thirteen Prefix and three physical Suffix effects. The four alignment Prefixes also have Orb placements. The main printed Force effect retains the catalog identity Force Effect. The alignment tooltips identify the weapon alignment and one negative level for an opposing wielder. These are conditional consequences described in the bench; the sixteen existing Melee solver options continue to represent named presence only.

The December 4 internal Chrome reading of Essence Crafting rev739382 scopes automatic Implement to a weapon or shield carrying a spell-related Prefix or Suffix. The Implement equals item ML. On the ten ordinary spellpower Prefixes, Shields therefore have both lines and Armor, Gloves and Trinkets have only the Equipment spellpower line. The ten ordinary and ten Insightful Orb placements retain their prior representation pending evidence for crafted Orbs. Named nonweapon Implement items do not establish the generic Orb rule. [Essence Crafting](https://ddowiki.com/page/Essence_Crafting) · [Spellcasting Implement](https://ddowiki.com/page/Spellcasting_Implement)

All twenty ordinary skill rows were individually read in the U81 supplemental table, revision 722515, including Spellsight (Spellcraft). Each prints Competence and +21 at ML31. The main Skill row gives +20 there and agrees at the other 35 levels. The combined-prefix table independently identifies the two components of Explosive, Heart's Desire, Limber, Sensory, Sneaky, Stealthy and Tinkering. They retain the served order and use individual scaling at the combined ML20 floor. [Combined prefixes and placement](https://ddowiki.com/page/Essence_Crafting/table_1b) · [Scaling](https://ddowiki.com/page/Essence_Crafting/table_3b) · [U81 tooltip table](https://ddowiki.com/page/Talk:Essence_Crafting)
