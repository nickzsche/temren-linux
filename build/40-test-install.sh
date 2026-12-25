#!/bin/bash
# Canli ISO'yu acar ve Calamares ile kurar. Kullanim: 40-test-install.sh bios|uefi plain|luks core|full DISK
# Ekran goruntuleri: /work/shots/<vm>-*.png
B=$(dirname "$0"); n=$1; mode=$2; I=/work/out/temren-linux-2026.4.3-$3-amd64.iso; S=/work/shots; mkdir -p $S
V(){ python3 $B/vm.py $n "$@"; }; next(){ V click 1033 742; sleep 2.5; }
V quit 2>/dev/null; sleep 1
V start $n $I --disk $4; sleep 7; V shot $S/$n-grub.png; V key ret; V wait 150 || exit 1
for i in $(seq 60); do V ga 'pgrep -x xfdesktop >/dev/null && test -e /home/temren/Masa*/temren-kur.desktop' && break; sleep 1; done; sleep 6
V shot $S/$n-desk.png
V ga 'su - temren -c "DISPLAY=:0 XDG_RUNTIME_DIR=/run/user/1000 LANG=tr_TR.UTF-8 nohup /usr/bin/temren-kur >/tmp/cal.log 2>&1 &"; for i in $(seq 60); do grep -q "STARTUP: Window now visible" /root/.cache/calamares/session.log 2>/dev/null && break; sleep 1; done; sleep 3'
V shot $S/$n-c0.png; next; next; next; sleep 1; V click 441 191; sleep 1.5
if [ $mode = luks ]; then [ $n = uefi ] && y=560 || y=524; V click 339 $y; sleep 1; V click 551 $y; V type temren2026; V click 778 $y; V type temren2026; sleep 1; fi
V shot $S/$n-c1.png; next
V click 429 178; V type deneme; sleep .5; V click 429 376; V type temren2026; V click 636 376; V type temren2026; sleep 1; V shot $S/$n-c2.png
next; V shot $S/$n-c3.png; V click 1044 742; sleep 2; V key ret; sleep 15; V shot $S/$n-c4.png
V ga 'grep -c "Starting job" /root/.cache/calamares/session.log' | grep -qv '^0' && echo "$n: kurulum basladi" || { echo "$n: kurulum BASLAMADI"; exit 1; }
