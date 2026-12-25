#!/bin/bash
# Bir asamayi calistirir, gunlugu /work/logs altina yazar, gercek cikis kodunu dondurur
b=$(dirname "$0"); s=$1; shift; mkdir -p /work/logs; l=/work/logs/$s${1:+-$(basename "$1")}.log; t=$(date +%s)
bash "$b/$s.sh" "$@" > "$l" 2>&1; rc=$?
echo "[$s $*] rc=$rc sure=$(( $(date +%s)-t ))s"; tail -n 4 "$l"
[ $rc -eq 0 ] || grep -nE '^(E:|dpkg: error|Errors were)|rror|not found' "$l" | tail -15
exit $rc
