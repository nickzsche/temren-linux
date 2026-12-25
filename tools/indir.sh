# source edilir: indir ADRES SHA256 DOSYA
indir(){ curl -fsSL --retry 3 "$1" -o "$3"; echo "$2  $3" | sha256sum -c - >/dev/null || { echo "OZET UYUSMUYOR: $1"; exit 1; }; }
