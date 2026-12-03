# CHANGELOG

One entry per install, appended by install.sh: the live tag, the date, and the commit subjects since the previous live tag.

## live-20261126-37a2410 (2026-11-26)
- first install

## live-20261126-dc07465 (2026-11-26)
- Release 2: bstack ab and the harness-ab-test skill
- Record shadow launch findings from pair 2
- Add bstack-watch and record shadow live-view findings
- Delete comment-guard and infra-guard
- CHANGELOG: install live-20261126-37a2410

## live-20261126-9931549 (2026-11-26)
- Drop committed __pycache__ and ignore it
- CHANGELOG: install live-20261126-dc07465

## live-20261126-3f6b3de (2026-11-26)
- bstack ab card: tables-only CARD.md per pair
- CHANGELOG: install live-20261126-9931549

## live-20261126-d91f164 (2026-11-26)
- bstack gripe: log harness misfires as GitHub issues
- CHANGELOG: install live-20261126-3f6b3de

## live-20261126-1fe4e8b (2026-11-26)
- Gripes go local: no GitHub issues
- gripe post: raw context first, retry-safe; defer remote log upload
- CHANGELOG: install live-20261126-d91f164

## live-20261126-0639e8e (2026-11-26)
- Slop gate: advisory hooks, rule engine, replay and labeling
- Design doc: hand-run pairs now live in ~/.bstack/experiments
- TODOS: drop done and obsolete items, add today's deferrals
- CHANGELOG: install live-20261126-1fe4e8b

## live-20261126-3fe4611 (2026-11-26)
- Slop gate: name and except-rule fixes, check-labels
- CHANGELOG: install live-20261126-0639e8e

## live-20261126-dd3661d (2026-11-26)
- Merge remote-tracking branch 'origin/main'
- Hands-off CI for bstack: design, pre-commit checks and agent guards (#2)
- CHANGELOG: install live-20261126-3fe4611

## live-20261127-4eb4e9c (2026-11-27)
- Merge pull request #8 from whnisbett/software-factory-gaps-198e8329
- Merge main: quarantine show-and-tell and design-riff too
- Drop gstack and plain, add the legacy map and /bstack:revive
- Rename the pstack copy to bstack
- Import the pstack Claude Code port at 1ab6b82
- Quarantine the pre-pstack harness in legacy/
- Record the pstack adoption plan and remove biased design text
- Add /show-and-tell and /design-riff skills (#7)
- Track two small leftovers from the PR #2 review (#6)
- Describe automerge in the CI cheatsheet (#5)
- Merge low-risk PRs automatically once CI passes (#4)
- Merge pull request #3 from whnisbett/slop-gate-ci-green
- Give the slop gate tests a pinned ruff
- Bring the slop gate under CI
- CHANGELOG: install live-20261126-dd3661d

## live-20261127-89427f5 (2026-11-27)
- Merge pull request #9 from whnisbett/software-factory-gaps-198e8329
- Load the bstack model sheet in every session
- CHANGELOG: install live-20261127-4eb4e9c

## live-20261127-a9614af (2026-11-27)
- Merge pull request #10 from whnisbett/revive-gripe
- Revive gripe as a live skill
- CHANGELOG: install live-20261127-89427f5

## live-20261128-2d0c851 (2026-11-28)
- Merge pull request #12 from whnisbett/keats-vs-bstack-structure-bf2d9b12
- majordomo test: portable sed -i for Linux CI
- Add majordomo, the day-list skill that replaces keats
- Merge pull request #11 from whnisbett/claude-md-skill-homes
- CLAUDE.md: repo-specific skills and runbooks live in their repo
- CHANGELOG: install live-20261127-a9614af

## live-20261129-aceca89 (2026-11-29)
- Merge pull request #14 from whnisbett/design-shotgun-skill
- Merge pull request #13 from whnisbett/majordomo-step4-tables
- majordomo: tables for the step 4 proposal, GitHub as a source
- design-shotgun: show 3-4 layouts of one output to pick from
- CHANGELOG: install live-20261128-2d0c851

## live-20261129-1303f6c (2026-11-29)
- CHANGELOG: install live-20261129-aceca89
- Merge pull request #15 from whnisbett/see-me-recitation
- see-me and recitation: harness feedback notes and a cross-session review

## live-20261129-564071c (2026-11-29)
- CHANGELOG: install live-20261129-1303f6c
- CHANGELOG: install live-20261129-aceca89
- Merge pull request #18 from whnisbett/claude-md-trim
- Merge pull request #17 from whnisbett/ci-structure-checks
- home/CLAUDE.md: drop rules that made agents ask and contradict bstack
- ci(structure): check skills, playbooks, principles and routing in pre-commit and CI
- Merge pull request #16 from whnisbett/recitation-root-cause
- recitation: find root causes before recommending fixes

## live-20261129-a946802 (2026-11-29)
- CHANGELOG: install live-20261129-564071c
- CHANGELOG: install live-20261129-1303f6c
- CHANGELOG: install live-20261129-aceca89
- Merge pull request #21 from whnisbett/trim-claude-md
- Merge pull request #19 from whnisbett/plain-names
- home: cut CLAUDE.md to three rules; move the rest where it loads when needed
- Merge plain-names into trim-claude-md
- forks.md: the bstack-mode row no longer claims the description change
- home/CLAUDE.md: cut to what the model can't work out (1,238 -> 293 words)
- bstack-mode: keep "concise" in the description
- plain names: reword the rules that pushed agents to invent names

## live-20261129-8b4b1d3 (2026-11-29)
- Merge pull request #22 from whnisbett/install-changelog-skip-self
- fix(install): leave install's own CHANGELOG commits out of each entry

## live-20261130-6c73b22 (2026-11-30)
- Merge pull request #23 from whnisbett/tldr-skill
- feat(skills): add tldr, a few-line cut of the last reply

## live-20261203-3433b5b (2026-12-03)
- chore(home): keep autoCompactWindow of 1000000 per model in settings.json
- Merge pull request #24 from whnisbett/pinned-feature
- feat(pin-down): rename golden to recorded, allow a whole-run example, list effects as data
- feat(bstack-mode): add the Pinned feature playbook and the pin-down interview

## live-20261203-01d9787 (2026-12-03)
- Merge remote-tracking branch 'origin/main'
- Merge pull request #27 from whnisbett/majordomo-agents
- Merge remote-tracking branch 'origin/main' into majordomo-agents
- Merge pull request #26 from whnisbett/majordomo-readable-board
- Merge pull request #25 from whnisbett/lab-notebook
- Merge branch 'lab-notebook' into majordomo-agents
- Merge remote-tracking branch 'origin/main' into lab-notebook
- feat(majordomo): the Paradev task board is the list
- feat(majordomo): review and investigation bots, waiting rows
- Merge branch 'lab-notebook' into majordomo-agents
- feat(lab-notebook): dated notebook entries with a checked schema
- feat(majordomo): board as Markdown grouped by kind, list written without an approval step
