# Phase 7: Automate it with Ansible (from the Pop!_OS laptop)

## What Ansible is
- It configures servers from YAML files, over plain SSH. Nothing gets installed on the Pis.
- **Inventory** = the list of servers and groups. **Playbook** = tasks, run in order. **Module** = what a task uses (`apt`, `copy`, `lineinfile`, `ufw`, `cron`...). **Role** = a folder of tasks for one job.
- **Idempotent:** the second run changes nothing (`changed=0`), so it's safe to re-run.
- Why I use it: rebuild a Pi with one command, the setup lives as code in the repo, and it's on job postings.

## Setup
- Installed with pipx: `sudo apt install pipx && pipx ensurepath && pipx install --include-deps ansible`. The "already in PATH" message is harmless.
- Everything lives in `~/homelab/ansible` and runs from there.
- `inventory.ini`: groups `[db]` (pi-db 192.168.68.86) and `[app]` (pi-app 192.168.68.66), combined into `[pis:children]`. Under `[pis:vars]`, my Pi username and `ansible_python_interpreter=/usr/bin/python3`.
- `ansible.cfg`: `inventory = inventory.ini` (so no `-i` needed), plus optionally `vault_password_file`.
- Test: `ansible pis -m ping` (both should say pong).

## Structure
```
ansible/
  ansible.cfg
  inventory.ini
  site.yml                 # which roles go on which group
  group_vars/pis/vars.yml  # ansible_become_password: "{{ vault_become_pass }}"
  group_vars/pis/vault.yml # encrypted: vault_become_pass
  group_vars/db/vault.yml  # encrypted: vault_appuser_password
  roles/common/    # Phase 2: updates, htop/ufw/git, ufw SSH + enable
  roles/postgres/  # Phase 4: install, listen_addresses, pg_hba (loop), ufw 5432, backup script + cron, restart handler
  roles/docker/    # Phase 5
  roles/nginx/     # Phase 6
```
- The original `base.yml` was moved into `roles/common`, then removed with `git rm` (it's still in Git history).
- **Handlers:** `notify: Restart PostgreSQL` restarts only if a config actually changed, and only once.
- **loop:** one `lineinfile` task adds several `pg_hba` lines (`appuser` and `mdumke`).

## Running
```
ansible-playbook site.yml --check --diff     # dry run: what WOULD change
ansible-playbook site.yml                    # real run
ansible-playbook site.yml --limit db         # pi-db only
```
On machines I set up by hand, a good role reports mostly `ok`.

## Vault (secrets)
- `ansible-vault create | view | edit | rekey <file>`. The encrypted file is safe to commit. The vault password is not, and must not be lost.
- Use nano instead of vim: `echo 'export EDITOR=nano' >> ~/.bashrc` (a column of `~` = you're in vim; quit with Esc, `:q!`).
- The become (sudo) password lives in the vault, so no `--ask-become-pass`.
- The vault password file `~/.ansible_vault_pass` holds just the password on one line, `chmod 600`, outside the repo.

## Q&A from this phase
- **Python interpreter warning?** Ansible guessed which Python to use on the Pis. Pinning `/usr/bin/python3` makes runs predictable.
- **BECOME password?** My sudo password on the Pis, not the laptop's. The `cryptography` warning above it is harmless.
- **Will base.yml touch my cron jobs?** No. But the postgres role adds its own `#Ansible: pg-backup` cron line, so **delete the hand-made line first** (`sudo crontab -e` on pi-db) to avoid two backups a night.
- **Delete base.yml?** Yes, once `site.yml` works: `git rm base.yml` and commit.
- **Add mdumke to pg_hba?** Use a `loop` over the lines. It's open to the whole LAN for now. **TODO:** restrict it to the laptop's IP (`/32`).

## Practice lab
VMs on the Fedora laptop (`vm-db` / `vm-app` on `192.168.122.0/24`) with `inventory-lab.ini` and snapshots for "rebuild from scratch" drills. See the "Practise Ansible on Fedora VMs" guide.
