### Feature

**You own the design. Plan, review, verify.** Delegate implementation. Stay in the lead.

Before step 1, check these facts against the code. Any yes routes the task to **Pinned feature** instead. Say in your first reply which one fired, or that none did.

- It writes or deletes durable data.
- It touches money, auth, or permissions.
- It changes an interface another repo or service calls.
- It is a new module, tool, or service, not a change to an existing one.
- A silent break would go unnoticed for a day.
- The user asked for a pinned feature.

1. Trace the affected subsystem. Ask whether the feature needs to exist, then check prior art: what in the repo already does it, then how other teams solve it (web research, not recall).
2. `architect` for the shape.
3. Write the claim list: three to six one-line statements of what a caller or user can observe once the feature exists, edges and failures included. Show it in your plan. If you can't write it, or the user says it is wrong, stop and run **pin-down**, or **Prototype** when the behavior is undecided.
4. Write the tests for the claims before the implementation, per the **test-behavior-not-implementation** principle skill. Run them and confirm each fails for the reason its claim predicts, as in **tdd** step 4, then commit them alone. A claim with no cheap test path keeps its line with `no test: <reason>` and is checked in the verify step.
5. Write the throughput checkpoint as four todo items. A dimension that genuinely does not apply (single file, no fan-out) keeps its item with `n/a: <reason>` rather than being dropped:
   - **Blocking first steps.** Gates run before fan-out.
   - **Independent workstreams.** Disjoint files, services, or layers parallelize. Shared writes serialize.
   - **Shared mutable state.** Default to splitting the target (the **separate-before-serializing-shared-state** principle skill). Serialize only for real invariants.
   - **Smallest safe decomposition.** If one worker is best, name why.
6. Delegate code-writing to a subagent using your configured feature model (default in bstack-mode's Models section) with a specific scope (file paths, named data shape and its organizing structure per **principle-model-the-domain**, a state machine over scattered booleans, a table/registry over branching, a typed model over repeated shape assumptions, chosen before the delegate writes logic, and success criteria). Name the test paths read-only in the brief. When the subagent reports done, run `git diff --name-only <tests commit> HEAD -- <test paths>` and reject the work on any output. Pick each subagent's reasoning level for the job, per the Subagents section. When the implementation admits multiple valid shapes (error handling, abstraction layer, test structure), delegate via the **arena** skill instead so the runners surface the alternatives and the cross-judge guards the pick. Mandatory: no skip-with-reason escape, and Laziness Protocol does not override it (the gain is review separation, not lines saved). A subagent forbidden to spawn satisfies this by owning the diff directly with the same review separation. No "standing by" reply that waits on a nested agent. **Give every file-writing delegate its own worktree** (spawn it with `isolation: "worktree"`, or hand it an exclusive branch), and do not write files or run a suite in a worktree a delegate still holds. On Claude Code, `isolation: "worktree"` branches from the remote default branch unless the `worktree.baseRef` setting is `"head"`. When the delegate builds on commits the default branch lacks, commit them, create its worktree with `git worktree add <path> -b <delegate-branch> HEAD`, and name that base commit in the brief. Fencing a file in the brief's prose is not a lock (**principle-separate-before-serializing-shared-state**). Surgical edits, re-ground against the source for upstream-derived files. Port shared-primitive improvements to all consumers and verify each. Commit liberally.
7. Verify on the matching surface. "Inconclusive" or wrong-surface is not a pass. Flag it.
8. Rebase into small, ordered commits. Stack follow-ups.
   Use the **sequence-verifiable-units** principle skill, building, verifying, and committing each small unit before the next.
9. If the design is contested, `interrogate` before shipping.
10. Run **Opening a PR**.

Code-coupled work (one feature, one migration) goes to a single owner with the checkpoint inline. That owner fans out internally after the blocking phase. Parent-level fan-out is for slices that produce independent artifacts (audits, cross-subsystem investigations, competing experiments). Rewrite the checkpoint at phase boundaries. Spawn a fresh owner rather than chaining interrupts.

**Reply:** what you built, what you chose and why, the claim list with each claim's test, the throughput checkpoint, open decisions. Tables for design alternatives.
