#!/bin/bash
# Example list: the daemon labels below are the study machine's (IDrive, Acronis); edit them for yours.
# The disable survives a reboot until restore_services_sudo.sh is run. Prereg v5 §5/§8: before the run, stop and disable the IDrive and Acronis daemons and turn Spotlight indexing off.
# Run once:  sudo bash scripts/prep_services_sudo.sh      Undo after the run: restore_services_sudo.sh
for l in IDriveDaemon com.acronis.aakore com.acronis.acroprld com.acronis.active_protection com.acronis.cyber-protect-service com.acronis.escyberprotect com.acronis.helpertool com.acronis.mms_mini com.acronis.mobile_backup_server com.acronis.mobile_backup_status_server com.acronis.mobile_drive_helper com.acronis.scheduler; do launchctl bootout system/$l 2>/dev/null; launchctl disable system/$l; done
ST=/var/db/energy_spotlight_on.txt   # volumes with indexing on before the run (publication edit), read by restore_services_sudo.sh
[ -e "$ST" ] || mdutil -a -s 2>/dev/null | awk '/:$/{v=substr($0,1,length($0)-1)} /Indexing enabled/{print v}' > "$ST"   # kept from a first run, so a second prep does not record all-off
mdutil -a -i off > /dev/null
echo "still running:"; ps -axo command= | grep -i -E "IDriveDaemon|acronis|aakore|schedul2|mobile_backup" | grep -v grep || echo "  none"
mdutil -s /System/Volumes/Data
