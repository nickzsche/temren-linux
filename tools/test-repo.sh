#!/bin/bash
# Temiz bir Kali konteynerinde (root) depoyu ekler, kurar, kaldirir. Kullanim: test-repo.sh URL
set -euxo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq; apt-get install -y -qq --no-install-recommends curl ca-certificates >/dev/null
curl -fsSLo /tmp/k.deb "$1/temren-archive-keyring.deb"; dpkg -i /tmp/k.deb
[ -z "${LOCAL:-}" ] || sed -i "s#^URIs:.*#URIs: $1#" /etc/apt/sources.list.d/temren.sources
apt-get update 2>&1 | tee /tmp/u; ! grep -qE '^(W|E|Err)' /tmp/u
apt-get install -y -qq --no-install-recommends temren-desktop temren-volatility3 temren-temalar temren-ek-araclar >/dev/null
for x in 'gau --version' 'x8 --version' 'capa --version' 'floss --version' 'interactsh-client -version'; do $x >/dev/null 2>&1 || { echo "calismadi: $x"; exit 1; }; done; hayabusa help | grep -q Hayabusa; [ -s /usr/share/temren/cyberchef/index.html ]; [ -s /usr/share/themes/Temren-Ayaz/gtk-3.0/gtk.css ]
temren ara nmap | grep -q nmap; { temren tamamla --goster || true; } 2>&1 | tee /tmp/tt; grep -q 'Diskte:' /tmp/tt; temren web jwt eyJhbGciOiJub25lIn0.eyJhIjoxfQ. | grep -q İmzasız; temren denetle >/dev/null; python3 -c "import sys; sys.path.insert(0, \"/usr/lib/temren/araclar\"); import temren_arac.merkez"
. /etc/os-release; [ "$ID" = temren ]; vol -h >/dev/null; volshell -h >/dev/null
[ -s /usr/share/themes/Temren-Dark/gtk-3.0/gtk.css ]; [ -s /usr/share/grub/themes/temren/inter20.pf2 ]; [ -e /etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml ]
if grep -rs path-exclude=/usr/lib /etc/dpkg/dpkg.cfg.d/; then exit 1; fi
dpkg --verify temren-artwork temren-settings temren-volatility3 temren-archive-keyring
apt-get install -y -qq --reinstall base-files >/dev/null; grep -q ^ID=temren /usr/lib/os-release   # Kali guncellemesi kimligi bozmamali
apt-get purge -y -qq temren-desktop temren-settings temren-volatility3 temren-ek-araclar >/dev/null
. /etc/os-release; [ "$ID" = kali ]; [ ! -e /usr/lib/temren/volatility3 ]; echo "DEPO TESTI GECTI"
