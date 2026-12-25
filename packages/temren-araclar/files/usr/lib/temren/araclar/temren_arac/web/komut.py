"""temren web ... komutlari."""
import datetime as dt, json, os, re, secrets, sys, tempfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from ..ortak import Hata, kalin, renk, soluk, tablo, temiz
from ..proje import ONEM, ONEM_AD, bulgu_ekle, etkin
from . import bagimlilik, jwt, pasif
from .aktif import Denetci, GeriCagri, _arindir, benzer
from .gezgin import Gezgin
from .istemci import Istemci, temizle_url
from .kurallar import DURUM, ELLE, OTO, OWASP

RENK = {"kritik": "97;41", "yuksek": "31;1", "orta": "33;1", "dusuk": "36", "bilgi": "2"}

def _baslik(l):
    s = []
    for x in l or []:
        if x.startswith("@"):
            try: x = Path(x[1:]).expanduser().read_text("utf-8").strip()
            except OSError as e: raise Hata(f"{x[1:]} okunamadı: {e.strerror}") from None
        for y in x.splitlines():
            k, a, v = y.partition(":")
            if not a or not re.fullmatch(r"[\w-]+", k.strip()): raise Hata("Başlık 'Ad: değer' biçiminde olmalı.")
            s.append((k.strip(), v.strip()))
    return s

def _url(u):
    r = temizle_url(u if "://" in u else "https://" + u)
    if not r: raise Hata(f"Geçersiz adres: {temiz(u)}")
    return r

def tekle(l):
    """Ayni sorunun sayfa sayfa tekrarini birlestirir."""
    s = {}
    for b in l:
        yer = urlsplit(b["url"]); site = b["kural"] in ("baslik-eksik", "surum-sizmasi", "cerez", "sri", "cors", "http", "eski-tls", "hata-izi", "hata-500", "csrf") or b["kural"].startswith("jwt-")
        k = "|".join((b["kural"], yer.netloc, "" if site else yer.path, "" if b["kural"] in ("hata-izi", "hata-500") else b.get("param", ""), b["baslik"] if b["kural"] in ("eski-tls", "bagimlilik", "hata-izi") else ""))
        if k in s: s[k].setdefault("diger", set()).add(b["url"] + (f" [{b['param']}]" if b.get("param") else ""))
        else: s[k] = {**b, "anahtar": k}
    for b in s.values(): b["diger"] = sorted(b.get("diger", set()) - {b["url"]})[:20]
    return sorted(s.values(), key=lambda b: (ONEM.index(b["onem"]), b["owasp"], b["url"]))

def yazdir(l):
    for b in l:
        print(f"{renk(' ' + ONEM_AD[b['onem']] + ' ', RENK[b['onem']])} {b['owasp']}  {kalin(temiz(b['baslik']))}" + (soluk(f"  [{b['param']}]") if b.get("param") else "") + (soluk("  (olası, elle doğrula)") if b["guven"] != "kesin" else ""))
        print(f"        {temiz(b['url'])[:160]}" + (soluk(f"  +{len(b['diger'])} yer") if b.get("diger") else ""))

def kaydet(p, l):
    var = {b.get("anahtar") for b in p.b["bulgular"]}; n = 0
    for b in l:
        if b["onem"] == "bilgi" or b["anahtar"] in var: continue
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / f"{re.sub(r'[^\w-]', '_', b['kural'])}.txt"; f.write_text(f"{b['url']}\nParametre: {b.get('param') or '-'}\n\n{b['kanit']}\n" + ("\nDiğer sayfalar:\n" + "\n".join(b["diger"]) if b.get("diger") else ""), "utf-8")
            bulgu_ekle(p, b["baslik"] + (f" ({b['param']})" if b.get("param") and b["kural"] != "bagimlilik" else ""), b["onem"], b["url"], b["aciklama"] + ("" if b["guven"] == "kesin" else "\nOtomatik denetim emin değil, elle doğrulanmalı."), b["cozum"], [f], owasp=b["owasp"], anahtar=b["anahtar"])
        n += 1
    print(f"{n} yeni bulgu projeye eklendi." if n else "Projeye eklenecek yeni bulgu yok.")

