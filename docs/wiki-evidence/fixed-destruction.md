# Fixed Destruction weapon enchantments

On December 2, 2026 UTC the coordinator observed the Item, Enchantments and ML columns in 39 rendered DDO Wiki weapon category tables in internal Chrome. Within the Enchantments cell the extraction selected `:scope > ul > li > span.popup > a` with link text exactly Destruction or Improved Destruction. This excludes nested random outcomes and upgrades. The individual [Ferrocrystal Longbow](https://ddowiki.com/index.php?oldid=630790) independently confirms its fixed ML5 Destruction.

[Table receipts](../../data/seed/compendium/fixed_destruction_tables.csv) identify each containing revision (https://ddowiki.com/index.php?oldid=REVISION), the observed count, and the SHA-256 of sorted UTF-8 path-suffix|ML|effect lines joined with LF and no trailing newline. A containing revision identifies the observed table; transcluded item pages can change separately.

[Matched rows](../../data/seed/compendium/fixed_destruction.csv) preserve the exact path, level and effect for 449 distinct tuples. Category, catalog name, original affix position and physical record count identify their placement in the build. Each of the 24 Long Bow tuples matches two catalog records. The 473 occurrences retain their Boolean presence and position. Conditional debuff magnitude and selectable recipes are outside this transfer.

Twenty-four occurrences remain in the planner input: nine Throwing Hammers, eleven Quarterstaffs, two Short Swords, one Great Sword and Breastplate of Destruction. Incomplete tables and the unavailable Throwing Hammers page leave their fixed status open.
