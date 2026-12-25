#!/bin/bash
# Tam paket kumesini cozer, .deb dosyalarini /work/debs altina paralel indirir (SHA256 denetimli)
set -u
R=$(cd "$(dirname "$0")/.." && pwd); S=/work/sim; D=/work/debs; mkdir -p $D
A="-o Dir::Etc=$S/etc -o Dir::Etc::sourcelist=$S/etc/sources.list -o Dir::Etc::sourceparts=/dev/null -o Dir::State=$S/state -o Dir::State::status=$S/status -o Dir::Cache=$S/cache -o Acquire::Languages=none"
sed 's/#.*//' $R/config/packages/desktop.list | tr -d '\r' | xargs -n1 > $S/desktop.txt
apt-cache $A pkgnames | sort > $S/names
grep -vxFf $S/names $S/desktop.txt | sed 's/^/YOK: /'
grep -xFf $S/names $S/desktop.txt > $S/desktop.ok
cat $S/desktop.ok $S/every.txt > $S/all; printf 'kali-linux-large\nkali-linux-default\n' >> $S/all
{ echo apt; echo kali-archive-keyring; } >> $S/all
apt-get $A -s install --no-install-recommends $(cat $S/all) > $S/final.out 2>&1; echo "cozum rc=$? paket=$(grep -c ^Inst $S/final.out)"
grep -E '^E:|Depends:|Conflicts' $S/final.out | head
[ "${1:-}" = check ] && exit
apt-get $A --print-uris -y install --no-install-recommends $(cat $S/all) 2>/dev/null | grep "^'http" | sed "s/'//g" | awk '{split($4,h,":"); print $1"\n  out="$2; if(h[1]=="SHA256")print "  checksum=sha-256="h[2]}' > $S/uris
which aria2c >/dev/null || apt-get install -y -qq aria2 >/dev/null 2>&1
for i in 1 2 3; do aria2c -q -i $S/uris -d $D -j8 -x2 --auto-file-renaming=false --allow-overwrite=true --conditional-get=false --continue=true --max-tries=8 --retry-wait=3 --log-level=error && break; done
echo "indirme rc=$? dosya=$(ls $D/*.deb | wc -l)/$(grep -c ^http $S/uris) boyut=$(du -sh $D | cut -f1)"
