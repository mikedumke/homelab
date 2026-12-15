I added an ssh config file to my main laptop in order to enable shortcuts for ssh'ing into the new raspberrypis

Went into my router settings to reserve the IP addresses of my raspberrypis.

Turned off password login on the raspberrypis

Set up a firewall with ufw
- `sudo ufw allow OpenSSH`
- `sudo ufw enable`
- `sudo ufw status verbose` (to make sure everything was set up correctly)

Confirmed automatic updates were enabled.

Installed fail2ban

Ran into problems with fail2ban where its active and sub were both "failed" (viewed via `systemctl list-units --type=service`). I used `journalctl -u fail2ban -n 30 --no-pager` to trace a problem to a missing python module. To resolve the issue I updated fail2ban, attempted to install any missing python modules, then restarted fail2ban and verified it was up and running. This taught me how to trace issues via the cmd line in linux.

Ran into another problem where fail2ban continued to crash, removed it for now with the assumption that this version of fail2ban is broken on ubuntu 26.04, flagging this is a future issue that will need to be resolved.
