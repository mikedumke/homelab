# Phase 9: Restructure the repo (one folder per app)

## Why
- The original layout split each app across folders: code in `app/`, its compose file and `.env` in `docker/app/`. Adding a second app (the Discord reaction bot) would have scattered it the same way.
- New rule: **everything one app needs to build and run lives in its own folder under `apps/`**. Things that serve the whole lab (monitoring, backups) live outside `apps/`.
- Done the way the dev workflow says: on a branch, tested on the laptop first, then Ansible updated, then deployed.

## Before and after
```
Before                              After
app/                                apps/
  main.py                             steam-tracker/
  collector.py                          compose.yaml       # name: steam-tracker
  Dockerfile                            compose.dev.yaml   # laptop-only dev database
  requirements.txt                      Dockerfile
  schema.sql                            requirements.txt
docker/                                 schema.sql
  app/compose.yaml                      .env               # git-ignored
  app/.env                              .env.example       # committed, fake values
  monitoring/                           .dockerignore
scripts/pg-backup.sh                    src/
ansible/roles/app/                        main.py
                                          collector.py
                                    infra/
                                      monitoring/          # Prometheus + Grafana
                                    scripts/pg-backup.sh   # unchanged
                                    ansible/roles/
                                      homelab_repo/        # git clone (split out of app)
                                      steam_tracker/       # was app
                                      backups/             # backup copy (split out of app)
```

## Where things go
- **Inside `apps/<name>/`:** anything built into that app's image or used to run it (compose file, Dockerfile, `.env`, `requirements.txt`, `schema.sql`).
- **`src/`:** only the Python code. Build and config files stay one level up.
- **`infra/`:** things that watch or support the whole lab (monitoring). It's not an app, so it sits next to `apps/`, not inside it.
- **`scripts/`:** `pg-backup.sh` runs on pi-db and backs up all of `appdb`, so it isn't part of the Steam tracker. The postgres role finds it at `{{ playbook_dir }}/../scripts/`, so it stayed put.

## File changes
- **`.env`** moved next to `compose.yaml`. `env_file: .env` is resolved relative to the compose file's folder. The `.gitignore` pattern `.env` (no slash) matches at any depth, so it's still ignored.
- **`compose.yaml`:** `build: ../../app` → `build: .`, and added `name: steam-tracker` at the top so the project name doesn't depend on the folder name. Container is now `steam-tracker-api-1` (was `app-api-1`).
- **`Dockerfile`:** `COPY *.py .` → `COPY src/ .`. Files still land in `/app` inside the image, so `CMD`, `python collector.py` and the cron job didn't change.
- **`.dockerignore`:** `__pycache__/`, `*.pyc`, `.env` (the container gets its settings from `env_file:` at run time, so `.env` never needs to be in the image).
- **`schema.sql`:** not used by the code, the image or Ansible. It's the record of the tables (and what you'd run to rebuild them without a backup). Kept in the app folder, out of `src/`.

## Testing on the laptop
- **Docker wasn't installed on the laptop** (`Command 'docker' not found`). Installed Docker Engine from Docker's own apt repo, same as pi-app, not Ubuntu's `docker.io`. Then `sudo usermod -aG docker $USER` and a reboot (logging out wasn't enough).
- **Dev database:** `compose.dev.yaml` adds a throwaway `postgres:16` and builds the tables from `schema.sql` through `/docker-entrypoint-initdb.d/`. pi-app only reads `compose.yaml`, so the dev database never reaches the Pi.
- **Laptop `.env`** points at it: `DATABASE_URL=postgresql://appuser:dev@db/appdb`. `db` is the Compose service name. The real password stays in Vault only.

```bash
cd apps/steam-tracker
docker compose -f compose.yaml -f compose.dev.yaml config          # check the merged file
docker compose -f compose.yaml -f compose.dev.yaml up --build
curl localhost:8000/health
docker compose -f compose.yaml -f compose.dev.yaml run --rm api python collector.py
curl localhost:8000/games
docker compose -f compose.yaml -f compose.dev.yaml down -v         # -v = fresh database next time
```

- `run --rm api python collector.py` starts a one-off container from the `api` service (same image, `.env` and network), runs the collector once and deletes the container. It's the same command as the 3:30 AM cron job.

