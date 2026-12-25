W=/work; P=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd); VER=2026.4.1
list(){ sed 's/#.*//' "$1" | tr -d '\r' | xargs -n1; }
mount_all(){ mkdir -p "${DEBS:=$W/debs}/partial"; mount -t proc proc "$1/proc"; mount -t sysfs -o ro sys "$1/sys"; mount -t devtmpfs dev "$1/dev" 2>/dev/null || mount --bind /dev "$1/dev"
  mount -t devpts devpts "$1/dev/pts" -o gid=5,mode=620; mount -t tmpfs run "$1/run"; mkdir -p "$1/var/cache/apt/archives"; mount --bind "$DEBS" "$1/var/cache/apt/archives"; cp -L /etc/resolv.conf "$1/etc/resolv.conf.build"; rm -f "$1/etc/resolv.conf"; mv "$1/etc/resolv.conf.build" "$1/etc/resolv.conf"; }
umount_all(){ { grep " $1/" /proc/mounts || true; } | awk '{print $2}' | sort -r | while read -r m; do umount -l "$m"; done; if grep -q " $1/" /proc/mounts; then echo "HATA: bagli kaldi: $1"; return 1; fi; }
in_apt(){ local r=$1; shift; chroot "$r" apt-get -y -q -o Dpkg::Use-Pty=0 -o APT::Sandbox::User=root -o Dpkg::Options::=--force-confnew -o Acquire::Retries=5 --no-install-recommends install "$@"; }
