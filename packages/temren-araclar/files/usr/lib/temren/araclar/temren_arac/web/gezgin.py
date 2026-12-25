"""Sayfalari gezer; baglanti, form, betik ve parametre noktalarini toplar."""
import re
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit
from .istemci import temizle_url

# Oturumu kapatan ya da veri silen adresler hic istenmez
SAKINCALI = re.compile(r"(?<![a-z])(log-?_?out|log-?_?off|sign-?_?out|cikis|oturumu?-?kapat|delete|remove|destroy|sil|kaldir|drop|truncate|reset|uninstall|unsubscribe|shutdown|restart|setup|install)(?![a-z])", re.I)
DURAGAN = re.compile(r"\.(png|jpe?g|gif|svg|ico|webp|css|woff2?|ttf|eot|mp[34]|webm|pdf|zip|gz|iso|exe|dmg|deb)$", re.I)
JSYOL = re.compile(r"""["'`](/?(?:api|rest|graphql|v\d+|ajax|service)/[\w/.\-]*(?:\?[\w=&%.\-]*)?)["'`]""")

class Ayrac(HTMLParser):
    def __init__(s): super().__init__(convert_charrefs=True); s.bag, s.form, s.betik, s.f, s.taban = [], [], [], None, None
    def handle_starttag(s, t, a):
        a = {k: v or "" for k, v in a}
        if t == "base" and a.get("href"): s.taban = a["href"]
        elif t in ("a", "area") and a.get("href"): s.bag.append(a["href"])
        elif t in ("iframe", "frame") and a.get("src"): s.bag.append(a["src"])
        elif t == "script" and a.get("src"): s.betik.append((a["src"], a.get("integrity", "")))
        elif t == "form": s.f = {"yontem": a.get("method", "get").upper(), "adres": a.get("action", ""), "alan": []}; s.form.append(s.f)
        elif t in ("input", "textarea", "select", "button") and s.f is not None and a.get("name"): s.f["alan"].append((a["name"], a.get("type", "text").lower() if t in ("input", "button") else t, a.get("value", "")))
    def handle_endtag(s, t):
        if t == "form": s.f = None

def ayristir(metin):
    a = Ayrac()
    try: a.feed(metin); a.close()
    except (AssertionError, ValueError): pass      # bozuk isaretleme
    return a

def bicim(url):
    """Ayni sayfanin farkli degerli hallerini tek sayar."""
    p = urlsplit(url); return p.netloc, re.sub(r"/\d+(?=/|$)", "/N", p.path), tuple(sorted({k for k, _ in parse_qsl(p.query, keep_blank_values=True)}))

def deger(ad, tur, v):
    if v: return v
    a = ad.lower()
    return "deneme@example.com" if tur == "email" or "mail" in a else "127.0.0.1" if re.search(r"(^|_)ip|host|addr", a) else "http://127.0.0.1/" if tur == "url" else "Deneme123!" if tur == "password" else "1" if tur in ("number", "range") or a.endswith("id") else "deneme"

class Nokta:
    """Denenecek bir parametre kumesi: adres + yontem + alanlar."""
    def __init__(s, url, yontem, alan, kaynak): s.url, s.yontem, s.alan, s.kaynak = url, yontem, alan, kaynak
    def anahtar(s): return s.yontem, *bicim(s.url)[:2], tuple(sorted(k for k, _ in s.alan))
    def istek(s, i=None, v=None):
        """i numarali alanin degeri v ile degistirilmis istek argumanlari."""
        a = urlencode([(k, v if j == i else x) for j, (k, x) in enumerate(s.alan)])
        return {"url": s.url + ("?" + a if a else "")} if s.yontem == "GET" else {"url": s.url, "yontem": "POST", "govde": a}

class Gezgin:
    def __init__(s, ist, baslangic, encok=100): s.i, s.kuyruk, s.encok, s.host = ist, [baslangic], encok, urlsplit(baslangic).netloc; s.gorulen, s.sayfa, s.nokta, s.betik, s.form, s.atlanan = {bicim(baslangic)}, [], {}, {}, [], set()
    def ekle(s, u):
        u = temizle_url(u)
        if not u or urlsplit(u).netloc != s.host: return
        p = urlsplit(u)
        if SAKINCALI.search(p.path + "?" + p.query): s.atlanan.add(u); return
        q = parse_qsl(p.query, keep_blank_values=True)
        if q: n = Nokta(u.split("?")[0], "GET", q, u); s.nokta.setdefault(n.anahtar(), n)
        if DURAGAN.search(p.path) or bicim(u) in s.gorulen: return
        s.gorulen.add(bicim(u)); s.kuyruk.append(u)
    def gez(s, bildir=lambda *_: None):
        while s.kuyruk and len(s.sayfa) < s.encok:
            u = s.kuyruk.pop(0); y = s.i.iste(u, takip=True)
            if not y: continue
            if urlsplit(y.url).netloc != s.host:
                if s.sayfa: continue
                s.host = urlsplit(y.url).netloc       # ilk adres (kapsam icinde) baska ada yonlendi
            s.gorulen.add(bicim(y.url)); s.sayfa.append(y); bildir(len(s.sayfa), len(s.kuyruk), y)
            if y.b("location"): s.ekle(urljoin(y.url, y.b("location")))
            if y.html:
                a = ayristir(y.metin); t = urljoin(y.url, a.taban) if a.taban else y.url; y.ayrac = a
                for b in a.bag: s.ekle(urljoin(t, b))
                for src, sri in a.betik:
                    v = temizle_url(urljoin(t, src))
                    if v: s.betik.setdefault(v, (sri, y.url)); (urlsplit(v).netloc == s.host) and s.ekle(v)
                for f in a.form:
                    h = temizle_url(urljoin(t, f["adres"] or y.url))
                    if not h or urlsplit(h).netloc != s.host: continue
                    s.form.append((y, h, f))
                    if SAKINCALI.search(h) or any(SAKINCALI.search(k) for k, _, _ in f["alan"]): s.atlanan.add(h); continue
                    alan = [(k, deger(k, tur, v)) for k, tur, v in f["alan"] if tur != "file"]
                    if alan: n = Nokta(h.split("?")[0] if f["yontem"] != "POST" else h, "POST" if f["yontem"] == "POST" else "GET", alan, y.url); s.nokta.setdefault(n.anahtar(), n)
            elif "javascript" in y.b("content-type"):
                for m in list(dict.fromkeys(JSYOL.findall(y.metin)))[:200]: s.ekle(urljoin(f"{urlsplit(y.url).scheme}://{s.host}/", m))
        return s
