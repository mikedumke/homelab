Ensured that postgresql 16 was installed on the raspberrypi meant to run the server. 

Created a role with a login in preparation for the app-db raspberrypi.

`CREATE ROLE appuser WITH LOGIN PASSWORD '...';`
`CREATE DATABASE appdb OWNER appuser;`

Updated postgresql to listen on all addresses
Allowed only my home network to connect, updated my firewall for to allow my home network as well.

Tested everything by generating an ssh key on my main windows computer, added the public key to the config files on both pi-db and pi-app raspberrypis, and verified I was able to connect from my windows computer.

Decided to collect data from my steam profile so I started building out a couple of tables (app/schema.sql)

Created scripts/pg-backup.sh to get experience backing up the database.

Copied the scripts/pg-backup.sh file to the pi-db box and set up a cron job to run it every day at 2am. Tested the script to make sure it ran without errors. I took the backup file it created and used it to start a new database and confirmed everything backed up correctly.