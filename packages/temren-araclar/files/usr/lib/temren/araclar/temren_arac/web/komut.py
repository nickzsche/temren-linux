"""temren web ... komutlari."""
import contextlib, datetime as dt, getpass, hashlib, json, os, re, secrets, sys, tempfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from ..ortak import Hata, kalin, renk, soluk, sor, tablo, temiz
from ..proje import ONEM, ONEM_AD, bulgu_ekle, etkin
from . import apitanim, bagimlilik, giris, jwt, pasif
from .aktif import Denetci, GeriCagri, _arindir, benzer, host_basligi
from .gezgin import Gezgin
from .istemci import Istemci, temizle_url
from .tarayici import Tarayici
from .kurallar import DURUM, ELLE, OTO, OWASP

SURUM = "1.3"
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

def _parola(x):
    if x is None: return getpass.getpass("Parola: ")
    if not x.startswith("@"): raise Hata("Parolayı komuta yazma: --parola @dosya kullan ya da hiç verme, sorulsun.")
    try: return Path(x[1:]).expanduser().read_text("utf-8").strip("\r\n")
    except OSError as e: raise Hata(f"{x[1:]} okunamadı: {e.strerror}") from None

def tekle(l):
    """Ayni sorunun sayfa sayfa tekrarini birlestirir."""
    s = {}
    for b in l:
        yer = urlsplit(b["url"]); site = b["kural"] in ("baslik-eksik", "surum-sizmasi", "cerez", "sri", "cors", "http", "eski-tls", "hata-izi", "hata-500", "csrf") or b["kural"].startswith(("jwt-", "gizli-"))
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
    p = etkin(); p.sure_denetle(); u = _url(a.adres); kod = secrets.token_hex(3); ist = Istemci(p, a.hiz, _baslik(a.baslik), a.vekil, f"temren-web/{SURUM} ({kod})", a.istek)
    ist.izinli(urlsplit(u).hostname); ist.ana = urlsplit(u).hostname; ist.taban = u; yanitsiz = []; bas = dt.datetime.now(); tty = sys.stderr.isatty(); l, kesildi = [], None
    geri = GeriCagri(a.geri_cagri) if a.geri_cagri and a.aktif else None
    if a.geri_cagri and not a.aktif: raise Hata("--geri-cagri, --aktif ile birlikte kullanılır.")
    if (a.form or a.zaman) and not a.aktif: raise Hata("--form ve --zaman, --aktif ile birlikte kullanılır.")
    if a.kullanici and not a.giris: raise Hata("--kullanici, --giris ile birlikte kullanılır.")
    if a.giris and not a.kullanici: raise Hata("--giris için --kullanici gerekli.")
    parola = _parola(a.parola) if a.giris else None; tar = None
    def durum(m):
        if tty: print(f"\r\033[K{m[:110]}", end="", file=sys.stderr, flush=True)
    ilk = ist.iste(u)
    if not ilk: raise Hata(f"{u} yanıt vermiyor.")
    if a.tarayici: tar = Tarayici(ist, a.form, a.dis_kaynak)
    with tar or contextlib.nullcontext(): return _tara(a, p, u, kod, ist, tar, parola, ilk, geri, durum, bas, l, kesildi, yanitsiz)

