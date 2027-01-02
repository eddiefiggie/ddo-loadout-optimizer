# DDO Loadout Optimizer

**Your best-in-slot gear, proven by math — not a guess.**

🎮 **Play it now:** https://eddiefiggie.github.io/ddo-loadout-optimizer/ · **Code:** https://github.com/eddiefiggie/ddo-loadout-optimizer

Build 01022027.4 adds +20 Artifact to each Spell Power for three heroic Cooking by the Book pieces. The spell critical bonuses remain on hold pending clarification of stacking and the conflicting four-piece descriptions (#1279).

Build 01022027.3 counts all eight heroic Cooking by the Book members. Three pieces add one Imbue Die and four add five Melee and Ranged Power. Spell bonuses remain excluded. This partial correction came from the internal catalog audit (#1279).

Build 01022027.2 counts the maximum spell points on War Wizard’s Amulet (+100) and Bracers (+50) toward Wizardry. Each named priority still reports presence. The catalog audit found this omission (#1337).

Build 01022027.1 credits Metalline through Murderous Edge on The Cleaving Claw and The Reaper of Lives. The catalog audit found this omission (#1332).

Build 01012027.5 credits Adamantine, Byeshk, Cold Iron and Mithral priorities to Legendary Mineral on Reflection of the Warblade. The catalog audit found this omission (#1340).

Build 01012027.4 names Dinosaur Bone inserts in Ranked Priorities and exports for new solves. It shows the equipped slot when the insert has a known host or only one equipped item fits. Thanks to galvarian for the example that led to this display fix (#1481).

Build 01012027.3 corrects Wizardry on Calitomes’ Sash (+150 spell points), heroic Ring of Thelis and level 16 Shadowmail (+175 each). Browse now shows only Prefix and Suffix for the 23 named craftable rune arms below level 10. The catalog audit found both issues (#1363, #1369, #1366).

Build 01012027.2 uses the level 14 [Cursed Skull](https://ddowiki.com/index.php?title=Item:Cursed_Skull&oldid=690850) and [Cursekeeper](https://ddowiki.com/index.php?title=Item:Cursekeeper&oldid=629275) tooltips for Curse Necromancer. The pair still grants +5 Artifact Negative Amplification. The unscored curse can trigger on Negative or Poison spells (#908).

Build 01012027.1 keeps 225 entries marked **Source verification pending** in Browse, inventory and saved loadouts. New solves exclude them. If you pinned one, remove or replace it in Gear pool before solving. [How verification works](docs/wiki-evidence/source-dispositions.md) (#911).

Build 12302026.2 stops awarding Tendon Slice on the level 15 Wallwatch Circlet. The Wiki reports that the effect does not proc. The legendary version is unchanged. Found during the catalog audit (#911).

Build 12302026.1 restores Whisperchain’s missing Insight bonus to damage on attacks that qualify as Sneak Attacks, including for non-Rogues. Levels 16, 17, 18, 23, 24 and 25 grant +2, +2, +3, +5, +6 and +8 damage respectively. Found during the catalog audit (#1338).

Build 12292026.12 restores the missing percent signs on First Light’s Negative Energy Absorption at levels 5, 15, 20, 25 and 30. Negative Resistance and priority scores stay the same. Found during the catalog audit (#1474).

Build 12292026.11 corrects Negative Energy Absorption to 20% on Fleshshaper’s Brigandine and Docent, Carved Bone Shield, First Light (level 10) and Belt of Thoughtful Rememberance, and to 37% on Ir’Kesslan’s Most Prescient Lens. Priority scores stay the same. Found during the catalog audit (#1375).

Build 12292026.10 fixes [Death’s Touch](https://ddowiki.com/index.php?title=Item:Death%27s_Touch&oldid=742294). Its Void Lore IV now counts the 14% Equipment bonus to spell critical chance for both Negative Energy and Poison. Found during the catalog audit (#1471).

Build 12292026.9 verifies the arcane spell failure reductions on [Mythic Arcane Armor](https://ddowiki.com/index.php?title=Item:Mythic_Arcane_Armor&oldid=745188) (15%) and [Seeker Tap of Spellsight](https://ddowiki.com/index.php?title=Item:Seeker_Tap_of_Spellsight&oldid=744178) (10%). The optimizer still uses the higher reduction when both are equipped.

Build 12292026.8 verifies DR 15/Good on both Legendary Cloaks of Night against the DDO Wiki pages for [level 32](https://ddowiki.com/index.php?title=Item:Legendary_Cloak_of_Night_(level_32)&oldid=745757) and [level 36](https://ddowiki.com/index.php?title=Item:Legendary_Cloak_of_Night_(level_36)&oldid=745758). Scores and item choices are unchanged.

Build 12292026.7 removes invalid “None”, blank and “TBD” priorities from active rankings. The optimizer explains unresolved placeholders on affected items and preserves pins, owned gear and saved results. Found during the catalog audit (#1467).

Build 12292026.6 verifies Lesser Arcane Casting Dexterity on [Fanged Gloves](https://ddowiki.com/index.php?title=Item:Fanged_Gloves&oldid=630728) and the Good or Lawful bypass on [Marilith Chain](https://ddowiki.com/index.php?title=Item:Marilith_Chain&oldid=708314) against DDO Wiki. Both retain their existing scores and stacking behavior.

Build 12292026.5 stops scoring the undefined maximum charge tier on [historic Coronach](https://ddowiki.com/index.php?title=Item:Coronach_(historic)&oldid=682836) and the caster level of Glacial Mint Bon Bon on [Enchanted Chocolates](https://ddowiki.com/index.php?title=Item:Enchanted_Chocolates_by_Fabiano_%26_Zelda&oldid=742413). Both items remain usable in saved builds. We found [#1464](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1464) during the Wiki migration.

Build 12292026.4 excludes Divine Augmentation IX on [Legendary Conduit of the Soul](https://ddowiki.com/index.php?title=Item:Legendary_Conduit_of_the_Soul&oldid=631977) from scoring. The Wiki reports a caster level reduction despite the printed bonus. The optimizer assigns no penalty. Other items keep their Divine Augmentation ranks. We found [#1462](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1462) during the Wiki migration.

Build 12292026.3 keeps [Broken Music Box](https://ddowiki.com/index.php?title=Item:Broken_Music_Box&oldid=741854) and its three augment slots available. Its hidden Cacophonic Guard stopped working with Update 48, so it no longer earns priority credit. We found [#1460](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1460) during the Wiki migration.

Build 12292026.2 marks the five [historical Elfcrafted armors](https://ddowiki.com/index.php?title=Elfcraft_Armor&oldid=509529) as having no known live drop source. The old exchange no longer sells them. You can still use owned copies and saved builds. The five current Elfcraft trades remain available. We found [#1374](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1374) during the Wiki migration.

Build 12292026.1 corrects [heroic Lion’s Mane](https://ddowiki.com/index.php?title=Item:Lion%27s_Mane&oldid=633261). Its +10 Insight bonus to hit points now stacks with Enhancement bonuses. Only the highest Insight bonus applies. Epic Lion’s Mane remains +20 Insight. We found [#1365](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1365) during the Wiki migration.

Build 12282026.9 verifies the printed Axeblock and Spearblock ranks on [Kobold Admiral’s Uniform and Fencer’s Garb](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8171966031), [Axe Bane and Spear Bane](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8172324319), and [Lost Docent of the Mastermind](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8172855403). Priorities continue to use rank II or III. The receipts record the corresponding 4 or 6 points of passive damage reduction separately.

Build 12282026.8 verifies Axeblock II on [Stonedust Chain and Leather](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8169680622) and [Spider Silk Robe](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8170030075), plus Axeblock X on Epic and [Legendary Silken Mail](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8170658441). Priorities still use the printed ranks.

Build 12282026.7 verifies the printed Spearblock ranks on [Widow Weave Cloak](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8162382312) and [The Falling Darkness](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8162793998). Priorities still use ranks III and VII. The buckler’s separate shield damage reduction stays independent.

Build 12282026.6 verifies the printed block ranks on Furor’s Hide, [both Rings of the Mire](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8159985644), the three Bramble-Casters variants and heroic Silken Mail. Priorities and eligibility stay the same.

Build 12282026.5 verifies the printed block ranks on Guardian’s Helmet (level 27), both versions of [Slave Master’s Cloak](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8157697474), Guardian Mantle and Mantle of Stria. Priorities keep the same ranks. The Legendary cloak’s conflicting save bonus remains unresolved.

Build 12282026.4 verifies the printed Axeblock, Hammerblock and Spearblock ranks on Kobold Admiral’s Tiller, Guardian’s Helmet (level 19) and Guardian’s Cloak (levels 19 and 27). Priorities still use the ranks. The [physical damage reduction amounts and bypass rules](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8156792598) are documented separately.

Build 12282026.3 uses the item tooltips for both versions of [Ludendorf Class Ring](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8152225481), [Memories of the Mighty](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8152668893) and [Bottle o’ Rum](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8153150891) to verify Tendon Slice duration. These items keep their existing values and scoring.

Build 12282026.2 uses item tooltips to verify [Tendon Slice duration](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8150877827) on Legendary Wallwatch Circlet and the four Forest’s Arrow and Forest’s Blade cloaks. The displayed number of seconds stays separate from the 6% chance on hit. Item values and scoring are unchanged.

Build 12282026.1 uses the [current item tooltips](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8141783671) for Incineration on the level 10 Flame Blade and DR 1/- on Protector’s Gloves. Both items keep their existing effects and level requirements.

Build 12272026.9 uses the item tooltips for [Jeweled Cloak](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8138182854) and [The Turmoil Within](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8138663103). The level 12 cloak retains five Spell Absorption charges and restores five daily. The level 25 rune arm retains its +5 Competence and +10 Insight bonuses to Acid Resistance. Saved priorities and scoring are unchanged.

Build 12272026.8 uses the [Ruler of Ruin tooltip](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8136000381) for Kinetic Intensity. The level 11 ring retains its +12% Enhancement bonus to critical damage with Force and Physical spells. Saved priorities and scoring are unchanged.

Build 12272026.7 shows [Legendary Shield of Reflecting](https://ddowiki.com/index.php?title=Item:Legendary_Shield_of_Reflecting&oldid=632848) with passive Absorb Petrification (5 charges, 5 restored daily). Saved clicky priorities still work. [Demogorgon's Reign](https://ddowiki.com/index.php?title=Item:Demogorgon%27s_Reign&oldid=703543) keeps its existing Curse Absorption behavior.

Build 12272026.6 sources [Arcane Casting Dexterity](https://ddowiki.com/index.php?title=Arcane_Casting_Dexterity&oldid=270270) on 12 items. The catalog and [spell failure calculations](https://ddowiki.com/index.php?title=Arcane_spell_failure&oldid=723385) stay unchanged.

Build 12272026.5 uses verified DDO Wiki records for nine more [passive Spell Absorption](https://ddowiki.com/index.php?title=Spell_Absorption&oldid=599434) effects. The [item catalog, charge labels and saved priorities](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911) stay unchanged.

Build 12272026.4 credits passive [Spell Absorption](https://ddowiki.com/index.php?title=Spell_Absorption&oldid=599434) on all five [epic Jeweled Cloak variants](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1437). Levels 23 and 24 carry 20 charges, level 25 carries 25, and each recharges 10 per day. Saved priorities still work. The level 23 end chest retains Magnetism +108 and the chain reward retains its extra Colorless socket.

Build 12272026.3 fixes [Void Lore on two items](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1435). [Pale Rod](https://ddowiki.com/index.php?title=Item:Pale_Rod&oldid=633869) and [Skull Fetish Mask](https://ddowiki.com/index.php?title=Item:Skull_Fetish_Mask&oldid=718598) now credit both Negative Energy and Poison spell critical chance. Their [Equipment bonuses](https://ddowiki.com/index.php?title=Spell_Lore&oldid=682774) are 16% and 13% respectively. Equipping both gives 16% in each school.

Build 12272026.2 extends [Spell Absorption](https://ddowiki.com/index.php?title=Spell_Absorption&oldid=599434) priority credit to the Epic and Legendary Phiarlan Mirror Cloaks, level 13 and 14 Jeweled Cloaks, The Two-Headed Platinum Piece and Mantle of the Worldshaper. Each item shows its own charges and daily recharge. The priority counts presence once, and saved clicky priorities still work.

Build 12272026.1 fixes [absorption priorities](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1432). Both Dream of the Worldshaper cloaks and Crystalline Gauntlets now count toward [Spell Absorption](https://ddowiki.com/index.php?title=Spell_Absorption&oldid=599434). Demogorgon's Reign counts toward [Curse Absorption](https://ddowiki.com/index.php?title=Curse_Absorption&oldid=601294). Each priority counts presence once. Charges and daily recharge appear on each item. A saved clicky priority still finds these items when the corresponding neutral priority is absent.

Build 12262026.10 lists the Fashion Madness end chest as historical for [Mythic Arcane Armor](https://ddowiki.com/index.php?title=Item:Mythic_Arcane_Armor&oldid=745188). The wiki says this version no longer drops. Owners can still import, pin and equip it. Arcane Armor and Epic Arcane Armor keep their existing farming routes.

Build 12262026.9 fixes [double counting of arcane spell failure reductions](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1427). [Arcane Casting Dexterity](https://ddowiki.com/index.php?title=Arcane_Casting_Dexterity&oldid=270270) and a Sapphire of Spell Agility share a [single global item maximum](https://ddowiki.com/index.php?title=Arcane_spell_failure&oldid=723385#Item_enchantments). For example, Nether Grasps at level 24 and a 5% Sapphire reduce the total failure chance by 10 percentage points together. Twilight still applies only to its host. No item records or source coverage changed.

Build 12262026.8 sources five Extend discounts from individual DDO Wiki receipts. The [Ring of the Black Abishai](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8105447671) reduces the additional cost by 1 SP. The Epic ring, [Legendary ring and Epic Elder’s Focus](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8105833329), and [Intricate Lenses](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8106250263) each reduce it by 2 SP. Only the highest matching item discount applies. Catalog and scoring remain unchanged. Fixed-effect Wiki coverage reaches 26,188 of 26,528, leaving 340 fallbacks.

Build 12262026.7 sources five more [Efficient Metamagic](https://ddowiki.com/index.php?title=Efficient_Metamagic&oldid=741329) placements from individual Wiki receipts. The [Bolt and Flame](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8102413779) and [Glacial](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8102708159) Insignias reduce the additional cost of Intensify by 2 SP. Bluescale Guides and [Legendary Night Hag’s Heartstone](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8103863369) reduce the additional cost of Embolden by 2 SP. Like item effects use the highest rank. Catalog and scoring are unchanged. Fixed-effect Wiki coverage reaches 26,183 of 26,528, leaving 345 fallbacks.

Build 12262026.6 sources three [Efficient Metamagic](https://ddowiki.com/index.php?title=Efficient_Metamagic&oldid=741329) ranks from [Acidic Insignia and Elder’s Focus](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8100681046) and [Attunement’s Gaze](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8101849393). They reduce the additional cost of Intensify by 2 SP, Extend by 1 SP and Embolden by 2 SP, respectively. The Wiki states no bonus type. Heighten remains separate. Catalog and scoring are unchanged. Fixed-effect Wiki coverage reaches 26,178 of 26,528, leaving 350 fallbacks.

Build 12262026.5 sources the remaining three [Elemental Resistance](docs/wiki-evidence/elemental-resistance.md) placements and [Epic Golden Guile’s qualified Improved Deception](docs/wiki-evidence/epic-golden-guile.md) from DDO Wiki. Both ML27 armors keep +30 Enhancement to all five elements and +10 Insight to the four excluding Sonic. The ML23 Jeweled Cloak keeps its chest and chain qualifiers. Guile still grants +5 Enhancement Bluff despite its printed +17. The public catalog and scoring are unchanged. Fixed-effect Wiki coverage reaches 26,175 of 26,528, leaving 353 fallbacks.

Build 12262026.4 moves seven [Seeker](docs/wiki-evidence/seeker-bonus-type.md) and three [Elemental Resistance](docs/wiki-evidence/elemental-resistance.md) placements to their individual DDO Wiki receipts. Seeker retains its Insight bonus to critical confirmation and critical damage before multipliers. The +10 Insight resistance covers Acid, Cold, Fire and Electricity only. The public catalog and scoring are unchanged. Fixed-effect Wiki coverage reaches 26,171 of 26,528, leaving 357 fallbacks.

Build 12262026.3 sources the Epic Quiver of Alacrity’s +4 Insight attack bonus from [its retained DDO Wiki revision](https://ddowiki.com/index.php?title=Item:Epic_Quiver_of_Alacrity&oldid=717902). The existing #1300 correction still supplies +6 Insight damage once. Both bonuses apply only to qualifying sneak attacks, including those by non-Rogues. The public catalog and scoring are unchanged. Fixed-effect Wiki coverage reaches 26,161 of 26,528, leaving 367 fallbacks.

Build 12262026.2 sources the fixed Dusk presence on the ML8 and ML12 Cloaks of Night from [their individual DDO Wiki receipts](docs/wiki-evidence/cloak-of-night-dusk.md). Invisibility Guard and the ML12 Deathblock keep their existing sources. The public catalog and scoring are unchanged. Fixed-effect Wiki coverage reaches 26,160 of 26,528, leaving 368 fallbacks.

Build 12262026.1 carries the six verified DDO Wiki effects from [#1417](https://github.com/eddiefiggie/ddo-loadout-optimizer/pull/1417). Build 12252026.11 merged on December 25 Pacific time, but the [publication check](https://github.com/eddiefiggie/ddo-loadout-optimizer/actions/runs/51918548395/job/160523397785) ran after midnight and blocked that stamp. Build 12252026.10 remained live.

The December 26 release changes only the build number and release notes. Both Battered Phiarlan Shield variants and the ML10 Shield of Reflecting retain their five absorption charges and five daily recharges. The ML32 and ML36 Legendary Cloaks of Night retain +14% and +15% Enhancement Dodge. Incandescent Band keeps its existing ID and +6 Enhancement Wisdom through the Wiki redirect to Incandescent Bead. The public catalog and scoring are unchanged.

Build 12252026.10 sources five fixed placements from individually captured, revision-bound DDO Wiki item fields: Iron Cloak of the Wolf's melee-only Diversion, Legendary Madness of the Demon Lords and Legendary Null Blade's explicit +16 weapon Enhancement, Null's off-hand Empower Healing II discount, and Palisade's curse absorption. The existing scope, adjacent source owners, and historical corrected public values remain intact; unknown stacking or activation details are not inferred. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,152 of 26,528 (98.58%), leaving 376 fallbacks. Ordinary sets and crafting are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12252026.9 sources six fixed Armor Mastery placements on the six individually captured Daggertooth's Belt variants. The source explicitly limits this Enhancement bonus to the maximum Dexterity bonus of equipped light, medium or heavy armor and excludes tower shields. Conditional socket ownership and the separate Constitution receipt remain unchanged. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,147 of 26,528 (98.56%), leaving 381 fallbacks. Ordinary sets and crafting are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12252026.8 sources five more fixed placements from exact revision-bound DDO Wiki fields: the Cormyrian Chainmail Shirt cross-reference, three explicit Carrying Capacity enhancements, and Improved Deception on the Seal of House Avithoul. The carrying-capacity bonus does not imply general Strength, the named deception grant preserves its explicit scope, and independent nearby grants and random-roll choices remain unchanged. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,141 of 26,528 (98.54%), leaving 387 fallbacks. Ordinary sets and crafting are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12252026.7 sources six more fixed placements from exact revision-bound DDO Wiki fields covering the independently captured summon marker, Enhanced Bloodrage, two Lesser Divine Augmentation spell ceilings, Improved Cold Augmentation and Lightning Guard. Explicit effect qualifiers and prior adjacent grants are preserved; conflicting Arcane Augmentation and Improved Deception remain held. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,136 of 26,528 (98.52%), leaving 392 fallbacks. Ordinary sets and crafting are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12252026.6 sources eight more fixed placements from exact revision-bound DDO Wiki fields on Cormyrian armor and clothing. Only the explicitly printed Eveningstar Challenge Pack cross-reference is sourced; random enchantments and alternate minimum levels are not inferred. The Chainmail Shirt alias discrepancy remains held. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,130 of 26,528 (98.50%), leaving 398 fallbacks. Ordinary sets and crafting are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12252026.5 sources nine more fixed placements from exact revision-bound DDO Wiki fields: Spider-spun Caparison, Spidersilk Robes, and seven Crystal Cove hat upgrade markers. The selected Ki fallback and prior Wizardry receipt are preserved independently; nested upgrade options are not treated as active scoring effects. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,122 of 26,528 (98.47%), leaving 406 fallbacks. Ordinary sets and crafting are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12252026.4 replaces nine fixed placements across nine item records with exact revision-bound DDO Wiki fields, preserving stated conditions, ranks, types, and separate upgrade requirements without new scoring. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,113 of 26,528 (98.44%), leaving 415 fallbacks. Ordinary set definitions and crafting are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12252026.3 replaces eleven fixed placements across eleven item records with exact revision-bound DDO Wiki fields, preserving explicitly printed qualifiers, ranks, scope and bonus types without new scoring. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,104 of 26,528 (98.40%), leaving 424 fallbacks. Ordinary set definitions and crafting are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12252026.2 replaces sixteen fixed placements across fifteen item records with exact revision-bound DDO Wiki fields, preserving explicitly printed conditions, ranks, scope and bonus types without new scoring. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,093 of 26,528 (98.36%), leaving 435 fallbacks. Ordinary set definitions and crafting are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12252026.1 replaces twelve fixed placements with exact revision-bound DDO Wiki fields, one Risk and Reward set definition, and the Dream Edge Vorpal crafting choice. The generated 9,232-item catalog matches the previous build byte-for-byte; scoring is unchanged. Fixed-effect Wiki coverage reaches 26,077 of 26,528 (98.30%), leaving 451 fallbacks. Ordinary sets reach 214 of 261, and 128 crafting fallbacks remain. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.13 sources eight additional fixed placements from exact revision-bound DDO Wiki fields: Everbright markers on Broccoli Bashers and Brussel Sprout Beater, all five named Nightmares markers on Shadowblade levels 10–30, and the Epic Slice 'n Dice Set membership marker on Epic Slice. The existing pair-only set correction and disputed Sneak Attack quarantine stay intact. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,065 of 26,528 (98.25%), leaving 463 fallbacks. Ordinary set definitions, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.12 sources five additional fixed placements from exact revision-bound DDO Wiki fields: Epic Unkor's Cleaver, Reflection of the Crownblade, Epic Ornamented Dagger (legacy) at levels 20 and 24, and Alarphon's Staff. The staff's 25 charges replenish only under the explicitly printed in-quest conditions. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,057 of 26,528 (98.22%), leaving 471 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.11 sources four additional fixed placements from exact revision-bound DDO Wiki fields: Madstone Rod, Great Axe of the Chained Soldier (historic), Madstone Boots and Legendary Warded Sewer Waders. The Waders’ printed Longstrider has zero charges and is explicitly reported not to work; no new functioning effect is inferred. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,052 of 26,528 (98.21%), leaving 476 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.10 sources six additional fixed placements from exact revision-bound DDO Wiki fields: Phiarlan's Pendant of Time, both Bracelets of Friends, Keoghtom's Ointment, Gloves of Titan's Grip, and Legendary Cape of the Roc. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,048 of 26,528 (98.19%), leaving 480 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.9 sources five additional fixed placements from exact revision-bound DDO Wiki fields: the Club of the Holy Flame (starter) Greater Good marker, Archivist's Necklace Minor Mnemonic Aid, both Devoted Goggles Heal and Power I, and Murlynd's Spoon. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,042 of 26,528 (98.17%), leaving 486 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.8 sources twelve additional fixed item placements from exact revision-bound DDO Wiki fields: five explicitly charged item activations and seven printed Wizardry suffixes. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,037 of 26,528 (98.15%), leaving 491 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.7 sources eight additional fixed item placements from exact revision-bound DDO Wiki fields: Royal Guard Mask, Lorikk’s Champion, Ring of Rage, Protective Gloves, Alchemical Apprentice’s Robe, Bracers of Assistance, Ring of Dragon’s Breath and Ring of Time. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,025 of 26,528 (98.10%), leaving 503 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.6 sources 13 additional fixed item placements from exact revision-bound DDO Wiki fields, including all four Flame Blade variants, Apprentice’s Robe, the Starter Shortbow and Battleworn Shield markers, and Anger’s Step’s charged activation. The generated 9,232-item catalog is byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,017 of 26,528 (98.07%), leaving 511 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.5 sources 14 additional fixed placements from exact revision-bound DDO Wiki fields, including Starter bow markers, ring requirements and manual activations, two throwable special effects, Anti-Magic Runes, and Enfeebling. All 9,232 gear variants in the generated catalog are byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 26,004 of 26,528 (98.02%), leaving 524 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.4 sources 18 more fixed item effects from exact revision-bound DDO Wiki fields, including five explicitly reconciled current item identities. All 9,232 gear variants in the public catalog are byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 25,990 of 26,528 (97.97%), leaving 538 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.3 sources 19 more fixed item effects from exact revision-bound DDO Wiki fields. All 9,232 gear variants in the public catalog are byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 25,972 of 26,528 (97.90%), leaving 556 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.2 sources 311 more fixed item effects from exact revision-bound DDO Wiki fields. All 9,232 gear variants in the public catalog are byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 25,953 of 26,528 (97.83%), leaving 575 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12242026.1 sources nine fixed activation effects from exact revision-bound DDO Wiki fields. All 9,232 gear variants in the public catalog are byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 25,642 of 26,528 (96.66%), leaving 886 fallbacks. Ordinary sets, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12212026.8 sources nineteen more fixed item effects from exact revision-bound DDO Wiki fields, including the existing paired Slice markers, both Epic Purifying Quiver ammunition effects, Dawn’s Herald-Charm Sacred markers, and six separate Shadowscale presence and activation markers. All 9,232 exported gear variants are byte-for-byte unchanged. Fixed-effect Wiki coverage reaches 25,633 of 26,528 (96.63%), leaving 895 fallbacks. Ordinary set definitions, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12212026.7 sources ten more fixed item fields from exact revision-bound DDO Wiki text, including the ML12 Jeweled Cloak chest-only marker, Necromantic Robe Power II, Inquisition Goggles Intimidate, two Skybreaker markers, Emerald Claw Talisman Fearsome, and the existing native Vestments and Slice fields. The generated item catalog is unchanged. Fixed-effect Wiki coverage reaches 25,614 of 26,528 (96.55%), leaving 914 fixed fallbacks. Named-set definitions, crafting and scoring are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12212026.6 moves ten fixed item effects to exact, revision-bound DDO Wiki fields. The emitted 9,232-item catalog remains byte-identical. No optimizer scoring, crafting, sets, or item behavior changed.

Build 12212026.5 lets Pages reuse the full pull-request Python checks when GitHub verifies the same signed release tree and catalog bytes. Otherwise Pages runs the existing full checks. No catalog, scoring, or inventory changes.

Build 12212026.4 sources two additional fixed item effects from exact, revision-bound DDO Wiki fields: Calitomes’ Sash’s Greater Spark activation marker and Epic Dusk Heart’s Dusk marker. Death Ward and the surrounding effects remain unchanged. The generated item catalog is unchanged. Fixed coverage reaches 25,594 of 26,528 placements, leaving 934 fallbacks. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12212026.3 sources three additional fixed item effects from exact, revision-bound DDO Wiki fields: Faedark Faerielights Quality Wizardry, the level 12 Jeweled Cloak's Competence Elemental Resistance, and the level 12 Daggertooth's Belt's Constitution. The generated item catalog is unchanged. Fixed coverage reaches 25,592 of 26,528 placements, leaving 936 fallbacks. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12212026.2 sources seven additional fixed item effects from exact, revision-bound DDO Wiki fields: Hide of the Goristro Vitality, two Epic Demonic Soldier shield Melee Power placements, Epic Lion’s Mane Insightful False Life, Light and Darkness damage reduction, and two named effects on Terror and Twilight, Element of Magic. The generated item catalog is unchanged. Fixed coverage reaches 25,589 of 26,528 placements, leaving 939 fallbacks. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12212026.1 sources 13 additional fixed damage reduction effects from literal, revision-bound DDO Wiki receipts. The generated item catalog is unchanged. Fixed coverage reaches 25,582 of 26,528 placements, leaving 946 fallbacks. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12202026.7 sources 129 additional fixed item effects from exact DDO Wiki receipts: typed numeric effects, named effects, damage reduction, and charges on seven item activations. Fixed coverage reaches 25,569 of 26,528 placements, leaving 959 fallbacks. The generated item catalog is unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12202026.6 sources 30 additional fixed item effects from exact DDO Wiki receipts: 11 Primal Rough Hide, nine Undying, six Manacles clicks, and four Souvenir Coin Seeker. Fixed coverage reaches 25,440 of 26,528 placements, leaving 1,088 fallbacks. Item and scoring output are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12202026.5 sources 31 additional fixed item effects from exact DDO Wiki receipts: 25 Legendary Conditioning and six Warblade Shadow Striker. Fixed coverage reaches 25,410 of 26,528 placements, leaving 1,118 fallbacks. Item and scoring output are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12202026.4 sources 30 additional fixed item effects from reviewed DDO Wiki receipts: 18 Cooking By the Book placements, six Rune Arm Charge Rate, three Resistance, two Proof Against Poison, and one Ranged Power. Fixed coverage reaches 25,379 of 26,528 placements, leaving 1,149 fallbacks. Item and scoring output are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12202026.3 sources 30 additional fixed item effects from reviewed DDO Wiki receipts: 20 metamagic, eight Seeker, and two Ranged Power. Fixed coverage reaches 25,349 of 26,528 placements, leaving 1,179 fallbacks. Item and scoring output are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12202026.2 sources 10 additional fixed Efficient Metamagic - Maximize item effects from reviewed DDO Wiki receipts. Fixed coverage reaches 25,319 of 26,528 placements, leaving 1,209 fallbacks. Item and scoring output are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12202026.1 sources 13 additional fixed Efficient Metamagic - Empower Healing item effects from reviewed DDO Wiki receipts. Fixed coverage reaches 25,309 of 26,528 placements, leaving 1,219 fallbacks. Item and scoring output are unchanged. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12172026.2 sources fourteen more fixed item placements from individually reviewed DDO Wiki evidence. Fixed-affix coverage reaches 25,230 of 26,528 placements, leaving 1,298 fallbacks. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12172026.1 sources four more fixed item placements from individually reviewed DDO Wiki evidence. Fixed-affix coverage reaches 25,216 of 26,528 placements, leaving 1,312 fallbacks. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12162026.2 sources four more fixed item placements from revision-pinned DDO Wiki evidence. Fixed-affix coverage reaches 25,212 of 26,528 placements, leaving 1,316 fallbacks. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12162026.1 sources four more fixed item placements from revision-pinned DDO Wiki evidence. Fixed-affix coverage reaches 25,208 of 26,528 placements, leaving 1,320 fallbacks. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12152026.5 sources 5 more fixed item placements from revision-pinned DDO Wiki evidence. Fixed-affix coverage reaches 25,204 of 26,528 placements, leaving 1,324 fallbacks. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12142026.5 sources eight more fixed item placements from revision-pinned DDO Wiki evidence. Fixed-affix coverage reaches 25,119 of 26,528 placements. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12142026.4 credits the Shroud of the Abbot and its upgraded version with the 15% Equipment Poison Lore supplied by Void Lore V. [Issue #1347](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1347)

Build 12142026.3 sources 26 additional fixed item placements from revision-pinned DDO Wiki evidence. Fixed-affix coverage reaches 25,111 of 26,528 placements (94.66%). [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12142026.1 sources 26 additional fixed item placements from revision-pinned DDO Wiki evidence. Fixed-affix coverage reaches 25,053 of 26,528 placements (94.44%). [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12132026.3 sources 25 additional fixed item placements from revision-pinned DDO Wiki evidence. This brings fixed-affix coverage to 25,027 of 26,528 placements (94.34%). [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12132026.2 sources 26 additional fixed item placements from revision-pinned DDO Wiki evidence. This brings fixed-affix coverage to 25,002 of 26,528 placements (94.25%). [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12132026.1 sources 31 additional fixed item placements from revision-pinned DDO Wiki evidence. This brings fixed-affix coverage to 24,976 of 26,528 placements (94.15%). [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12122026.5 counts Essence placements in Results when comparing crafting steps between alternative loadouts. [Issue #1330](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1330)

Build 12122026.4 sources 34 additional fixed item placements from revision-pinned DDO Wiki evidence. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12122026.3 adds Shatter to Melee → Tactics as its own priority. Thanks to galvarian for [forum report #455](https://forums.ddo.com/index.php?threads/ddo-loadout-optimizer-your-best-in-slot-gear-proven-by-math.29709/post-468368). [#1317](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1317)

Build 12122026.2 sources 24 additional fixed item placements from revision-pinned DDO Wiki evidence. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12122026.1 sources 14 fixed placements from DDO Wiki, restores the Bluff bonus on Rahl’s Might, and corrects passive protection on Palisade and the Shield of Reflecting.

Build 12112026.1 sources 163 fixed placements and includes eleven scoped corrections to item scoring, equipped-hand effects, and Essence crafting. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12102026.5 sources 43 fixed placements across 15 items, including Crystallized Eternity and Docent of Shadow variants. [Migration #911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12102026.2 ties 26 fixed item effects to revision-pinned DDO Wiki receipts for starter equipment, Infested armor, the Amulet of the Brute and two Cloaks of Night. [#911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12102026.1 adds offline checks for item, crafting and set vocabulary. The checks identify unresolved source fields for review. [#910](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/910)

Build 12092026.5 sources 16 Sacred bonuses to effective turning level and Tchurvul’s Touch from retained item revisions. [#911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12092026.4 sources 46 fixed item effects from revision-pinned DDO Wiki records, including conditional Dragonmark benefits and Starter equipment restrictions. [#911](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911)

Build 12092026.3 counts a legal second copy of a ring when checking whether a required set can be equipped. [#1282](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1282)

Build 12092026.2 shows Skybreaker’s “The Reaver’s Resolve” inscription as having no effect and retires its priority from active settings. [#1280](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1280)

Build 12092026.1 sources 71 fixed item grants from revision-checked Wiki receipts and preserves the ordered Build 12082026.7 item export.

Build 12082026.7 shows ×2 for a pair of identical rings in Results and lists each copy’s assigned augments and crafts.

Build 12082026.1 displays the Hunting Horn’s Summon Raptor inscription as having no effect. Its once-daily Summon Legendary Dinosaur activation remains rankable. This release also carries the Sacred, Hallowed and turning-attempt label corrections from unpublished Build 12072026.7.

Build 12072026.1 counts Hyrsam's Fiddle toward the one-Minor-Artifact limit. Two pinned Minor Artifacts make a build infeasible whether automatic artifact selection is on or off. Either artifact can be pinned individually, and Syne can still pair with an ordinary orb. Thanks to galvarian and peng for reporting and correcting the classification. [#1261](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1261)

Build 12062026.14 sources 293 affix placements, five Belashyrra crafting combinations and four two-piece Red Fens set definitions from DDO Wiki. All 9,232 variants retain their order and gameplay values.

Build 12062026.13 sources 300 ordered accessory, armor and weapon affix placements from DDO Wiki. All 9,232 variants retain their order and gameplay values.

Build 12062026.12 excludes the Dinosaur Bone Armor crafting blank and seven Warblade recipes that require a raid drop when raid gear is disabled. Thanks to Elwedta for reporting the armor cases in forum post #446 ([#1256](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1256)).

Build 12062026.11 sources 491 ordered affix placements from DDO Wiki. All 9,232 exported variants retain their IDs, order and mechanics.

Build 12062026.9 sources 147 ordered affix placements from DDO Wiki. The 9,232 exported variants retain their IDs, order and mechanics.

Build 12062026.8 sources 131 ordered affix placements and eight set definitions from DDO Wiki. Existing item IDs, grants and conditional effects are preserved. Seven sets have updated citations.

Build 12062026.7 sources 387 ordered affix placements from DDO Wiki item and category revisions. All 9,232 exported variants retain their previous values and order.

Build 12062026.6 sources 228 ordered affix placements from DDO Wiki. Legendary Madness of the Demon Lords now grants its printed +16 weapon enhancement. Existing saved item IDs are preserved.

Build 12062026.5 sources 629 ordered affix placements from revision-pinned Wiki receipts. The exported dataset and roster retain their prior order and values.

Build 12062026.4 sources the final 30 pack fields and 529 ordered affix placements. Browse and the solver exclude four heroic Cataclysmic shields available only in the Lamannia Test Dojo. Their catalog IDs remain available for saved builds.

Build 12062026.3 sources 322 ordered affix placements, 295 pack fields and the Legendary Renegade Champion and Archivist set definitions. The roster corrects 159 acquisition fields. The served dataset changes only the two sets’ citations and the build ID.

Build 12062026.2 sources the final 48 raw item links and the remaining structural fields, including eight Night Revels level corrections and the excluded Leaves of the Forest family index. Wiki receipts also supply ordered drop menus and quarterstaff insert declarations. All served items retain their exact bytes. The minimum-level overlay correction count falls from eight to zero.

Build 12062026.1 sources 146 crafting declarations and 32 item links from DDO Wiki receipts. The upgrade, crafting and random-set menus retain their existing order. All 8,222 roster positions and the exported dataset match build 12052026.17 byte for byte.

Build 12052026.17 sources 50 item links and 193 crafting declarations, including the three tiers on Legendary Green Steel blanks and the selectable set on all 44 Lost Purpose hosts. The ordered roster and exported dataset reproduce build 12052026.16 byte for byte.

Build 12052026.16 sources 554 crafting declarations, nine item links and three affix placements. All Viktranium host declarations now resolve from Wiki receipts. The ordered roster and exported dataset reproduce build 12052026.15 byte for byte.

Build 12052026.15 sources 130 item links, 282 crafting declarations and 43 affix placements from DDO Wiki receipts. The ordered roster and exported dataset reproduce build 12052026.14 byte for byte.

Build 12052026.14 reconstructs 20,066 affix placements, 48 crafting declarations and three item links from revision-pinned DDO Wiki receipts. The ordered catalog and exported values are byte-identical to build 12052026.13.

Build 12052026.13 sources 266 item links, 293 crafting declarations, 25 affix placements and six alternate-slot structural records from DDO Wiki receipts. The ordered catalog is preserved.

Build 12052026.12 sources 4,040 item links and 714 crafting declarations from retained DDO Wiki evidence. The ordered catalog and saved crafting layouts are preserved.

Build 12052026.11 sources the final 60 item-host augment declarations from individual DDO Wiki item and crafting receipts. It preserves the ordered gear export, including conditional variants and the finished Slave Lords configuration.

Build 12052026.10 sources 1,396 fixed augment sockets across 1,058 weapons and shields from DDO Wiki category tables. The remaining 60 catalog declarations are listed for individual verification.

Build 12052026.9 transfers 1,780 fixed augment socket declarations to DDO Wiki sources. For 509 item identities, explicit position vectors preserve the socket order used by saved builds and exports.

Build 12052026.8 sources 1,139 fixed augment sockets across 893 weapons, large shields, orbs, and rune arms from eleven DDO Wiki equipment tables.

Build 12052026.7 sources 1,271 fixed augment sockets across 813 quarterstaffs, docents, and suits of cloth, light, medium, and heavy armor from the DDO Wiki.

Build 12052026.6 sources 1,044 sockets on 652 Hand, Waist, Feet, and Eye items and reconstructs 60 Slave Lords menu markers on six dual-slot Slave Lords items.

Build 12052026.5 sources 904 fixed augment sockets on 630 Clubs, Long Bows, Trinkets, and Wrist items from DDO Wiki receipts.

Build 12052026.4 sources 1,714 fixed augment sockets on 1,072 items from DDO Wiki receipts and preserves the published socket and crafting order.

Build 12052026.3 sources 2,251 more item URLs from revision-matched Wiki receipts and derives 3,525 pack fields from verified quest mappings. The published roster and solver data are unchanged.

Build 12052026.2 uses the DDO Wiki to supply 8,205 item structures, 1,393 item links, 101 Minor Artifact flags and 7,986 acquisition lists. It also preserves 38 inactive Green Steel labels from the Wiki. The ordered item dataset matches the previous release.

Build 12052026.1 retires 132 raw crafting choices and 14 host declarations. Epic Fell Shiv now allows both independent rolls at minimum levels 25, 26 and 27. The Blackstone Liturgy now grants its documented Poison spell power alongside Negative spell power.

Build 12042026.12 sources the final six fixed item memberships, seven set definitions, 16 fixed Intensity grants and five fixed Deathblock grants from the DDO Wiki.

Build 12042026.11 sources 115 fixed memberships from 60 verified Wiki set rosters and 13 set definitions from the Wiki’s named set table.

Build 12042026.10 sources 210 fixed memberships from verified Wiki set rosters and item pages.

Build 12042026.9 sources 222 fixed memberships from verified Wiki rosters and restores the companion-only Deadly Diabolist set display at all three tiers. Thanks to RobShow for reporting it in DDO forum post #433.

Build 12042026.8 sources 198 fixed memberships from 24 verified Temple, Desert and Red Dragon set rosters.

Build 12042026.7 sources 276 fixed set memberships from verified Wiki rosters and clarifies that YourDDO helped add Essence Crafting support sooner.

Build 12042026.6 builds all 368 Essence recipes from DDO Wiki evidence. Historical attribution is retained. Conditional effects and unverified magnitudes are identified on the bench.

Build 12042026.5 reconstructs 57 additional Essence recipes from Wiki evidence. Crafted tactics follow the ML1 DC, Insightful Dodge is available on eligible Extra slots, and the bench displays on-hit dice and fixed shard effects.

Build 12042026.4 sources 390 fixed set memberships, the Perfected Twisted Talisman activation and three Essence recipes from Wiki evidence. The complete ordered dataset matches the previous build.

Build 12042026.3 sources 31 fixed set memberships from the Wiki and removes 181 redundant planner definitions. The ordered gear and Essence data are unchanged.

Build 12042026.2 sources 68 fixed weapon placements, 82 manual activations and eight Captain’s and Griffon memberships from verified Wiki receipts. Four redundant raw set definitions are retired.

Build 12042026.1 reconstructs 19 more complete Essence recipes. Removing all 121 verified recipes from the pinned input preserves the complete ordered dataset.

Release 12032026.19 reconstructs 35 more complete Essence recipes. The complete ordered dataset rebuilds identically after removing all 102 verified Essence recipes from the pinned input.

Release 12032026.18 reconstructs eight additional Essence recipes from Wiki evidence. The bench and solver now rebuild 67 recipe identities after their pinned records are removed.

Release 12032026.17 reconstructs 59 complete Essence recipes from Wiki evidence and sources the Healing and Repair Amplification rating curves.

Release 12032026.16 reconstructs eight Essence resistance recipes from Wiki data and sources 32 placements and 142 additional component magnitudes.

Release 12032026.15 sources 183 additional Essence Crafting placements for melee weapons, ranged weapons and orbs from DDO Wiki.

Release 12032026.14 sources 66 spellpower component curves and 56 elemental resistance curves from DDO Wiki. All level values match the previous release.

Release 12032026.13 uses verified DDO Wiki magnitude curves for 171 Essence Crafting menu placements. All 36 level values agree with the previous build.

Release 12032026.12 sources 1,178 Essence Crafting menu placements from DDO Wiki. Generated outputs and recipe values are unchanged.

Release 12032026.11 sources 208 fixed weapon and accessory effect placements from verified Wiki entries.

Release 12022026.14 sources 122 fixed Armor Class bonuses and three legacy Glass Cannon tier labels from individual DDO Wiki item pages.

Release 12022026.13 restores verified grants and augment sockets on 19 Cannith Challenge armors. This follows up on [peng’s original Cannith item report](https://forums.ddo.com/index.php?threads/ddo-loadout-optimizer-your-best-in-slot-gear-proven-by-math.29709/post-426092).

Release 12022026.12 removes Upgradeable - Tier and VotAU from optimizer priorities. Item upgrade details remain visible, and previously saved results retain their original totals.

Release 12022026.11 sources 188 existing upgrade properties on 182 item paths from DDO Wiki.

Release 12022026.10 corrects random drop choices on Star of Day, The Changestone and Fell Shiv. Shield of Morning blocks and worn Tendon Slice rolls now disclose their conditional effects. Siren’s Ward grants shield AC with an equipped shield, and Vulkoor’s Cunning shows its on-vorpal poison.

Release 12012026.16 sources 355 named weapon enchantments from Wiki equipment lists.

Release 12012026.15 sources heroic and legendary Vile Grip membership for 99 Defiled Reliquary weapons from the Wiki.

Release 12012026.14 sources 89 fixed Shield Bashing bonuses from Wiki enchantment tooltips.

Release 12012026.13 sources all three Might of the Abishai set definitions from the Wiki.

Release 12012026.12 sources 749 fixed weapon enchantments from 38 rendered Wiki tables.

Release 12012026.11 sources 473 fixed Destruction and Improved Destruction occurrences from 39 Wiki weapon tables.

Release 12012026.10 credits the three-piece Dreadkeeper bonus to Poison Spell Power and Poison Lore and sources eight caster set definitions from the Wiki.

Release 12012026.9 sources 273 existing cloth armor AC fields from the rendered Wiki table.

Release 12012026.8 sources armor bonuses from independently fingerprinted Wiki table rows.

Release 12012026.7 sources the printed Shield Bonus for 295 named shields.

Release 12012026.6 sources maximum filigree capacity for 100 minor artifacts from their printed Wiki table entries.

Release 12012026.5 avoids repeated priority solves when the same optimum has already been proved. Thanks to peng for the reproduction in [#1142](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1142).

Release 12012026.4 sources 126 rune arm charge tiers from the Wiki.

Release 12012026.3 extends raid exclusion to Dinosaur Bone Cloak and Helmet following an internal audit. Thanks to [Jeronimo, forum post #426](https://forums.ddo.com/index.php?threads/ddo-loadout-optimizer-your-best-in-slot-gear-proven-by-math.29709/post-465260), for the original Dinosaur Bone Runearm reproduction.

**Current build:** 01022027.4 — the live site's footer shows the deployed value. `tests/test_build_stamp.py` fails the build when this line drifts from `web/app.js`, so it cannot go stale silently.


---

## The problem this solves

You capped a life. You have a bag full of named loot, a spreadsheet somebody posted in 2023, and a vague sense that your gear is *fine*. But you want Melee Power, then Doublestrike, then as much Constitution as you can get without giving up either — and working out which thirteen items actually do that, once you account for which bonus types stack and which quietly overwrite each other, is genuinely hard.

Most gear advice is somebody's opinion, frozen at the update it was written for. This isn't. Tell it what you care about and it searches every named item, augment, set bonus, and crafting option it knows about, then hands you the loadout that is **provably optimal** for your priorities — slot by slot, with the receipts.

## What you get

Give it your **ML cap**, optionally your race, armor type, and weapon setup, and a **ranked list of the stats you want**. It returns one loadout and shows its work.

Not a tier list. Not "what a good player usually wears." It considers **9,232 gear variants** built from 8,147 wiki-sourced records, spanning **ML 1 through 36**, and solves for the mathematically best answer under DDO's real stacking rules. When it tells you a set beats three individual items, it's because it checked.

Two things make it more useful than a static list:

**It respects the ranking you gave it.** Priority 1 is maximized first. Priority 2 is then maximized *without giving up a single point* of priority 1, and so on down. You are never quietly traded out of your top stat to pad a lower one.

**It tells you what to craft, not just what to farm.** A drop is only half a slot:

- **Which augment goes in which slot**, respecting the real color rules — Colorless fits anywhere, Red fits Red/Purple/Orange, and so on.
- **Which "Sealed in X" effect to unseal** at the Ritual Table or Augmentation Altar.
- **Which Nearly Completed** option to pick on Terror of Demogorgon gear.
- **Which Viktranium experiment** to run on Chill of Ravenloft (Lamordia) gear.
- **Which Dinosaur Bone insert** to slot from Isle of Dread.
- **Which set bonus to craft into a host** — *awaken* one on a Vecna *Lost Purpose* item at the Cannith Repurposing Station, or slot a Set Bonus augment on a Dino Bone host. It will even complete an artifact set like Vol's Influence or Delight of the Devourer that no single item grants natively.

You can also point it at **only the gear you actually own** by importing a Trove inventory export — useful when you want the best build you can assemble tonight rather than the best build that exists.

## What it knows about

| System | Status |
|---|---|
| Named gear, all slots and tiers, ML 1–36 | ✅ 9,232 variants |
| Bonus-type stacking (Enhancement vs Insightful vs Quality, etc.) | ✅ highest of each type counts, different types add |
| Set bonuses, intrinsic and piece-threshold | ✅ |
| Augments, including multi-fit colors and Lunar/Solar gems | ✅ 1,063 augments (incl. the ML36 tier) |
| Weapon handedness, dual-wield/TWF, shields, off-hand, druid oath | ✅ |
| **Vecna Unleashed set crafting** (Lost Purpose → awaken a set) | ✅ 28 craftable-membership sets |
| **Dino Set-Bonus** augments (Isle of Dread) | ✅ 21 augment sets |
| Sealed in X (Ritual Table / Augmentation Altar) | ✅ all four pools sourced (Undeath, Fire, Gloom, Mist) |
| Nearly Completed (Terror of Demogorgon, U81) | ✅ |
| Viktranium / Lamordia (Chill of Ravenloft, U75) | ✅ |
| Dinosaur Bone inserts (Isle of Dread) | ✅ 111 inserts |
| Endgame ML 30–36 (U81 / Isle of Dread / Myth Drannor) | ✅ named + raid gear |
| **Wildcard set pieces** (Gem of Many Facets — counts toward a set you choose) | ✅ |
| **On/off affixes** (Ghost Touch, True Seeing, Freedom of Movement, immunities) | ✅ tracked as present, not as a number |
| **Utility tier** (on by default, ranked last) | ✅ after your ranked stats are locked, empty slots fill with gear carrying distinct utility effects (worn toggles like Ghostly, True Seeing and Freedom of Movement — not weapon procs, which stay rankable on their own) — drag the tier up if those matter more than a marginal stat |
| **Minor Artifacts** (build around one, optimizer picks the best) | ✅ opt-in |
| **Legendary Green Steel** (ML 26 blanks, three Legendary Altars) | ✅ 156 choices (81 accessory + 75 weapon), with 153 independently sourced and three held on the historical source. There are 144 tier slots on 48 blanks (8 accessories + 40 weapons). One effect is chosen per altar tier, independently. The bonus a *matched* tier combination unlocks (the Dominion / Opposition / Ethereal / Material aspects) is not modelled and the result says so — the exhaustive combinatorial space is a standing non-goal. Heroic Green Steel (ML 11–12) has no recipe data and stays browse-only |
| Thunder-Forged | **Not modelled, by decision** (#767, 2026-09-17) — a non-goal, not a gap. The 42 `Thunder-Forged Alloy` weapons are in the dataset and solvable as Orange augment hosts; only the tier recipes are unmodelled, and no source carries them. The pool that once shipped under this name is Legendary Green Steel's weapon half — the menu keys are generic and the mapping was an inference (#653). Since #687 both blank classes live in ONE `legendary_green_steel` container; real Thunder-Forged (Magma Forge) has no menu in the catalog. |
| **Essence Crafting** (Gem of Many Facets, and the Rune Arm / Ring / Melee blanks) | ✅ partial — all twelve menus are solved, choosing from 513 of 639 host/menu candidates in the same [DDO Wiki Essence Crafting](https://ddowiki.com/page/Essence_Crafting) catalog the bench uses. [YourDDO](https://yourddo.com/) formerly supplied 368 Essence recipes under the MIT license (#839 and #843). The build now uses DDO Wiki sources exclusively for these recipes. [Historical copyright and permission notice](docs/third-party/YourDDO-LICENSE.txt) · [Original license at the pinned revision](https://github.com/veteran-software/yourddo/blob/25c90c65b671eb3d8333e689526230142c35b527/LICENSE). A shard is offered once its placement and every enchantment's bonus type and level curve are sourced and every name is one the tool ranks; on/off effects (`Holy`, `Undead Bane`) are offered on/off, and a shard granting several effects at once (`Sheltering`, `Combat Mastery`) is taken whole and credits each (#844). Withheld and named in the result: names the catalog cannot match, and any compound shard with one such part. |
| **Slaver's crafting** (Chains / Five Rings / Shackles, heroic and legendary) | ✅ the four typed slots (Prefix / Suffix / Extra / Bonus) from the catalog's own pools, one effect each, and the Set Bonus slot as a chosen Slave Lord's set. One pool name the catalog defines no set for is disclosed per build rather than mapped (#766) |
| Filigrees | **Not modelled, by decision** (#196, 2026-09-17) — a non-goal, not a gap. No source carries filigree data: the seed tree holds one prose line about slot counts and nothing else. #412 put them out of scope for the owned-inventory path, and the app tells players so. |
| **Items you describe yourself** (Cannith/Essence-crafted gear the wiki has no record of) | ✅ up to 12 per build. Name it, pick its slot, level, augment colours and effects, and it joins the search as a real item — pinnable into a slot, counted in the stacking buckets, filling around the rest of your gear. Effects can be numbers (a stat plus its bonus type) or on/off toggles like Ghost Touch and True Seeing, which count for the Utility tier exactly as a named item's would. Names come from the same lists the tool uses, so everything you enter can be ranked. **These numbers are yours, not wiki-sourced**, so the item is shown as "(yours)" everywhere it appears and every result and export says so |

## Why you can trust the numbers

Gear tools are easy to build and hard to trust, so this one is deliberately paranoid.

**Nothing is guessed.** Every value traces to the DDO Wiki. If the wiki doesn't state a number outright, it is quarantined rather than inferred — and the result tells you what was excluded. A visible gap beats a confident wrong number, because a wrong number looks exactly like a right one in a finished loadout.

**The one exception is the one you make yourself, and it is labelled.** You can describe an item the catalog has never heard of — the Cannith-crafted ring you are weighing up, the Essence-crafted dagger you already made — and the solver will use it. Those numbers are the only ones in the tool that did not come from the wiki, so they never pass as if they had: the item is named `(yours)` on the paperdoll, in the pin list and in all six exports, and a result that uses one says outright that it is only as right as what you typed. The same rule already applied to the two smaller versions of this — a declared "I already have this" bonus, and a bonus type you corrected by hand.

**A rendered default is not a value.** Some wiki templates fill in a placeholder when nobody has recorded the real number. Those are detected and excluded rather than treated as fact.

**The data checks itself on every deploy.** Derived values are compared against the wiki's own rendered text before the site ships. If our number and the wiki's number disagree, the build fails rather than publishing. That guard exists because `Topaz of Swiftness 15%` was shipped granting no attack speed at all, was ruled correct twice, and took three player reports to catch — the whole cell said `Speed +30%` while the tooltip behind it said 15% attack speed.

**When a correction makes your gear worse, we say so.** `Parrying` ships in two versions under one name. The Arabic form (`Parrying 4`) grants what it says; the Roman form (`Parrying VIII`) is a *rank* that grants 4. Both were flattened to the same stored number, so four items were credited with double what they actually give. They now score correctly, which makes them weaker: **Oathblade**, **Balizarde, Protector of the King**, and **Bracers of the Sun Soul** drop from 8 to 4, and **Bladed Steel Ring** drops from 4 to 2. (**Ethereal Bracers** is `Parrying I`, which really is +1, so it did not move — a blanket "halve the Roman ones" fix would have broken it.) If any of those anchored a loadout you built here, re-solve; the answer may have changed. In the same pass the correction went the other way for far more gear: 165 items carrying `Parrying` or `Heightened Awareness` now score the Armor Class and saving throws they grant, having previously counted for nothing at all.

A second case, found by re-running the bonus-type audit (#88): **`Meridian Fragment`** and **`Crystallized Drop of Tea`** were each credited **+24 Universal Spell Power**, permanently. The wiki says that bonus arrives *"once every three seconds when you take physical damage… can stack up to three times and each stack lasts for 20 seconds"* — so 24 is the fully-stacked ceiling of a buff you only hold while being hit. Because Universal Spell Power feeds every element spellpower, the over-credit landed on all of them. Both are now **excluded** rather than given a smaller number, because the wiki states no sustained value and guessing one would be the same mistake in the other direction. If you built a caster here, **re-solve**: expect Universal Spell Power and each element spellpower to drop by 24. That is the tool getting closer to the game, not a nerf.

**The bonus type is checked against the wiki's own sentence, on every build.** A wrong bonus type is the quiet defect: the number is right, the stacking is wrong, and nothing on screen looks off. For every enchantment whose rendered tooltip is on file, the build compares the type that sentence states ("+5 Insight bonus") with the type the catalog stores for that item, and refuses to ship a disagreement it has no ruling for. The Seeker mislabel that took a player's combat-log screenshot to find (#697) is now a field the build reads: the wiki engraves it "Exceptional", the sentence says Insight, and no item is allowed to store it as Exceptional again.

**When an upgrade renames an effect, we say so.** Some item families change the name of an on/off effect between tiers: `Wraithborn Emerald` carries `Ethereal` at ML 8 and `Legendary Wraithborn Emerald` carries `Ghostly` at ML 30. Where the wiki rules two such names one mechanic at two magnitudes (`Blurry` and `Lesser Displacement` are both Concealment), both already score the same stat and nothing is hidden. Where it rules them different effects (`Ghostly` is strictly more than `Ethereal`), the tool does not merge them, and a result that ranks either name says which families carry the other name at the other tier, so you can rank both if the shared part is what you wanted. Every such family is found by the build, not by hand, and the build refuses to ship one it has no ruling for (#850).

**When a gate gets stricter, we say that too.** Armor type is now **required** before the character step will continue, alongside race and your ML cap. This is a behavior change, not a relabelling: until this build you could advance without it, and the solve would then hand you a loadout you may not be able to wear — armor filters which body armor is equippable. Forged races are exempt; they wear a docent and have no armor choice to make. **A build name is now required too**, for the same reason and with the same honesty: the character step will not continue without one. Naming used to be asked for from a panel beside the form, which meant the one moment that actually needed a name — the unsaved-changes prompt offering “Save and continue” — sent your cursor to a field you had never looked at. The name is now the first thing the Required group asks for, and saving sits in the step's own action bar beside Continue. Existing saved builds are unaffected: every record is keyed by its name, so none of them can have been saved without one. A build you saved earlier that carries no armor still loads, and still shows the loadout it was solved for; the character step marks armor as needing an answer rather than silently blocking you somewhere else.

**Found a wrong value?** On the result's **Share** tab, press **Report a problem**: it saves a reproduction file (your settings, priorities, pins, the loadout and its stat breakdown) and opens a [GitHub issue form](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/new/choose) with the build filled in. Reports that carry that file get diagnosed from the file alone; the ones that could not be reproduced were missing exactly it. Reports are checked against the wiki and, when confirmed, usually come with a new automated check so the same class of error can't come back.

## How to use it

A short guided wizard walks you through it:

1. Open the [live site](https://eddiefiggie.github.io/ddo-loadout-optimizer/).
2. **Character** — three labelled groups. **Required** holds your build name, ML cap, race and armor type; **Restrictions** holds everything optional (ML floor, alignment, oath, **Include an Artifact**, and how much crafting the solver may assume); **Weapon setup** folds away, and says whether it holds anything. Press Continue with a required field blank and the step holds, scrolls to it, and names every field still needed.
3. **Gear pool** — everything in the game, or only what you own via a Trove import.
4. **Priorities** — add the stats you want, in order, and drag to reorder. First is most important.
5. **Solve.** Solve time depends on the gear pool and crafting options. When the solve finishes, you get six tabs:

| Tab | What it shows |
|---|---|
| **Loadout** | The full kit, slot by slot, set pieces highlighted, with augments and craft steps on each item |
| **Ranked Priorities** | Where every point of every stat came from — which item, which set, which bonus type; and, per priority, what giving ground on it would buy the priorities beneath |
| **Set Bonuses** | Every set you actually complete and what it grants |
| **Adjustment Studio** | What your adjustments did — this build against the one you had before, every difference, *including stats you never ranked* |
| **Farming List** | Where every item comes from, grouped by source and ordered so the best run is first — tick things off as you get them |
| **Share** | Forum-ready Markdown, CSV, a print-friendly page, or a DDOBuilder-importable `.gearset` |

Above the tabs, the notes panel carries an **Upgrades** card. Ask it to search and it looks for builds that reach the same totals while completing another set, freeing a slot, taking fewer crafting steps, or picking up a stat you never ranked — and it shows you only the ones that **cost you nothing**. Widen the bar if you want to see trades, and a suggestion still has to clear it twice: the loss must be small as a share of that priority's total, *and* what it buys must outweigh it once your ranking is taken into account. A point of your first priority is worth far more than a point of your last, so "+1 Dodge for −5 Melee Power" can never reach you. For the one trade you want priced by name, the **Ranked Priorities** tab asks it directly: *what would giving ground here buy me?*

Don't like a slot? **Pin** an item you insist on wearing, **lock** a slot empty, or **free** it, then re-solve in place. A pin is the more specific instruction, so it is honored through the soft filters (the ML floor, the Artifact opt-in, your owned-gear import, an excluded set, a content pack you did not tick) and the result says so each time; where a pin cannot be honored (an item above your ML cap, a race-locked item, a pinned augment the cap or your crafting rung excludes) the result says that too, and the pin is kept for when the condition lifts. Keep getting gear you've already rejected? **Block** it in the gear-pool step — search anything placeable (items *and* augments), tick a whole family across searches, and block the selection in one action; the result then reports itself as optimal *given your exclusions*. **Name** your build in the character step's Required group and **save** it from any step's action bar, beside Continue — saving works at any step, not only after a solve, and reopening a saved build returns you to the step you stopped on. Everything stays in your browser; **Your data**, in the header and on the Share tab, moves every saved build between devices.

There's also a **Browse items** view for searching the whole roster when you just want to look something up.

## Under the hood (for theorycrafters)

It's a real solver, not a pile of if-statements. Every stat source — a worn affix, an augment, a set tier, a crafted option, a crafted set membership — is a **gated contribution** `(stat, bonus_type, value)` that only counts when its enabling conditions hold. Those feed a mixed-integer linear program solved **in your browser** by [HiGHS](https://highs.dev/) compiled to WebAssembly, run as a staged lexicographic solve with a deterministic tie-break so the same query always returns the same build.

Same math a good spreadsheet-wielding theorycrafter does — just exhaustive, exact, and instant.

Set definitions come from a single source of truth, so a set you complete by crafting grants exactly what a set you complete by looting does. Where a real in-game limit **cannot** be sourced, it is disclosed rather than guessed: your armor's Maximum Dexterity Bonus reduces Maximum Dodge Bonus in game, but that limit belongs to the individual armor and the wiki does not state it per item — so if you rank Dodge, the tool says plainly that the total it shows is not reduced by your armor, and invites you to set the limit yourself if you know it.

**Known limits, stated plainly.** The solver maximizes your ranked stats slot-by-slot, which is not the same as "what an experienced player would wear." It has no concept of how hard an item is to farm, and it will happily recommend a niche level-13 item if that item genuinely wins on your priorities. Treat it as a rigorous answer to the question you asked, not as build advice.

## Build & run (developers)

```
python3 build_dataset.py          # seed + wiki shards -> web/data/items.json
python3 -m http.server 8000       # then open http://localhost:8000/web/
python3 tests/run_tests.py        # Python suite (stdlib only; pytest also works)
./scripts/run_js_tests.sh         # JS suite — one file at a time, stops on first failure
```

For an opt-in parallel Python run on a clean committed checkout, build the dataset first, then run `python3 tests/run_local_shards.py` with Python 3.11 or newer. It rebuilds and verifies the dataset from HEAD, runs the same full suite in three detached worktrees with separate temporary directories, and audits every successful test ID. It prints the path to the retained shard logs. The serial command above also supports work in progress. Run JS, isolated performance and stamp checks separately.

Run the JS suite through **`scripts/run_js_tests.sh`** rather than a bare loop. It invokes one file at a time (`node a.js b.js` executes only the first, which has silently skipped the golden solver check before), exits non-zero on the first red file, and builds the gitignored `web/data/items.json` if it is missing — otherwise `dataset.test.js` and `browse.test.js` throw on require and a bare loop swallows the exit code.

`web/data/items.json` is a **generated artifact** (gitignored) — edit the pipeline (`build_dataset.py`, `src/`) and the seed data, never the JSON. `web/` is a self-contained static site deployed to GitHub Pages by `.github/workflows/deploy.yml`, which rebuilds the dataset and runs the full suite on every push to `main` before deploying.

## Files

- `web/` — the static app: `wizard.js` (guided-wizard entry point), `solver.js`, `model.js`, `results.js`, `alternatives.js`, `browse.js`, the crafting/data layer (`crafting-systems.js`, `import.js`), and the persistence/sharing layer (`persist.js`, `backup.js`, `exporters.js`).
- `src/` + `build_dataset.py` — the Python pipeline: parse wiki affix text, expand tier variants, verify/quarantine, build the dataset.
- `data/seed/` — hand-verified seed plus wiki-sourced shards.
- [`docs/plans/README.md`](docs/plans/README.md) — dated index of the design plans; implementation status lives in GitHub Issues.
- [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md) — work selection, dependency order, and completion criteria.
- `docs/solutions/` — documented solutions to past problems (bugs, conventions, design patterns), organized by category with YAML frontmatter (`module`, `tags`, `problem_type`). Relevant when implementing or debugging in a documented area.
- `docs/wiki-evidence/` — the harvest method and the standing rulings behind contested values.
- `CONCEPTS.md` — shared domain vocabulary. Relevant when orienting to the codebase or discussing domain concepts.
- `AGENTS.md` — operating context for coding agents: where the knowledge stores are and the standing rules that have each cost a real defect. `CLAUDE.md` is a symlink to it.

## Resume prompt

Copy this into a fresh session to pick the project back up:

```
Working on ddo-loadout-optimizer — a public, client-side DDO best-in-slot gear optimizer
(https://github.com/eddiefiggie/ddo-loadout-optimizer, live at
https://eddiefiggie.github.io/ddo-loadout-optimizer/). A Python pipeline builds a
wiki-sourced dataset; a static site solves an exact MILP over it in the browser via
HiGHS-WASM. Deployed to GitHub Pages from main.

Read AGENTS.md first — it carries the standing rules, each of which has cost a real
defect: never infer a value, prove a guard fails before trusting it, prove a new test
fails against the pre-change tree, and the three-place build-stamp bump. It also lists
the Non-goals, which are declined-on-purpose and must not be filed as issues.

GitHub Issues is the single source of truth for open work — not this README, not the
plans. Check the open issues before choosing what to do.

Tests: python3 tests/run_tests.py and ./scripts/run_js_tests.sh (never a bare node loop).
```

## Continued development

[GitHub Issues](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues) is the live backlog.
Start with the [development guide](docs/DEVELOPMENT.md) for the improvement sequence,
the [plan index](docs/plans/README.md) for design context, and the
[2026-10-31 triage](docs/reports/2026-10-31-issue-plan-triage.md) for the reviewed issue snapshot and proposed cleanup.

The long-running direction is the [own-item-harvest migration (#911)](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911).
Player reports and safe data refreshes continue alongside it.
[Historical project-state notes](docs/reports/project-state-history.md) preserve the earlier release narrative.

The [follow-through report](docs/reports/2026-10-31-improvement-follow-through.md)
records the latest upstream retest and set-harvest measurements from the organization pass.
