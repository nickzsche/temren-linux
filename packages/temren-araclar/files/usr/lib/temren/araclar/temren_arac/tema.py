"""Masaustu temalari: pencere, ikon, duvar kagidi ve terminal renkleri birlikte degisir (XFCE)."""
import glob, os, re
from .ortak import Hata, cikti, kalin, sade, soluk, tablo, var

DUVAR = "/usr/share/backgrounds/temren"
KOYU = "#1b222a;#d8504d;#7fb069;#e0a43a;#6f9fc8;#b58ac7;#5fb0ae;#c3cbd4;#55616d;#f06a62;#98c983;#f2bd5c;#8fbbe0;#cda6dc;#7fcac7;#ffffff"
ACIK = "#22303c;#b3312e;#3f7a32;#9a6a00;#2766a3;#7d4a96;#1f7a78;#5b6975;#44525e;#c9403c;#4c8f3d;#ad7a0a;#2f79c0;#9159ad;#258f8c;#8593a0"
#        anahtar: ad, aciklama, GTK temasi, ikon, vurgu, terminal zemini, yazi, palet, koyu mu
TEMA = {
    "bozkir": ("Bozkır", "Bakır ve antrasit; varsayılan", "Temren-Dark", "Temren", "#e8622a", "#0b0f14", "#dde3e9", KOYU, True),
    "gokboru": ("Gökbörü", "Çelik mavisi gece", "Temren-Gokboru", "Temren-Gokboru", "#4a90c2", "#0a0f15", "#dbe4ec", KOYU, True),
    "ergenekon": ("Ergenekon", "Zümrüt orman", "Temren-Ergenekon", "Temren-Ergenekon", "#3fa36b", "#0a110e", "#dce6e0", KOYU, True),
    "kizilelma": ("Kızılelma", "Kızıl ufuk", "Temren-Kizilelma", "Temren-Kizilelma", "#c8323c", "#120b0c", "#ebdfe0", KOYU, True),
    "tulpar": ("Tulpar", "Mor alacakaranlık", "Temren-Tulpar", "Temren-Tulpar", "#8b5fbf", "#0f0c15", "#e3deec", KOYU, True),
    "ayaz": ("Ayaz", "Açık renk, buz mavisi", "Temren-Ayaz", "Temren-Ayaz", "#2f86b8", "#f4f7fa", "#22303c", ACIK, False),
}

def kurulu(k): return os.path.isdir(f"/usr/share/themes/{TEMA[k][2]}")
def duvarlar(k=None):
    if k == "bozkir": k = "temren"
    return sorted(glob.glob(f"{DUVAR}/{k or '*'}-[0-9]*.jpg"))
def _al(kanal, oz): return (cikti(["xfconf-query", "-c", kanal, "-p", oz]) or "").strip()
def _yaz(kanal, oz, tur, d):
    if cikti(["xfconf-query", "-c", kanal, "-p", oz, "-n", "-t", tur, "-s", d]) is None: raise Hata(f"Ayar yazılamadı: {kanal} {oz}")
def _masa():
    if not var("xfconf-query") or not os.environ.get("DISPLAY"): raise Hata("Tema yalnızca XFCE masaüstü oturumunda değiştirilir (sudo olmadan).")
    if os.geteuid() == 0: raise Hata("Kendi kullanıcınla çalıştır, sudo ile değil.")
def etkin():
    t = _al("xsettings", "/Net/ThemeName"); return next((k for k, v in TEMA.items() if v[2] == t), None)

def duvar_yap(yol):
    yol = os.path.abspath(os.path.expanduser(yol))
    if not os.path.isfile(yol): raise Hata(f"Dosya yok: {yol}")
    p = {x.strip() for x in (cikti(["xfconf-query", "-c", "xfce4-desktop", "-l"]) or "").splitlines() if x.strip().startswith("/backdrop/") and x.strip().endswith("/last-image")}
    ekran = re.findall(r"^(\S+) connected", cikti(["xrandr", "--query"]) or "", re.M)
    for e in ekran: p |= {f"/backdrop/screen0/monitor{e}/workspace{n}/last-image" for n in range(4)}
    if not p: raise Hata("Bağlı ekran bulunamadı.")
    for x in sorted(p): _yaz("xfce4-desktop", x, "string", yol); _yaz("xfce4-desktop", x.replace("last-image", "image-style"), "int", "5")

