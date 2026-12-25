"""Kilit dosyalarindaki surumleri osv.dev uzerinden bilinen aciklarla karsilastirir (A03)."""
import json, os, re, tomllib, urllib.request
from pathlib import Path
from ..ortak import Hata, soluk, sor, tablo
from .pasif import bulgu
ATLA = {"node_modules", ".git", "vendor", ".venv", "venv", "__pycache__", "dist", "build", "site-packages"}
KITAPLIK = {"jquery": "jquery", "jquery-ui": "jquery-ui", "bootstrap": "bootstrap", "angular": "angular", "angularjs": "angular", "lodash": "lodash", "moment": "moment", "vue": "vue", "react": "react", "handlebars": "handlebars", "underscore": "underscore", "dompurify": "dompurify", "axios": "axios", "jquery.validate": "jquery-validation", "marked": "marked", "highcharts": "highcharts", "ckeditor": "ckeditor4", "tinymce": "tinymce"}
_AD = "|".join(sorted(map(re.escape, KITAPLIK), key=len, reverse=True))

def js_surum(url, metin=""):
    """(npm adi, surum) ya da None: dosya adindan, yoldan ya da bastaki aciklamadan."""
    u = url.split("?")[0].lower()
    m = re.search(rf"/({_AD})(?:\.slim|\.bundle|\.min|\.global|\.prod)*[-.@]v?(\d+\.\d+\.\d+)", u) or re.search(rf"/({_AD})/v?(\d+\.\d+\.\d+)/", u) or re.search(rf"/\*!?[\s*]*({_AD})(?:\.js)?(?: core| javascript library)?[\s,-]*v?(\d+\.\d+\.\d+)", metin[:600].lower())
    return (KITAPLIK[m[1]], m[2]) if m else None

def _toml(d, eko): return [(eko, p["name"], p["version"]) for p in tomllib.loads(d.read_text("utf-8")).get("package", []) if "version" in p and (eko != "crates.io" or "source" in p)]
def oku(d):
    """Kilit dosyasi -> ([(ekosistem, ad, surum)], surumu belirsiz sayisi)"""
    ad = d.name
    if ad == "package-lock.json":
        j = json.loads(d.read_text("utf-8")); s = []
        for y, p in j.get("packages", {}).items():
            if y and p.get("version") and not p.get("link"): s.append(("npm", p.get("name") or y.rpartition("node_modules/")[2], p["version"]))
        def in_(b):
            for k, p in (b or {}).items(): s.append(("npm", k, p.get("version", ""))); in_(p.get("dependencies"))
        if not s: in_(j.get("dependencies"))
        return [x for x in s if re.match(r"\d", x[2])], 0
    if ad == "yarn.lock": return [("npm", a, v) for a, v in re.findall(r'^"?(@?[^@\s"]+)@[^\n]*:\n\s+version:?\s+"?([\d][^"\s]*)', d.read_text("utf-8"), re.M)], 0
    if ad in ("poetry.lock", "uv.lock"): return _toml(d, "PyPI"), 0
    if ad == "Cargo.lock": return _toml(d, "crates.io"), 0
    if ad == "composer.lock": j = json.loads(d.read_text("utf-8")); return [("Packagist", p["name"], p["version"].lstrip("v")) for p in j.get("packages", []) + j.get("packages-dev", [])], 0
    if ad == "Gemfile.lock": return [("RubyGems", a, v) for a, v in re.findall(r"^    ([\w.-]+) \((\d[\w.]*)[^)]*\)$", d.read_text("utf-8"), re.M)], 0
    if ad == "go.mod": return [("Go", a, v) for a, v in re.findall(r"^\s*(?:require\s+)?([\w.-]+\.[\w./~-]+)\s+v(\d\S*)", d.read_text("utf-8"), re.M)], 0
    s, belirsiz = [], 0
    for x in d.read_text("utf-8", errors="replace").splitlines():       # requirements*.txt
        x = x.split("#")[0].split(";")[0].strip(); m = re.match(r"([\w.-]+)(?:\[[^\]]*\])?\s*===?\s*(\d[\w.]*)", x)
        if m: s.append(("PyPI", m[1], m[2]))
        elif x and not x.startswith("-"): belirsiz += 1
    return s, belirsiz

def bul(kok):
    kok = Path(kok)
    if kok.is_file(): return [kok]
    if not kok.is_dir(): raise Hata(f"Klasör yok: {kok}")
    s = []
    for y, k, f in os.walk(kok):
        k[:] = [x for x in k if x not in ATLA]; s += [Path(y) / x for x in f if x in ("package-lock.json", "yarn.lock", "poetry.lock", "uv.lock", "Cargo.lock", "composer.lock", "Gemfile.lock", "go.mod") or re.fullmatch(r"requirements[\w.-]*\.txt", x)]
    return sorted(s)

