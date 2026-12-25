"""Parametre denemeleri. Veri degistirmeyen, zararsiz isaretler kullanir: aritmetik, echo, dosya okuma, kisa bekleme."""
import html, http.server, random, re, secrets, socketserver, threading, time
from collections import Counter
from urllib.parse import quote, quote_plus, unquote, urlsplit
from ..ortak import Hata
from .gezgin import JsonNokta, Nokta
from .pasif import IZ, bulgu, kesit

SQL = re.compile(r"You have an error in your SQL syntax|MariaDB server version for the right syntax|mysqli?_(?:fetch|num|query)\w*\(|MySqlException|valid MySQL result|unterminated quoted string|syntax error at or near|PG::SyntaxError|pg_query\(|"
                 r"SQLITE_ERROR|SQLite3::|sqlite3\.OperationalError|near \"[^\"]{0,40}\": syntax error|unrecognized token:|Unclosed quotation mark|Incorrect syntax near|Microsoft OLE DB|ODBC SQL Server|ORA-\d{5}|quoted string not properly terminated|SQLSTATE\[(?:42|HY)", re.I)
YONLEN = re.compile(r"url|uri|redirect|return|next|dest|target|continue|goto|^to$|link|callback|image|img|file|path|page|site|host|feed|fetch|load|src|ref", re.I)

def _arindir(m, yuk="", asil=""):
    """Yansiyan yuku asil degere cevirir, degisken parcalari atar; boylece iki yanit karsilastirilabilir."""
    if yuk:
        y = yuk
        for b in sorted({y, html.escape(y), html.escape(y, False), quote(y), quote_plus(y), y.replace("'", "&#39;"), y.replace("'", "&#039;")}, key=len, reverse=True): m = m.replace(b, asil)
    return re.sub(r"[0-9a-f]{16,}|\d{2}:\d{2}(:\d{2})?|\d{9,}", "", m)
def benzer(a, b):
    """0-1 arasi benzerlik: ortak satirlarin (kisa ya da tek satirlik metinde parcalarin) orani. Buyuk yanitta da hizlidir."""
    if a == b: return 1.0
    x, y = a.splitlines(), b.splitlines()
    if min(len(x), len(y)) < 8 or max(map(len, x)) > 2000: x, y = re.split(r"(?<=[>,}\s])", a), re.split(r"(?<=[>,}\s])", b)
    return 2 * sum((Counter(x) & Counter(y)).values()) / max(len(x) + len(y), 1)

