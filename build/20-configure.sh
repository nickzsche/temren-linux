#!/bin/bash
# Kimlik, tema ve ayarlari uygular. Kullanim: 20-configure.sh core|hafif|full  (tekrar calistirilabilir)
set -euo pipefail
. "$(dirname "$0")/lib.sh"
V=$1; case "$V" in core|hafif|full) ;; *) echo "core|hafif|full"; exit 2;; esac
R=$W/root-$V; ART=$P/branding/art
DEBS=$W/debs-extra-$V; umount_all "$R"
python3 -c 'import PIL' 2>/dev/null || apt-get install -y -qq python3-pil >/dev/null
# --- desktop.list'e sonradan eklenen paketler ---
want(){ list "$P/config/packages/desktop.list"; case "$V" in full) list "$P/config/packages/tools-extra.list";; hafif) list "$P/config/packages/hafif.list";; esac; }
miss=$(comm -23 <(want | sort -u) <(chroot "$R" dpkg-query -Wf '${Package} ${db:Status-Status}\n' | awk '$2=="installed"{print $1}' | sort -u))
if [ -n "$miss" ]; then echo "eksik paketler: $(echo $miss)"
  printf '#!/bin/sh\nexit 101\n' > "$R/usr/sbin/policy-rc.d"; chmod +x "$R/usr/sbin/policy-rc.d"
  mount_all "$R"; chroot "$R" apt-get -q -o APT::Sandbox::User=root update; DEBIAN_FRONTEND=noninteractive in_apt "$R" $miss; umount_all "$R"
fi
# --- dosyalar ---
rsync -rl --chown=root:root --chmod=D755,F644 "$P/config/overlay/" "$R/"
# --- Temren paketleri: kendi depomuzdan ---
rm -rf "${R:?}/opt/pipx" "${R:?}/usr/local/bin/vol" "${R:?}/usr/local/bin/volshell"; find "$R/etc/apt/sources.list.d" -type f ! -name temren.sources -delete
echo 'deb http://http.kali.org/kali kali-rolling main contrib non-free non-free-firmware' > "$R/etc/apt/sources.list"
curl -fsSL https://nickzsche.github.io/temren-linux/temren-archive-keyring.deb -o "$R/tmp/k.deb"
dpkg-deb --fsys-tarfile "$R/tmp/k.deb" | tar xO ./usr/share/keyrings/temren-archive-keyring.gpg | cmp - "$P/packages/temren-archive-keyring/files/usr/share/keyrings/temren-archive-keyring.gpg"
chroot "$R" dpkg -i --force-confnew /tmp/k.deb; rm "$R/tmp/k.deb"
mount_all "$R"; chroot "$R" apt-get -q -o APT::Sandbox::User=root update
DEBIAN_FRONTEND=noninteractive in_apt "$R" temren-desktop temren-archive-keyring temren-artwork temren-settings temren-araclar temren-temalar $(case "$V" in full) echo temren-volatility3 temren-ek-araclar numix-icon-theme-circle moka-icon-theme starship;; hafif) echo temren-volatility3 temren-gau temren-x8;; esac)
eski=$(chroot "$R" apt list --upgradable 2>/dev/null | grep '^temren-' || true); umount_all "$R"
[ -z "$eski" ] || { echo "HATA: guncel olmayan Temren paketi: $eski"; exit 1; }
chmod 755 "$R"/usr/lib/temren/{post-install,live-session} "$R/usr/bin/temren-kur" "$R/usr/lib/live/config/9990-temren"
# --- derleme artiklari: dpkg ayari (temren-artik) yeni surumlerde de disarida tutar ---
if [ -d "$R/usr/lib/code-oss" ]; then find "$R/usr/lib/code-oss/resources/app" -name '*.map' -type f -delete; rm -rf "${R:?}/usr/lib/code-oss/resources/app/node_modules/electron/dist"; fi
# --- dock: bu surumde olmayan uygulamanin kisayolu cikarilir ---
pan=$R/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml
grep -oP 'plugin-\K\d+(?=" type="string" value="launcher"><property name="items" type="array"><value type="string" value="[^"]+)' "$pan" | while read -r n; do
  d=$(grep -oP "plugin-$n\" type=\"string\" value=\"launcher\"><property name=\"items\" type=\"array\"><value type=\"string\" value=\"\K[^\"]+" "$pan"); [ -e "$R/usr/share/applications/$d" ] || { sed -i "s#<value type=\"int\" value=\"$n\"/>##; /name=\"plugin-$n\"/d" "$pan"; echo "dock: $d yok, cikarildi"; }; done
