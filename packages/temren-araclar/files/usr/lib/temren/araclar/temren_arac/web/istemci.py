"""Kapsam denetimli, hizi sinirli HTTP istemcisi. Kapsam disina yonlendirme izlenmez."""
import http.client, re, ssl, time
from urllib.parse import quote, urljoin, urlsplit
from ..ortak import Hata

ENCOK = 2 << 20
class Yanit:
    def __init__(s, durum, basliklar, govde, sure, url, istek): s.durum, s.basliklar, s.govde, s.sure, s.url, s.istek = durum, basliklar, govde, sure, url, istek
    def b(s, ad, yok=""): return next((v for k, v in s.basliklar if k.lower() == ad.lower()), yok)
    def hepsi(s, ad): return [v for k, v in s.basliklar if k.lower() == ad.lower()]
    @property
    def metin(s):
        m = re.search(r"charset=([\w-]+)", s.b("content-type"))
        try: return s.govde.decode(m[1] if m else "utf-8", "replace")
        except LookupError: return s.govde.decode("utf-8", "replace")
    @property
    def html(s): return "html" in s.b("content-type").lower() or (not s.b("content-type") and b"<html" in s.govde[:2000].lower())

def temizle_url(u):
    """Parcayi atar, gecersiz karakterleri kodlar. http/https degilse None."""
    try: p = urlsplit(u.strip()); p.port
    except ValueError: return None
    if p.scheme not in ("http", "https") or not p.hostname: return None
    q = lambda m, g: quote(m, safe=g + "%")
    return f"{p.scheme}://{p.netloc.rpartition('@')[2].lower()}{q(p.path or '/', '/:@!$&()*+,;=~.-_[]')}" + (f"?{q(p.query, '/:@!$&()*+,;=~.-_[]?')}" if p.query else "")

