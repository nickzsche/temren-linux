"""Test projesi: kapsam, bulgu ve kanit kaydi."""
import datetime as dt, hashlib, ipaddress, json, os, re, shutil, socket, tempfile
from pathlib import Path
from .ortak import Hata, bakir, kalin, soluk, sor, tablo, temiz

ONEM = ["kritik", "yuksek", "orta", "dusuk", "bilgi"]
ONEM_AD = {"kritik": "Kritik", "yuksek": "Yüksek", "orta": "Orta", "dusuk": "Düşük", "bilgi": "Bilgi"}
ALAN = re.compile(r"(?=.{1,253}$)([a-z0-9_]([a-z0-9_-]{0,61}[a-z0-9])?\.)*[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")

def kok(): return Path(os.environ.get("TEMREN_PROJELER") or Path.home() / "Projeler")
def _etkin(): return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "temren" / "etkin-proje"

def hedef_coz(m):
    """'10.0.0.0/24' -> ag nesnesi, 'ornek.com' -> kucuk harfli ad. Gecersizse Hata."""
    m = m.strip().lower().rstrip(".")
    try: return ipaddress.ip_network(m, strict=False)
    except ValueError: pass
    if not re.search(r"[a-z]", m.rsplit(".", 1)[-1]) or not ALAN.match(m[2:] if m.startswith("*.") else m): raise Hata(f"Geçersiz hedef: {temiz(m)}")
    return m

def _kapsar(kural, h):
    k = hedef_coz(kural); ag = not isinstance(k, str)
    if ag != (not isinstance(h, str)): return False
    if ag: return k.version == h.version and h.subnet_of(k)
    return h.endswith(k[1:]) if k.startswith("*.") else h == k

def _adresler(ad):
    try: return sorted({x[4][0].split("%")[0] for x in socket.getaddrinfo(ad, None)})
    except (OSError, UnicodeError): return []

class Proje:
    def __init__(s, yol):
        s.yol = Path(yol)
        try: s.b = json.loads((s.yol / "proje.json").read_text("utf-8"))
        except FileNotFoundError: raise Hata(f"Proje bulunamadı: {s.yol.name}") from None
        except ValueError as e: raise Hata(f"{s.yol/'proje.json'} bozuk: {e}") from None
    def yaz(s):
        f, g = tempfile.mkstemp(dir=s.yol, prefix=".proje-")     # yarim kalan yazma eskiyi bozmaz
        with os.fdopen(f, "w", encoding="utf-8") as d: json.dump(s.b, d, ensure_ascii=False, indent=2)
        os.replace(g, s.yol / "proje.json")
    def sure_denetle(s, bugun=None):
        b = s.b.get("bitis")
        if b and (bugun or dt.date.today()) > dt.date.fromisoformat(b): raise Hata(f"Projenin izin süresi {b} tarihinde bitti. Uzatıldıysa: temren proje duzenle --bitis YYYY-AA-GG")
    def denetle(s, metin, coz=_adresler):
        """Hedef kapsamdaysa (hedef, haric tutulacaklar) dondurur, degilse Hata."""
        h = hedef_coz(metin)
        if isinstance(h, str) and h.startswith("*."): raise Hata("Joker ad taranamaz, tek bir ad ver.")
        if not any(_kapsar(k, h) for k in s.b["hedefler"]): raise Hata(f"{temiz(metin)} kapsam dışı. Kapsam: {', '.join(s.b['hedefler']) or 'boş'}")
        for k in s.b["haric"]:
            if _kapsar(k, h): raise Hata(f"{temiz(metin)} hariç tutulanlar arasında ({k}).")
        haric = []
        if isinstance(h, str):
            for ip in coz(h):
                for k in s.b["haric"]:
                    if _kapsar(k, ipaddress.ip_network(ip)): raise Hata(f"{h}, hariç tutulan {ip} adresine çözülüyor ({k}).")
        else:
            for k in s.b["haric"]:
                n = hedef_coz(k)
                if isinstance(n, str):
                    if n.startswith("*."): continue            # komut_tara uyarir
                    ip = coz(n)
                    if not ip: raise Hata(f"Hariç tutulan {n} çözülemedi; yanlışlıkla taranmasın diye durdum. IP adresini de ekle: temren proje duzenle --haric IP")
                    haric += [i for i in ip if ipaddress.ip_address(i) in h]
                elif n.version == h.version and n.subnet_of(h): haric.append(str(n))
        ad = h if isinstance(h, str) else str(h.network_address) if h.num_addresses == 1 else str(h)
        return ad, haric

