#!/bin/bash
# SessionStart: list files where ~ differs from the dotfiles repo. Prints nothing when clean.
command -v chezmoi >/dev/null || exit 0
drift=$(chezmoi status --exclude scripts,externals 2>/dev/null) || exit 0
[ -z "$drift" ] && exit 0
echo "── dotfiles drift: these differ from ~/.dotfiles (chezmoi diff to inspect, chezmoi re-add or edit the .tmpl to keep) ──"
echo "$drift"
