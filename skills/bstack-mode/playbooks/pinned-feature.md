### Pinned feature

**You own the claim list. The user approves it before any test exists, and the agent that builds the feature never edits its tests.**

Feature routes here when one of its triggers fires, or the user asks for a pinned feature by name. Use it for behavior that must not break silently. Everything else stays on Feature.

1. Check the repo gate. One command runs the repo's checks, and CI runs that command on every PR. If either is missing, stop and set it up first as its own PR.
2. Trace the affected subsystem and check prior art, as in Feature step 1.
3. Run **pin-down**. It returns the claim list, each claim marked `example`, `property`, `recorded` or `not pinned`. For a branch it marks `undecided`, run **Prototype** to decide it, then return here.
4. Get the user's approval of the claim list. This is the one place this playbook waits for the user.
5. `architect` for the shape, down to signatures and stubs that raise. No logic yet. For a feature with side effects, design the type that lists its intended effects as data, returned by the logic and carried out by one outer layer, so a test compares that list.
6. Give the claim list and the stubs to a fresh test-writing subagent. It writes one test per claim, in the claim's kind, per the **test-behavior-not-implementation** principle skill. Use the repo's property-testing library for `property` claims, and save `recorded` outputs from real inputs.
7. Run the tests against the stubs. Each must fail for the reason its claim predicts, as in **tdd** step 4. An import error or a fixture error is not that reason. Commit the tests alone.
8. Give the build to a different fresh subagent on your configured feature model, with the test paths named read-only in its brief. When it reports green, run `git diff --name-only <tests commit> HEAD -- <test paths>`. Any output rejects the work. A builder that thinks a test is wrong reports it, and you take the claim back to the user.
9. Attack the code. Raise the example count on the property tests and fuzz the inputs at each boundary for a fixed time box.
10. Attack the tests. Run the language's mutation tool (mutmut, Stryker, cargo-mutants) on the changed files. For each surviving mutant, add a claim or record `not pinned: <reason>`.
11. Drive the feature the way a user does, with the project `verify` skill, or `run` when the repo has none. "Inconclusive" or wrong-surface is not a pass.
12. Turn each failure from steps 9 to 11 into a claim, then a failing test, then a fix through step 8. A new claim that changes intended behavior goes back to the user first.
13. If the design is contested, `interrogate` before shipping.
14. Run **Opening a PR**. Under `## Verification`, list each claim beside the test that pins it.

Steps 9 and 10 scale with what a silent break would cost. Skip one with `skip: <reason>` in the todolist when a break would surface within the hour and cost nothing durable. Steps 3 to 8 never skip.

**Reply:** the approved claim list with each claim's test, the red-check evidence, what steps 9 to 11 found and what became of each finding, the claims left `not pinned` and why, open decisions.
