# Armor Class in the named armor tables

The coordinator observed 605 rows in shared Chrome on December 2 UTC (December 1 Pacific). The AC column links to Armor Class. The table revisions identify the containing pages and the fingerprint receipts identify the rendered item rows at observation time. [Light armor, 412487](https://ddowiki.com/?oldid=412487) · [Medium armor, 412492](https://ddowiki.com/?oldid=412492) · [Heavy armor, 535846](https://ddowiki.com/?oldid=535846)

The independent SHA-256 receipts cover 63 groups. Within each armor type, group by the uppercase first character of the linked item path suffix. Serialize the exact escaped suffix, printed ML and decimal AC separated by vertical bars. Sort these strings lexicographically, join with newlines without a final newline, and hash the UTF-8 bytes. Each group of tuples reconstructed from catalog data must reproduce both the independently recorded count and full digest before it can supply a value.

All 605 printed rows reproduce the 63 fingerprints. The four groups requiring individual rows (Light C, Medium C, Medium L and Heavy C) contained 89 existing AC fields and seven printed zeroes. The pipeline restores 598 existing fields: 237 light, 178 medium and 183 heavy. The seven zeroes are retained only in the receipt.

Two items change armor weight in the pre-existing metadata overlay. Epic Cavalry Plate (legacy, level 24) appears in the medium table and emits as heavy. Restored Elfcraft Breastplate appears in the light table and emits as medium. Both match the exact item path, minimum level and printed AC. The affix lookup uses that identity across the three supported armor weights and leaves the separate weight metadata intact.

## Cloth armor

The coordinator observed 251 cloth rows on December 2 UTC (December 1 Pacific). Each tuple contains the exact linked item path suffix, printed ML, AC, and the literal named enchantment (for example, `Armor Bonus +5`) or an empty fourth column. Sorting the tuples, joining with newlines without a trailing newline and hashing their UTF-8 bytes yields SHA-256 `256817f38a8bdd74f6937801e0cd173a78d21dc49e82adea7ce977d8ded92f0b`. The containing page revision identifies the table observed; the digest identifies its transcluded rows. [Cloth armor, revision 512261](https://ddowiki.com/?oldid=512261)

Of 222 nonzero AC values, Epic Ironweave Robe and the Epic and Legendary Robes of Dissonance retain their individual receipts. The table supplies the other 219 intrinsic values and all 54 separately printed enchantments. For Shadowscale Outfit and Shadowscale Robe these are AC 11 and Armor Bonus +10. The remaining 52 pairs have equal values. The placement index preserves the historical affix order. All 29 printed zeroes remain receipt-only.