def etkin():
    e = _etkin()
    if not e.exists(): raise Hata("Seçili proje yok. Yeni proje: temren proje yeni AD --hedef 10.0.0.0/24")
    return Proje(e.read_text("utf-8").strip())

def _tarih(m):
    try: return dt.date.fromisoformat(m).isoformat()
    except ValueError: raise Hata(f"Tarih YYYY-AA-GG biçiminde olmalı: {m}") from None

def _sec(yol):
    e = _etkin(); e.parent.mkdir(parents=True, exist_ok=True); e.write_text(str(yol), "utf-8")

def _yol(ad):
    if not re.fullmatch(r"[\w][\w .-]{0,63}", ad) or ad.endswith("."): raise Hata("Proje adında yalnızca harf, rakam, boşluk, nokta, tire kullan.")
    return kok() / ad

def yeni(ad, hedefler, haric=(), izin="", bitis=None, musteri=""):
    y = _yol(ad)
    if y.exists(): raise Hata(f"{y} zaten var.")
    for h in [*hedefler, *haric]: hedef_coz(h)
    if not hedefler: raise Hata("En az bir --hedef ver.")
    bitis = _tarih(bitis) if bitis else None
    for d in ("tarama", "kanit", "kayit", "rapor"): (y / d).mkdir(parents=True, mode=0o700)
    y.chmod(0o700)
    (y / "notlar.md").write_text(f"# {ad}\n\n", "utf-8")
    p = Proje.__new__(Proje); p.yol = y
    p.b = {"surum": 1, "ad": ad, "musteri": musteri, "izin": izin, "baslangic": dt.date.today().isoformat(), "bitis": bitis, "hedefler": list(hedefler), "haric": list(haric), "bulgular": []}
    p.yaz(); _sec(y); return p

def bulgu_ekle(p, baslik, onem, host="", aciklama="", cozum="", kanit=(), owasp="", anahtar=""):
    if onem not in ONEM: raise Hata(f"Önem şunlardan biri olmalı: {', '.join(ONEM)}")
    kaynak = [Path(k) for k in kanit]
    for k in kaynak:
        if not k.is_file(): raise Hata(f"Kanıt dosyası yok: {k}")
    no = max((b["no"] for b in p.b["bulgular"]), default=0) + 1; dosya = []
    for k in kaynak:
        ad = f"{no:03d}-{re.sub(r'[^\w.-]', '_', k.name)}"; h = p.yol / "kanit" / ad; i = 1
        while h.exists(): h = p.yol / "kanit" / f"{no:03d}-{i}-{re.sub(r'[^\w.-]', '_', k.name)}"; i += 1
        shutil.copyfile(k, h); dosya.append({"dosya": h.name, "sha256": hashlib.sha256(h.read_bytes()).hexdigest()})
    b = {"no": no, "baslik": baslik, "onem": onem, "host": host, "aciklama": aciklama, "cozum": cozum, "kanit": dosya, "owasp": owasp, "anahtar": anahtar, "tarih": dt.datetime.now().isoformat(timespec="seconds")}
    p.b["bulgular"].append(b); p.yaz(); return b

def sirali(p): return sorted(p.b["bulgular"], key=lambda b: (ONEM.index(b["onem"]), b["no"]))