def _osv(yol, veri=None):
    i = urllib.request.Request("https://api.osv.dev/v1/" + yol, json.dumps(veri).encode() if veri is not None else None, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(i, timeout=30) as r: return json.load(r)
    except (OSError, ValueError) as e: raise Hata(f"osv.dev'e ulaşılamadı: {e}") from None

def sorgula(paketler):
    """{(eko, ad, surum): [{"id","onem","ozet","duzeltme"}]}"""
    p = sorted(set(paketler)); acik = {}; ayrinti = {}
    for i in range(0, len(p), 500):
        bekleyen = [(x, None) for x in p[i:i+500]]
        while bekleyen:
            r = _osv("querybatch", {"queries": [{"package": {"ecosystem": e, "name": a}, "version": v, **({"page_token": t} if t else {})} for (e, a, v), t in bekleyen]})["results"]; sonra = []
            for (x, _), c in zip(bekleyen, r):
                for z in c.get("vulns", []): acik.setdefault(x, []).append(z["id"])
                if c.get("next_page_token"): sonra.append((x, c["next_page_token"]))
            bekleyen = sonra
    for i in {i for v in acik.values() for i in v}: ayrinti[i] = _osv("vulns/" + i)
    s = {}
    for (e, a, v), idler in acik.items():
        gorulen = set()
        for i in idler:
            d = ayrinti[i]; ad = {i, *d.get("aliases", [])}
            if d.get("withdrawn") or ad & gorulen: continue
            gorulen |= ad; duz = sorted({o["fixed"] for x in d.get("affected", []) if x.get("package", {}).get("name", "").lower() == a.lower() for r in x.get("ranges", []) if r.get("type") != "GIT" for o in r.get("events", []) if "fixed" in o}, key=_sira)
            o = str(d.get("database_specific", {}).get("severity", "")).upper()
            s.setdefault((e, a, v), []).append({"id": next((x for x in sorted(ad) if x.startswith("CVE-")), i), "onem": {"CRITICAL": "kritik", "HIGH": "yuksek", "MODERATE": "orta", "MEDIUM": "orta", "LOW": "dusuk"}.get(o, "orta"), "ozet": d.get("summary") or d.get("details", "")[:160], "duzeltme": next((x for x in duz if _sira(x) > _sira(v)), "")})
    return s
def _sira(v): return [int(x) for x in re.findall(r"\d+", v)[:4]]

SIRA = ["kritik", "yuksek", "orta", "dusuk"]
def bulgular(acik, yer):
    for (e, a, v), z in sorted(acik.items()):
        z.sort(key=lambda x: SIRA.index(x["onem"])); en = max((x["duzeltme"] for x in z if x["duzeltme"]), key=_sira, default="")
        yield bulgu("bagimlilik", "A03", z[0]["onem"], f"Bilinen açığı olan bileşen: {a} {v}", yer, f"{len(z)} bilinen açık.", f"En az {en} sürümüne yükselt." if en else "Yayımlanmış düzeltme görünmüyor; bileşeni değiştir ya da etkisini sınırla.", "\n".join(f"{x['id']} ({x['onem']}) {x['ozet']}" for x in z[:25]), f"{e}:{a}")

def komut(a):
    d = bul(a.klasor)
    if not d: raise Hata("Kilit dosyası bulunamadı (package-lock.json, yarn.lock, requirements.txt, poetry.lock, uv.lock, Cargo.lock, composer.lock, Gemfile.lock, go.mod).")
    p, top = {}, 0
    for f in d:
        try: x, b = oku(f)
        except (ValueError, KeyError, OSError, TypeError, AttributeError): print(f"Okunamadı: {f}"); continue
        top += b; p[f] = x; print(soluk(f"{f}: {len(x)} paket" + (f", {b} satırda kesin sürüm yok (denetlenmedi)" if b else "")))
    hepsi = {y for x in p.values() for y in x}
    if not hepsi: raise Hata("Sürümü belli paket yok.")
    if not a.evet and not sor(f"{len(hepsi)} paketin adı ve sürümü osv.dev'e gönderilecek (kod gönderilmez). Devam?"): return 0
    acik = sorgula(hepsi); b = []
    for f, x in p.items(): b += bulgular({k: v for k, v in acik.items() if k in set(x)}, str(f))
    if b: tablo(["ÖNEM", "PAKET", "SÜRÜM", "AÇIK", "ÇÖZÜM"], [[x["onem"], x["param"].partition(":")[2], x["baslik"].split()[-1], x["kanit"].split()[0] + (f" +{x['kanit'].count(chr(10))}" if "\n" in x["kanit"] else ""), x["cozum"]] for x in sorted(b, key=lambda x: SIRA.index(x["onem"]))])
    print(f"\n{len(hepsi)} pakette bilinen açığı olan {len(acik)} paket."); return b
