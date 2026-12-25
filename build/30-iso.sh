#!/bin/bash
# ISO uretir. Kullanim: 30-iso.sh core|hafif|full
set -euo pipefail
. "$(dirname "$0")/lib.sh"
V=$1; case "$V" in core|hafif|full) ;; *) echo "core|hafif|full"; exit 2;; esac
R=$W/root-$V; I=$W/iso-$V; OUT=$W/out; mkdir -p $OUT; umount_all "$R"
# REUSE=1: var olan filesystem.squashfs korunur, yalnizca ISO yeniden paketlenir
[ "${REUSE:-}" = 1 ] || rm -rf "${I:?}"; mkdir -p "$I/live" "$I/boot/grub/themes"
k=$(ls "$R"/boot/vmlinuz-* | sort -V | tail -1); cp "$k" "$I/live/vmlinuz"; cp "${k/vmlinuz/initrd.img}" "$I/live/initrd.img"
# xz %3-4 daha kucuk ama canli acilisi 20 sn, program baslatmayi 7-10 kat yavaslatti (olculdu)
[ "$V" = core ] && Z=(-comp zstd -Xcompression-level 3) || Z=(-comp zstd -Xcompression-level 22); [ -z "${SIKISTIR:-}" ] || Z=($SIKISTIR)
# Windows'u bellek sikintisina sokmamak icin: sinirli bellek + onbellegi duzenli bosalt
( while sleep 15; do echo 1 > /proc/sys/vm/drop_caches; done ) & DC=$!; trap 'kill $DC 2>/dev/null' EXIT
[ "${REUSE:-}" = 1 ] && unsquashfs -s "$I/live/filesystem.squashfs" || mksquashfs "$R" "$I/live/filesystem.squashfs" -noappend "${Z[@]}" -b 1M -mem 2G -processors 12 -no-progress -wildcards -e 'proc/*' 'sys/*' 'dev/*' 'run/*' 'tmp/*' 'var/cache/apt/archives/*' 'boot/initrd*' '... __pycache__'
chroot "$R" dpkg-query -W > "$I/live/filesystem.packages"
cp -r "$R/usr/share/grub/themes/temren" "$I/boot/grub/themes/"
C="boot=live components username=temren hostname=temren"
TR="locales=tr_TR.UTF-8 keyboard-layouts=tr timezone=Europe/Istanbul"; EN="locales=en_US.UTF-8 keyboard-layouts=us timezone=Etc/UTC"
cat > "$I/boot/grub/grub.cfg" <<G
insmod all_video
insmod gfxterm
insmod png
insmod gfxmenu
set gfxmode=1920x1080,1280x720,1024x768,auto
for f in inter16 inter20 inter40 jbm16; do loadfont (\$root)/boot/grub/themes/temren/\$f.pf2; done
terminal_output gfxterm
set theme=(\$root)/boot/grub/themes/temren/theme.txt
export theme
set timeout=15
set default=0
menuentry "Temren Linux  –  Türkçe" { linux /live/vmlinuz $C $TR quiet splash; initrd /live/initrd.img; }
menuentry "Temren Linux  –  English" { linux /live/vmlinuz $C $EN quiet splash; initrd /live/initrd.img; }
menuentry "Kalıcı USB (persistence)" { linux /live/vmlinuz $C $TR persistence quiet splash; initrd /live/initrd.img; }
menuentry "Adli bilişim (disklere dokunmaz)" { linux /live/vmlinuz $C $TR noswap noautomount quiet splash; initrd /live/initrd.img; }
menuentry "Güvenli grafik" { linux /live/vmlinuz $C $TR nomodeset; initrd /live/initrd.img; }
if [ "\$grub_platform" = efi ]; then menuentry "UEFI ayarları" { fwsetup; }; fi
G
grub-script-check "$I/boot/grub/grub.cfg"
f=$OUT/temren-linux-$VER-$V-amd64.iso
grub-mkrescue -o "$f" "$I" -iso-level 3 -volid TEMREN_2026_4 2>&1 | tail -5
(cd $OUT && sha256sum "$(basename "$f")" > "$(basename "$f").sha256"); ls -la "$f" "$I/live"; echo "TAMAM iso $V"