class Denetci:
    def __init__(s, ist, zaman=False, geri=None): s.i, s.zaman, s.geri, s.yanitsiz, s.iz = ist, zaman, geri, [], {}
    def g(s, n, i, v, **k): r = n.istek(i, v); return s.i.iste(r.pop("url"), **r, **k)
    def dene(s, n):
        """Bir noktadaki butun parametreler."""
        for i, (ad, deger) in enumerate(n.alan):
            if re.search(r"csrf|xsrf|authenticity|viewstate|^submit$|^btn", ad, re.I): continue
            t = s.g(n, i, deger)
            if not t: s.yanitsiz.append(f"{n.yontem} {n.url} [{ad}]"); continue
            for f in (s.sql, s.nosql, s.xss, s.sablon_komut, s.dosya, s.yonlendirme, s.baslik, s.hata):
                b = f(n, i, ad, deger, t)
                if b: b["param"] = ad; b["url"] = n.url.split("?")[0]; b["yontem"] = n.yontem; yield b
            if s.geri and (YONLEN.search(ad) or re.match(r"https?:|//|/", deger)): s.geri.gonder(s, n, i, ad)
    def _b(s, kural, onem, baslik, y, yuk, aciklama, cozum, kanit, owasp="A05", guven="kesin"): return bulgu(kural, owasp, onem, baslik, y.url.split("?")[0], aciklama, cozum, f"{y.istek[:1200]}\n\nDenenen değer: {yuk}\nYanıt: HTTP {y.durum}\n{kanit}", guven=guven)

    def sql(s, n, i, ad, d, t):
        coz = "Sorguyu parametreli yaz (prepared statement); kullanıcı girdisini SQL metnine ekleme."; ack = "Girdi veritabanı sorgusuna karışıyor; veriler okunabilir ya da değiştirilebilir."
        if not SQL.search(t.metin):
            for ek in ("'", '"', "')"):
                y = s.g(n, i, d + ek); m = y and SQL.search(y.metin)
                if m:
                    z = s.g(n, i, d + "temren")       # gecersiz deger de ayni hatayi veriyorsa sql degil
                    if z and SQL.search(z.metin) and not re.fullmatch(r"-?\d+", d): break
                    return s._b("sql", "kritik", "SQL enjeksiyonu (hata tabanlı)", y, d + ek, ack, coz, kesit(y.metin, m))
        taban = _arindir(t.metin); t2 = s.g(n, i, d)
        if t2 and benzer(taban, _arindir(t2.metin)) > .985 and t.durum == t2.durum:
            for kalip in ([] if not re.fullmatch(r"-?\d+", d) else ["{d} AND {k}"]) + ["{d}' AND {q}", "{d}%' AND {k}-- -", "{d}') AND ({q2}", "{d}')) AND {k}-- -", "{d}' OR {q3}"]:
                def cift(dogru):
                    a = random.randint(100, 999); b = a if dogru else a + random.randint(1, 99); k = kalip.format(d=d, k=f"{a}={b}", q=f"'{a}'='{b}", q2=f"'{a}'='{b}", q3=f"'{a}'='{b}"); y = s.g(n, i, k)
                    return k, y, _arindir(y.metin, k, d) if y else ""
                kd, yd, md = cift(True)
                if not yd: continue
                ky, yy, my = cift(False)
                if not yy or SQL.search(md): continue
                ayrik = (benzer(md, my) < .97 or yd.durum != yy.durum) and yd.durum < 500
                esit = benzer(taban, md) > .985 and yd.durum == t.durum if "OR" not in kalip else benzer(taban, my) > .985 and yy.durum == t.durum and yd.durum < 400
                if not (ayrik and esit): continue
                tekrar = [cift(x) for x in (True, False, True, False)]     # rastlantiyi ele
                kararli = lambda: all((y := s.g(n, i, d)) and y.durum == t.durum and benzer(taban, _arindir(y.metin)) > .985 for _ in range(6)) and all((c := cift(x))[1] and c[1].durum == ry.durum and benzer(c[2], rm) > .985 for x, rm, ry in ((True, md, yd), (False, my, yy)) * 3)
                if all(y and benzer(m, r) > .985 and y.durum == ry.durum for (_, y, m), (r, ry) in zip(tekrar, [(md, yd), (my, yy)] * 2)) and kararli(): return s._b("sql", "kritik", "SQL enjeksiyonu (koşul tabanlı)", yd, kd, ack, coz, f"Doğru koşul: {kd} → {yd.durum}, {len(yd.govde)} bayt\nYanlış koşul: {ky} → {yy.durum}, {len(yy.govde)} bayt\nAltı turda da aynı sonuç alındı.")
        if s.zaman and t.sure < 1.5:
            for ek, sifir in (("' AND SLEEP(4)-- -", "' AND SLEEP(0)-- -"), (" AND SLEEP(4)", " AND SLEEP(0)"), ("' AND 1=(SELECT 1 FROM PG_SLEEP(4))-- -", "' AND 1=(SELECT 1 FROM PG_SLEEP(0))-- -"), ("'; WAITFOR DELAY '0:0:4'-- -", "'; WAITFOR DELAY '0:0:0'-- -"), ("; sleep 4", "; sleep 0"), ("$(sleep 4)", "$(sleep 0)")):
                if ek.startswith(" ") and not d.isdigit(): continue
                y = s.g(n, i, d + ek, bekle=20)
                if y and y.sure >= 3.9 and (z := s.g(n, i, d + sifir)) and z.sure < 2 and (y2 := s.g(n, i, d + ek, bekle=20)) and y2.sure >= 3.9:
                    k = "sleep 4" in ek; return s._b("komut" if k else "sql", "kritik", "Komut enjeksiyonu (süre tabanlı)" if k else "SQL enjeksiyonu (süre tabanlı)", y, d + ek, "Girdi sunucuda komut olarak çalışıyor." if k else ack, "Kabuk çağırma; işlevi doğrudan kullan ve girdiyi izin listesiyle sınırla." if k else coz, f"4 sn bekletme: {y.sure:.1f} ve {y2.sure:.1f} sn; 0 sn: {z.sure:.1f} sn")

    def nosql(s, n, i, ad, d, t):
        """MongoDB islecleri: {"$ne": ...} esitlik denetimini bozuyor mu?"""
        if isinstance(n, JsonNokta): ist = lambda op, v: s.g(n, i, {op: v})
        elif type(n) is Nokta:
            def ist(op, v): x = Nokta(n.url, n.yontem, [(f"{k}[{op}]", v) if j == i else (k, w) for j, (k, w) in enumerate(n.alan)], ""); q = x.istek(); return s.i.iste(q.pop("url"), **q)
        else: return
        a = lambda y, r: _arindir(re.sub(r'\{\s*"\$(?:ne|eq)"\s*:\s*("' + r + r'")\s*\}', r'\1', y.metin), r); ilk = None       # geri yazilan islec yanitlari farkli gostermesin
        for _ in range(3):              # her turda yeni deger: degisken sayfalarda rastlanti elenir
            r = secrets.token_hex(6); yok, ne = s.g(n, i, r), ist("$ne", r)
            if not (yok and ne) or ne.durum >= 400 or SQL.search(ne.metin) or not (yok.durum != ne.durum or benzer(a(yok, r), a(ne, r)) < .9): return
            eq = ist("$eq", r)
            if not eq or eq.durum != yok.durum or benzer(a(yok, r), a(eq, r)) <= .985 or (ilk and benzer(ilk, a(ne, r)) <= .985): return
            ilk, bos = a(ne, r), a(yok, r)
        for op in ("$ne", "$eq") * 5:
            r = secrets.token_hex(6); y = ist(op, r); h, m = (ne, ilk) if op == "$ne" else (eq, bos)
            if not y or y.durum != h.durum or benzer(m, a(y, r)) <= .985: return
        return s._b("nosql", "kritik", "NoSQL enjeksiyonu", ne, '{"$ne": "' + r + '"}', "Sorgu işleçleri kullanıcıdan kabul ediliyor; giriş denetimi atlanabilir, bütün kayıtlar okunabilir.", "Değerin metin olduğunu denetle; nesne ve $ ile başlayan anahtarları reddet.", f"Var olmayan değer: {yok.durum}, {len(yok.govde)} bayt\n$ne: {ne.durum}, {len(ne.govde)} bayt\n$eq: {eq.durum}, {len(eq.govde)} bayt")

    def kalici(s, adresler):
        """POST ile gonderilen isaretler baska sayfalarda kodlanmadan cikiyor mu?"""
        if not s.iz: return
        for u in adresler:
            y = s.i.iste(u, takip=True)
            if not y or not y.html: continue
            for r in set(re.findall(r"<(t[0-9a-f]{8})>", y.metin)) & set(s.iz):
                n, ad, yuk = s.iz.pop(r); k = y.metin.find(f"<{r}>"); b = bulgu("xss-kalici", "A05", "kritik", "Kalıcı XSS: kaydedilen girdi sayfaya kodlanmadan yazılıyor", n.url.split("?")[0], f"Bir kullanıcının girdiği betik, {y.url} sayfasını açan herkeste çalışır.", "Çıktıyı gösterirken kodla; zengin metin gerekiyorsa izin listeli temizleyici kullan; CSP ekle.", f"Gönderilen: {n.yontem} {n.url}\n{ad}={yuk}\nGörüldüğü sayfa: {y.url}\n{y.metin[max(0, k-120):k+80]}", ad); b["yontem"] = n.yontem; yield b

    def xss(s, n, i, ad, d, t):
        r = "t" + secrets.token_hex(4); yuk = f"{r}'\"><{r}>"; y = s.g(n, i, d + yuk)
        if n.yontem != "GET": s.iz[r] = (n, ad, yuk)
        if not y or not y.html: return
        m = y.metin; k = m.find(f"<{r}>")
        if k >= 0:
            on = m[:k].lower(); kapali = any(on.rfind("<" + e) > on.rfind("</" + e) for e in ("textarea", "title", "noscript")) or on.rfind("<!--") > on.rfind("-->")
            return s._b("xss", "orta" if kapali else "yuksek", "XSS: girdi sayfaya kodlanmadan yazılıyor", y, yuk, "Hazırlanan bağlantıya tıklayan kullanıcının tarayıcısında saldırganın betiği çalışır.", "Çıktıyı bulunduğu yere göre kodla (HTML, öznitelik, JavaScript); CSP ekle.", m[max(0, k-120):k+80], guven="olası" if kapali else "kesin")
        for b in re.finditer(r"<script\b[^>]*>(.*?)</script>", m, re.S | re.I):
            j = b[1].find(r + "'\"")
            if j >= 0: return s._b("xss", "yuksek", "XSS: girdi betik içine tırnaklarıyla yazılıyor", y, yuk, "Tırnak kaçırılmadığı için metin dışına çıkılıp betik çalıştırılabilir.", "Veriyi betiğe JSON olarak, tırnak ve < işaretini kodlayarak aktar.", b[1][max(0, j-120):j+80])

    def sablon_komut(s, n, i, ad, d, t):
        a, b = random.randint(1100, 9900), random.randint(1100, 9900); r = "t" + secrets.token_hex(3); c = r + str(a*b)
        for y1 in ("%s{{%d*%d}}", "%s${%d*%d}", "%s<%%= %d*%d %%>", "%s#{%d*%d}"):
            y = s.g(n, i, y1 % (r, a, b))
            if y and c in y.metin: return s._b("sablon", "kritik", "Şablon enjeksiyonu", y, y1 % (r, a, b), f"Sunucu girdiyi şablon olarak hesapladı ({a}*{b}={a*b}); genellikle kod çalıştırmaya kadar gider.", "Kullanıcı girdisini şablon metnine ekleme, şablona değişken olarak ver.", c)
        for y1 in (f"{d};echo {r}$(({a}*{b}))", f"{d}|echo {r}$(({a}*{b}))", f"$(echo {r}$(({a}*{b})))", f"{d}'; echo {r}$(({a}*{b})) #", f"{d}&set /a {a}*{b}"):
            y = s.g(n, i, y1)
            if y and (c in y.metin or ("set /a" in y1 and str(a*b) in y.metin)): return s._b("komut", "kritik", "Komut enjeksiyonu", y, y1, "Girdi işletim sistemi komutuna ekleniyor; sunucuda istenen komut çalıştırılabilir.", "Kabuk çağırma; işlevi doğrudan kullan ve girdiyi izin listesiyle sınırla.", kesit(y.metin, re.search(str(a*b), y.metin)))

    def dosya(s, n, i, ad, d, t):
        if not (YONLEN.search(ad) or re.search(r"doc|name|lang|template|include|dir|view|content|download|log", ad, re.I) or re.search(r"[./]\w{1,5}$", d)): return
        for v, k in (("../" * 9 + "etc/passwd", r"root:[^:\n]*:0:0:"), ("/etc/passwd", r"root:[^:\n]*:0:0:"), ("....//" * 9 + "etc/passwd", r"root:[^:\n]*:0:0:"), ("..\\" * 9 + "windows\\win.ini", r"\[fonts\]"), ("file:///etc/passwd", r"root:[^:\n]*:0:0:")):
            y = s.g(n, i, v); m = y and re.search(k, y.metin)
            if m and not re.search(k, t.metin):
                return s._b("dosya-yolu", "kritik", "Sunucudan dosya okunabiliyor", y, v, "Dosya adı denetlenmiyor; ayar dosyaları ve kaynak kod okunabilir.", "Dosyayı adla değil, sunucudaki bir listeden numarayla seç; yolu çözüp izinli klasörde kaldığını denetle.", m[0], "A01")

    def yonlendirme(s, n, i, ad, d, t):
        if not (YONLEN.search(ad) or re.match(r"https?:|//|/", d)): return
        h = secrets.token_hex(4) + ".temren.invalid"
        for v in (f"https://{h}/", f"//{h}/", f"/\\{h}/", f"https://{h}/?{d}"):
            y = s.g(n, i, v); l = y.b("location") if y else ""
            if y and 300 <= y.durum < 400 and (urlsplit(l.replace("\\", "/")).hostname or "") == h: return s._b("yonlendirme", "orta", "Açık yönlendirme", y, v, "Bağlantı bu siteye ait görünür ama kullanıcı başka siteye gider; oltalamada kullanılır.", "Yalnızca site içi yollara ya da sabit listedeki adreslere yönlendir.", f"Location: {l}", "A01")

    def baslik(s, n, i, ad, d, t):
        r = "t" + secrets.token_hex(4); v = f"{d}\r\nX-Temren-{r}: 1"; y = s.g(n, i, v)
        if y and y.b(f"X-Temren-{r}"): return s._b("baslik-enj", "yuksek", "HTTP başlık enjeksiyonu", y, repr(v), "Yanıta istenen başlık eklenebiliyor; çerez yazma ve önbellek zehirlemede kullanılır.", "Başlığa yazılan değerlerden satır sonu karakterlerini çıkar.", f"X-Temren-{r}: 1")

    def hata(s, n, i, ad, d, t):
        """Bozuk girdide hata ayrintisi ya da 500."""
        if IZ.search(t.metin) or t.durum >= 500: return
        r = n.dizi(i); son = None
        for y in (s.i.iste(r.pop("url"), **r), s.g(n, i, "\x00"), s.g(n, i, "9" * 400), s.g(n, i, "%c0%ae'\"\\")):
            if not y: continue
            m = IZ.search(y.metin)
            if m: return s._b("hata-izi", "orta", "Bozuk girdide hata ayrıntısı sızıyor", y, "beklenmeyen tür ya da değer", "Yığın izi ya da çerçeve hata iletisi dosya yollarını ve kod yapısını gösteriyor.", "Hataları merkezi olarak yakala; kullanıcıya genel ileti göster.", kesit(y.metin, m), "A10")
            if y.durum == 500: son = y
        if son: return s._b("hata-500", "dusuk", "Bozuk girdi 500 hatasına yol açıyor", son, "beklenmeyen tür ya da değer", "Girdi denetlenmeden işleniyor; hata ele alınmamış.", "Girdiyi baştan denetle, geçersizse 400 döndür.", son.metin[:300], "A10")

