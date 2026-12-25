"""Kapsam denetimli nmap taramasi, sonuclar ve iki tarama arasindaki fark."""
import datetime as dt, re, subprocess, xml.etree.ElementTree as E
from .ortak import Hata, calistir, kalin, soluk, tablo, var, yetkili
from .proje import etkin

PROFIL = {"hizli": ["-sT", "-sV", "--version-light", "-F"], "normal": ["-sT", "-sV", "-sC"], "tam": ["-sT", "-sV", "-sC", "-p-"], "udp": ["-sU", "-sV", "--version-light", "--top-ports", "50"]}

def komut_kur(hedef, haric, profil, dosya):
    k = ["nmap", *PROFIL[profil], "-T4" if profil != "tam" else "-T3", "--stats-every", "30s"]
    if ":" in hedef: k.append("-6")
    if haric: k += ["--exclude", ",".join(haric)]
    return k + ["-oX", str(dosya) + ".xml", "-oN", str(dosya) + ".txt", "--", hedef]

def oku(yol):
    """nmap XML -> {adres: {"ad": str, "port": {(proto, port): "servis surum"}}}; yalnizca acik portlar."""
    try: r = E.parse(yol).getroot()
    except (E.ParseError, OSError): raise Hata(f"{yol.name} okunamadı; tarama yarıda kalmış olabilir.") from None
    s = {}
    for h in r.iter("host"):
        d, ad = h.find("status"), h.find("address")
        if ad is None or (d is not None and d.get("state") != "up"): continue
        n = h.find("hostnames/hostname"); pt = {}
        for p in h.iter("port"):
            if (p.find("state").get("state") if p.find("state") is not None else "") != "open": continue
            v = p.find("service")
            pt[(p.get("protocol"), int(p.get("portid")))] = " ".join(filter(None, (v.get(x) for x in ("name", "product", "version")))) if v is not None else ""
        s[ad.get("addr")] = {"ad": n.get("name") if n is not None else "", "port": pt}
    return s

def dosyalar(p): return sorted((p.yol / "tarama").glob("*.xml"), key=lambda f: f.stat().st_mtime)

def birlesik(p):
    """Butun taramalardaki acik portlar; ayni portta yeni tarama gecerli. Bozuk dosyalar ayrica doner."""
    s, bozuk = {}, []
    for f in dosyalar(p):
        try: o = oku(f)
        except Hata: bozuk.append(f.name); continue
        for a, h in o.items():
            x = s.setdefault(a, {"ad": "", "port": {}}); x["ad"] = h["ad"] or x["ad"]; x["port"].update(h["port"])
    return s, bozuk

def fark(eski, yeni):
    duz = lambda s: {(a, *pp): v for a, h in s.items() for pp, v in h["port"].items()}
    e, y = duz(eski), duz(yeni)
    return sorted([("+", *k, v) for k, v in y.items() if k not in e] + [("-", *k, v) for k, v in e.items() if k not in y] + [("~", *k, f"{e[k]} → {v}") for k, v in y.items() if k in e and e[k] != v], key=lambda t: t[1:4])

def _yaz(s):
    satir = [[a, h["ad"] or "-", f"{n}/{pr}", v or "-"] for a, h in s.items() for (pr, n), v in sorted(h["port"].items(), key=lambda t: t[0][::-1])]
    tablo(["ADRES", "AD", "PORT", "SERVİS"], satir) if satir else print("Açık port görünmüyor.")

def komut_tara(a):
    p = etkin(); p.sure_denetle()
    if not var("nmap"): raise Hata("nmap kurulu değil: sudo apt install nmap")
    isler = [(*p.denetle(h), h) for h in (a.hedef or [h for h in p.b["hedefler"] if not h.startswith("*.")])]   # hepsi once denetlenir
    if not isler: raise Hata("Taranacak tek bir hedef yok; joker ad için adı kendin ver.")
    joker = [k for k in p.b["haric"] if k.startswith("*.")]
    if joker and any("/" in i[0] for i in isler): print(f"Uyarı: {', '.join(joker)} bir ağ taramasında ayıklanamaz; bu sunucuların IP adreslerini de --haric ile ekle.")
    kod = 0
    for hedef, haric, _ in isler:
        ad = f"{dt.datetime.now():%Y%m%d-%H%M%S}-{a.profil}-{re.sub(r'[^\w.-]', '_', hedef)}"; f = p.yol / "tarama" / ad
        k = komut_kur(hedef, haric, a.profil, f)
        if a.goster: print(" ".join(k)); continue
        for u in (".xml", ".txt"): (p.yol / "tarama" / (ad + u)).touch()      # sudo ile de kullaniciya ait kalsin
        print(kalin(f"{hedef} taranıyor ({a.profil})")); r = calistir(yetkili(k) if a.profil == "udp" else k)
        if r: kod = 1; print(f"nmap {r} koduyla bitti."); continue
        _yaz(oku(p.yol / "tarama" / (ad + ".xml")))
    return kod

def komut_sonuc(a):
    p = etkin()
    if a.fark:
        d = dosyalar(p); son = d[-1].name if d else ""
        ayni = [f for f in d if f.name[15:] == son[15:]]       # ayni profil ve hedef
        if len(ayni) < 2: raise Hata("Karşılaştırmak için aynı hedefte, aynı profille iki tarama gerekli.")
        e, y = ayni[-2], ayni[-1]; print(soluk(f"{e.stem}  →  {y.stem}")); f = fark(oku(e), oku(y))
        return tablo(["", "ADRES", "PORT", "SERVİS"], [[i, ad, f"{n}/{pr}", v or "-"] for i, ad, pr, n, v in f]) if f else print("Fark yok.")
    if not dosyalar(p): raise Hata("Henüz tarama yok: temren tara")
    s, bozuk = birlesik(p); _yaz(s)
    if bozuk: print(soluk("Okunamayan taramalar: " + ", ".join(bozuk)))

def komut_kayit(a):
    p = etkin(); f = p.yol / "kayit" / f"{dt.datetime.now():%Y%m%d-%H%M%S}.log"
    print(f"Oturum kaydediliyor: {f}\nBitirmek için: exit")
    return calistir(["script", "-q", "-f", "-O", str(f), "-T", str(f.with_suffix(".sure"))])
