#!/bin/bash
# Commit and push any local changes to GitHub.
cd "$(dirname "$0")"
exec > >(tee push.log) 2>&1
git add -A
git commit -q -m "Update docs for GitHub Actions data-branch scheduling

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Uy9QKuY9nVWQ1pgH717VyL" || echo "nothing to commit"
git push -q origin main && echo "== PUSH COMPLETE"
