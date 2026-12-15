What I did: Used raspberrypi-imager to flash ubuntu server 24.04.5 LTS on to 2 different SSD in order to set up a postgres database server and an app server
What I broke: Upon startup of the raspberry pis with the SSDs attached via usb-A, I ran into a problem where the boot sequence wasn't completing. I found this because I was unable to find the new raspberrypis on my router's settings.
How I fixed it: I attempted to reflash the drive, but that didn't work. I hooked up a monitor to the raspberrypi and was able to read what was going on: the power supply wasn't powerful enough. Using the correctly sized power supply resolved the issue.
What I learned: I need to double check the required settings for physical equipment to ensure everything is set up correctly.

Additional issues: During my troubleshooting of the power supply, I kept attempting to ssh into a separate raspberrypi on my network, one that was running a dakboard downstairs. I realized this was the wrong pi after I noticed it was connected via wifi rather than ethernet cable.

Steps taken during this:

1. Made sure the bootloader was up to date on both pis by flashing an sd card with the raspberrypi-imager to specifically update the bootloader.
2. Flashed the ssds with the raspberrypi-imager with the ubuntu server -- set them up for ssh only, generated an ssh keypair
3. After ensuring the drives were up and running I double checked settings in `findmnt`, `lsusb -t`, `sudo vcgencmd get_throttled`, then updated everything with `sudo apt update && sudo apt full-upgrade -y && sudo reboot`.

