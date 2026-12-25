#!/bin/bash
# Kok dosya sistemi. Kullanim: 10-rootfs.sh base | tools | hafif
#  base : cekirdek + XFCE + Calamares  -> /work/root-base
#  tools: root-base kopyasi + tum araclar -> /work/root-full
set -euo pipefail
. "$(dirname "$0")/lib.sh"
export DEBIAN_FRONTEND=noninteractive
case "$1" in
base)
  R=$W/root-base; umount_all "$R"; rm -rf --one-file-system "${R:?}"
  mmdebstrap --variant=apt --components="main contrib non-free non-free-firmware" \
    --keyring=/usr/share/keyrings/kali-archive-keyring.gpg --include=kali-archive-keyring,ca-certificates \
    kali-rolling "$R" http://http.kali.org/kali
  printf '#!/bin/sh\nexit 101\n' > "$R/usr/sbin/policy-rc.d"; chmod +x "$R/usr/sbin/policy-rc.d"
  echo force-unsafe-io > "$R/etc/dpkg/dpkg.cfg.d/temren-build"
  echo 'deb http://http.kali.org/kali kali-rolling main contrib non-free non-free-firmware' > "$R/etc/apt/sources.list"
  rm -f "$R"/etc/apt/sources.list.d/*
  mount_all "$R"; chroot "$R" apt-get -q -o APT::Sandbox::User=root update
  chroot "$R" debconf-set-selections <<'D'
wireshark-common wireshark-common/install-setuid boolean true
kismet-capture-common kismet-capture-common/install-users string
kismet-capture-common kismet-capture-common/install-setuid boolean true
macchanger macchanger/automatically_run boolean false
sslh sslh/inetd_or_standalone select standalone
encfs encfs/security-information boolean true
D
  in_apt "$R" $(list "$P/config/packages/desktop.list") user-setup x11-xserver-utils
  # GRUB meta paketleri birbiriyle cakisir; ikisi de cevrimdisi kurulum icin diske konur
  mkdir -p "$R/usr/share/temren/debs/pc" "$R/usr/share/temren/debs/efi"
  (cd "$R/usr/share/temren/debs/pc" && chroot "$R" sh -c 'cd /usr/share/temren/debs/pc && apt-get -o APT::Sandbox::User=root download grub-pc')
  chroot "$R" sh -c 'cd /usr/share/temren/debs/efi && apt-get -o APT::Sandbox::User=root download grub-efi-amd64 && apt-cache show grub-efi-amd64 | grep ^Depends'
  umount_all "$R" ;;
hafif)
  R=$W/root-hafif; DEBS=$W/debs; umount_all "$R"; rm -rf --one-file-system "${R:?}"
  cp -a --one-file-system "$W/root-base" "$R"; mount_all "$R"; chroot "$R" apt-get -q -o APT::Sandbox::User=root update
  in_apt "$R" $(list "$P/config/packages/hafif.list")
  umount_all "$R" ;;
tools)
  R=$W/root-full; umount_all "$R"; rm -rf --one-file-system "${R:?}"
  cp -a --one-file-system "$W/root-base" "$R"; mount_all "$R"
  in_apt "$R" kali-linux-large kali-linux-default $(cat $W/sim/every.txt)
  umount_all "$R" ;;
esac
echo "TAMAM $1 $(du -shx "$R" | cut -f1) paket=$(chroot "$R" dpkg -l | grep -c ^ii) sorunlu=$(chroot "$R" dpkg -l | grep -cE '^(iU|iF|iH|rF)' || true)"