def _tara(a, p, u, kod, ist, tar, parola, ilk, geri, durum, bas, l, kesildi, yanitsiz):
    if a.giris:
        gu = _url(urljoin(u, a.giris)); ist.izinli(urlsplit(gu).hostname); ist.giris_yolu = urlsplit(gu).path
        gir = (lambda: tar.giris(urljoin(u, a.giris), a.kullanici, parola)) if tar else (lambda: giris.ac(ist, gu, a.kullanici, parola))
        durum("Giriş yapılıyor")
        if not gir(): raise Hata("Giriş yapılamadı; adresi, kullanıcıyı ve parolayı denetle.")
        ist.yenile = gir; durum(""); print("Giriş yapıldı.")
    g = Gezgin(ist, u, a.sayfa)
    if a.adres.partition("#")[2][:1] in ("/", "!"): g.parca.append(a.adres if "://" in a.adres else "https://" + a.adres)
    if a.openapi: _api(ist, g, a.openapi if "://" in a.openapi or Path(a.openapi).exists() else urljoin(u, a.openapi), u)
    for x in (Path(a.liste).read_text("utf-8").split() if a.liste else []): (g.parca.append(urljoin(u, x)) if "#/" in x else g.ekle(urljoin(u, x)))
    try:
        g.gez(lambda n, k, y: durum(f"Geziliyor: {n} sayfa, {k} sırada"))
        if tar:
            tar.gez(g, max(5, a.sayfa // 3), lambda n, k, x: durum(f"Tarayıcıda: {n} sayfa, {k} sırada: {x}")); g.gez(lambda n, k, y: durum(f"Geziliyor: {n} sayfa, {k} sırada"))
        https = urlsplit(g.sayfa[0].url).scheme == "https" if g.sayfa else False
        if g.sayfa: ist.ana = urlsplit(g.sayfa[0].url).hostname; l += pasif.basliklar(g.sayfa[0], https)
        l += pasif.cerezler(ilk, urlsplit(u).scheme == "https")
        for y in g.sayfa: l += pasif.sayfa(y, https)
        l += pasif.formlar(g); l += pasif.betikler(g); l += pasif.haritalar(ist, g); kit = {}
        for y in g.sayfa:
            if "javascript" in y.b("content-type"): kit[bagimlilik.js_surum(y.url, y.metin)] = y.url
        for s in g.betik: kit.setdefault(bagimlilik.js_surum(s), s)
        kit.pop(None, None)
        if kit and a.osv:
            for k, z in bagimlilik.sorgula([("npm", *x) for x in kit]).items(): l += bagimlilik.bulgular({k: z}, kit[k[1:]])
        elif kit: l.append(pasif.bulgu("js-surum", "A03", "bilgi", "Sürümü görünen JavaScript kitaplıkları", u, "Bilinen açıklarla karşılaştırmak için --osv ekle: " + ", ".join(f"{k} {v}" for k, v in kit), "Kitaplıkları güncel tut."))
        kok = f"{urlsplit(u).scheme}://{g.host}/"; durum("Aktarım ve yapılandırma denetleniyor")
        l += pasif.aktarim(ist, kok); dos = list(pasif.dosyalar(ist, kok)); l += dos; l += pasif.yontemler(ist, kok)
        for b in dos if not a.openapi else []:
            if "API tanımı" in b["baslik"]:
                with contextlib.suppress(Hata): _api(ist, g, b["url"], u); g.gez(); break
        for c in list(dict.fromkeys([g.sayfa[0].url if g.sayfa else kok, *[y.url for y in g.sayfa if "json" in y.b("content-type")]]))[:6]: l += pasif.cors(ist, c)
        y = ist.iste(kok + secrets.token_hex(6) + "%ff'\"")
        if y: l += [b for b in pasif.sayfa(y, https) if b["kural"] == "hata-izi"]
        if a.aktif:
            if (b := host_basligi(ist, g.sayfa[0].url if g.sayfa else kok)): l.append(b)
            d = Denetci(ist, a.zaman, geri); yanitsiz = d.yanitsiz; n = [x for x in g.nokta.values() if x.yontem == "GET" or a.form]
            for k, x in enumerate(n, 1):
                durum(f"Deneniyor {k}/{len(n)}: {x.url}  ({ist.sayi} istek)"); l += d.dene(x)
            if a.form: durum("Kalıcı XSS aranıyor"); l += d.kalici([y.url for y in g.sayfa if y.html][:80])
            if tar: l = _tarayici_xss(tar, g, l, durum)
        if geri: durum("Geri çağrılar bekleniyor"); l += geri.sonuc()
    except KeyboardInterrupt: kesildi = "Elle durduruldu"
    except Hata as e: kesildi = str(e)
    durum(""); l = tekle(l); f = p.yol / "web"; f.mkdir(mode=0o700, exist_ok=True); f /= f"{bas:%Y%m%d-%H%M%S}-{re.sub(r'[^\w.-]', '_', g.host)}.json"
    kapsam = sorted({"A01", "A02", "A03", "A04", "A07", "A08", "A10"} | ({"A05"} if a.aktif else set())) if not kesildi else []
    veri = {"adres": u, "kod": kod, "baslangic": bas.isoformat(timespec="seconds"), "bitis": dt.datetime.now().isoformat(timespec="seconds"), "aktif": a.aktif, "istek": ist.sayi, "kesildi": kesildi, "denetlenen": kapsam, "sayfalar": [y.url for y in g.sayfa], "atlanan": sorted(g.atlanan), "yanitsiz": yanitsiz, "bulgular": l}
    with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as d: json.dump(veri, d, ensure_ascii=False, indent=1)
    yazdir(l); post = sum(n.yontem != "GET" for n in g.nokta.values())
    print(f"\n{len(g.sayfa)} sayfa, {len(g.nokta)} parametreli adres, {ist.sayi} istek, {len(l)} bulgu. Kayıt: {f}")
    if kesildi: print(renk("Tarama yarım kaldı: ", "33;1") + kesildi)
    if g.kuyruk: print(f"Sayfa sınırına ulaşıldı, {len(g.kuyruk)} adres gezilmedi (--sayfa).")
    if yanitsiz: print(renk(f"{len(yanitsiz)} parametre yanıt alınamadığı için denenemedi: ", "33;1") + ", ".join(yanitsiz[:5]))
    if g.atlanan: print(soluk(f"Çıkış ya da silme gibi göründüğü için istenmeyen {len(g.atlanan)} adres kayıtta listeli."))
    if not a.aktif: print("Yalnızca edilgen denetim yapıldı. Enjeksiyon denemeleri için: --aktif")
    elif post and not a.form: print(f"{post} POST/PUT isteği denenmedi. Kayıt oluşturabilecekleri için ayrıca istenir: --form")
    if tar and tar.engel: print(soluk("Tarayıcıda engellenen kapsam dışı sunucular: " + ", ".join(sorted(tar.engel))[:300]) + ("" if a.dis_kaynak else "\nSayfalar bu yüzden eksik çalıştıysa: --dis-kaynak"))
    if not tar and g.sayfa and len(g.sayfa) < 6 and any("javascript" in y.b("content-type") for y in g.sayfa): print("Site JavaScript ile kuruluyor olabilir; daha çok adres için: --tarayici")
    if a.kaydet: kaydet(p, l)
    elif any(b["onem"] != "bilgi" for b in l): print("Bulguları projeye eklemek için --kaydet kullan.")
    print("Tarama her şeyi bulmaz. Elle yapılacaklar: temren web liste")
    if a.sarif: _sarif(veri, a.sarif)
    if kesildi: return 1
    return 3 if a.esik and any(ONEM.index(b["onem"]) <= ONEM.index(a.esik) and b["guven"] == "kesin" for b in l) else 0

def _sarif(v, yol):
    """SARIF 2.1.0: GitHub code scanning ve benzeri araclar icin."""
    duzey = {"kritik": ("error", "9.5"), "yuksek": ("error", "8.0"), "orta": ("warning", "5.5"), "dusuk": ("note", "3.0"), "bilgi": ("note", "0.0")}; kural = {}
    for b in v["bulgular"]: kural.setdefault(b["kural"], {"id": b["kural"], "name": b["baslik"], "shortDescription": {"text": b["baslik"]}, "fullDescription": {"text": b["aciklama"]}, "help": {"text": b["cozum"]}, "properties": {"tags": ["security", f"OWASP-{b['owasp']}:2025"], "security-severity": duzey[b["onem"]][1]}})
    s = [{"ruleId": b["kural"], "level": duzey[b["onem"]][0], "message": {"text": f"{b['baslik']}: {b['url']}" + (f" [{b['param']}]" if b.get("param") else "")}, "locations": [{"physicalLocation": {"artifactLocation": {"uri": b["url"]}, "region": {"startLine": 1}}}], "partialFingerprints": {"temren/v1": hashlib.sha256(b["anahtar"].encode()).hexdigest()}} for b in v["bulgular"]]
    try: Path(yol).write_text(json.dumps({"$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0", "runs": [{"tool": {"driver": {"name": "temren-web", "version": SURUM, "informationUri": "https://github.com/nickzsche/temren-linux", "rules": list(kural.values())}}, "results": s}]}, ensure_ascii=False, indent=1), "utf-8")
    except OSError as e: raise Hata(f"{yol} yazılamadı: {e.strerror}") from None
    print(f"SARIF: {yol}")

def _taramalar(p):
    s = []
    for f in sorted((p.yol / "web").glob("*.json")):
        try: s.append(json.loads(f.read_text("utf-8")))
        except ValueError: pass
    return s

def fark(a):
    p = etkin(); t = _taramalar(p)
    if not t: raise Hata("Henüz web taraması yok.")
    son = t[-1]; h = urlsplit(son["adres"]).netloc; once = next((x for x in reversed(t[:-1]) if urlsplit(x["adres"]).netloc == h and x["aktif"] == son["aktif"] and not x["kesildi"]), None)
    if son["kesildi"]: raise Hata(f"Son tarama yarım kalmış ({son['kesildi']}); karşılaştırma yanıltır.")
    if not once: raise Hata("Aynı sitede, aynı türde (--aktif) daha önce tamamlanmış tarama yok.")
    e, y = ({b["anahtar"]: b for b in x["bulgular"]} for x in (once, son)); print(soluk(f"{h}: {once['baslangic']}  →  {son['baslangic']}"))
    for ad, l in (("Yeni", [y[k] for k in y if k not in e]), ("Artık görünmüyor", [e[k] for k in e if k not in y]), ("Sürüyor", [y[k] for k in y if k in e])):
        print(f"\n{kalin(ad)}: {len(l)}"); ad != "Sürüyor" and yazdir(l)
    gez = {urlsplit(u).path for u in son["sayfalar"]}; eksik = [k for k in {urlsplit(u).path for u in once["sayfalar"]} if k not in gez]
    if eksik: print(renk("\nDikkat: ", "33;1") + f"önceki taramada gezilen {len(eksik)} sayfa bu kez açılmadı; 'artık görünmüyor' düzeldiği anlamına gelmeyebilir.")
    return 0

def _api(ist, g, yer, u):
    n, adres, atla = apitanim.noktalar(apitanim.yukle(ist, yer), yer if "://" in yer else u)
    for x in adres: g.ekle(x)
    for x in n:
        if urlsplit(x.url).netloc == g.host: g.nokta.setdefault(x.anahtar(), x)
    g.atlanan.update(atla); print(f"API tanımı: {len(adres)} GET adresi, {sum(x.yontem != 'GET' for x in n)} gövdeli istek" + (f", {len(atla)} silme ve benzeri işlem atlandı" if atla else ""))

def _tarayici_xss(tar, g, l, durum):
    durum("XSS tarayıcıda deneniyor")
    for x, ad, yuk, parca in tar.xss(g):
        yol = x.split("?")[0]; b = next((b for b in l if b["kural"] == "xss" and b.get("param") == ad and b["url"] == yol), None); k = f"Tarayıcıda çalıştırıldı: {x}"
        if b: b["kanit"] = k + "\n\n" + b["kanit"]; b["guven"] = "kesin"; b["onem"] = "yuksek"
        else: l.append({**pasif.bulgu("xss-dom", "A05", "yuksek", "DOM XSS: adresteki değer tarayıcıda betik olarak çalışıyor", yol, "Hazırlanan bağlantıya tıklayan kullanıcının tarayıcısında saldırganın betiği çalışır. Açık, sayfadaki JavaScript kodunda" + (" ve sunucu günlüklerinde görünmez." if parca else "."), "innerHTML yerine textContent kullan; HTML gerekiyorsa DOMPurify ile temizle, çerçevenin güvenlik atlatma işlevlerini (bypassSecurityTrust, v-html, dangerouslySetInnerHTML) kaldır.", k, ad), "yontem": "GET"})
    return l

def giris_komut(a):
    p = etkin(); p.sure_denetle(); u = _url(a.adres); ist = Istemci(p, a.hiz, (), a.vekil, f"temren-web/{SURUM} (giris)"); ist.izinli(urlsplit(u).hostname); ist.ana = urlsplit(u).hostname
    if a.json:
        try: ok = {"%K", "%P"} <= {str(v) for v in json.loads(a.json).values()}
        except (ValueError, AttributeError): ok = False
        if not ok: raise Hata("""--json örneği: '{"email":"%K","password":"%P"}'""")
    if not 3 <= a.sayi <= 50: raise Hata("--sayi 3 ile 50 arasında olmalı.")
    if not a.evet and not sor(f"'{temiz(a.kullanici)}' hesabına en çok {a.sayi} yanlış parola gönderilecek; hesap kilitlenebilir. Hesap senin mi, devam edilsin mi?"): return 0
    l, n, kilit = giris.denetle(ist, u, a.kullanici, a.sayi, a.json); l = tekle(l); yazdir(l)
    print(f"\n{n} deneme yapıldı. " + ("Sınır ya da yavaşlatma görüldü." if kilit else "Sınır görülmedi.") + ("" if any("ad-" in b["kural"] for b in l) else " Hesap adı sızması görülmedi."))
    if a.kaydet: kaydet(p, l)
    return 0

def erisim(a):
    """A hesabiyla gezilen sayfalari B hesabiyla ve oturumsuz ister."""
    p = etkin(); p.sure_denetle(); u = _url(a.adres); h = urlsplit(u).hostname; hes = {}; gu = _url(urljoin(u, a.giris)) if a.giris else None
    if not a.a and not a.a_kullanici: raise Hata("A hesabı gerekli: --a 'Cookie: …' ya da --giris ADRES --a-kullanici AD")
    if (a.a_kullanici or a.b_kullanici) and not a.giris: raise Hata("Kullanıcı adıyla giriş için --giris ADRES gerekli.")
    if a.a_kullanici and a.a_kullanici == a.b_kullanici: raise Hata("A ve B farklı hesaplar olmalı.")
    g = None
    for ad, x, kul, par in (("A", a.a, a.a_kullanici, a.a_parola), ("B", a.b, a.b_kullanici, a.b_parola), ("oturumsuz", None, None, None)):
        if ad == "B" and not x and not kul: continue
        i = Istemci(p, a.hiz, _baslik(x), a.vekil, f"temren-web/{SURUM} (erisim)"); i.izinli(h); i.ana, i.taban = h, u; hes[ad] = i
        if kul: print(f"{ad} hesabı: {temiz(kul)}"); par = _parola(par)
        with (Tarayici(i) if a.tarayici and ad != "oturumsuz" else contextlib.nullcontext()) as tar:
            if kul and not (tar.giris(urljoin(u, a.giris), kul, par) if tar else giris.ac(i, gu, kul, par)): raise Hata(f"{ad} hesabıyla giriş yapılamadı.")
            if ad == "A":
                g = Gezgin(i, u, a.sayfa); g.gez()
                if tar: tar.gez(g, max(5, a.sayfa // 3)); g.gez()
            elif tar: tar.ac(u); tar.cerez_al()        # sayfanin kendi jetonunu yakalar
    if not a.isaret and a.a_kullanici and len(a.a_kullanici) > 4 and any(a.a_kullanici in y.metin for y in g.sayfa): a.isaret = a.a_kullanici; print(soluk(f"İşaret: {temiz(a.isaret)}"))
    say = [y for y in g.sayfa if y.durum == 200 and "javascript" not in y.b("content-type")]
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
    x.add_argument("--tarayici", action="store_true", help="JavaScript siteleri için Chromium ile gezer, XSS'i tarayıcıda doğrular"); x.add_argument("--dis-kaynak", action="store_true", help="tarayıcının dış sunuculardan betik ve stil indirmesine izin verir")
    x.add_argument("--openapi", metavar="ADRES|DOSYA", help="OpenAPI/Swagger tanımı"); x.add_argument("--giris", metavar="ADRES", help="giriş sayfası"); x.add_argument("--kullanici"); x.add_argument("--parola", metavar="@DOSYA", help="verilmezse sorulur")
    y = ekle_(s, "erisim", "iki hesabın birbirinin verisini görüp görmediğine bakar", erisim); y.add_argument("adres"); y.add_argument("--a", action="append", metavar="BAŞLIK", help="A hesabı: 'Cookie: …' ya da @dosya"); y.add_argument("--b", action="append", metavar="BAŞLIK", help="B hesabı"); y.add_argument("--isaret", metavar="METİN", help="yalnızca A hesabında görünen metin")
    y.add_argument("--giris", metavar="ADRES", help="giriş sayfası"); y.add_argument("--a-kullanici"); y.add_argument("--a-parola", metavar="@DOSYA", help="verilmezse sorulur"); y.add_argument("--b-kullanici"); y.add_argument("--b-parola", metavar="@DOSYA"); y.add_argument("--tarayici", action="store_true", help="JavaScript siteleri için")
    x.add_argument("--sarif", metavar="DOSYA", help="sonucu SARIF olarak da yazar"); x.add_argument("--esik", choices=ONEM, help="bu önemde ya da üstünde kesin bulgu varsa çıkış kodu 3 olur")
    ekle_(s, "fark", "son iki taramayı karşılaştırır: yeni çıkan, artık görünmeyen", fark)
    x.add_argument("--baslik", action="append", metavar="BAŞLIK", help="her isteğe eklenir: 'Cookie: …' ya da @dosya")
    for z in (x, y): z.add_argument("--sayfa", type=int, default=100, help="en çok sayfa"); z.add_argument("--hiz", type=float, default=10, help="saniyedeki istek"); z.add_argument("--vekil", metavar="IP:PORT", help="Burp ya da ZAP"); z.add_argument("--kaydet", action="store_true", help="bulguları projeye ekler")
    x = ekle_(s, "giris", "giriş sayfasında deneme sınırı ve hesap adı sızmasına bakar", giris_komut); x.add_argument("adres"); x.add_argument("--kullanici", required=True, help="kendi test hesabın"); x.add_argument("--json", metavar="GÖVDE", help="JSON ile giriş: %%K kullanıcı, %%P parola yerine geçer"); x.add_argument("--sayi", type=int, default=10)
    x.add_argument("--hiz", type=float, default=5); x.add_argument("--vekil", metavar="IP:PORT"); x.add_argument("--evet", action="store_true"); x.add_argument("--kaydet", action="store_true")
    x = ekle_(s, "bagimlilik", "kilit dosyalarındaki bilinen açıklara bakar", bagimli); x.add_argument("klasor", nargs="?", default="."); x.add_argument("--evet", action="store_true"); x.add_argument("--kaydet", action="store_true")
    x = ekle_(s, "jwt", "JWT inceler (çevrimdışı)", jwt_komut); x.add_argument("jeton", help="jeton ya da - (standart girdi)"); x.add_argument("--sozluk", metavar="DOSYA")
    x = ekle_(s, "liste", "elle yapılacak denetimler ve kapsam", liste); x.add_argument("--isaretle", nargs=2, metavar=("MADDE", "DURUM"), help="durum: gecti, kaldi, uygulanamaz"); x.add_argument("--not", dest="not_", default="")
