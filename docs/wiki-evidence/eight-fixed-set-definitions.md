# Eight named sets, 2 December 2026

The coordinating reviewer observed the [named set table](https://ddowiki.com/index.php?oldid=730838) and the following category or item revisions in internal Chrome. The category revisions identify the containers for the rendered membership lists.

| Set | Member evidence (Wiki revision IDs) | Fixed paths | Pieces |
|---|---|---:|---:|
| The Devil's Handiwork | [Heroic category](https://ddowiki.com/index.php?oldid=403220) | 8 | 5 |
| Epic The Devil's Handiwork | [Epic category member links](https://ddowiki.com/index.php?oldid=388761), [Epic Ivy Helix](https://ddowiki.com/index.php?oldid=630193) | 8 | 5 |
| Astute Alchemist | [Crown](https://ddowiki.com/index.php?oldid=631765), [Pendant](https://ddowiki.com/index.php?oldid=631766) | 2 | 2 |
| Conduit of the Titans | [Hammer](https://ddowiki.com/index.php?oldid=633097), [Matrix](https://ddowiki.com/index.php?oldid=635551) | 2 | 2 |
| The Labyrinthian Inferno | [Demands](https://ddowiki.com/index.php?oldid=690211), [Desire](https://ddowiki.com/index.php?oldid=672490) | 2 | 2 |
| Renegade Champion | [Heroic category](https://ddowiki.com/index.php?oldid=624092) | 5 | 3 |
| Fried & Frozen Frenzy | [Category](https://ddowiki.com/index.php?oldid=570026), [Fried](https://ddowiki.com/index.php?oldid=719229), [Frozen](https://ddowiki.com/index.php?oldid=719230) | 2 | 2 |
| Legendary Fried & Frozen Frenzy | [Category](https://ddowiki.com/index.php?oldid=570029), [Fried](https://ddowiki.com/index.php?oldid=719228), [Frozen](https://ddowiki.com/index.php?oldid=719227) | 2 | 2 |

Both Alchemist items and the grant table specify Fire, Poison and Acid. On build 12022026.6, equipping both gave +30 Artifact Nullification and +6 Artifact Void Lore while both Poison targets remained zero. The corrected definition directs those two grants to Poison Spell Power and Poison Lore. The crown's own 148 Nullification remains eligible.

The Epic Handiwork category listed eight item links even though its dynamic table returned no results. Its Barbette item path is singular. Handiwork members also retain their other memberships. Epic Double Helix remains separately disputed, and Legendary Renegade Champion and the Korthos sets retain their prior definitions.

Recapturing all 24 native solver fixtures changed only endgame-caster-ml32's Nullification total and effective score, from 352 to 347. Its chosen gear and all other fixtures matched the previous snapshot.

The local December 4 source transfer uses the eight roster receipts above for all 31 fixed memberships. Each Handiwork member keeps its existing paired membership and ordering. The eight Captain’s and Griffon members also have individual receipts for both memberships in [the paired-set ledger](captain-griffon.md). The separate Epic Double Helix value conflict remains open.

The same transfer removes 181 previously filtered planner definitions. Of these, 160 canonical names already have sourced definitions in `wiki_set_definitions.json`, and 21 exact names have three-piece definitions in [the augment evidence](augment-sets.md). The remaining 86 planner definitions keep their original names, thresholds, values and order. The offline harvest audit still compares all 267 names using the historical input from commit `18353a8cb2775e79d14c6a3265c13f589ff30ff8` plus current fallback records. In a shallow checkout, point `DDO_SET_COMPARISON_BASELINE` to the exact historical file exported from that commit. Neither production builds nor unit tests require Git history.