## Ansible changes
| File | Change |
|---|---|
| `roles/app/` | Renamed to `roles/steam_tracker/` (role names use underscores; folders under `apps/` can use hyphens) |
| `roles/homelab_repo/` | New. The git clone task, moved out of the app role. Registers `repo` |
| `roles/backups/` | New. The 4 AM backup copy from pi-db (key, `authorized_key`, folder, rsync cron), moved out of the app role |
| `steam_tracker` tasks | `.env` dest, compose `project_src` and the collector cron `cd` now use `{{ app_dir }}/apps/steam-tracker` |
| `monitoring` tasks | `src: "{{ playbook_dir }}/../infra/monitoring/"` (trailing `/` copies the folder's contents) |
| `postgres` tasks | No change (`scripts/` didn't move) |
| `env.j2` | No change |
| `site.yml` | `app` play: `[docker, nginx, monitoring, homelab_repo, steam_tracker, backups]` |

- The group name `app` (inventory, `hosts: app`, `group_vars/app/`) stayed. It means "the pi-app host group", not the role.
- Checked with `ansible-playbook site.yml --syntax-check` and `--list-tasks --limit app`: every task listed once, in the right order.

## Deploy steps (pi-app)
1. Merge `feature/directory-restructure` into `main` and push. `homelab_repo` pulls `main`, so pi-app won't see the new layout until then.
2. Stop the old project while its folder still exists: `ssh pi-app 'cd ~/homelab/docker/app && docker compose down'`. Otherwise the old container keeps port 8000.
3. `ansible-playbook site.yml --check --diff --limit app`, then `ansible-playbook site.yml --limit app`.
4. Remove the leftover `~/homelab/docker/app/` on pi-app. Git doesn't delete ignored files, so the old `.env` is still in there.
5. Check: `docker compose ls` shows `steam-tracker`, `curl http://pi-app/games` works, `crontab -l` has one `steam-collector` line with the new path.

## Problems I hit
- **`git status` showed every moved file as deleted.** Git only detects renames for staged changes. `git add -A` showed them as `renamed:`.
- **Port 5432 already in use** when starting the dev database. A local PostgreSQL install was on it. Mapped the dev database to `127.0.0.1:5433:5432`. The API still uses `db:5432` inside Compose.
- **VS Code "terminal environment injection is disabled".** A Python-extension notice, not a save error. Left it off so secrets don't end up in every terminal.
- **The new `steam_tracker` role still had the git task and backup tasks** (an unsaved edit). The second git task would have overwritten `repo` with `changed: false`, so the image would never rebuild after a code change.
- **`git push` with no upstream.** First push of a new branch: `git push -u origin feature/directory-restructure` (the first word after `push` is the remote, not a branch). `git config --global push.autoSetupRemote true` makes this automatic.

## Q&A from this phase
- **Does `.env` move with the app?** Yes, next to `compose.yaml`. Move it with plain `mv`, not `git mv`, since Git doesn't track it.
- **Code straight in `steam-tracker/` or in `src/`?** `src/`. One Dockerfile line changes (`COPY src/ .`) and nothing else does.
- **What's `__pycache__`?** Python's compiled bytecode cache, made when a `.py` file is imported. Safe to delete, kept out of Git and the image.
- **Where did `.venv` come from?** A Python virtual environment from running the code outside Docker earlier. Fine to keep, ignored by Git (`.venv/`).
- **How does the laptop know which database to use?** `DATABASE_URL` in `.env` decides it, not the compose merge. Check it in the `config` output (should end in `@db/appdb`).
- **Does the env template care which vault a value is in?** It cares which *group*. Steam values are in `group_vars/app`, so pi-app sees them. The database password is in `group_vars/db`, so the template reads it from pi-db with `hostvars[groups['db'][0]]`.
- **Does `$USER` need replacing in `usermod`?** No, the shell fills it in. Don't run it from a root shell.

## Still to do
- [ ] Merge, deploy and verify on pi-app (steps above)
- [ ] Rotate the `appuser` password (it showed up in a chat) and update `group_vars/db/vault.yml`
- [ ] Add `__pycache__/` and `*.pyc` to `.gitignore`, and `.venv/` to `.dockerignore`
- [ ] Use the same layout for the reaction bot: `apps/reaction-bot/` and a `reaction_bot` role