python3 -c 'import sys,xml.dom.minidom as m; m.parse(sys.argv[1])' "$pan"
# --- gorseller ---
br=$R/etc/calamares/branding/temren
for i in 1 2 3 4; do convert "$ART/slide-$i.png" -resize 1280x720 "$br/slide-$i.png" & done
convert "$ART/logo.png" -trim +repage -resize 160x160 -gravity center -background none -extent 180x180 "$br/logo.png" &
convert "$ART/logo.png" -trim +repage -resize 200x260 "$br/welcome.png" &
wait
mkdir -p "$R/usr/share/images/desktop-base"; ln -sfn /usr/share/backgrounds/temren/temren-1.jpg "$R/usr/share/images/desktop-base/default"
# --- grub varsayilanlari (grub-pc/grub-efi kurulunca ucf bunu korur) ---
[ -e "$R/etc/default/grub" ] || printf 'GRUB_DEFAULT=0\nGRUB_TIMEOUT=5\nGRUB_CMDLINE_LINUX=""\n' > "$R/etc/default/grub"
# --- kurulum gereksinimi: kurulu boyut + pay ---
sz=$(( $(du -sx --block-size=1G "$R" | cut -f1) * 5 / 4 + 5 )); sed -i "s/@STORAGE@/$sz/" "$R/etc/calamares/modules/welcome.conf"; echo "gereken disk: ${sz}GB"
# --- servis politikasi ---
en(){ chroot "$R" systemctl list-unit-files --state=enabled --no-legend | awk '{print $1}' | sort -u; }
allow=$(sed -n 's/^enable //p' "$R/usr/lib/systemd/system-preset/00-temren.preset" | sort -u)
off=$(comm -23 <(en) <(echo "$allow")); [ -z "$off" ] || chroot "$R" systemctl disable $off 2>&1 | grep -v Removed || true
for u in bluetooth.service logrotate.timer man-db.timer plocate-updatedb.timer binfmt-support.service; do chroot "$R" systemctl enable $u >/dev/null 2>&1 || true; done
echo "kapatilan: $(echo $off)"; echo "acik: $(en | tr '\n' ' ')"
# --- sistem ---
cat > $W/in-$V.sh <<'IN'
set -e
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8
ln -sf ../usr/lib/os-release /etc/os-release
sed -i 's/^# *\(en_US.UTF-8 UTF-8\|tr_TR.UTF-8 UTF-8\)/\1/' /etc/locale.gen; locale-gen >/dev/null
echo 'LANG=tr_TR.UTF-8' > /etc/default/locale
ln -sf /usr/share/zoneinfo/Europe/Istanbul /etc/localtime; echo Europe/Istanbul > /etc/timezone
sed -i 's/^XKBLAYOUT=.*/XKBLAYOUT="tr"/' /etc/default/keyboard
echo temren > /etc/hostname; printf '127.0.0.1\tlocalhost\n127.0.1.1\ttemren\n::1\tlocalhost ip6-localhost ip6-loopback\n' > /etc/hosts
sed -i 's#^\(\# *\)\?SHELL=.*#SHELL=/usr/bin/zsh#' /etc/default/useradd
sed -i 's#^\#\?DSHELL=.*#DSHELL=/usr/bin/zsh#' /etc/adduser.conf
[ ! -f /etc/skel/.zshrc ] || sed -i 's/prompt_symbol=㉿/prompt_symbol=@/; s/%F{%(#.blue.green)}/%F{%(#.red.208)}/g; s/%(#.red.blue)/%(#.red.white)/g; s/%F{blue}\$/%F{208}$/' /etc/skel/.zshrc
for f in /etc/skel/.bashrc /root/.bashrc /root/.zshrc; do [ ! -f $f ] || sed -i 's/prompt_symbol=㉿/prompt_symbol=@/' $f; done      # JetBrains Mono'da bu isaret yok
[ ! -x /usr/share/kali-menu/update-kali-menu ] || /usr/share/kali-menu/update-kali-menu || true
gtk-update-icon-cache -qtf /usr/share/icons/hicolor || true
gtk-update-icon-cache -qtf /usr/share/icons/Temren || true
update-desktop-database -q || true
rm -f /etc/dpkg/dpkg.cfg.d/temren-build
printf 'COMPRESS=zstd\nCOMPRESSLEVEL=19\n' > /etc/initramfs-tools/conf.d/imaj; update-initramfs -u -k all; rm /etc/initramfs-tools/conf.d/imaj
# Python onbellegi imaja konmaz; kurulumda ayni klasorlerde yeniden uretilir
find /usr /opt -xdev -type d -name __pycache__ -not -empty -printf '%h\n' | sort -u > /usr/share/temren/pyc.list; wc -l /usr/share/temren/pyc.list
IN
mount_all "$R"; cp $W/in-$V.sh "$R/tmp/in.sh"; chroot "$R" bash /tmp/in.sh; rm "$R/tmp/in.sh"; umount_all "$R"
# --- imaj temizligi: benzersiz anahtar/kimlik birakma ---
rm -f "${R:?}/usr/sbin/policy-rc.d" "${R:?}"/etc/ssh/ssh_host_* "${R:?}/var/lib/systemd/random-seed" "${R:?}/var/lib/dbus/machine-id" "${R:?}/etc/resolv.conf"
: > "$R/etc/machine-id"; ln -sf /etc/machine-id "$R/var/lib/dbus/machine-id"
rm -rf "${R:?}"/var/lib/apt/lists/* "${R:?}"/var/cache/apt/*.bin "${R:?}"/tmp/* "${R:?}"/var/tmp/* "${R:?}"/root/.cache
find "${R:?}/var/log" -type f -exec truncate -s0 {} +
ls -la "$R/boot"; echo "TAMAM configure $V"
