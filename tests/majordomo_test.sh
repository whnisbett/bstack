#!/usr/bin/env bash
# Fixture tests for skills/majordomo/scripts/{board,agent}.py against a fake paradev that keeps tasks in JSON.
set -uo pipefail
SRC=$(cd "$(dirname "$0")/.." && pwd)
B=$SRC/skills/majordomo/scripts/board.py
A=$SRC/skills/majordomo/scripts/agent.py
PASS=0 FAILS=0
check() { if eval "$2"; then
  PASS=$((PASS + 1))
  echo "ok   $1"
else
  FAILS=$((FAILS + 1))
  echo "FAIL $1"
  echo "     $2"
fi; }
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
export MAJORDOMO_HOME=$T PARADEV_BIN=$T/paradev MAJORDOMO_TODAY=2026-12-03

cat >"$T/paradev" <<'EOF'
#!/usr/bin/env python3
import json, sys
from pathlib import Path
here = Path(__file__).parent
db = here / "tasks.json"
tasks = json.loads(db.read_text()) if db.exists() else []
argv = [a for a in sys.argv[1:] if a != "--json"]
with open(here / "paradev.log", "a") as log:
    log.write(" ".join(argv) + "\n")
def opt(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
cmd = " ".join(argv[:2])
STATUSES = [{"id": f"s-{n}", "name": n} for n in ["Backlog", "Todo", "In Progress", "In Review", "Done", "Canceled"]]
if cmd == "tasks statuses":
    print(json.dumps(STATUSES))
elif cmd == "tasks list":
    want = opt("--labels")
    print(json.dumps([t for t in tasks if not want or want in t["labels"]]))
elif cmd == "tasks create":
    t = {"id": f"id-{len(tasks) + 1}", "slug": f"BILLY-{len(tasks) + 1}", "title": opt("--title"),
         "description": opt("--description"), "statusId": opt("--status-id"), "priority": opt("--priority", "none"),
         "labels": opt("--labels").lower().split(","), "createdAt": opt("--created", "2026-12-03T09:00:00Z"), "completedAt": None}
    tasks.append(t)
    print(json.dumps(t))
elif cmd == "tasks update":
    t = next(t for t in tasks if t["slug"] == argv[2])
    for flag, key in [("--description", "description"), ("--status-id", "statusId"), ("--priority", "priority")]:
        if flag in argv:
            t[key] = opt(flag)
    if "--labels" in argv:
        t["labels"] = opt("--labels").lower().split(",")
    if t["statusId"] == "s-Done":
        t["completedAt"] = "2026-12-03T15:00:00Z"
    print(json.dumps(t))
elif cmd == "projects list":
    print(json.dumps([{"id": "p-web", "repo": "https://github.com/acme/web"}, {"id": "p-api", "repo": "https://github.com/acme/api.git"}]))
elif cmd == "workspaces list":
    print(json.dumps([{"name": "review-web-7"}]))
elif cmd in ("workspaces create", "notifications show"):
    print("{}")
else:
    sys.exit(2)
db.write_text(json.dumps(tasks))
EOF
chmod +x "$T/paradev"
task() { python3 -c "import json,sys; t=[t for t in json.load(open('$T/tasks.json')) if t['slug']==sys.argv[1]][0]; print(json.dumps(t))" "$1"; }

check "the first scan has no window" '[[ $("$B" window) == "Scan since: none" ]]'
"$B" stamp --at 2026-12-03T09:05 >/dev/null
check "stamp sets the scan window" '[[ $("$B" window) == "Scan since: 2026-12-03T09:05" ]]'

out=$("$B" add "Reply to Dana on queue gaps" --kind quick --source "slack DM Dana 12-03" --done-when "reply sent" --note "she needs it by Friday")
t=$(task BILLY-1)
check "add files a Todo task labelled majordomo and its kind" '[[ $out == BILLY-1 && $t == *"\"statusId\": \"s-Todo\""* && $t == *"[\"majordomo\", \"kind/quick\"]"* ]]'
check "add writes source, done when and note at the top of the description" '[[ $t == *"source: slack DM Dana 12-03\\ndone when: reply sent\\nnote: she needs it by Friday"* ]]'
check "add skips a task already open with the same title" '[[ $("$B" add "Reply to Dana on queue gaps" --kind quick --source x --done-when y) == "BILLY-1 exists" ]]'
err=$("$B" add "$(printf 'x%.0s' {1..61})" --kind quick --source s --done-when d 2>&1)
check "a long title fails with the fix" '[[ $err == MAJORDOMO_LONG_TITLE*"move the rest to --note." ]]'
err=$("$B" add "Do a thing" --kind chore --source s --done-when d 2>&1)
check "an unknown kind fails with the fix" '[[ $err == MAJORDOMO_BAD_KIND*"Use one of now, review, investigate, quick, build." ]]'

"$B" add "Apply infra#479" --kind quick --source github --done-when applied --jira ABC-66 --waiting-on Lee >/dev/null
t=$(task BILLY-2)
check "waiting and jira are labels, and waiting notes who and since" '[[ $t == *"waiting-on/lee"* && $t == *"jira/abc-66"* && $t == *"note: waiting on Lee since 2026-12-03"* ]]'
"$B" add "web#50 (Ann)" --kind review --source github --done-when "approved or commented" --priority high >/dev/null
"$B" add "Plan the KPI MVP" --kind build --source billy --done-when "17 KPIs defined" >/dev/null
python3 - "$T/tasks.json" <<'EOF'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
d[3]["createdAt"] = "2026-11-27T09:00:00Z"
json.dump(d, open(p, "w"))
EOF

out=$("$A" review acme/web 50 --task BILLY-3 --notify U123)
log=$(cat "$T/paradev.log")
check "review launches a bot on the PR head, linked to its task" '[[ $out == review-web-50 && $log == *"workspaces create --local --project p-web --pr 50 --name review-web-50 --tag majordomo --task id-3 --agent claude --prompt"* ]]'
check "the review prompt keeps the review pending, never submits, and DMs only billy" '[[ $log == *"no \`event\` field"* && $log == *"never submit"* && $log == *"channel U123"* && $log == *"agent.py done review-web-50"* ]]'
check "launching labels the task with its agent" '[[ $(task BILLY-3) == *"agent/review-web-50"* ]]'
: >"$T/paradev.log"
check "a review whose workspace exists starts nothing" '[[ $("$A" review acme/web 7 --task BILLY-3 --notify U1) == "review-web-7 exists" ]] && ! grep -q "workspaces create" "$T/paradev.log"'
err=$("$A" review acme/nope 1 --task BILLY-3 --notify U1 2>&1)
check "a repo with no Paradev project fails with the fix" '[[ $err == MAJORDOMO_NO_PROJECT*"Add the repo in Paradev"* ]]'
err=$("$A" review acme/web 9 --task BILLY-99 --notify U1 2>&1)
check "an unknown task fails before anything launches" '[[ $err == MAJORDOMO_NO_TASK* ]]'
"$B" add "Were long breaks an empty queue?" --kind investigate --source "slack Dana" --done-when "answer sent" >/dev/null
: >"$T/paradev.log"
out=$("$A" investigate "Queue gaps!" --question "Were long breaks an empty queue?" --asked-by Dana --task BILLY-5 --notify U123)
log=$(cat "$T/paradev.log")
check "investigate runs in a project-less session and writes a lab-notebook entry" '[[ $out == investigate-queue-gaps && $log == *"--local --session --name investigate-queue-gaps"* && $log == *"lab-notebook/SKILL.md"* && $log == *"slug \`queue-gaps\`"* ]]'
: >"$T/paradev.log"
"$A" "done" review-web-50 "web#50: 3 findings, 1 important · https://example.test/pr/50" >/dev/null
check "done pops a desktop notification with sound" 'grep -q "^notifications show majordomo: review-web-50 is ready --body web#50: 3 findings, 1 important" "$T/paradev.log" && grep -q -- "--sound$" "$T/paradev.log"'

"$B" add "Close or fill ABC-77" --kind quick --source jira --done-when closed --jira ABC-77 --priority low >/dev/null
"$B" set BILLY-1 --state "done" --evidence "billy sent it in the thread" >/dev/null
check "set done keeps the description and adds dated evidence" '[[ $(task BILLY-1) == *"source: slack DM Dana 12-03"*"evidence: billy sent it in the thread (2026-12-03)"* && $(task BILLY-1) == *"s-Done"* ]]'
out=$("$B" show)
want='**Thu 3 Dec · 4 left · 1 waiting · 1 ready from agents · 1 done today**

**Reviews**

- BILLY-3 web#50 (Ann) · **ready:** web#50: 3 findings, 1 important · https://example.test/pr/50

**Investigations**

- BILLY-5 Were long breaks an empty queue? · agent running (investigate-queue-gaps)

**Quick (under 15 min)**

- BILLY-6 Close or fill ABC-77

**Stuck (open 3+ workdays)**

- BILLY-4 Plan the KPI MVP ⚑

**Waiting on others**

- BILLY-2 Apply infra#479 · ABC-66 · waiting on Lee since 2026-12-03

**Done today**

- ~~Reply to Dana on queue gaps~~'
check "show groups by kind, flags old build work, uppercases Jira keys not already in the title, lists waiting last and today's done" '[[ $out == "$want" ]]'
"$B" set BILLY-2 --not-waiting --state now >/dev/null
check "not-waiting drops the label and now moves it to the top" '[[ $(task BILLY-2) != *waiting-on/* ]] && [[ $("$B" show) == *"**Now**"*"BILLY-2 Apply infra#479"*"**Reviews**"* ]]'

echo "$PASS passed, $FAILS failed"
[[ $FAILS -eq 0 ]]
