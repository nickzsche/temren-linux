#!/bin/bash
# Derleme gereksinimlerini kurar, butun paketleri derler (Debian 13, root). Kullanim: build-all.sh CIKTI
set -euo pipefail
b=$(cd "$(dirname "$0")" && pwd); P=$b/../packages
dep=$(cat "$P"/*/build-depends | tr '\n' ' '); miss=$(for p in $dep; do dpkg -s "$p" >/dev/null 2>&1 || echo "$p"; done)
if [ -n "$miss" ]; then apt-get update -qq; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends $miss >/dev/null; fi
for d in "$P"/*/; do bash "$b/build-package.sh" "$(basename "$d")" "$1"; done
