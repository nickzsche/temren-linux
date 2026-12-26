#!/bin/bash
# .deb'lerden imzali apt deposu kurar. Kullanim: make-repo.sh DEB_KLASORU SITE_KLASORU
# GPG gizli anahtari acik anahtarlikta bulunmali. URL verilirse yayindaki ayni surumlu paketler korunur.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$2"; S=$(cd "$2" && pwd); FPR=$(cat "$REPO/site/parmak-izi")
mkdir -p "$S/pool/main" "$S/dists/temren/main/binary-amd64"
for f in "$1"/*.deb; do
  n=$(basename "$f"); o=$S/pool/main/$n
  c=404; [ -z "${URL:-}" ] || c=$(curl -sSL --retry 3 -o "$o.eski" -w '%{http_code}' "$URL/pool/main/$n")
  case $c in
    200) mv "$o.eski" "$o"      # ayni surum numarasi asla farkli icerikle yayimlanmaz
      if ! cmp -s <(dpkg-deb -I "$f" md5sums; dpkg-deb -f "$f"; dpkg-deb -I "$f" postinst 2>/dev/null) <(dpkg-deb -I "$o" md5sums; dpkg-deb -f "$o"; dpkg-deb -I "$o" postinst 2>/dev/null); then
        echo "::warning::$n icerigi degismis ama surumu ayni; yayindaki korundu. Yayimlamak icin control icindeki Version'i artir."; fi;;
    404) rm -f "$o.eski"; cp "$f" "$o"; echo "yeni: $n";;
    *) echo "yayindaki depo okunamadi: HTTP $c"; exit 1;;
  esac
done
cd "$S"; B=dists/temren/main/binary-amd64
apt-ftparchive packages pool > $B/Packages; gzip -9nk $B/Packages; xz -k $B/Packages
apt-ftparchive -o APT::FTPArchive::Release::Origin=Temren -o APT::FTPArchive::Release::Label=Temren -o APT::FTPArchive::Release::Suite=temren -o APT::FTPArchive::Release::Codename=temren \
  -o APT::FTPArchive::Release::Components=main -o APT::FTPArchive::Release::Architectures=amd64 release dists/temren | sed "s/^Date: .*/Date: $(LC_ALL=C date -u -d '-15 min' '+%a, %d %b %Y %H:%M:%S +0000')/" > "$S/Release.tmp"; mv "$S/Release.tmp" dists/temren/Release
# saati biraz geri olan bilgisayarlar yeni imzayi "henuz gecerli degil" saymasin
Z=(--faked-system-time "$(date -u -d "-15 min" +%Y%m%dT%H%M%S)")
gpg --batch --yes "${Z[@]}" -u "$FPR" --clearsign -o dists/temren/InRelease dists/temren/Release
gpg --batch --yes "${Z[@]}" -u "$FPR" -ab -o dists/temren/Release.gpg dists/temren/Release
cp "$REPO/packages/temren-archive-keyring/files/usr/share/keyrings/temren-archive-keyring.gpg" temren.gpg
cp "pool/main/temren-archive-keyring_$(sed -n 's/^Version: *//p' "$REPO/packages/temren-archive-keyring/control")_all.deb" temren-archive-keyring.deb
rows=$(for f in pool/main/*.deb; do echo "<tr><td><a href=\"$f\">$(dpkg-deb -f "$f" Package)</a></td><td>$(dpkg-deb -f "$f" Version)</td><td>$(dpkg-deb -f "$f" Description | head -1)</td></tr>"; done)
awk -v r="$rows" -v k="$FPR" '{gsub(/@PAKETLER@/,r); gsub(/@PARMAKIZI@/,k)} 1' "$REPO/site/index.html" > index.html
convert "$REPO/branding/art/logo.png" -trim +repage -resize 128x128 logo.png; touch .nojekyll
gpgv --keyring "$S/temren.gpg" dists/temren/InRelease; echo "depo hazir: $(ls pool/main | wc -l) paket"
