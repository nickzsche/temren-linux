"""Form ile giris ve giris sayfasi denetimi (A07)."""
import json, re, secrets, statistics
from urllib.parse import urlencode, urljoin, urlsplit
from ..ortak import Hata, sor
from .aktif import _arindir, benzer
from .gezgin import ayristir
from .istemci import temizle_url
from .pasif import bulgu

def form(ist, url):
    """(adres, alanlar, kullanici alani, parola alani)"""
    y = ist.iste(url, takip=True)
    if not y: raise Hata("Giriş sayfası yanıt vermiyor.")
    for f in ayristir(y.metin).form if y.html else []:
        p = next((k for k, t, _ in f["alan"] if t == "password"), None)
        k = next((k for k, t, _ in f["alan"] if t in ("text", "email", "tel")), None)
        if p and k: return temizle_url(urljoin(y.url, f["adres"] or y.url)), [(a, v) for a, t, v in f["alan"] if t not in ("file", "checkbox", "radio")], k, p
    raise Hata("Sayfada giriş formu bulunamadı. JavaScript ile kuruluyorsa --tarayici ekle ya da oturumu --baslik ile ver.")

def gonder(ist, url, ad, parola, govde=None):
    if govde: return ist.iste(url, "POST", json.dumps(_doldur(json.loads(govde), ad, parola)), {"Content-Type": "application/json"})
    h, alan, k, p = form(ist, url); return ist.iste(h, "POST", urlencode([(a, ad if a == k else parola if a == p else v) for a, v in alan]), {"Referer": url})
def _doldur(b, ad, parola):
    if isinstance(b, dict): return {k: _doldur(v, ad, parola) for k, v in b.items()}
    return ad if b == "%K" else parola if b == "%P" else b

def ac(ist, url, ad, parola):
    y = gonder(ist, url, ad, parola)
    if not y: return False
    if y.b("location"): y = ist.iste(temizle_url(urljoin(y.url, y.b("location"))), takip=True) or y
    return y.durum < 400 and not (y.html and any(t == "password" for f in ayristir(y.metin).form for _, t, _ in f["alan"]) and urlsplit(y.url).path == urlsplit(url).path)

def denetle(ist, url, ad, sayi, govde=None):
    """Kendi hesabinla rastgele yanlis parolalar. Parola tahmini yapmaz."""
    y, l = [], []; yan = lambda a: gonder(ist, url, a, "Yanlis-" + secrets.token_hex(6), govde)
    olmayan = [f"yok{secrets.token_hex(4)}" + ("@" + ad.split("@")[1] if "@" in ad else "") for _ in range(3)]; yok = [z for z in map(yan, olmayan) if z]
    for n in range(sayi):
        z = yan(ad)
        if not z: break
        y.append(z)
        if z.durum in (423, 429) or (n > 1 and z.durum != y[0].durum): break
    if len(y) < 3 or len(yok) < 3: raise Hata("Yeterli yanıt alınamadı.")
    a = lambda z, k: _arindir(z.metin, k, "KULLANICI"); son = y[-1]
    kilit = son.durum in (423, 429) or son.durum != y[0].durum or benzer(a(y[0], ad), a(son, ad)) < .97 or son.sure > max(1.5, 4*statistics.median(z.sure for z in y[:3]))
    if not kilit: l.append(bulgu("giris-sinir", "A07", "yuksek", "Girişte deneme sınırı yok", url, f"Aynı hesapta arka arkaya {len(y)} yanlış parola denendi; engel, yavaşlatma ya da uyarı görülmedi. Parola tahmin saldırısına açık.", "Hesap ve IP başına deneme sınırı, artan bekleme ve ikinci adım doğrulama ekle.", f"{len(y)} deneme, son yanıt HTTP {son.durum}, {son.sure:.2f} sn"))
    ic = [benzer(a(yok[0], olmayan[0]), a(z, k)) for z, k in zip(yok[1:], olmayan[1:])]; dis = benzer(a(yok[0], olmayan[0]), a(y[0], ad))
    if yok[0].durum != y[0].durum or (min(ic) > .985 and dis < .985 and a(y[0], ad) != a(yok[0], olmayan[0])): l.append(bulgu("giris-ad-sizmasi", "A07", "orta", "Giriş yanıtı hesabın var olduğunu belli ediyor", url, "Var olan ve olmayan hesapta farklı yanıt dönüyor; geçerli hesap adları toplanabilir.", "Her iki durumda aynı ileti, durum kodu ve süreyi kullan.", f"Var olan: HTTP {y[0].durum}, {len(y[0].govde)} bayt\nOlmayan: HTTP {yok[0].durum}, {len(yok[0].govde)} bayt"))
    else:
        v, o = statistics.median(z.sure for z in y[:3]), statistics.median(z.sure for z in yok)
        if abs(v - o) > .15 and max(v, o) > 3*min(v, o): l.append(bulgu("giris-ad-suresi", "A07", "dusuk", "Giriş süresi hesabın var olduğunu belli ediyor", url, f"Var olan hesapta {v:.2f} sn, olmayanda {o:.2f} sn.", "Hesap yokken de aynı parola özetleme işini yap.", guven="olası"))
    return l, len(y), kilit
