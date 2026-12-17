# Phase 3: GitHub repo

## What I did
- Created the public `homelab` repo, worked on in `~/homelab` on the Pop!_OS laptop:
  ```
  homelab/
    README.md     # what it is, a diagram, links to each phase
    docs/         # these notes: 00-ssd-check.md, 01-os-install.md ...
    scripts/      # pg-backup.sh and helpers
    docker/       # compose files (whoami, app)
    app/          # the Python app
    ansible/      # inventory, roles, site.yml
  ```
- The laptop copy is the master. The Pis get files via `scp` or `git clone` / `git pull`.

## Secrets: .env and .gitignore
- Passwords and API keys go in `.env` files, never in code. The code reads them from environment variables.
- `.gitignore` lists files Git must never commit: `.env`, `.venv/`, `*.dump`, `__pycache__/`.
- Check before every commit: `git status` must not list `.env` or `.venv`.
- If a secret ever gets committed, change the secret. Deleting the file doesn't remove it from Git history.

## Never in the public repo
Passwords, private keys, API keys, my public IP, drive serial numbers, database dumps.

## Everyday Git
- `git status`, then `git add <files>`, then `git commit -m "message"`, then `git push`
- `git log --oneline -5`: recent history
- `git grep -n TODO`: find my TODO notes (skips `.venv`)