def uygula(k, duvar=True):
    if not kurulu(k): raise Hata(f"{TEMA[k][0]} kurulu değil: sudo apt install temren-temalar")
    _, _, gtk, ikon, vurgu, zemin, yazi, palet, koyu = TEMA[k]
    _yaz("xsettings", "/Net/ThemeName", "string", gtk); _yaz("xsettings", "/Net/IconThemeName", "string", ikon); _yaz("xfwm4", "/general/theme", "string", gtk); _yaz("xfce4-panel", "/panels/dark-mode", "bool", "true" if koyu else "false")
    for o, v in (("color-background", zemin), ("color-foreground", yazi), ("color-cursor", vurgu), ("color-palette", palet)): _yaz("xfce4-terminal", "/" + o, "string", v)
    for o, v in (("gtk-theme", gtk), ("icon-theme", ikon), ("color-scheme", "prefer-dark" if koyu else "prefer-light")): cikti(["gsettings", "set", "org.gnome.desktop.interface", o, v])
    if duvar and duvarlar(k): duvar_yap(duvarlar(k)[0])

def ikon_temalari():
    s = {}
    for f in glob.glob("/usr/share/icons/*/index.theme") + glob.glob(os.path.expanduser("~/.local/share/icons/*/index.theme")):
        try: m = open(f, encoding="utf-8", errors="replace").read(20000)
        except OSError: continue
        d = re.search(r"^Directories=(.+)", m, re.M)
        if d and d[1].strip() and not re.search(r"^Hidden=true", m, re.M) and os.path.basename(os.path.dirname(f)) not in ("hicolor", "default", "locolor"): s[os.path.basename(os.path.dirname(f))] = f
    return sorted(s, key=str.lower)

def _bul(ad):
    s = sade(ad).replace(" ", ""); k = next((k for k in TEMA if s in (k, sade(TEMA[k][0]))), None)
    if not k: raise Hata(f"'{ad}' diye bir tema yok. Temalar: {', '.join(TEMA)}")
    return k

def komut_tema(a):
    if a.is_ in (None, "liste"):
        e = etkin() if var("xfconf-query") else None
        tablo(["", "TEMA", "ANAHTAR", "DURUM", "AÇIKLAMA"], [["*" if k == e else "", v[0], k, "kurulu" if kurulu(k) else "kurulu değil", v[1]] for k, v in TEMA.items()]); print(soluk("\nDeğiştirmek için: temren tema sec gokboru")); return
    if a.is_ == "sec": k = _bul(a.ad); _masa(); uygula(k, not a.duvarsiz); print(f"Tema: {TEMA[k][0]}")
    elif a.is_ == "duvar":
        l = duvarlar()
        if not a.secim: return tablo(["NO", "DUVAR KÂĞIDI"], [[i, os.path.basename(x)] for i, x in enumerate(l, 1)])
        if a.secim.isdigit() and not 1 <= int(a.secim) <= len(l): raise Hata(f"1 ile {len(l)} arasında bir numara ver.")
        _masa(); y = l[int(a.secim)-1] if a.secim.isdigit() else a.secim; duvar_yap(y); print(f"Duvar kâğıdı: {y}")
    elif a.is_ == "ikon":
        l = ikon_temalari()
        if not a.ad: return print("\n".join(l))
        t = next((x for x in l if x.lower() == a.ad.lower()), None)
        if not t: raise Hata(f"'{a.ad}' ikon teması yok. Liste: temren tema ikon")
        _masa(); _yaz("xsettings", "/Net/IconThemeName", "string", t); print(f"İkonlar: {t}")
