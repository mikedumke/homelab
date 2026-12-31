# Phase 10: Ride or Play (first Python project)

## Why
- The guides I was following assumed I already knew Python, and I didn't. I wanted something smaller first, about things I like: snowboarding and video games.
- **Ride or Play** checks the Tahoe snow forecast. If there's fresh snow, it says where to ride. If not, it suggests games I've barely played. The answer is posted to Discord every morning.
- Then I added a **Discord bot**, so I can ask for the same thing whenever I want (see [The Discord bot](#the-discord-bot)).
- Followed a guide written with Claude, typing the code myself and asking questions along the way.

## How it fits together
- **Snow:** [Open-Meteo](https://open-meteo.com/en/docs), free and needs no API key. It gives daily snowfall at mid-mountain.
- **Games:** the Steam tracker's `/games` endpoint on pi-app. The data lives in PostgreSQL on pi-db, but this app never talks to the database.
- **Discord, morning message:** a webhook, a private URL that posts into one channel. It only works one way.
- **Discord, on demand:** a bot, which can also receive commands and reply.
- The morning script only uses Python's standard library. The bot needs `discord.py`, pinned in `requirements.txt`.

```
apps/ride-or-play/
  compose.yaml       # two services: app (morning script) and bot (always on)
  Dockerfile
  requirements.txt   # discord.py, for the bot
  .dockerignore
  .env               # git-ignored: webhook URL, bot token, games URL
  .env.example
  src/ride_or_play.py       # forecasts, game picks, morning message
  src/ride_or_play_bot.py   # slash commands, reuses the functions above
ansible/roles/ride_or_play/
  tasks/main.yml     # .env from Vault, build the image, 6:30 AM cron, start the bot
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
- Added Northstar, and later Boreal and Mammoth. Each mountain has an `include` setting: only the ones set to `True` (Palisades and Boreal) count towards the daily pick.
- Suggests up to 3 games instead of 1 (`random.sample`), from games with under 2 hours played.
- Posts as "Snow Report".
- Posts every day, not only on powder days. I want a message either way.

## The Discord bot
For this part I asked for hints instead of a finished guide, and wrote the code myself.

| Command | What it does |
|---|---|
| `/rideorplay` | The morning message, on demand |
| `/forecasts` | Daily snowfall for all six mountains. Optional number of days, 1 to 7 |
| `/randomgame` | Random games from my whole library. Optional number of games, 1 to 25 |
| `/hello`, `/wassup` | My first test commands |

| Step | Result | What I learned |
|---|---|---|
| 1 | Bot account, invited to my server | scopes (`bot` and `applications.commands`), permissions, tokens |
| 2 | Bot online | virtual environments, intents, events like `on_ready` |
| 3 | First slash command | decorators, `async`/`await`, syncing commands |
| 4 | Reuse the morning script | importing my own file, `if __name__ == "__main__"` |
| 5 | Real answers from the bot | `defer`, `followup`, `asyncio.to_thread` |
| 6 | Second service in Compose, token in Vault, role starts the bot | `command` and `restart` in Compose |
| 7 | `/forecasts` and `/randomgame` with options | nested data, list comprehensions, parameters with defaults, type hints |

Along the way I tidied up `ride_or_play.py`:
- `get_snow` and `get_forecast` both had the same web address in them. Now `get_snow` calls `get_forecast` and adds up the days.
- The number of days and the number of games are settings at the top, used everywhere.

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

The bot, without Docker, from `apps/ride-or-play`:
```bash
source .venv/bin/activate         # first time: python3 -m venv .venv, activate, pip install -r requirements.txt
set -a; source .env; set +a
python3 src/ride_or_play_bot.py   # Ctrl+C to stop
```

The bot, with Docker:
```bash
docker compose build
docker compose up bot             # name the service, or the forecast gets posted too
docker compose down
```
Only run one copy of the bot at a time. Two with the same token would both try to answer.

To try one function without Discord, from `src`:
```bash
python3 -c "from ride_or_play import random_games; print(random_games(5))"
```

## Problems I hit
- **`ValueError: unknown url type: 'paste-your-url-here'`** when posting to Discord. The Python was fine. The script had been given the placeholder text instead of the real webhook URL. Fix: put the real URL in `.env`, then load the file again, because the terminal keeps the old value until you do. The last line of a traceback is the one to read first.
- **"Not defined" error in a `for` loop.** `zip` hands back two values each time, but my loop only named one (`for inches in zip(...)`), so `day` never existed. Fix: `for day, inches in zip(...)`.
- **`{total:d}` gave an error.** `d` only accepts whole numbers, and `total` is a decimal. Use `{total:.0f}` to round, or `{int(total):d}` to drop the decimals.
- **Only the first mountain counted** (found while writing this up). In `build_message`, the final `if` and `return` lines were indented inside the `for` loop. `return` ends the function, so it stopped after Palisades and never checked the other three. Nothing crashed, so it was easy to miss. Fix: moved those lines back 4 spaces so they run after the loop.
- **The Ansible dry run failed with `Unable to change directory before execution`.** `--check` doesn't really pull the repo, so `apps/ride-or-play` wasn't on pi-app yet when the build task tried to enter it. The real run pulls first, so it worked.
- **The bot wouldn't come online, with no error.** `ride_or_play_bot.py` was still empty on disk because I hadn't saved it. Python runs an empty file without complaining.
- **The morning script silently did nothing.** I had typed `"___main__"` with three underscores before `main`, so the check never matched and everything under it was skipped. Caught it before deploying.
- **`defer()` did nothing.** I had left out `await`. Python doesn't call that a syntax error, it only warns that the coroutine "was never awaited".
- **`/hello` stopped answering while `/rideorplay` was working.** `build_message` is ordinary code that waits on websites, so it held up the whole bot. Fix: `message = await asyncio.to_thread(build_message)`. No `()` after `build_message`, because `to_thread` needs the function itself, not its result.
- **`'str' object has no attribute 'items'`** in `format_forecasts`. Looping over a dictionary only gives the keys, so I was holding a mountain's name, not its forecast. Fix: `.items()` on the outer loop, and a plain loop over the days inside it.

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

- **Is this a list or a dictionary?** Look at the outside brackets. `[ ]` is a list, looked up by position. `{ }` with colons is a dictionary, looked up by key. `[{...}, {...}]` is a list of dictionaries.
- **Does the order of functions in the file matter?** No, as long as they all exist before anything calls them.
- **If I import `build_message`, do I need to import the functions it uses?** No. A function remembers the file it was written in.
- **One big function or several?** Split it when part of it is useful elsewhere, or when it does more than one job.
- **Can I shorten "loop and add up"?** Yes: `sum(day['snow'] for day in data)`.
- **How do I change a date's format?** Turn the text into a date with `date.fromisoformat(...)`, then back into text with `.strftime("%a, %b %d")`.

### The bot
- **Is `/` just the default prefix?** No. Slash commands are built into Discord. Prefixes like `!` or `$` are the older style, where the bot reads every message and checks how it starts.
- **What does `intents.message_content` do?** Lets the bot read what messages say. Slash commands don't need it, so it's off.
- **Does the function under `@tree.command` run when the bot starts?** No. It's only added to the list of commands. It runs each time someone uses the command.
- **Are commands synced every time the bot starts?** Yes, because `sync` is in `on_ready`. It's only needed when a name, description or option changes.
- **Why `defer`?** Discord gives up if there's no reply within 3 seconds. `defer` shows "thinking...", and the real answer goes through `followup.send`.
- **Do I need `to_thread` on every `await`?** No, only for slow ordinary functions. discord.py's own functions just need `await`.
- **How do I give a command an option?** Add a parameter with a type and a default. `app_commands.Range[int, 1, 25]` sets the limits, and `@app_commands.describe` adds the help text.
- **Why do some examples online look different?** Some use `commands.Bot` (also discord.py). Others use Pycord, a different library that is also imported as `discord`.

### Settings and Docker
- **What does `set -a; source ../.env; set +a` do?** Loads `.env` into the terminal so Python can see it. Needed in every new terminal, and again after editing `.env`. Docker Compose does it for me through `env_file`.
- **Why `WORKDIR /app` and not `/apps/ride-or-play`?** It's a folder inside the container, not on the laptop or the Pi. Any name works.
- **Is `CMD` the same as running `python3 ride_or_play.py` myself?** Yes, but inside the container, each time it starts.
- **Do I need `docker compose down` afterwards?** No. `--rm` removes the container when the script finishes.
- **Could I have skipped `docker compose build`?** The first time, yes: `run` builds the image if there isn't one. After a code change, no: it would use the old image.
- **Can one image run two scripts?** Yes. `CMD` in the Dockerfile is the default (the morning script), and `command` in `compose.yaml` replaces it for the bot. Only the last `CMD` in a Dockerfile counts.
- **Do I need to `pip install` every time I start the venv?** No, only when `requirements.txt` changes. `.env` does have to be loaded again in each new terminal.
- **`.yml` or `.yaml`?** No difference. Just match the exact file name wherever it's referenced.

### Running on pi-app
- **Where does `print` go when cron runs it?** To `/home/mike/ride-or-play.log`. Nothing reads it. It's for checking whether the script ran and what it decided.
- **Does `GAMES_URL` belong in Vault?** No, it isn't secret. Only the webhook URL and the bot token do. `GAMES_URL` goes straight into `env.j2`.
- **Why `127.0.0.1:8000` on pi-app but `192.168.68.66` on the laptop?** `127.0.0.1` means "this same machine", and the Steam tracker's API runs on pi-app. It only works from a container because of `network_mode: host`.

## Deploying to pi-app
The morning message:
- Fixed the loop, filled in `env.j2`, and added `ride_or_play` to the `app` play in `site.yml`.
- Merged `feature/ride-or-play` into `main` on GitHub, pulled it on the laptop, then ran `ansible-playbook site.yml --limit app`.
- Tested with `docker compose run --rm app` on pi-app. Cron now runs the same command at 6:30 AM every day.
- To check on it: `ssh pi-app 'cat ~/ride-or-play.log'`

The bot:
- The token is in Vault, and the role writes it to `.env` as `BOT_TOKEN`.
- The role starts only the `bot` service (`services: [bot]`), so deploying never posts the forecast. `restart: unless-stopped` brings the bot back after a crash or reboot.
- pi-app pulls from `main`, so merge and push first, then run `ansible-playbook site.yml --limit app`. Stop the laptop's copy before that.
- To check on it: `ssh pi-app 'cd ~/homelab/apps/ride-or-play && docker compose ps'`, or `docker compose logs bot` for its output.

## Still to do
- [ ] Add `when: not ansible_check_mode` to the "Build the image" task, so a dry run works on a freshly rebuilt Pi (see Problems)
- [ ] Reply with an error message when the weather service or the games list is down. For now the command stays on "thinking..."
8