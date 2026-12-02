#!/bin/bash
# Undo prep_services_sudo.sh after the run: re-enable and start the daemons, Spotlight indexing back on.
# Indexing goes back on only for the volumes that had it on before prep_services_sudo.sh; keep the label list in step with it.
for l in IDriveDaemon com.acronis.aakore com.acronis.acroprld com.acronis.active_protection com.acronis.cyber-protect-service com.acronis.escyberprotect com.acronis.helpertool com.acronis.mms_mini com.acronis.mobile_backup_server com.acronis.mobile_backup_status_server com.acronis.mobile_drive_helper com.acronis.scheduler; do launchctl enable system/$l; done
for f in /Library/LaunchDaemons/com.prosoftnet.idrivedaemon.plist /Library/LaunchDaemons/com.acronis.*.plist; do launchctl bootstrap system "$f" 2>/dev/null; done
ST=/var/db/energy_spotlight_on.txt
if [ -e "$ST" ]; then while IFS= read -r v; do mdutil -i on "$v" > /dev/null; done < "$ST"; rm -f "$ST"   # an empty file means no volume had indexing on
else echo "no saved Spotlight state; turning indexing on for / and /System/Volumes/Data only"; mdutil -i on / > /dev/null; mdutil -i on /System/Volumes/Data > /dev/null; fi
mdutil -s /System/Volumes/Data
