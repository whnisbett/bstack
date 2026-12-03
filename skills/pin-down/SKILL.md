---
name: pin-down
description: "Interview the user about how a feature or piece of software should behave, one question at a time, and hand back a claim list: one-line statements of observable behavior, each marked as an example test, a property, a recorded output, or not pinned. Use for /pin-down, 'pin down <feature>', 'what tests do I need for this', 'interview me about how this should work', 'I know how it should work but not what to test'. NOT for writing the tests (tdd, or the Pinned feature playbook), stress-testing a design that already exists (interrogate), or restating a prompt (in-your-own-words, sharpen)."
---

# Pin down

The output is a claim list the user approves. You write no test code and no production code.

A claim is one sentence about what a caller or user can observe: a return value, a row written, a message sent, an error shown. "A refund over the original charge is rejected with `RefundExceedsCharge`" is a claim. "The validator is called" is not.

1. Read the code, docs and tickets the feature touches. Answer from them every question they can answer, and never ask the user one of those.
2. Ask one question at a time, each with your recommended answer, so the user can reply "yes" or correct you. Walk these four in order, and stay on one until its answers stop producing new claims:
   1. **Observable.** What does a caller or user see when this works?
   2. **Rules.** What is always true, never true, or true only under a condition?
   3. **Edges.** For each rule, where does the answer change? Offer the candidates yourself: zero, one, many, empty, the limit, one past the limit, a duplicate, out of order.
   4. **Failures.** What happens on bad input, a dependency that times out, or the same request arriving twice?
3. Give each claim a kind:
   - `example`: you can state the exact input and output. It can be a whole run: a small input built with one row per rule and edge, and an expected output the user wrote or checked value by value. Prefer that as the definition of a feature. Nobody regenerates its expected output.
   - `property`: you can't state the exact output, but something is true of every output. Look for a round trip, running it twice equals running it once, a total that still adds up, or agreement with a slow obvious version.
   - `recorded`: the behavior exists and nobody can state its rule. Save what the code produces on real inputs and review changes as diffs. It pins what the code does today, bugs included, so use it before a refactor or for a format someone else parses.
   - `not pinned: <reason>`: a silent break would cost nothing a week later. Glue code, config and log wording usually land here.
4. When the user can't answer because the behavior isn't decided, stop the interview on that branch. Mark it `undecided` and recommend the [Prototype](../bstack-mode/playbooks/prototype.md) playbook to decide it. Don't write a claim from a guess.
5. Stop when a full pass over the four questions adds no claim.

**Reply:** the claim list as a table (claim, kind, where it came from: the user, the code, or your recommendation they accepted), then the `undecided` branches, then the claims you marked `not pinned` so the user can overrule. Ask for approval of the list in the reply text.
