# AGENTS.md — DDO Loadout Optimizer

Client-side DDO gear optimizer. A Python pipeline builds Wiki-sourced gear data; the browser solves an exact MILP using HiGHS-WASM. GitHub Pages publishes from main. See `README.md` for the practical workflow.

## Working approach

Use the owner's current task and global collaboration preferences as the authorization boundary. Work proactively and independently on routine research, implementation, tests, repairs, documentation and coordination within the assigned scope. Use judgment rather than mandatory paperwork or repeated approvals. Escalate material changes to scope, project direction, architecture, primary user workflows, significant security/privacy risks, destructive actions or financial commitments. Respect explicit limits, platform requirements and repository protections.

## DDO Wiki is the source of truth

- Confirm material game-mechanics claims directly against [DDO Wiki](https://ddowiki.com/): exact item and version, minimum level, bonuses and their types, stacking, prerequisites, eligibility, set bonuses, crafting, and interactions as relevant.
- Cite the precise pages, record observation dates or revisions where available, and distinguish directly verified facts, derived calculations, conditional results, assumptions and unknowns. Consult prior evidence before reopening a ruling; recheck current sources when evidence changes.
- Official release notes and in-game observations may clarify or identify conflicts in the Wiki; do not silently substitute another source or guess missing values. Disclose unresolved discrepancies and keep uncertain values out of certified totals or solver inputs until adequately supported.
- Verify mechanics independently of software results. Passing tests or an optimizer output proves software behavior, not game rules.

## Project knowledge and scope

- Consult relevant `docs/wiki-evidence/`, `docs/solutions/`, `CONCEPTS.md`, issues and current code as needed. Keep institutional knowledge and established rulings; prefer focused reading rather than a universal checklist.
- GitHub Issues tracks actionable open work. Reconcile duplicates, record verified findings and genuine deferrals, close resolved issues with evidence; link resolving PRs with `Closes #N`. `data/bug_reports.txt` retains raw reports.
- Preserve strict lexicographic priorities, explicit concession probes and player-controlled exclusions. Maintain the client-side design and disclosed non-goals (accounts/server inventory/live integration, unmodeled Thunder-Forged crafting, exhaustive Green Steel/Thunder-Forged combinations, filigrees/sentience, numerical TWF penalty, default attainability weighting). Historical decisions can be reconsidered with the owner when materially relevant.

## Data and mechanics

- Never infer an unsupported game value. Inspect exact Wiki tooltips and template definitions rather than placeholder numbers or bundled summary cells. Use the documented Wiki harvest method, respecting site access controls.
- `web/data/items.json` is generated and gitignored; change the actual source pipeline or seed data. Preserve the Wiki-first metadata and enchantment harvest (`src/wiki_item_meta.py`, `src/wiki_enchantments.py`, `src/harvest_meta.py`, `src/harvest_affixes.py` and corresponding seed shards).
- Gear-planner is the structured catalog/fallback for unmapped effects, set and crafting data; Wiki evidence remains authoritative for values. Avoid re-parsing its free text or creating parallel set definitions. Follow `docs/wiki-evidence/harvest-method.md` for the existing Wiki supplement and stale-source safeguards.
- Check current implementation before acting on a historical issue. Verify population definitions and actual built records before claiming coverage; guard against empty inspections and drift.

## Verification and delivery

- Run appropriate focused regressions and the documented suites as needed: `python3 tests/run_tests.py` and `./scripts/run_js_tests.sh`. Use `tests/_harness.js` for JS tests; verify that tests actually run and new regressions fail appropriately before the fix. Deliberately review changed golden/parity results rather than blindly accepting them.
- Work through PRs and squash merges; respect CI and repository controls. Verify the scope, checks, and publication before claiming completion. For player-facing changes, advance matching build stamps in `web/index.html`, `web/app.js`, and `README.md`; docs-only changes are exempt. Existing build and test safeguards remain in force.
- Keep fixes focused, accessible and maintainable. Use descriptive commits, preserve unrelated work, and report actual checks, results and limitations. No secrets or private data in GitHub.

Number player-facing releases by the Pacific calendar (`America/Los_Angeles`, including daylight saving time). Start each new date at `.1` and advance exactly once per release that day. Keep administrative runs at the published stamp. Follow the [release stamp procedure](docs/release-stamp.md).
