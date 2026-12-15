#!/bin/bash
# Creates the public GitHub repo and pushes the project (secrets and data are excluded by .gitignore).
cd "$(dirname "$0")"
exec > >(tee github.log) 2>&1
if ! command -v gh >/dev/null; then
  if command -v brew >/dev/null; then brew install gh; else echo "NO_GH_NO_BREW"; exit 1; fi
fi
if ! gh auth status >/dev/null 2>&1; then
  echo "== Log in to GitHub: press Enter at each prompt, then finish in the browser"
  gh auth login --hostname github.com --git-protocol https --web
fi
gh auth setup-git
[ -d .git ] || git init -b main
git config user.name >/dev/null || git config user.name "Azzam Zahid"
git config user.email >/dev/null || git config user.email "azzam.zahid14@gmail.com"
git add -A
echo "== Files being committed:"; git diff --cached --name-only
git commit -q -m "Fortnite creator analytics pipeline: YouTube API ingestion, dbt/DuckDB warehouse, Airflow + GitHub Actions scheduling

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01Uy9QKuY9nVWQ1pgH717VyL" || true
if git remote get-url origin >/dev/null 2>&1; then git push -u origin main; else
  gh repo create fortnite-creator-pipeline --public --source=. --remote=origin --push \
    --description "ELT pipeline: YouTube Data/Analytics APIs -> JSONL lake -> dbt + DuckDB, scheduled with GitHub Actions/Airflow"
fi
echo "REPO_URL=$(gh repo view --json url -q .url)"
echo "== GITHUB COMPLETE"