class Istemci:
    def __init__(s, proje, hiz=10, basliklar=(), vekil=None, ajan="temren-web", encok_istek=5000, bekle=12):
        s.proje, s.aralik, s.ek, s.ajan, s.encok, s.bekle = proje, 1/max(hiz, .1), list(basliklar), ajan, encok_istek, bekle
        s.giris_yolu, s.iyi, s.kapali, s.canli = None, set(), set(), None; s.vekil = urlsplit(vekil if "//" in vekil else "http://" + vekil) if vekil else None
        s.cerez, s.izin, s.sayi, s.hata, s.son, s.ana, s.taban, s.sakinca, s.yenile, s.yenileme = {}, {}, 0, 0, 0, None, None, set(), None, 0
        s.tls = ssl._create_unverified_context(); s.tls.set_ciphers("ALL:@SECLEVEL=0")    # sertifika sorunlari ayrica raporlanir
    def izinli(s, host):
        if host not in s.izin:
            try: s.proje.denetle(host); s.izin[host] = None
            except Hata as e: s.izin[host] = str(e)
        if s.izin[host]: raise Hata(s.izin[host])
    def nefes(s):
        """Hiz ve istek siniri."""
        if s.sayi >= s.encok: raise Hata(f"İstek sınırına ulaşıldı ({s.encok}).")
        d = s.son + s.aralik - time.monotonic()
        if d > 0: time.sleep(d)
        s.sayi += 1; s.son = time.monotonic()
    def iste(s, url, *a, oturum=True, **k):
        """Oturum duserse bir kez yeniden giris yapip istegi tekrarlar."""
        y = s._iste(url, *a, oturum=oturum, **k); yol = urlsplit(url).path
        if y and oturum and s.yenile and not s.dustu(y):
            s.iyi.add(yol); s.canli = s.canli or url
        elif y and oturum and s.yenile and s.yenileme < 5 and s._gercek(yol):
            f, s.yenile = s.yenile, None; s.yenileme += 1
            try: ok = f()
            finally: s.yenile = f
            if ok: return s._iste(url, *a, oturum=oturum, **k)
        return y
    def _gercek(s, yol):
        """Yetkisiz yanit oturumun dustugunu mu gosteriyor, yoksa sayfa zaten mi kapali?"""
        if yol in s.iyi: return True
        if yol in s.kapali or not s.canli: return False
        s.kapali.add(yol); y = s._iste(s.canli); return bool(y and s.dustu(y))
    def dustu(s, y): return y.durum == 401 or (y.durum in (301, 302, 303, 307) and urlsplit(urljoin(y.url, y.b("location"))).path == s.giris_yolu and urlsplit(y.url).path != s.giris_yolu)
    def _iste(s, url, yontem="GET", govde=None, ek=None, takip=False, bekle=None, oturum=True):
        """Yanit ya da baglanti hatasinda None. Kapsam disi hedefte Hata."""
        for _ in range(6):
            y = s._tek(url, yontem, govde, ek or {}, bekle or s.bekle, oturum)
            if not (takip and y and y.durum in (301, 302, 303, 307, 308) and y.b("location")): return y
            yeni = temizle_url(urljoin(url, y.b("location")))
            if not yeni: return y
            try: s.izinli(urlsplit(yeni).hostname)
            except Hata: return y
            url = yeni
            if y.durum in (301, 302, 303): yontem, govde = "GET", None
        return y
    def _tek(s, url, yontem, govde, ek, bekle, oturum):
        p = urlsplit(url); s.izinli(p.hostname)
        s.nefes()
        port = p.port or (443 if p.scheme == "https" else 80); yol = (p.path or "/") + (f"?{p.query}" if p.query else "")
        b = {"User-Agent": s.ajan, "Accept": "*/*", "Accept-Encoding": "identity", "Connection": "close"}
        if oturum and p.hostname == s.ana:         # kullanicinin oturumu yalnizca asil hedefe gider
            for k, v in s.ek: b[k] = v
        c = dict(s.cerez.get(p.hostname, {})) if oturum else {}
        elle = {x.split("=", 1)[0].strip() for x in b.get("Cookie", "").split(";")}
        c = "; ".join([x for x in [b.get("Cookie", "")] if x] + [f"{k}={v}" for k, v in c.items() if k not in elle])
        if c: b["Cookie"] = c
        if govde is not None: b["Content-Type"] = "application/x-www-form-urlencoded"
        b.update(ek); t = time.monotonic()
        try:
            if s.vekil:
                if p.scheme == "https": bag = _tunel(s, p.hostname, port, bekle)
                else: bag = http.client.HTTPConnection(s.vekil.hostname, s.vekil.port or 8080, timeout=bekle); yol = url
            else: bag = http.client.HTTPSConnection(p.hostname, port, timeout=bekle, context=s.tls) if p.scheme == "https" else http.client.HTTPConnection(p.hostname, port, timeout=bekle)
            b.setdefault("Host", p.netloc)
            bag.request(yontem, yol, body=govde.encode() if isinstance(govde, str) else govde, headers=b); r = bag.getresponse(); g = r.read(ENCOK)
            y = Yanit(r.status, r.getheaders(), g, time.monotonic() - t, url, f"{yontem} {url}" + (f"\n\n{govde}" if govde else "")); bag.close()
        except (OSError, http.client.HTTPException, ValueError):
            s.hata += 1
            if s.hata >= 15: raise Hata("Hedef üst üste 15 isteğe yanıt vermedi, durduruldu.") from None
            return None
        s.hata = 0
        if oturum:
            for x in y.hepsi("set-cookie"):
                k, _, v = x.split(";", 1)[0].partition("="); s.cerez.setdefault(p.hostname, {})[k.strip()] = v.strip()
        if y.durum == 429:
            s.aralik = min(s.aralik*2, 5); ra = y.b("retry-after"); time.sleep(min(int(ra) if ra.isdigit() else 3, 30))
        return y

def _tunel(s, host, port, bekle):
    """HTTP vekili uzerinden TLS (CONNECT)."""
    bag = http.client.HTTPConnection(s.vekil.hostname, s.vekil.port or 8080, timeout=bekle); bag.set_tunnel(host, port); bag.connect()
    bag.sock = s.tls.wrap_socket(bag.sock, server_hostname=host); return bag
