# Fixed guards, immunities and weapon effects

Build 12032026.7 transfers 107 guard, ward and immunity placements from individually inspected Wiki item pages and 96 weapon placements from seven directly inspected category tables. Each entry restores its original Boolean presence at its catalog position. The two receipt files contain the exact path, printed label, revision, ML, slot, category and catalog name.

- [Guard and immunity item receipts](../../data/seed/compendium/fixed_guard_immunities.csv) include Stout Oak Walking Stick revision 731118 and Epic Seal of the Earth revision 731237. The second browser pass confirmed the 24 previously held entries.
- [Weapon category and item receipts](../../data/seed/compendium/fixed_weapon_effect_labels.csv) include Throwing Hammers 671068 (12), Daggers 671053 (16), Great Swords 671062 (15), Long Swords 671061 (11), Short Swords 706056 (13), Scimitars 671063 (9) and Quarterstaffs 671052 (20). Both Legendary Duergarcraft swords appeared in this pass.
- The printed ranks on Critical Weakening, Critical Wounding, Telekinetic and Freezing Ice identify the observed enchantment. The existing named targets each grant presence 1. Multiple fixed labels on one weapon remain independent.
- Four Flame Blade rows remain in fallback. Five level-specific Thorn Blade rows and two level-specific Shadowblade rows also remain there. Their retained acquisition fields do not establish ordinary item eligibility. This hold does not apply to separately named weapons.

All 203 pins matched the .6 solver and the complete ordered dataset matched the .6 bytes. Raw catalog affixes decline from 27,808 to 27,605 and serving fallback from 3,322 to 3,119. Other source categories retain 86 fallback set definitions, 327 crafting choices in 27 keys, and 69 synonym integrity groups with 145 raw mappings (147 effective keys). Sun Flask has no populated upstream quest. The receipts do not change any set, crafting choice, acquisition fact or synonym.
