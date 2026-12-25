#!/bin/bash
# Kurulu sistemi diskten acar, giris yapar, denetler. Kullanim: 42-test-installed.sh bios|uefi plain|luks
B=$(dirname "$0"); n=$1; S=/work/shots; V(){ python3 $B/vm.py $n "$@"; }
L=/root/.cache/calamares/session.log
if V ga "test -e $L" 2>/dev/null && ! V ga "grep -q 'completion: succeeded' $L"; then echo "$n: kurulum bitmemis, makine kapatilmadi"; exit 1; fi
V ga 'sync' >/dev/null 2>&1; V quit 2>/dev/null; sleep 1; V start $n --keep
if [ "$2" = luks ]; then sleep 6; V shot $S/$n-luks.png; V type temren2026; V key ret; sleep 12; V shot $S/$n-grub2.png; V key ret; else sleep 4; V shot $S/$n-grub2.png; fi
V wait 120 || { V shot $S/$n-fail.png; exit 1; }
for i in $(seq 40); do V ga 'pgrep -f lightdm-gtk-greeter >/dev/null' && break; sleep 1; done; sleep 4; V shot $S/$n-login.png
V type temren2026; V key ret; sleep 14; V shot $S/$n-desk2.png
echo "=== $n"; V ga 'cat /etc/os-release | head -1; findmnt -no SOURCE,FSTYPE,OPTIONS /; swapon --show --noheadings; echo "acilis: $(systemd-analyze | head -1)"; echo "basarisiz: $(systemctl --failed --no-legend)"; echo "dinleyen:"; ss -Hlntup; id deneme; getent passwd deneme; ls /home; echo "live kalintisi: $(dpkg -l | grep -E "^ii  (live-|calamares|user-setup)"; ls -d /etc/calamares /usr/bin/temren-kur /etc/sudoers.d/live 2>/dev/null)"; dpkg -l | grep -E "^ii  grub-(pc|efi-amd64) " | awk "{print \$2,\$3}"; ls /boot; ls -R /boot/efi 2>/dev/null | head; cat /etc/machine-id; ls /etc/ssh/*_key 2>/dev/null; date; localectl | head -4; cat /etc/apt/sources.list; dpkg --audit | head -3; apt-get update 2>&1 | tail -2; apt-get check 2>&1 | tail -1; ls /home/deneme'
