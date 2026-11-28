---
name: optimizer-update-check
description: Audit the DDO Loadout Optimizer GitHub backlog, monitor its DDO forum thread and relevant public feedback, verify game mechanics directly against DDO Wiki and actual current Optimizer behavior, and track verified defects, feature proposals and research leads in GitHub with reporter credit.
---

# Optimizer Update Check

Use for scheduled or requested Optimizer issue audits, release/update triage and forum feedback checks. Repository: `eddiefiggie/ddo-loadout-optimizer`.

## Ground rules

- **DDO Wiki is the mechanics source of truth.** A report is a lead, not a bug. Confirm both the expected mechanic directly on the relevant current DDO Wiki page and the discrepancy in the current Optimizer before calling an ordinary mechanics/data report a confirmed bug or filing a new bug issue.
- Read actual pages and tooltips, not search summaries. Record item and version, exact bonus value/type and stacking/eligibility/conditions, URL, date or revision, and the specific supporting text or table. Check the current game's update and official release notes/in-game evidence when the Wiki is unclear or conflicts; do not silently substitute them or assume unresolved evidence is settled.
- Respect access controls. If Wiki or forum access fails, preserve the pending lead and report the specific limitation; do not infer a value or represent a cached/retained source as newly accessed.
- Test current production or current main with a minimal focused functional case appropriate to the report. Record build, commit/data version, settings, expected versus actual, and limitations. Source inspection alone may substantiate a narrower data mismatch; do not claim a completed solver replay or in-game test if not performed.
- Ordinary interface or platform issues can be investigated separately as software behavior; do not claim they are Wiki-confirmed mechanics defects. Feature suggestions are not bugs.
- Follow project AGENTS.md, existing scope and GitHub review requirements. This skill authorizes no unrelated project changes, forum replies, exploit development/reproduction, or code fixes outside assigned scope.

## 1. Audit the existing backlog

1. Enumerate all open issues (paginate until exhausted), read current descriptions and comments, and review relevant merged and pending PRs.
2. Group overlapping migration/roadmap, maintenance, genuine mechanics/data defects, unresolved source conflicts, feature requests and non-goals. Read current code/data and relevant `docs/wiki-evidence/`, `docs/solutions/`, tests, and decisions rather than trusting an old issue.
3. Recheck the exact Wiki source and current product behavior for each mechanics defect. For a broader source-conflict issue, record what remains disputed rather than choosing a value by catalog agreement. For engineering/migration issues, validate current dependencies, code and completion evidence; no fabricated Wiki requirement.
4. Classify each: **confirmed open**, **resolved/verified**, **expected behavior**, **blocked/unverified**, or **planned engineering/feature**. Close or update only within authorized scope and with evidence; retain history and link the resolving PR. Don't close an issue just because access is blocked.

## 2. Scan actual player feedback

- Primary thread: https://forums.ddo.com/index.php?threads/ddo-loadout-optimizer-your-best-in-slot-gear-proven-by-math.29709/
- For a daily incremental check, resume after the last reviewed post, check edits and follow-ups to pending reports, and record the new checkpoint. For a requested historical or full scan, start at the first post in the requested range (the beginning of the thread for a full scan), paginate chronologically and include older resolved reports in the review. If interrupted, save the last contiguous page/post/date, unreviewed ranges and pending leads. Resume at the first unchecked post and claim completion only after covering the requested range.
- For both modes, inspect actual replies, not the index. Review relevant public r/ddo reports where useful; do not confuse other gear planners with this project.
- Before filing, search `data/bug_reports.txt`, open and closed GitHub issues and comments, merged and pending PRs, changelogs and release history. Search by item, mechanic, symptom and alternate names. Compare the report date and affected build with the shipped fix. A new report of an existing defect is reporter-credit evidence, not a duplicate issue.
- Preserve public forum handle exactly, date/time if available, post number and permalink, and concise report description. If multiple independent reporters contributed, credit each without assuming identities or collecting personal information.
- Reproduce ordinary functional/data discrepancies with the smallest relevant fixture or verified current behavior. Disclose edge cases and constraints. If the report cannot be reproduced or source evidence is missing, keep it pending, not confirmed. Do not ask the reporter directly or post to forums without separate authorization.

## 3. Maintain GitHub

Use the existing labels and choose the record according to what the evidence supports.

| Finding | GitHub action |
|---|---|
| Verified mechanics or data defect | Use `bug` when a direct Wiki rule and a demonstrated discrepancy in the current Optimizer establish the defect. Record the evidence below. |
| Software behavior under investigation | Use `question` for an actionable report awaiting reproduction. Record the workflow, reported symptom, build if known, expected behavior and smallest next reproduction check. Once verified, update the same record and use `bug` if appropriate. |
| Mechanics research or conflicting evidence | Use `question` for a concrete unresolved question. Link the available sources, identify the missing evidence and state the observation that would settle it. |
| Feature request | Use `enhancement`. Describe the player’s goal, current workflow, proposed change and a way to assess it. Keep prioritization and implementation separate from tracking. |
| Duplicate, shipped fix or expected behavior | Link the existing issue, resolving release or documented ruling in the audit. Append new evidence and independent reporter credit once to the existing record, including a closed record when relevant. Open a distinct regression only when evidence demonstrates the problem on a build containing the fix. |

For each actionable proposal or investigation, update the matching issue or create one if none exists. Include the reporter’s handle, date, post number and permalink whenever available. For a newly verified mechanics defect, include:

- **Reported by:** exact public handle(s), date, post link, original report summary.
- **DDO Wiki evidence:** precise verified page(s), observation date/revision, item/variant, effect, type/value, relevant rule and source-to-claim explanation.
- **Current Optimizer evidence:** tested build/commit/data version, settings, observed vs expected, minimal reproducible case or exact data/code discrepancy; scope and what was not tested.
- **Impact and proposed acceptance checks:** affected users/queries, regression expectation, unaffected controls; distinguish proposed fix from actual implementation.
- **Related records:** existing issues/PRs or prior rulings; disclose contradictions and any uncertainty.

Verify each GitHub write by reading it back. Append evidence and reporter credit to existing issues without duplicating the same post. Do not invent report attribution; note owner/internal discovery as such. When a feature is actionable, only track it as a proposal within scope, never a confirmed mechanics bug.

## 4. Report and follow through

Provide a concise audit: total open issues reviewed; verified bugs, software investigations, research leads, enhancement proposals, duplicates and already-addressed or expected behavior, updated/created/closed issue links, unresolved source conflicts, engineering items, forum coverage (page/post range/date), pending leads and access limits. Identify reporter handles in issue records so Ed can independently credit them in a future forum changelog. Deduplicate notifications on future checks; report material changes and newly verified bugs promptly. On scheduled runs, remain quiet when no material change. Preserve last reviewed post and pending evidence in the task record and use actual access/CI results, not assumptions.
