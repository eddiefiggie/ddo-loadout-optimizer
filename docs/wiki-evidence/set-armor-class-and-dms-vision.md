# Percentage Armor Class and DM’s Vision

Internal Chrome observations through November 29, 2026 establish the grants below. The native solver uses separate stacking buckets for flat Armor Class and Armor Class (%). The verified Artifact percentages share the latter bucket with other Artifact percentages and take the maximum.

| Tier | Pieces | Artifact AC percent |
|---|---:|---:|
| Wards of House Kundarak, heroic / epic / legendary | 2 | 5 / 10 / 15 |
| Guardian of the Gates, heroic / legendary | 3 | 10 / 15 |
| Knight of the Shadows, heroic / legendary | 3 | 10 / 15 |
| Siren’s Ward, epic / legendary | 2 | 10 / 15 |
| Legacy of Levikk | 2 | 15 |
| Devotion of the Firemouth, ordinary or selected | 3 | 15 |
| Armaments of the Archons, heroic / legendary selected | 3 | 5 / 15 |

The [Named item sets table, revision 730838](https://ddowiki.com/index.php?title=Named_item_sets&oldid=730838) gives the ordinary grants. Heroic Siren’s flat +3 AC is unchanged. The current Legacy of Levikk row supersedes the historical +10% comparison: Champion of the Twins and Legendary Levik’s Bracers together give +15% AC, +30 PRR and +75% melee threat, all Artifact. [Historical comparison](named-item-sets-structure.md)

[Lost Purpose](https://ddowiki.com/page/Lost_Purpose) gives Armaments three-piece Artifact PRR/MRR 10/30, Artifact AC 5/15%, and Legendary maximum HP 5/10%. The 20 heroic and 24 legendary station hosts each carry one selectable membership. Winter’s 22 ordinary members and the Sphere of Souls random season share one six-threshold definition. Its percentage AC was corrected in .21. [Winter membership and tooltip](https://ddowiki.com/page/Item:Sphere_of_Souls)

DM’s Vision requires [Mantle of the Worldshaper](https://ddowiki.com/page/Item:Mantle_of_the_Worldshaper) and either [Voice of the Master](https://ddowiki.com/page/Item:Voice_of_the_Master) or [Epic Voice of the Master](https://ddowiki.com/page/Item:Epic_Voice_of_the_Master). The two-piece grant is a single True Seeing presence. Set-augment suppression still applies to both required pieces. The explicit Bool grant is limited to this named tier.

Siren’s separate +3 shield AC was resolved in [#1171](https://github.com/eddiefiggie/ddo-loadout-optimizer/pull/1171). Firemouth’s threat scope, Sorcery’s unspecific spell power and conflicting legendary three-piece amount, and acquisition-specific affixes remain open.
