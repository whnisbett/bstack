---
name: bstack-help
description: Guides users through bstack setup, /bstack-mode, and picking the skill, playbook, or principle for a task. Also answers how to do in bstack what an old skill from before the switch did (grill-me, tradeoffs, keats, diagnose and the rest in legacy/). Type /bstack-help with a question.
---

# bstack help

Answer the user's question about bstack, hand them a prompt they can send, and link the file the answer came from. For a help question, don't start the work. The user asked how, and a bstack run spends real tokens, so let them send the prompt.

A message that asks for work, such as "use bstack to fix this bug", is not a help question. Read [`bstack-mode`](../bstack-mode/SKILL.md) and do the work under it.

This file maps questions to the installed skills, playbooks, and platform mappings that own the answers. Read the matching source before answering. Its instructions take precedence over this map and any upstream guide, which describes Cursor and may differ from this port. The local links point into the installed plugin, so give the user the file's public copy: `https://github.com/michael-denyer/pstack-claude/blob/main/plugins/pstack/` followed by its path relative to the plugin root.

## Find out what they need

Infer the need from the message and the conversation. A named situation, such as "which skill reviews a PR?", goes straight to its section. If the need is still unclear, ask one multiple-choice question with these options, then answer only the section they pick:

- Get set up
- Start a task with `/bstack-mode`
- Pick a skill for a situation
- Fix a run that went wrong
- Make bstack my own
- Do something my old stack did

Check the state that changes the answer, and mention it only when it does:

- For model or routing questions, identify the runtime and installation type, then read [`setup-bstack`](../setup-bstack/references/runtimes.md) for the sheet's location and how that runtime loads it. Check that configuration before saying whether defaults or overrides apply.
- No project `verify` or `verify-*` skill or other app harness means agents have no scripted way to drive the app. Mention `/create-verification-skill` when the question is about proving a change works.
- No formal verification skill in the project means no property is checked past what tests reach. Mention `/create-formal-verification-skill` when the question is about a race, an invariant, or another case tests rarely hit. When one exists and the code it covers changed after the commit it records as last in sync, mention `/maintain-formal-verification-skill` if the question touches that code.

When the model sheet is missing and it matters, ask whether the user wants to pick a model for each role and a default effort now. It matters when the user is new, the question is about setup or cost, or the answer depends on which models run. Ask at most once per chat. If the need is also unclear, ask both questions together. Offer two choices:

- Now: give them `/setup-bstack` to type, and answer their question too.
- Later: answer their question, and add one line saying every role keeps its default model until they run `/setup-bstack`.

## Do something my old stack did

The user names an old skill or habit from before the switch, such as "I used to use grill-me for this". The old harness is in [`legacy/`](../../legacy/MAP.md), two folders up from this file, and none of it loads.

1. Read the old piece's row in [`legacy/MAP.md`](../../legacy/MAP.md), then its file under `legacy/` (for a skill, `legacy/skills/<name>/SKILL.md`).
2. Read the bstack skills and playbooks the row names. Decide which one, or which combination, does the job the user described.
3. Hand over a prompt they can send to get that job done in bstack.
4. Say in one or two lines what the old piece did that the bstack route won't do, from the row and your reading. If the gap matters for their task, offer `/bstack:revive <old-skill> <the gap>` to bring that part back.

## Get set up

1. Identify the user's runtime and whether they want a native plugin/package or skills-only installation. Read its section in the [README](https://github.com/michael-denyer/pstack-claude/blob/main/README.md#install) or [shared installation reference](https://github.com/michael-denyer/pstack-claude/blob/main/docs/reference.md#shared-skills-installation), then give the matching install command.
2. Read [`/setup-bstack`](../setup-bstack/SKILL.md), including its [Other runtimes](../setup-bstack/references/runtimes.md) table, before explaining model choices, effort, sheet loading, or automatic routing. For a bundled routing hook or extension, use its persistent `session hook: off` setting in the current runtime's sheet to turn routing off. In a Claude Code cloud session, where the sheet does not persist, set `BSTACK_SESSION_HOOK=off` in the cloud environment instead. After the model sheet, it offers once each to generate a verification skill and a formal verification skill for the project, unless the project already has one.
3. Offer a first task prompt with a goal and a check that can pass or fail, per [`references/prompting.md`](references/prompting.md). Use the current runtime's invocation syntax from the [slash-command reference](https://github.com/michael-denyer/pstack-claude/blob/main/docs/reference.md#slash-commands).

