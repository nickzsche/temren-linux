#!/bin/bash
# Bir paketi derler. Kullanim: build-package.sh AD CIKTI_KLASORU
set -euo pipefail
export REPO; REPO=$(cd "$(dirname "$0")/.." && pwd); n=$1; mkdir -p "$2"; out=$(cd "$2" && pwd)
[[ $n =~ ^[a-z0-9][a-z0-9+.-]+$ ]] || { echo "gecersiz paket adi: $n"; exit 2; }
d=$REPO/packages/$n; f(){ sed -n "s/^$1: *//p" "$d/control" | head -1; }
[ "$(f Package)" = "$n" ] || { echo "$n: control icindeki Package klasor adiyla ayni degil"; exit 1; }
export SOURCE_DATE_EPOCH=1798156800 LC_ALL=C.UTF-8; umask 022
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; export DESTDIR=$t/kok; mkdir -p "$DESTDIR/DEBIAN" "$DESTDIR/usr/share/doc/$n"
[ ! -d "$d/files" ] || cp -r --no-preserve=mode,ownership "$d/files/." "$DESTDIR/"
[ ! -f "$d/build" ] || (cd "$t" && bash "$d/build")
[ -f "$d/copyright" ] || { echo "$n: copyright dosyasi gerekli"; exit 1; }
cp "$d/copyright" "$DESTDIR/usr/share/doc/$n/copyright"
# izinler: klasor 755, dosya 644, betikler 755
find "$DESTDIR" -type d -exec chmod 755 {} +; find "$DESTDIR" -type f -exec chmod 644 {} +
find "$DESTDIR" -type f \( -path '*/usr/bin/*' -o -path '*/usr/sbin/*' \) -exec chmod 755 {} +
[ ! -d "$DESTDIR/usr/lib/temren" ] || find "$DESTDIR/usr/lib/temren" -maxdepth 2 -type f | while read -r s; do case "$(head -c4 "$s" | tr -d '\0')" in '#!'*|$'\x7fELF') chmod 755 "$s";; esac; done
for s in preinst postinst prerm postrm; do [ ! -f "$d/$s" ] || install -m755 "$d/$s" "$DESTDIR/DEBIAN/$s"; done
(cd "$DESTDIR"; [ ! -d etc ] || find etc -type f -printf '/%p\n' | sort > DEBIAN/conffiles
 find . -path ./DEBIAN -prune -o -type f -printf '%P\0' | sort -z | xargs -0 md5sum > DEBIAN/md5sums)
{ grep -v '^Description\|^ ' "$d/control"; echo "Maintainer: Temren Linux <47067690+nickzsche@users.noreply.github.com>"; echo "Installed-Size: $(du -sk --exclude=DEBIAN "$DESTDIR" | cut -f1)"; sed -n '/^Description/,$p' "$d/control"; } > "$DESTDIR/DEBIAN/control"
o=$out/${n}_$(f Version)_$(f Architecture).deb
dpkg-deb --root-owner-group -Zxz -b "$DESTDIR" "$o" >/dev/null; echo "$(basename "$o") $(stat -c%s "$o") bayt"
