#!/bin/bash
# Kurulumun sonucunu bekler. Kullanim: 41-wait-install.sh VM SANIYE
B=$(dirname "$0"); n=$1; L=/root/.cache/calamares/session.log; e=$(( $(date +%s)+$2 ))
while [ $(date +%s) -lt $e ]; do
  r=$(python3 $B/vm.py $n ga "if grep -q onInstallationFailed $L; then echo BASARISIZ; elif grep -q 'completion: succeeded' $L; then echo BASARILI; fi")
  [ -n "$r" ] && break; sleep 3
done
echo "$n: ${r:-suruyor}"; python3 $B/vm.py $n shot /work/shots/$n-end.png
python3 $B/vm.py $n ga "grep 'Starting job' $L | sed -n '1p;\$p'; grep -iE 'error|failed|not found' $L | tail -8 | cut -c1-200"
[ "$r" = BASARILI ]      # suruyor ya da basarisizsa cikis kodu 1; 42 calistirilmamali
