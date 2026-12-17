# Phase 5: Docker on pi-app

## What Docker is
- A **container** runs an app with everything it needs, sharing the Pi's kernel. It's not a full VM, so it's light and starts fast.
- An **image** is the recipe (built from a `Dockerfile`). A **container** is a running copy of it.
- **Compose** (`compose.yaml`) describes a set of containers. `docker compose up -d` starts them all.
- Why I use it: the app runs the same everywhere, it's easy to roll back, things stay isolated, and employers ask for it. PostgreSQL stays native on pi-db.

## What I did
- Installed Docker Engine + Compose from **Docker's own apt repo** (Ubuntu's is older): added the GPG key to `/etc/apt/keyrings/docker.asc`, added `docker.sources`, then `sudo apt install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin`.
- Added my user to the `docker` group, so I don't need sudo for docker commands (log out and in afterwards).
- Tested with `docker run --rm hello-world`, then a first Compose stack, `docker/whoami/compose.yaml` (image `traefik/whoami`, port `8080:80`). Checked `http://192.168.68.66:8080`, then took it down with `docker compose down`.

## Core commands
| Command | What it does |
|---|---|
| `docker ps` (`-a`) | Running (and stopped) containers |
| `docker images` | Images on the Pi |
| `docker logs -f <name>` | A container's output |
| `docker exec -it <name> sh` | Shell inside a container |
| `docker compose up -d` (`--build`) | Start or update the stack in the current folder |
| `docker compose down` | Stop and remove the stack |
| `docker system df` / `docker image prune` | Disk use / clean up old images |

Run `docker compose` commands from the folder that holds `compose.yaml`.

## Watch out
Ports Docker publishes **skip ufw**. That's why real apps bind to `127.0.0.1` and sit behind Nginx (Phase 6). Don't leave test stacks running.

## Q&A from this phase
- **curl "Port number was not a decimal number"?** The command got mangled when I pasted it (extra characters after the host). Retyped it on one line and it worked.
- **Where do I create compose.yaml?** On the laptop, in `~/homelab/docker/whoami/`. Use `mkdir -p` (no sudo in your home folder), then copy it over with `scp -r ~/homelab/docker pi-app:~/`.
- **scp "No such file: /homelab/docker"?** The `~` was missing, so it looked at the root of the disk.
- **"no configuration file provided: not found"?** I wasn't in the folder that holds `compose.yaml`. Check with `pwd` and `ls -la`.
- **`http://pi-app:8080` can't be reached?** SSH aliases don't work in browsers. Use `http://192.168.68.66:8080`, or add the Pis to `/etc/hosts`.
