#!/bin/bash
# Paket cozumunu ve boyutlari indirmeden hesaplar
set -u
S=/work/sim; mkdir -p $S/{etc/apt.conf.d,etc/preferences.d,etc/trusted.gpg.d,state/lists/partial,cache/archives/partial}; : > $S/status
echo 'deb [signed-by=/usr/share/keyrings/kali-archive-keyring.gpg] http://http.kali.org/kali kali-rolling main contrib non-free non-free-firmware' > $S/etc/sources.list
A="-o Dir::Etc=$S/etc -o Dir::Etc::sourcelist=$S/etc/sources.list -o Dir::Etc::sourceparts=/dev/null -o Dir::State=$S/state -o Dir::State::status=$S/status -o Dir::Cache=$S/cache -o Acquire::Languages=none"
apt-get $A update 2>&1 | tail -2
dep(){ apt-cache $A show "$1" | sed -n 's/^Depends: //p' | head -1; }
EXCL='^(kali-linux-wsl|kali-community-wallpapers|kali-wallpapers-all|android-sdk|kali-linux-(core|default|headless|large)|kali-system-gui)$'
dep kali-linux-everything | tr ',' '\n' | sed 's/([^)]*)//;s/|.*//;s/ //g' | grep -vE "$EXCL" | sort -u > $S/every.txt
echo "everything listesi: $(wc -l < $S/every.txt)"
BASE="linux-image-amd64 live-boot live-config-systemd calamares calamares-settings-debian xfce4 lightdm systemd-sysv"
sim(){ n=$1; shift; apt-get $A -s install --no-install-recommends "$@" > $S/$n.out 2>&1; echo "== $n rc=$? paket=$(grep -c ^Inst $S/$n.out)"; grep -E '^E:|unmet|Depends:|Conflicts' $S/$n.out | head -15
 apt-get $A --print-uris -y install --no-install-recommends "$@" 2>/dev/null | awk '/^.http/{s+=$3}END{printf "  indirme GB: %.2f\n",s/1e9}'
 apt-get $A --assume-no install --no-install-recommends "$@" 2>/dev/null | grep -iE 'disk space|Space needed|Download size'; }
sim base $BASE &
sim large $BASE kali-linux-large kali-linux-default &
sim full $BASE kali-linux-large kali-linux-default $(cat $S/every.txt) &
wait
echo "== wsl/system-gui/system-core:"; for p in kali-linux-wsl kali-system-gui kali-system-core; do echo "$p: $(dep $p)"; done
grep '^Inst' $S/full.out | awk '{print $2}' | grep -E '^kali-|wallpaper|theme' | tr '\n' ' '
