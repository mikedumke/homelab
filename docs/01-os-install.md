# Phase 1: Install Ubuntu Server and boot from SSD over USB

## What I did
- Chose **Ubuntu Server LTS**. LTS gets 5 years of updates. The x.10 interim releases (like 26.10) get only 9 months.
- Updated the Pi 5 bootloader so it boots from USB first. In Raspberry Pi Imager: Misc utility images → Bootloader → USB Boot, written to an SD card. Boot the Pi from it once, then remove the card.
- Flashed Ubuntu Server to each SSD with Imager, using customisation for the hostname (pi-db / pi-app), my username, and public-key-only SSH with my laptop's `~/.ssh/id_ed25519.pub`.
- Both Pis are wired (modem → router → switches), so there are no Wi-Fi settings.

## Power: the big gotcha
- The first boot looped, and the screen showed `supply: USB-C 3000 mA`. I had the older 15 W (3 A) supplies. A Pi 5 booting from a USB SSD needs the official **27 W (5 V / 5 A)** supply.
- Fixed by using the 27 W supply that came with the case (ordered more, returning the 15 W ones).
- Temporary workaround with a 3 A supply: `usb_max_current_enable=1` in `config.txt`.
- Check for power problems: `sudo vcgencmd get_throttled` (`0x0` = all good). It needs `sudo`, or you get a `/dev/vcio` error.

## Q&A from this phase
- **Imager install:** Flatpak id `org.raspberrypi.rpi-imager`.
- **Boot from SD card?** No. The SD card is only used once, for the bootloader update. The OS lives on the SSD.
- **Imager offers no customisation for Ubuntu?** Then log in with the default `ubuntu` / `ubuntu`, which forces a password change, and copy your key with `ssh-copy-id`.
- **Make the SSH key now?** Yes, on the laptop: `ssh-keygen -t ed25519`. Paste the whole `.pub` line (type, key, comment) into Imager.
- **Username: laptop's or the Pi's?** The Pi's, the one set in Imager: `ssh <pi-user>@<ip>`.
- **`ping pi-db.local` fails.** Ubuntu Server doesn't announce `.local` names (no avahi). Find the Pi in the router's client list or with `nmap -sn 192.168.68.0/24`.
- **"Authenticity of host can't be established"** is normal the first time. Type `yes`. After re-flashing, clear the old entry with `ssh-keygen -R <ip>`.
- **SSH'd into the wrong Pi.** 192.168.68.62 is my separate DAKboard Pi, not a lab Pi. Check the router's client list.
- **Switch-to-switch wiring OK?** Yes.
