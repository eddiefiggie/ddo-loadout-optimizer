# Numeric affix serialization

The item-revision harvest in `wiki_item_affixes.json` supplies the ordered
effect, stacking type and amount. The underlying template reader parses signed
and percentage arguments as numbers, so the shard does not preserve the literal
spelling of every tooltip. For example the enhancement template distinguishes
the implement contribution from the enhancement of the weapon, armor or orb.
See [Enhancement bonus revision 548191](https://ddowiki.com/index.php?oldid=548191)
and [Combustible Devoted Quarterstaff revision 689877](https://ddowiki.com/index.php?oldid=689877).

The export uses the existing `harvest_affixes.fmt` contract. On 6,103 matched
raw records it yields 10,462 unsigned numeric strings, 19 negative strings,
3,891 explicitly positive bonus strings (2,876 weapon, 928 armor, 87 orb), and
5,694 integer presence flags. The latter accompany the numeric effects on these
records. The sign in an exported string follows the effect's export convention.
The amount, sign of the number, effect and bonus type come from the item receipt.

Ownership required the same exact decoded item path, ML, equipment type and
slot, matching metadata and enchantment revisions, no unread mapped calls and
complete ordered equality with every dictionary in the old raw affix carrier.
This check covers the carrier; other item lines have separate pipeline owners.
The marker pins the source tuple sequence and revision with the existing
receipt digest. It stores no magnitudes or formatting overrides. The vocabulary
population hashes were frozen before this transfer. An unsupported row keeps
its original carrier.
