#!/usr/bin/env python3
"""Bots majordomo starts without asking, each in its own Paradev workspace.

  agent.py review OWNER/REPO PR --task TASK --notify SLACK_ID
      a review bot on the PR's head: /code-review, findings left as one pending (unsubmitted) GitHub review
  agent.py investigate SLUG --question Q --task TASK --notify SLACK_ID [--asked-by NAME] [--repo OWNER/REPO]
      a read-only bot that answers Q in a lab-notebook entry; in a project-less session unless --repo
  agent.py done NAME SUMMARY
      what a bot runs last: writes agents/NAME.md, whose first line the board shows as ready, and pops a
      Paradev desktop notification with sound (a Slack DM to yourself never pings)

Launching links the workspace to the board task and labels the task agent/<workspace>. A launch whose
workspace exists already prints that name and starts nothing. Errors start with a MAJORDOMO_ code and end
with the fix. Overrides for tests: MAJORDOMO_HOME, PARADEV_BIN.
"""

import argparse
import re
import sys
from pathlib import Path

from board import BoardError, find, home, label, paradev, relabel

SKILLS = Path(__file__).resolve().parents[2]
ME = Path(__file__).resolve()


def project_for(repo):
    for p in paradev("projects", "list"):
        if p.get("repo", "").lower().rstrip("/").removesuffix(".git").endswith("/" + repo.lower()):
            return p["id"]
    raise BoardError(f"MAJORDOMO_NO_PROJECT: no Paradev project for {repo}. Add the repo in Paradev, then rerun.")


def ending(name, notify):
    return f"""
When you finish, and also when you stop early:
1. Run `python3 {ME} done {name} "<one line: the result, with a link>"`. It also pops billy a desktop notification.
2. Send that same line to billy as a Slack DM, as his record: slack_send_message to channel {notify}.
Never message anyone else, never post on GitHub except the pending review this prompt allows, and never submit, approve or merge anything."""


def review_prompt(name, repo, pr, notify):
    return f"""Read {SKILLS / "bstack-mode" / "worker.md"} before anything else.

Goal: give billy a pending review on {repo}#{pr} that he can edit and submit himself. This workspace has the PR's head checked out.
1. Run /code-review at medium effort on PR {pr}.
2. Leave the findings as ONE pending review: `gh api repos/{repo}/pulls/{pr}/reviews -X POST --input <file>`, where the file holds `body` (a short summary) and `comments` (each with path, line, side "RIGHT", body), and no `event` field, so the review stays pending and nobody else sees it. If billy already has a pending review on this PR, create nothing and put the findings in your summary instead.
3. Your one-line result reads: `{repo}#{pr}: <n> findings, <k> important · https://github.com/{repo}/pull/{pr}`.
{ending(name, notify)}"""


def investigate_prompt(name, slug, question, asked_by, notify):
    return f"""Read {SKILLS / "bstack-mode" / "worker.md"} before anything else.

Goal: answer this question for billy, with evidence he can cite: {question}
1. Follow {SKILLS / "lab-notebook" / "SKILL.md"}. Use slug `{slug}`, and asked_by `{asked_by}`. Extend an existing entry instead if `nb find` shows one already asks this.
2. Read-only: query, read and compute, but change nothing outside the notebook entry. No PRs, no ticket edits, no writes to shared data.
3. If {asked_by} asked it, add a reply billy could send them under the entry's Log. Draft it; billy sends it.
4. Your one-line result is the entry's answer line followed by ` · <entry path>`.
{ending(name, notify)}"""


def existing(name):
    return any(w.get("name") == name for w in paradev("workspaces", "list", "--local"))


def launch(name, prompt, where, task_ref):
    task = find(task_ref)
    if existing(name):
        print(f"{name} exists")
        return
    paradev(
        "workspaces",
        "create",
        "--local",
        *where,
        "--name",
        name,
        "--tag",
        "majordomo",
        "--task",
        task["id"],
        "--agent",
        "claude",
        "--prompt",
        prompt,
    )
    if label(task, "agent") != name:
        labels = relabel(list(task.get("labels") or []), "agent", name)
        paradev("tasks", "update", task["slug"], "--tracker", "superset", "--labels", ",".join(labels))
    print(name)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("review")
    r.add_argument("repo")
    r.add_argument("pr", type=int)
    r.add_argument("--notify", required=True)
    r.add_argument("--task", required=True)
    i = sub.add_parser("investigate")
    i.add_argument("slug")
    i.add_argument("--question", required=True)
    i.add_argument("--notify", required=True)
    i.add_argument("--asked-by", default="billy")
    i.add_argument("--repo")
    i.add_argument("--task", required=True)
    d = sub.add_parser("done")
    d.add_argument("name")
    d.add_argument("summary")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "review":
            name = f"review-{slugify(a.repo.split('/')[-1])}-{a.pr}"
            where = ["--project", project_for(a.repo), "--pr", str(a.pr)]
            launch(name, review_prompt(name, a.repo, a.pr, a.notify), where, a.task)
        elif a.cmd == "investigate":
            slug = slugify(a.slug)
            name = f"investigate-{slug}"
            where = ["--project", project_for(a.repo), "--branch", name] if a.repo else ["--session"]
            launch(name, investigate_prompt(name, slug, a.question, a.asked_by, a.notify), where, a.task)
        else:
            out = home() / "agents" / f"{a.name}.md"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(a.summary.strip() + "\n")
            paradev("notifications", "show", f"majordomo: {a.name} is ready", "--body", a.summary.strip(), "--sound")
            print(out)
    except BoardError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