def tara(a):
    p = etkin(); p.sure_denetle(); u = _url(a.adres); kod = secrets.token_hex(3); ist = Istemci(p, a.hiz, _baslik(a.baslik), a.vekil, f"temren-web/1.1 ({kod})", a.istek)
    ist.izinli(urlsplit(u).hostname); ist.ana = urlsplit(u).hostname; yanitsiz = []; bas = dt.datetime.now(); tty = sys.stderr.isatty(); l, kesildi = [], None
    geri = GeriCagri(a.geri_cagri) if a.geri_cagri and a.aktif else None
    if a.geri_cagri and not a.aktif: raise Hata("--geri-cagri, --aktif ile birlikte kullanılır.")
    if (a.form or a.zaman) and not a.aktif: raise Hata("--form ve --zaman, --aktif ile birlikte kullanılır.")
    def durum(m):
        if tty: print(f"\r\033[K{m[:110]}", end="", file=sys.stderr, flush=True)
    ilk = ist.iste(u)
    if not ilk: raise Hata(f"{u} yanıt vermiyor.")
    g = Gezgin(ist, u, a.sayfa)
    for x in (Path(a.liste).read_text("utf-8").split() if a.liste else []): g.ekle(urljoin(u, x))
    try:
        g.gez(lambda n, k, y: durum(f"Geziliyor: {n} sayfa, {k} sırada")); https = urlsplit(g.sayfa[0].url).scheme == "https" if g.sayfa else False
        if g.sayfa: ist.ana = urlsplit(g.sayfa[0].url).hostname; l += pasif.basliklar(g.sayfa[0], https)
        l += pasif.cerezler(ilk, urlsplit(u).scheme == "https")
        for y in g.sayfa: l += pasif.sayfa(y, https)
        l += pasif.formlar(g); l += pasif.betikler(g); kit = {}
        for y in g.sayfa:
            if "javascript" in y.b("content-type"): kit[bagimlilik.js_surum(y.url, y.metin)] = y.url
        for s in g.betik: kit.setdefault(bagimlilik.js_surum(s), s)
        kit.pop(None, None)
        if kit and a.osv:
            for k, z in bagimlilik.sorgula([("npm", *x) for x in kit]).items(): l += bagimlilik.bulgular({k: z}, kit[k[1:]])
        elif kit: l.append(pasif.bulgu("js-surum", "A03", "bilgi", "Sürümü görünen JavaScript kitaplıkları", u, "Bilinen açıklarla karşılaştırmak için --osv ekle: " + ", ".join(f"{k} {v}" for k, v in kit), "Kitaplıkları güncel tut."))
        kok = f"{urlsplit(u).scheme}://{g.host}/"; durum("Aktarım ve yapılandırma denetleniyor")
        l += pasif.aktarim(ist, kok); l += pasif.dosyalar(ist, kok); l += pasif.yontemler(ist, kok)
        for c in list(dict.fromkeys([g.sayfa[0].url if g.sayfa else kok, *[y.url for y in g.sayfa if "json" in y.b("content-type")]]))[:6]: l += pasif.cors(ist, c)
        y = ist.iste(kok + secrets.token_hex(6) + "%ff'\"")
        if y: l += [b for b in pasif.sayfa(y, https) if b["kural"] == "hata-izi"]
        if a.aktif:
            d = Denetci(ist, a.zaman, geri); yanitsiz = d.yanitsiz; n = [x for x in g.nokta.values() if x.yontem == "GET" or a.form]
            for k, x in enumerate(n, 1):
                durum(f"Deneniyor {k}/{len(n)}: {x.url}  ({ist.sayi} istek)"); l += d.dene(x)
        if geri: durum("Geri çağrılar bekleniyor"); l += geri.sonuc()
    except KeyboardInterrupt: kesildi = "Elle durduruldu"
    except Hata as e: kesildi = str(e)
    durum(""); l = tekle(l); f = p.yol / "web"; f.mkdir(mode=0o700, exist_ok=True); f /= f"{bas:%Y%m%d-%H%M%S}-{re.sub(r'[^\w.-]', '_', g.host)}.json"
    kapsam = sorted({"A01", "A02", "A03", "A04", "A07", "A08", "A10"} | ({"A05"} if a.aktif else set())) if not kesildi else []
    veri = {"adres": u, "kod": kod, "baslangic": bas.isoformat(timespec="seconds"), "bitis": dt.datetime.now().isoformat(timespec="seconds"), "aktif": a.aktif, "istek": ist.sayi, "kesildi": kesildi, "denetlenen": kapsam, "sayfalar": [y.url for y in g.sayfa], "atlanan": sorted(g.atlanan), "yanitsiz": yanitsiz, "bulgular": l}
    with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as d: json.dump(veri, d, ensure_ascii=False, indent=1)
    yazdir(l); post = sum(n.yontem == "POST" for n in g.nokta.values())
    print(f"\n{len(g.sayfa)} sayfa, {len(g.nokta)} parametreli adres, {ist.sayi} istek, {len(l)} bulgu. Kayıt: {f}")
    if kesildi: print(renk("Tarama yarım kaldı: ", "33;1") + kesildi)
    if g.kuyruk: print(f"Sayfa sınırına ulaşıldı, {len(g.kuyruk)} adres gezilmedi (--sayfa).")
    if yanitsiz: print(renk(f"{len(yanitsiz)} parametre yanıt alınamadığı için denenemedi: ", "33;1") + ", ".join(yanitsiz[:5]))
    if g.atlanan: print(soluk(f"Çıkış ya da silme gibi göründüğü için istenmeyen {len(g.atlanan)} adres kayıtta listeli."))
    if not a.aktif: print("Yalnızca edilgen denetim yapıldı. Enjeksiyon denemeleri için: --aktif")
    elif post and not a.form: print(f"{post} POST formu denenmedi. Kayıt oluşturabilecekleri için ayrıca istenir: --form")
    if a.kaydet: kaydet(p, l)
    elif any(b["onem"] != "bilgi" for b in l): print("Bulguları projeye eklemek için --kaydet kullan.")
    print("Tarama her şeyi bulmaz. Elle yapılacaklar: temren web liste"); return 1 if kesildi else 0