def host_basligi(ist, url):
    """Host ve X-Forwarded-Host sayfadaki baglantilara yansiyor mu? Ortak onbellegi kirletmemek icin adrese benzersiz deger eklenir."""
    for ad in ("X-Forwarded-Host", "Host"):
        h = secrets.token_hex(5) + ".temren.invalid"; u = url + ("&" if "?" in url else "?") + "temren=" + secrets.token_hex(6); y = ist.iste(u, ek={ad: h, "Cache-Control": "no-cache"})
        m = y and (re.search(rf"^(https?:)?//{re.escape(h)}", y.b("location")) or re.search(rf"(?:href|src|action|content)\s*=\s*[\"']?(?:https?:)?//{re.escape(h)}", y.metin))
        if m: return bulgu("host-basligi", "A05", "orta", "Host başlığına güveniliyor", url, f"{ad} başlığındaki değer sayfanın bağlantılarına yazılıyor. Parola sıfırlama iletisinde bağlantı saldırganın sitesine çevrilebilir, önbellek zehirlenebilir.", "Site adresini ayardan al; yalnızca beklenen Host değerlerini kabul et, X-Forwarded-Host'u yalnızca kendi vekilinden geldiğinde kullan.", f"{ad}: {h}\nYanıtta: {m[0][:200]}")