Before giving runtime-specific instructions or adapting a recipe, read the [Codex mapping](../bstack-mode/references/codex-tools.md) or [Pi mapping](../bstack-mode/references/pi-tools.md) when applicable. Their routing sections cover hook trust, extension loading, and skills-only installs. For other runtimes, use the [runtime support reference](https://github.com/michael-denyer/pstack-claude/blob/main/docs/reference.md#runtime-support).

If cost is the worry, say where the tokens go and how to spend fewer. bstack spends extra tokens on subagents and review panels. Rerun `/setup-bstack` and pick a lower effort or cheaper models. A role set to `auto` or `inherit-parent` runs on the chat's model, which costs less when the chat runs on a cheaper model. A shorter panel list runs fewer subagents, one for each entry. Save `/bstack-mode` for work that needs rigor.

## Start a task with `/bstack-mode`

`/bstack-mode` matches the task to a playbook, copies the playbook's steps into the todo list, and runs the other skills as the steps need them. A good prompt states the goal and how to tell it's done. It doesn't list skills, because a hand-written sequence tends to drop or reorder steps the playbook would keep. Read [`references/prompting.md`](references/prompting.md) before you help word one.

For whether later tasks route automatically, use the setup and runtime sources under [Get set up](#get-set-up). Check that routing is enabled for this installation before promising it. Without automatic routing, invoke `bstack-mode` for each new task. Mid-chat, "new task" makes the mode match a fresh playbook. For subagent defaults, read [bstack-mode's Subagents section](../bstack-mode/SKILL.md#subagents) and the current runtime's mapping.

## Pick a skill

The default answer is `/bstack-mode`, which runs most of the others when its steps need them. Name a skill directly when the user wants more or less of something than the playbook gives. Read the skill before you recommend it, and give one example prompt.

| The user wants to | Skill |
|---|---|
| Do any non-trivial task with rigor | [`/bstack-mode`](../bstack-mode/SKILL.md) |
| Check that the agent understood their goal and the problem before it starts | [`/in-your-own-words`](../in-your-own-words/SKILL.md) |
| Get a prompt rewritten deeper, not bigger, before sending it: what a top professional would add, their raw material and methods, and an outside check. It returns the prompt and doesn't do the task | [`/sharpen`](../sharpen/SKILL.md) |
| Learn the expert words for what they're building, including words borrowed from neighboring fields, with every cited source checked, and get their description rewritten with them | [`/reframe`](../reframe/SKILL.md) |
| Get interviewed about how a feature should behave and receive the list of claims to pin, each marked as an example test, a property, a recorded output, or not worth pinning. It writes no tests | [`/pin-down`](../pin-down/SKILL.md) |
| Know how code works now, or where new code should live | [`/how`](../how/SKILL.md) |
| Know why code is shaped this way, or where a number came from | [`/why`](../why/SKILL.md) |
| Understand a change or subsystem, explained plainly | [`/teach`](../teach/SKILL.md) |
| Catch up on their own recent work on a topic | [`/recall`](../recall/SKILL.md) |
| Catch up on what changed in this chat since their last message, in plain words and small visuals, with every item waiting on them listed and decidable from the reply alone | [`/ketchup`](../ketchup/SKILL.md) |
| Catch up like `/ketchup`, in a short subtitled video of slides, with the waiting calls as text under it | [`/ketchup-video`](../ketchup-video/SKILL.md) |
| Know what a small diff could break outside itself | [`/blast-radius`](../blast-radius/SKILL.md) |
| Settle types and module shape before code that crosses a function boundary | [`/architect`](../architect/SKILL.md) |
| Get several attempts at one brief, merged into the best one | [`/arena`](../arena/SKILL.md) |
| See 3-4 different layouts of one report or message, rendered with real data, and pick one | [`/design-shotgun`](../design-shotgun/SKILL.md) |
| Run parallel checks over slices, or race workers | [`/swarm`](../swarm/SKILL.md) |
| Have different models review a diff and try to break it | [`/interrogate`](../interrogate/SKILL.md) |
| Fix a bug test-first when a cheap local test exists | [`/tdd`](../tdd/SKILL.md) |
| Apply TypeScript rules to `.ts` or `.tsx` work | [`/typescript-best-practices`](../typescript-best-practices/SKILL.md) |
| Strip comments before review, using a reviewer that didn't write them | [`/no-comments`](../no-comments/SKILL.md) |
| Clean AI tells out of prose | [`/unslop`](../unslop/SKILL.md) |
| Write docs, an RFC, a README, a PR description, or a commit message to a standard | [`/technical-writing`](../technical-writing/SKILL.md) |
| Hear the last reply again in plain words | [`/bro`](../bro/SKILL.md) |
| Get the last reply cut down to a few lines | [`/tldr`](../tldr/SKILL.md) |
| Give agents a scripted way to drive the app and prove behavior | [`/create-verification-skill`](../create-verification-skill/SKILL.md) |
| Bring a verification skill and its feature map back in line with the app | [`/maintain-verification-skill`](../maintain-verification-skill/SKILL.md) |
| Formally verify a race, invariant, or other property that tests rarely reach | [`/create-formal-verification-skill`](../create-formal-verification-skill/SKILL.md) |
| Bring a formal verification back in line after the code it covers changed, and learn whether a failure is drift or a bug | [`/maintain-formal-verification-skill`](../maintain-formal-verification-skill/SKILL.md) |
| Show a PM or designer what the user sees as a chart checked by a TLA+ model, with the shortest path to each state that breaks a rule | [`/statechart`](../statechart/SKILL.md) |
| Vet a performance number before reporting or acting on it | [`/benchmark-checklist`](../benchmark-checklist/SKILL.md) |
| Run a large or cross-cutting change, or one to review after stepping away | [`/figure-it-out`](../figure-it-out/SKILL.md) |
| Keep a decision log during a run, and review it afterward | [`/show-me-your-work`](../show-me-your-work/SKILL.md) |
| Pick a model for each role and a default effort | [`/setup-bstack`](../setup-bstack/SKILL.md) |
| Turn their own working habits into a personal mode skill | [`/automate-me`](../automate-me/SKILL.md) |
| Turn what a finished task taught into skill edits | [`/reflect`](../reflect/SKILL.md) |
| Leave the harness a note: a misfire, "keep doing this", or a missing skill | [`/see-me`](../see-me/SKILL.md) |
| Work through the period's notes and sessions into harness PRs | [`/recitation`](../recitation/SKILL.md) |
| Stop agents from repeating the same mistakes in this repo | [`/correct`](../correct/SKILL.md) |
| Keep their task board fed from chat and ticket asks, with bots for reviews and investigations | [`/majordomo`](../majordomo/SKILL.md) |
| Record an investigation or experiment so it can be found, cited and rerun later | [`/lab-notebook`](../lab-notebook/SKILL.md) |
| Remove AI-generated code slop and tidy code style before commit | [`/deslop`](../deslop/SKILL.md) |
| Find a PR's failing checks and fix them | [`/fix-ci`](../fix-ci/SKILL.md) |
| Resolve merge conflicts and re-run build and tests | [`/fix-merge-conflicts`](../fix-merge-conflicts/SKILL.md) |
| Read the review comments on the current PR | [`/get-pr-comments`](../get-pr-comments/SKILL.md) |
| Tidy a PR's history and description so it is easy to review, without changing behavior | [`/make-pr-easy-to-review`](../make-pr-easy-to-review/SKILL.md) |
| Audit a branch for bugs and security (two reviewers) and code quality together | [`/thermos`](../thermos/SKILL.md) |
| Audit a branch's diff for bugs, breaking changes and security only | [`/thermo-nuclear-review`](../thermo-nuclear-review/SKILL.md) |
| Audit a branch's code quality only: abstractions, giant files, branching growth | [`/thermo-nuclear-code-quality-review`](../thermo-nuclear-code-quality-review/SKILL.md) |
| Summarize what they committed over a period | [`/what-did-i-get-done`](../what-did-i-get-done/SKILL.md) |
| Find their way around bstack | `/bstack-help` |

If a skill directory next to this one is missing from the table, read its frontmatter and route by its description. The `principle-*` directories are covered under principles below.

Close calls:

- `/how` explains what the code does. `/why` explains the reasons. `/teach` runs one or both and explains the result plainly.
- `/arena` gives every worker the same brief and merges the best parts. `/swarm` splits work into slices or a race and returns one report. `/design-shotgun` shows the user different layouts of one output and lets them pick; nothing is merged.
- `/interrogate` reviews the diff. `/blast-radius` looks for breakage outside the diff and proves the one fact that makes the change safe.
- `/recall` rebuilds context across recent chats. `/ketchup` covers only this chat since the user's last message. Resuming one specific chat or branch is the Session pickup playbook.
- `/figure-it-out` designs one rigorous run. The Autonomous run playbook drives one task to a finish condition.

Not in bstack:

- The Cursor driver skills have no port. The driver policy in bstack-mode's Non-negotiables names the Claude Code equivalents, the `run` skill and a project `verify` skill.
- `/loop` is a Claude Code bundled skill, and the **plugin-dev:skill-development** skill is Claude Code's skill-authoring guidance.
- bstack has no orchestrate skill. If the slash menu shows an orchestrate command, another plugin provides it.

## Playbooks and principles

Playbooks are step lists inside `/bstack-mode`, not skills, so they have no slash command. Inside `/bstack-mode`, describing the task picks one, and these phrases name one directly:

- "babysit this pr" or "check on pr 123" runs Babysit. It drives the PR to merge-ready and stops there. It doesn't merge unless the user asks to merge, land, or ship.
- "land the stack" runs Shipping.
- "take over this branch" runs Session pickup.
- "pause safely" runs Pause safely.
- "full autopilot on this queue" runs [Autopilot-full](../bstack-mode/playbooks/autopilot-full.md). "stack them, don't ship" runs [Autopilot-stack](../bstack-mode/playbooks/autopilot-stack.md). Read the selected playbook's merge rules before explaining what runs unattended.
- "run the eval playbook" runs Eval.

Without `/bstack-mode`, a phrase such as "babysit this pr" can start bstack's standalone [`/babysit`](../babysit/SKILL.md) skill instead. The [Playbooks section](../bstack-mode/SKILL.md#playbooks) lists every playbook and when it applies. Read [Babysit](../bstack-mode/playbooks/babysit.md) or [Shipping](../bstack-mode/playbooks/shipping.md) for the port's PR workflow.

bstack has no planning skill. Claude Code's plan mode works alongside it. For work that spans phases or stacked PRs, asking `/bstack-mode` for a plan runs the [Multi-phase plan playbook](../bstack-mode/playbooks/multi-phase-plan.md), which writes the plan and doesn't implement it. For a design question, the Prototype playbook or `/architect` settles it in code first.

Principles are one-rule skills that `/bstack-mode` reads and cites in its replies. The user rarely invokes one. They steer with the names instead, as in "apply prove it works. show me the real output." On Claude Code the `principle-*` leaves are hidden from the slash menu and `/bstack-mode` reads them by path. On Codex they are left out of the model's skill list and read by path through the [Codex mapping](../bstack-mode/references/codex-tools.md). Other runtimes may list them in their skill picker. The [Principles index](../bstack-mode/SKILL.md#principles) lists them.

## Fix a run that went wrong

| Symptom | Fix |
|---|---|
| The mode stopped applying after a few turns | Check the current runtime's routing configuration through the sources under Get set up. Without automatic routing, invoke `bstack-mode` for each task. |
| A question got treated as the next step of the last task | Say "new task", or say the turn doesn't need the mode. |
| A new model choice had no effect | Read [setup-bstack](../setup-bstack/references/runtimes.md) and the current runtime's mapping, then check its sheet location and loading method. |
| Runs cost more than expected | See the cost paragraph under Get set up. |
| A skill didn't load on its own | Read its description and the current runtime's skill-loading instructions. Invoke it explicitly when needed; `/bstack-mode` doesn't run every skill. |
| Parallel agents overwrote each other | Give each agent its own worktree. |
| An overnight run moved but finished nothing | Read [Autonomous run](../bstack-mode/playbooks/autonomous-run.md) and the current runtime's wake mechanism. For a queue, read the selected Autopilot playbook above. Give the run a check that can pass or fail. |
| The reply claims success from a green build | Ask for the real command, flow, stored value, or profile. That's the prove-it-works principle. |

For a run that drifts, [`references/prompting.md`](references/prompting.md) has one-line steers, and [`references/recipes.md`](references/recipes.md) has prompts to adapt.

## Make bstack my own

- [`/automate-me`](../automate-me/SKILL.md) drafts a personal mode skill from the user's own history, to use alongside `/bstack-mode`.
- [`/reflect`](../reflect/SKILL.md) after a session turns its lessons into skill edits the user approves.
- `/bstack-mode write a skill for <workflow>` runs the authoring playbook. The eval playbook tests a skill change blind.
- Fix a misbehaving skill in its own PR, not inside the feature work where it went wrong.

## Reply

Lead with the answer. Give at most one example prompt in a code block, adapted from [`references/recipes.md`](references/recipes.md) when one fits, then the link to that file. Keep it short unless the user asked for the whole map.