def erisim(a):
    """A hesabiyla gezilen sayfalari B hesabiyla ve oturumsuz ister."""
    p = etkin(); p.sure_denetle(); u = _url(a.adres); h = urlsplit(u).hostname; hes = {}
    for ad, x in (("A", a.a), ("B", a.b), ("oturumsuz", None)):
        if ad == "B" and not x: continue
        i = Istemci(p, a.hiz, _baslik(x), a.vekil, "temren-web/1.1 (erisim)"); i.izinli(h); i.ana = h; hes[ad] = i
    g = Gezgin(hes["A"], u, a.sayfa); g.gez(); say = [y for y in g.sayfa if y.durum == 200 and "javascript" not in y.b("content-type")]
    if not say: raise Hata("A hesabıyla açılan sayfa yok; oturum başlığını denetle.")
    if a.isaret and not any(a.isaret in y.metin for y in say): raise Hata(f"'{a.isaret}' A hesabının hiçbir sayfasında geçmiyor; işaret ya da oturum yanlış.")
    l, ozet = [], []
    for y in say:
        r = [y.url, "200"]
        for ad in list(hes)[1:]:
            z = hes[ad].iste(y.url); s = benzer(_arindir(y.metin), _arindir(z.metin)) if z and z.durum == 200 else 0; r.append("-" if not z else f"{z.durum} %{int(s*100)}" if z.durum == 200 else str(z.durum))
            if not s: continue
            if a.isaret and a.isaret in y.metin and a.isaret in z.metin: l.append(pasif.bulgu("erisim", "A01", "kritik" if ad == "oturumsuz" else "yuksek", f"A hesabının verisi {'oturum açmadan' if ad == 'oturumsuz' else 'B hesabıyla'} görülüyor", y.url, f"A hesabına ait '{a.isaret}' yanıtta geçiyor.", "Her istekte kaydın istek sahibine ait olduğunu sunucuda denetle.", f"GET {y.url}\nHesap: {ad}\nYanıt: {z.durum}, {len(z.govde)} bayt", ad))
        ozet.append(r)
    tablo(["ADRES", "A", *list(hes)[1:]], [[r[0][:90], *r[1:]] for r in ozet]); l = tekle(l); print(); yazdir(l)
    print("\n%: yanıtın A hesabındakine benzerliği. Yüksek olup herkese açık olmaması gereken sayfaları elle incele." + ("" if a.isaret else "\nKesin sonuç için --isaret ile yalnızca A hesabında görünen bir metin ver (e-posta gibi)."))
    if a.kaydet: kaydet(p, l)
    return 0

def jwt_komut(a):
    t = sys.stdin.read().strip() if a.jeton == "-" else a.jeton; c = jwt.coz(t)
    if not c: raise Hata("Bu bir JWT değil.")
    print(kalin("Başlık"), temiz(json.dumps(c[0], ensure_ascii=False))); print(kalin("İçerik"), temiz(json.dumps(c[1], ensure_ascii=False)))
    def kel():
        yield from jwt.ZAYIF
        if a.sozluk:
            with open(a.sozluk, encoding="utf-8", errors="surrogateescape") as f:
                for x in f: yield x.rstrip("\r\n")
    try: l = jwt.incele(t, kel())
    except OSError as e: raise Hata(f"{a.sozluk} okunamadı: {e.strerror}") from None
    for o, onem, b, ac, cz in l: print(f"\n{renk(' ' + ONEM_AD[onem] + ' ', RENK[onem])} {o}  {kalin(b)}\n  {temiz(ac)}\n  Çözüm: {cz}")
    if not l: print("\nSorun bulunmadı." + ("" if a.sozluk else " Daha geniş anahtar denemesi için: --sozluk DOSYA"))

