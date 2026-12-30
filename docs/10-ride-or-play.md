# Phase 10: Ride or Play (first Python project)

## Why
- The guides I was following assumed I already knew Python, and I didn't. I wanted something smaller first, about things I like: snowboarding and video games.
- **Ride or Play** checks the Tahoe snow forecast. If there's fresh snow, it says where to ride. If not, it suggests games I've barely played. The answer is posted to Discord.
- Followed a guide written with Claude, typing the code myself and asking questions along the way.

## How it fits together
- **Snow:** [Open-Meteo](https://open-meteo.com/en/docs), free and needs no API key. The script adds up the next 3 days of snowfall at mid-mountain.
- **Games:** the Steam tracker's `/games` endpoint on pi-app. The data lives in PostgreSQL on pi-db, but this app never talks to the database.
- **Discord:** a webhook, a private URL that posts into one channel. No bot needed.
- Only uses Python's standard library, so there's no `requirements.txt`.

```
apps/ride-or-play/
  compose.yaml
  Dockerfile
  .dockerignore
  .env               # git-ignored: webhook URL, games URL
  .env.example
  src/ride_or_play.py
ansible/roles/ride_or_play/
  tasks/main.yml     # .env from Vault, build the image, 6:30 AM cron
  templates/env.j2
```

## What I built, stage by stage
| Stage | Result | Python I learned |
|---|---|---|
| 1 | Snow forecast for Palisades | variables, imports, f-strings, `if`/`else` |
| 2 | Several mountains | lists, dictionaries, `for` loops, `zip` |
| 3 | Pick barely played games | functions, `return`, filtering a list, `random` |
| 4 | Post to Discord | environment variables, JSON, sending a POST request |
| 5 | Docker and Ansible files | no new Python |

Where mine differs from the guide:
- Added Northstar as a fourth mountain.
- Suggests up to 3 games instead of 1 (`random.sample`), from games with under 2 hours played.
- Posts as "Snow Report".
- Posts every day, not only on powder days. I want a message either way.

## Running it on the laptop
Without Docker, from `apps/ride-or-play/src`:
```bash
set -a; source ../.env; set +a    # load .env into this terminal
python3 ride_or_play.py
```

With Docker, from `apps/ride-or-play`:
```bash
docker compose build              # again after every change to the script
docker compose run --rm app
```
Both post to Discord for real. `Discord answered 204` means it was accepted.

## Problems I hit
- **`ValueError: unknown url type: 'paste-your-url-here'`** when posting to Discord. The Python was fine. The script had been given the placeholder text instead of the real webhook URL. Fix: put the real URL in `.env`, then load the file again, because the terminal keeps the old value until you do. The last line of a traceback is the one to read first.
- **"Not defined" error in a `for` loop.** `zip` hands back two values each time, but my loop only named one (`for inches in zip(...)`), so `day` never existed. Fix: `for day, inches in zip(...)`.
- **`{total:d}` gave an error.** `d` only accepts whole numbers, and `total` is a decimal. Use `{total:.0f}` to round, or `{int(total):d}` to drop the decimals.
- **Only the first mountain counted** (found while writing this up). In `build_message`, the final `if` and `return` lines were indented inside the `for` loop. `return` ends the function, so it stopped after Palisades and never checked the other three. Nothing crashed, so it was easy to miss. Fix: moved those lines back 4 spaces so they run after the loop.
- **The Ansible dry run failed with `Unable to change directory before execution`.** `--check` doesn't really pull the repo, so `apps/ride-or-play` wasn't on pi-app yet when the build task tried to enter it. The real run pulls first, so it worked.

## Q&A from this phase

### Python
- **What does the `f` before a string do?** It makes it an f-string ("formatted"). Python fills in whatever is inside `{ }`. Without the `f`, the braces are printed as they are.
- **Is the `f` in `{total:.1f}` the same thing?** No, just the same letter. That one means "fixed-point": show a set number of decimals.
- **What else can go there?** For 0.256: `.1%` gives 25.6%, `.2e` gives 2.56e-01, `.2g` gives 0.26. For whole numbers, `,` adds thousands separators.
- **Any harm in putting `f` on every line of a long string, as VS Code suggested?** No. Without `{ }` it does nothing, though some linters flag it.
- **Do variables have to be declared?** No, assigning a value creates them. `best_total = -1` is there because the loop compares against it on the first pass, and -1 means any total wins, even 0 inches.
- **How do I loop over two lists together?** `zip(days, inches)` pairs them up by position.
- **Why are some names in capitals?** Only a convention, for settings that don't change while the script runs. Python treats them the same.
- **Single or double quotes?** Either, as long as they match. Inside an f-string, use the other kind: `f"{mountain['lat']}"`. Before Python 3.12, reusing the same kind was an error.
- **Why check `if not barely_played`?** If no game qualifies, the list is empty and there's nothing to pick from, so it returns "an old favorite" instead.

### Settings and Docker
- **What does `set -a; source ../.env; set +a` do?** Loads `.env` into the terminal so Python can see it. Needed in every new terminal, and again after editing `.env`. Docker Compose does it for me through `env_file`.
- **Why `WORKDIR /app` and not `/apps/ride-or-play`?** It's a folder inside the container, not on the laptop or the Pi. Any name works.
- **Is `CMD` the same as running `python3 ride_or_play.py` myself?** Yes, but inside the container, each time it starts.
- **Do I need `docker compose down` afterwards?** No. `--rm` removes the container when the script finishes.
- **Could I have skipped `docker compose build`?** The first time, yes: `run` builds the image if there isn't one. After a code change, no: it would use the old image.
- **`.yml` or `.yaml`?** No difference. Just match the exact file name wherever it's referenced.

### Running on pi-app
- **Where does `print` go when cron runs it?** To `/home/mike/ride-or-play.log`. Nothing reads it. It's for checking whether the script ran and what it decided.
- **Does `GAMES_URL` belong in Vault?** No, it isn't secret. Only the webhook URL does. `GAMES_URL` goes straight into `env.j2`.
- **Why `127.0.0.1:8000` on pi-app but `192.168.68.66` on the laptop?** `127.0.0.1` means "this same machine", and the Steam tracker's API runs on pi-app. It only works from a container because of `network_mode: host`.

## Deployed to pi-app
- Fixed the loop, filled in `env.j2`, and added `ride_or_play` to the `app` play in `site.yml`.
- Merged `feature/ride-or-play` into `main` on GitHub, pulled it on the laptop, then ran `ansible-playbook site.yml --limit app`.
- Tested with `docker compose run --rm app` on pi-app. Cron now runs the same command at 6:30 AM every day.
- To check on it: `ssh pi-app 'cat ~/ride-or-play.log'`

## Still to do
- [ ] Add `when: not ansible_check_mode` to the "Build the image" task, so a dry run works on a freshly rebuilt Pi (see Problems)