class Dinleyici(socketserver.ThreadingTCPServer): allow_reuse_address = daemon_threads = True      # HTTPServer'in aksine DNS sorgusu yapmaz

class GeriCagri:
    """SSRF icin dinleyici: hedef sunucu bize baglanirsa hangi parametreden geldigini bilir."""
    def __init__(s, adres):
        h, _, p = adres.rpartition(":")
        if not h or not p.isdigit(): raise Hata("--geri-cagri IP:PORT biçiminde olmalı; IP, hedefin sana ulaşabildiği adres.")
        s.adres, s.jeton, s.gelen = adres, {}, {}; dis = s
        class I(http.server.BaseHTTPRequestHandler):
            def do_GET(i):
                t = i.path.strip("/").split("?")[0]
                if t in dis.jeton: dis.gelen.setdefault(t, (i.client_address[0], i.headers.get("User-Agent", "-")))
                i.send_response(200); i.send_header("Content-Length", "6"); i.end_headers(); i.wfile.write(b"temren")
            do_HEAD = do_POST = do_GET
            def log_message(i, *a): pass
        try: s.s = Dinleyici(("", int(p)), I)
        except OSError as e: raise Hata(f"{p} portu açılamadı: {e.strerror}") from None
        threading.Thread(target=s.s.serve_forever, daemon=True).start()
    def gonder(s, d, n, i, ad):
        t = secrets.token_hex(8); v = f"http://{s.adres}/{t}"; s.jeton[t] = (n, ad, v); d.g(n, i, v)
    def sonuc(s):
        if set(s.jeton) - set(s.gelen): time.sleep(3)          # gec baglananlari bekle
        s.s.shutdown(); s.s.server_close()
        for t, (ip, ua) in s.gelen.items():
            n, ad, v = s.jeton[t]; b = bulgu("ssrf", "A01", "yuksek", "SSRF: sunucu verilen adrese bağlanıyor", n.url.split("?")[0], "Sunucu, dışarıdan verilen adrese kendi ağından istek atıyor; iç servislere ulaşılabilir.", "Adresi izin listesiyle sınırla, iç ağ ve bulut üst veri adreslerini engelle.", f"{n.yontem} {n.url}\n{ad}={v}\nGelen bağlantı: {ip}, User-Agent: {ua}", ad); b["yontem"] = n.yontem; yield b