def kapsam(p):
    """{A01: {"oto": bool, "bulgu": n, "elle": (yapilan, toplam), "kaldi": n}}"""
    oto = set(); say = {}
    for f in (p.yol / "web").glob("*.json"):
        try: oto |= set(json.loads(f.read_text("utf-8")).get("denetlenen", []))
        except (ValueError, OSError): pass
    for b in p.b["bulgular"]: say[b.get("owasp")] = say.get(b.get("owasp"), 0) + 1
    d = p.b.get("owasp", {}); return {k: {"oto": k in oto, "bulgu": say.get(k, 0), "elle": (sum(m in d for m in ELLE if m.startswith(k)), sum(m.startswith(k) for m in ELLE)), "kaldi": sum(d[m]["durum"] == "kaldi" for m in d if m.startswith(k))} for k in OWASP}

def liste(a):
    p = etkin(); d = p.b.setdefault("owasp", {})
    if a.isaretle:
        m, s = a.isaretle[0].upper(), a.isaretle[1]
        if m not in ELLE: raise Hata(f"{m} diye bir madde yok. Liste: temren web liste")
        if s not in DURUM: raise Hata(f"Durum şunlardan biri olmalı: {', '.join(DURUM)}")
        d[m] = {"durum": s, "not": a.not_, "tarih": dt.date.today().isoformat()}; p.yaz(); print(f"{m}: {DURUM[s]}"); return
    for k, x in kapsam(p).items():
        print(f"\n{kalin(k + ':2025 ' + OWASP[k])}" + (f"  {x['bulgu']} bulgu" if x["bulgu"] else "")); print("  " + (("✓ " if x["oto"] else "· ") + "Otomatik: " + OTO[k] if k in OTO else soluk("Otomatik denetlenemez")))
        for m, soru in ELLE.items():
            if m.startswith(k): e = d.get(m); print(f"  {'[' + DURUM[e['durum']] + ']' if e else '[ ]'} {m} {soru}" + (soluk(f"  {e['not']}") if e and e["not"] else ""))
    print("\nİşaretlemek için: temren web liste --isaretle A07-1 gecti --not \"5 denemede kilitlendi\"")

def bagimli(a):
    b = bagimlilik.komut(a)
    if a.kaydet and b: kaydet(etkin(), tekle(b))
    return 0

def ekle(k, ekle_):
    p = ekle_(k, "web", "web uygulaması testi: OWASP Top 10 (2025)"); s = p.add_subparsers(dest="is_", metavar="İŞ", required=True)
    x = ekle_(s, "tara", "siteyi gezer ve denetler", tara); x.add_argument("adres"); x.add_argument("--aktif", action="store_true", help="parametrelerde enjeksiyon dener (zararsız işaretlerle)"); x.add_argument("--form", action="store_true", help="POST formlarını da dener; sitede kayıt oluşturabilir")
    x.add_argument("--zaman", action="store_true", help="süre tabanlı denemeler, yavaştır"); x.add_argument("--geri-cagri", metavar="IP:PORT", help="SSRF için bu bilgisayarın hedeften ulaşılan adresi"); x.add_argument("--osv", action="store_true", help="JavaScript kitaplıklarını osv.dev'e sorar"); x.add_argument("--liste", metavar="DOSYA", help="ek adresler, satır başına bir tane"); x.add_argument("--istek", type=int, default=5000, help="en çok istek")
    y = ekle_(s, "erisim", "iki hesabın birbirinin verisini görüp görmediğine bakar", erisim); y.add_argument("adres"); y.add_argument("--a", action="append", required=True, metavar="BAŞLIK", help="A hesabı: 'Cookie: …' ya da @dosya"); y.add_argument("--b", action="append", metavar="BAŞLIK", help="B hesabı"); y.add_argument("--isaret", metavar="METİN", help="yalnızca A hesabında görünen metin")
    x.add_argument("--baslik", action="append", metavar="BAŞLIK", help="her isteğe eklenir: 'Cookie: …' ya da @dosya")
    for z in (x, y): z.add_argument("--sayfa", type=int, default=100, help="en çok sayfa"); z.add_argument("--hiz", type=float, default=10, help="saniyedeki istek"); z.add_argument("--vekil", metavar="IP:PORT", help="Burp ya da ZAP"); z.add_argument("--kaydet", action="store_true", help="bulguları projeye ekler")
    x = ekle_(s, "bagimlilik", "kilit dosyalarındaki bilinen açıklara bakar", bagimli); x.add_argument("klasor", nargs="?", default="."); x.add_argument("--evet", action="store_true"); x.add_argument("--kaydet", action="store_true")
    x = ekle_(s, "jwt", "JWT inceler (çevrimdışı)", jwt_komut); x.add_argument("jeton", help="jeton ya da - (standart girdi)"); x.add_argument("--sozluk", metavar="DOSYA")
    x = ekle_(s, "liste", "elle yapılacak denetimler ve kapsam", liste); x.add_argument("--isaretle", nargs=2, metavar=("MADDE", "DURUM"), help="durum: gecti, kaldi, uygulanamaz"); x.add_argument("--not", dest="not_", default="")
