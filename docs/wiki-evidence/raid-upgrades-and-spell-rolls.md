# Raid upgrades and random spell rolls

The October 14 internal-browser transcription in
[data/seed/compendium/upgradeable_items.json](../../data/seed/compendium/upgradeable_items.json)
supplies 24 fixed upgrade inputs comprising 40 affixes. Ten presence values use
native integer 1. The retained item roster supplies the base items and upgrade
host markers: 25 distinct names, including Litany of the Dead's no-stat ruling.
The same name-block identity covers the base and its upgraded twin. Optional
Mythic boosts remain excluded.

On November 30 the coordinator inspected all 18 normal Wiki item pages and
their individual revisions in internal Chrome. Each row grants exactly one
random Equipment effect. Shadowmail and Wizard's Ward list Combustion,
Corrosion, Glaciation, Impulse and Magnetism; Impulse uses the existing shared
Force channel. Nether Orb lists only Conjuration, Enchantment, Evocation,
Necromancy and Transmutation Focus. Selection order and labels follow the
existing native menu. These are drop rolls; fixed raid upgrades are separate.

| Shadowmail | Wizard's Ward | Spell power | Nether Orb | School DC |
|---|---|---:|---|---:|
| [ML16](https://ddowiki.com/?oldid=708483) | [ML16](https://ddowiki.com/?oldid=690624) | 78 | [ML17](https://ddowiki.com/?oldid=690628) | 2 |
| [ML17](https://ddowiki.com/?oldid=708485) | [ML17](https://ddowiki.com/?oldid=690641) | 84 | [ML18](https://ddowiki.com/?oldid=690639) | 3 |
| [ML18](https://ddowiki.com/?oldid=708486) | [ML18](https://ddowiki.com/?oldid=690633) | 90 | [ML19](https://ddowiki.com/?oldid=690629) | 3 |
| [ML23](https://ddowiki.com/?oldid=708492) | [ML23](https://ddowiki.com/?oldid=690615) | 108 | [ML26](https://ddowiki.com/?oldid=690644) | 4 |
| [ML24](https://ddowiki.com/?oldid=708494) | [ML24](https://ddowiki.com/?oldid=690614) | 114 | [ML27](https://ddowiki.com/?oldid=690627) | 5 |
| [ML25](https://ddowiki.com/?oldid=708495) | [ML25](https://ddowiki.com/?oldid=690613) | 120 | [ML28](https://ddowiki.com/?oldid=690638) | 5 |

## Prismatic Cloaks, November 30, 2026

Direct internal Chrome inspection of all 30 item pages and their expanded tooltips confirmed one random roll per cloak. In ascending ML order (17, 18, 19, 26, 27, 28), the individual revisions are:

| Color | Item revisions |
|---|---|
| Blue | 650090, 650097, 650112, 650100, 664368, 664369 |
| Green | 650117, 650121, 650127, 650120, 649182, 649195 |
| Grey | 650119, 650118, 650130, 664361, 664362, 664366 |
| Red | 650143, 650152, 650134, 650154, 650162, 650166 |
| Violet | 650139, 650140, 650146, 650169, 650144, 650147 |

The heroic and epic rolls respectively grant +6/+10 Competence Accuracy, +6/+10 Natural AC, or +13/+20 Competence to one of Bluff, Concentration, Diplomacy, Haggle, Heal, Intimidate, Listen, Search, Spellcraft or Spot. Wizardry VI/X grants +150/+250 Enhancement SP. Pinned Blue ML17/28 solves on .9 returned +6/+10. One further roll grants +6/+10 Resistance to Fortitude, Reflex and Will together. Build 11302026.18 reconstructs that single physical outcome on all 30 hosts. Each save keeps its own Resistance stacking bucket. [Wizardry revision 617801](https://ddowiki.com/?oldid=617801) · [Internal audit #1110](https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/1110)