def bilgi(p):
    b = p.b; print(kalin(bakir(b["ad"])), soluk(str(p.yol)))
    for e, k in (("Müşteri", "musteri"), ("İzin", "izin"), ("Başlangıç", "baslangic"), ("Bitiş", "bitis")):
        if b.get(k): print(f"  {e:<10} {b[k]}")
    print(f"  {'Kapsam':<10} {', '.join(b['hedefler'])}")
    if b["haric"]: print(f"  {'Hariç':<10} {', '.join(b['haric'])}")
    print(f"  {'Tarama':<10} {len(list((p.yol/'tarama').glob('*.xml')))}\n  {'Bulgu':<10} {len(b['bulgular'])}")
    if not b.get("izin"): print("  Yazılı izin kaydı yok. Eklemek için: temren proje duzenle --izin \"sözleşme no / dosya\"")

def komut_proje(a):
    if a.is_ == "yeni":
        p = yeni(a.ad, a.hedef, a.haric, a.izin, a.bitis, a.musteri); print("Proje oluşturuldu ve seçildi."); bilgi(p)
    elif a.is_ == "liste":
        try: e = _etkin().read_text("utf-8").strip()
        except OSError: e = ""
        s = []
        for f in sorted(kok().glob("*/proje.json")):
            try: p = Proje(f.parent); s.append(["*" if str(p.yol) == e else "", p.b["ad"], ", ".join(p.b["hedefler"]), p.b.get("bitis") or "-", len(p.b["bulgular"])])
            except Hata as x: s.append(["!", f.parent.name, str(x), "-", "-"])
        tablo(["", "PROJE", "KAPSAM", "BİTİŞ", "BULGU"], s) if s else print("Henüz proje yok.")
    elif a.is_ == "sec": p = Proje(_yol(a.ad)); _sec(p.yol); bilgi(p)
    elif a.is_ == "bilgi": bilgi(etkin())
    elif a.is_ == "duzenle":
        p = etkin()
        for h in [*a.hedef, *a.haric]: hedef_coz(h)
        for h in a.cikar:
            if h not in p.b["hedefler"] + p.b["haric"]: raise Hata(f"{h} listede yok.")
        p.b["hedefler"] = [h for h in p.b["hedefler"] if h not in a.cikar] + [h for h in a.hedef if h not in p.b["hedefler"]]
        p.b["haric"] = [h for h in p.b["haric"] if h not in a.cikar] + [h for h in a.haric if h not in p.b["haric"]]
        for k in ("izin", "musteri"):
            if getattr(a, k): p.b[k] = getattr(a, k)
        if a.bitis: p.b["bitis"] = _tarih(a.bitis)
        p.yaz(); bilgi(p)

def komut_bulgu(a):
    p = etkin()
    if a.is_ == "ekle":
        b = bulgu_ekle(p, a.baslik, a.onem, a.host, a.aciklama, a.cozum, a.kanit, a.owasp); print(f"Bulgu #{b['no']} eklendi ({ONEM_AD[b['onem']]}).")
        for k in b["kanit"]: print(soluk(f"  {k['dosya']}  sha256 {k['sha256']}"))
    elif a.is_ == "liste":
        tablo(["NO", "ÖNEM", "OWASP", "SUNUCU", "KANIT", "BAŞLIK"], [[b["no"], ONEM_AD[b["onem"]], b.get("owasp") or "-", b["host"] or "-", len(b["kanit"]), b["baslik"]] for b in sirali(p)]) if p.b["bulgular"] else print("Henüz bulgu yok.")
    elif a.is_ == "sil":
        b = next((b for b in p.b["bulgular"] if b["no"] == a.no), None)
        if not b: raise Hata(f"#{a.no} numaralı bulgu yok.")
        if a.evet or sor(f"#{b['no']} {b['baslik']} silinsin mi?"):
            p.b["bulgular"].remove(b); p.yaz(); print("Silindi. Kanıt dosyaları kanit/ klasöründe duruyor.")
