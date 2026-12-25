"""Hedefe ek yuk bindirmeyen ya da birkac zararsiz istekle yapilan denetimler."""
import datetime as dt, ipaddress, re, secrets, socket, ssl
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit
from . import jwt

def bulgu(kural, owasp, onem, baslik, url, aciklama, cozum, kanit="", param="", guven="kesin"):
    return {"kural": kural, "owasp": owasp, "onem": onem, "baslik": baslik, "url": url, "param": param, "aciklama": aciklama, "cozum": cozum, "kanit": kanit[:3000], "guven": guven}

IZ = re.compile(r"Traceback \(most recent call last\)|\bat [\w$.]+\([\w$]+\.java:\d+\)|(?:Fatal error|Parse error|Warning|Notice|Uncaught \w+)</?b?>?:.{0,300}? on line <?b?>?\d+|Server Error in '[^']*' Application|"
                r"\bat .{1,80}\(?(?:/|[A-Z]:\\|file:)[^\s()]+\.[cm]?[jt]s:\d+:\d+\)?|SQLSTATE\[|You're seeing this error because you have <code>DEBUG = True|Whoops, looks like something went wrong|goroutine \d+ \[running\]|\.rb:\d+:in [`']", re.S)
OTURUM = re.compile(r"sess|sid$|auth|token|jwt|remember|login", re.I)
SERI = re.compile(r"^(rO0AB|AAEAAAD/////|gAS[UV]|[OaC]:\d+:[\"{])")

def kesit(metin, m, once=60, sonra=300): return metin[max(0, m.start()-once):m.end()+sonra].strip()

def basliklar(y, https):
    var = lambda ad: y.b(ad); csp = var("content-security-policy"); eksik = []
    if not csp: eksik.append("Content-Security-Policy")
    if "nosniff" not in var("x-content-type-options").lower(): eksik.append("X-Content-Type-Options: nosniff")
    if not var("x-frame-options") and "frame-ancestors" not in csp: eksik.append("X-Frame-Options ya da CSP frame-ancestors")
    if https and not var("strict-transport-security"): eksik.append("Strict-Transport-Security")
    if not var("referrer-policy"): eksik.append("Referrer-Policy")
    if eksik: yield bulgu("baslik-eksik", "A02", "dusuk", "Güvenlik başlıkları eksik", y.url, "Yanıtta bulunmayan başlıklar: " + ", ".join(eksik), "Başlıkları web sunucusunda bütün yanıtlara ekle.", "\n".join(f"{k}: {v}" for k, v in y.basliklar if k.lower() != "set-cookie"))
    s = [f"{k}: {v}" for k, v in y.basliklar if k.lower() in ("server", "x-powered-by", "x-aspnet-version", "x-generator") and re.search(r"\d+\.\d+", v)]
    if s: yield bulgu("surum-sizmasi", "A02", "bilgi", "Yazılım sürümü görünüyor", y.url, "Sürüm bilgisi saldırgana bilinen açıkları aramada yardım eder: " + "; ".join(s), "Sürümü başlıklardan kaldır (ServerTokens Prod, expose_php=Off).", "\n".join(s))

def cerezler(y, https):
    for c in y.hepsi("set-cookie"):
        ad, _, kalan = c.partition("="); ad = ad.strip(); deger = kalan.split(";")[0]; o = c.lower().split(";")[1:]; o = [x.strip() for x in o]; e = []
        if deger in ("", "deleted"): continue
        if OTURUM.search(ad):
            if "httponly" not in o: e.append("HttpOnly")
            if https and "secure" not in o: e.append("Secure")
            if not any(x.startswith("samesite") for x in o): e.append("SameSite")
            if e: yield bulgu("cerez", "A02", "orta" if {"HttpOnly", "Secure"} & set(e) else "dusuk", f"Oturum çerezinde eksik ayar: {ad}", y.url, "Eksik: " + ", ".join(e), "Oturum çerezini HttpOnly, Secure ve SameSite=Lax ile gönder.", f"Set-Cookie: {ad}=…;" + c.partition(";")[2], ad)
        if SERI.match(unquote(deger)): yield bulgu("seri-nesne", "A08", "yuksek", f"Çerezde seri hale getirilmiş nesne: {ad}", y.url, "Sunucu bu değeri imzasını denetlemeden açıyorsa kod çalıştırmaya yol açabilir.", "Nesne yerine imzalı, basit veri (JSON) kullan.", f"{ad}={deger[:200]}", ad, "olası")

def sayfa(y, https):
    """Her sayfada ek istek yapmadan bakilanlar."""
    yield from cerezler(y, https); m = y.metin if len(y.govde) < 1 << 20 and "javascript" not in y.b("content-type") else ""; i = IZ.search(m)
    if i: yield bulgu("hata-izi", "A10", "orta", "Hata ayrıntısı dışarı sızıyor", y.url, "Yanıtta yığın izi ya da çerçeve hata iletisi var; dosya yolu ve kod yapısı görünüyor.", "Canlıda hata ayıklamayı kapat; kullanıcıya genel ileti göster, ayrıntıyı günlüğe yaz.", kesit(m, i))
    if y.html and re.search(r"<title>(Index of /|Directory listing for)|<h1>Index of /", m, re.I): yield bulgu("dizin-listesi", "A02", "orta", "Dizin içeriği listeleniyor", y.url, "Klasördeki bütün dosyalar görünüyor.", "Otomatik dizin listesini kapat (Options -Indexes, autoindex off).", m[:600])
    for k, v in parse_qsl(urlsplit(y.url).query):
        if re.fullmatch(r"(php|j|asp)?sess(ion)?_?id|sid|access_?token|auth_?token", k, re.I) and len(v) > 7: yield bulgu("oturum-adreste", "A07", "orta", "Oturum kimliği adreste taşınıyor", y.url, f"'{k}' geçmişe, günlüklere ve başka sitelere (Referer) sızar.", "Oturum kimliğini yalnızca çerezde ya da Authorization başlığında taşı.", param=k)
    yield from gizliler(y.metin, y.url)
    for t in set(jwt.BUL.findall(m + " " + " ".join(y.hepsi("set-cookie")))):
        for o, onem, b, a, c in jwt.incele(t): yield bulgu("jwt-" + b, o, onem, b, y.url, a, c, t.rpartition(".")[0] + ".…")

def formlar(g):
    for y, h, f in g.form:
        parola = any(t == "password" for _, t, _ in f["alan"])
        if parola and h.startswith("http://") and not yerel(urlsplit(h).hostname): yield bulgu("parola-http", "A04", "yuksek", "Parola şifresiz gönderiliyor", h, "Giriş formu http adresine gidiyor; ağdaki herkes parolayı okuyabilir.", "Siteyi tümüyle HTTPS'e taşı.")
        if parola and f["yontem"] == "GET": yield bulgu("parola-get", "A07", "yuksek", "Parola adres satırında gönderiliyor", h, "Form GET kullanıyor; parola geçmişe ve günlüklere yazılır.", "Formu POST yap.")
        if f["yontem"] == "POST" and not any(re.search(r"csrf|xsrf|token|nonce|authenticity|viewstate", k, re.I) for k, _, _ in f["alan"]):
            yield bulgu("csrf", "A01", "dusuk", "Formda CSRF jetonu görünmüyor", h, "Başka bir site, oturumu açık kullanıcı adına bu formu gönderebilir. SameSite çerezi ya da başlık denetimi varsa sorun olmayabilir.", "Her forma oturuma bağlı, tahmin edilemez jeton ekle; çerezde SameSite kullan.", "Alanlar: " + ", ".join(k for k, _, _ in f["alan"]), guven="olası")

def betikler(g):
    dis = sorted({(urlsplit(u).netloc, u, s) for u, (sri, s) in g.betik.items() if not sri and urlsplit(u).netloc != g.host})
    if dis: yield bulgu("sri", "A08", "dusuk", "Dış betikler bütünlük denetimi olmadan yükleniyor", dis[0][2], "Bu sunuculardan biri ele geçirilirse sitede istenen kod çalışır: " + ", ".join(sorted({d[0] for d in dis})), "script etiketine integrity ve crossorigin ekle ya da dosyayı kendi sunucunda barındır.", "\n".join(d[1] for d in dis[:20]))

def yerel(h):
    try: return ipaddress.ip_address(h).is_loopback
    except ValueError: return h == "localhost"

def aktarim(ist, url):
    """TLS surumu, sertifika ve HTTP->HTTPS yonlendirmesi."""
    p = urlsplit(url); h = p.hostname; ist.izinli(h)
    if p.scheme == "http":
        if not yerel(h):
            y = ist.iste(url, oturum=False)
            if y and not y.b("location").startswith("https://"): yield bulgu("http", "A04", "orta", "Site şifresiz HTTP ile sunuluyor", url, "Trafik yolda okunabilir ve değiştirilebilir.", "HTTPS'i zorunlu kıl, HTTP isteklerini kalıcı yönlendir.")
        return
    port = p.port or 443
    try:
        with socket.create_connection((h, port), 8) as s, ssl.create_default_context().wrap_socket(s, server_hostname=h) as t:
            gun = (dt.datetime.fromtimestamp(ssl.cert_time_to_seconds(t.getpeercert()["notAfter"])) - dt.datetime.now()).days
            if gun < 21: yield bulgu("sertifika-suresi", "A04", "dusuk", f"Sertifika {gun} gün sonra bitiyor", url, "Süre dolunca tarayıcılar siteyi engeller.", "Sertifika yenilemeyi otomatikleştir.")
    except ssl.SSLCertVerificationError as e: yield bulgu("sertifika", "A04", "yuksek", "Sertifika geçerli değil", url, f"Doğrulama hatası: {e.verify_message}", "Alan adıyla eşleşen, tanınan bir kurumdan alınmış sertifika kur.", e.verify_message)
    except OSError: pass
    for ad in ("TLSv1", "TLSv1_1"):
        c = ssl._create_unverified_context(); c.set_ciphers("ALL:@SECLEVEL=0")
        try:
            c.minimum_version = c.maximum_version = getattr(ssl.TLSVersion, ad)
            with socket.create_connection((h, port), 8) as s, c.wrap_socket(s, server_hostname=h) as t: yield bulgu("eski-tls", "A04", "orta", f"Eski şifreleme açık: {t.version()}", url, "TLS 1.0 ve 1.1 bilinen zayıflıklar içerir.", "Yalnızca TLS 1.2 ve 1.3 kullan.", f"{t.version()} {t.cipher()[0]}")
        except (OSError, ValueError): pass
    if port == 443:
        y = ist.iste(f"http://{h}/", oturum=False)
        if y and y.durum < 400 and not y.b("location").startswith("https://"): yield bulgu("http", "A04", "orta", "HTTP, HTTPS'e yönlendirilmiyor", f"http://{h}/", "İlk istek şifresiz gidebilir ve araya girilebilir.", "80 numaralı porttan HTTPS'e kalıcı yönlendir.", f"{y.durum}")

GIZLI = [("Özel anahtar", r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----", "kritik"), ("Stripe gizli anahtarı", r"\b[sr]k_live_[0-9A-Za-z]{20,}", "kritik"), ("GitHub jetonu", r"\b(?:gh[pousr]_[0-9A-Za-z]{36}|github_pat_\w{60,})", "kritik"), ("AWS erişim anahtarı", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b", "yuksek"),
    ("Slack jetonu", r"\bxox[abprs]-[0-9A-Za-z-]{20,}", "kritik"), ("Anthropic anahtarı", r"\bsk-ant-[\w-]{30,}", "kritik"), ("OpenAI anahtarı", r"\bsk-(?:proj-)?[A-Za-z0-9_-]{40,}", "kritik"), ("SendGrid anahtarı", r"\bSG\.[\w-]{20,}\.[\w-]{40,}", "kritik"), ("Telegram bot jetonu", r"\b\d{8,10}:AA[\w-]{33}\b", "yuksek"),
    ("Parolalı bağlantı adresi", r"\b(?:mongodb(?:\+srv)?|postgres(?:ql)?|mysql|redis|amqps?)://[^\s:/@\"'`]+:[^\s@\"'`]{3,}@[\w.-]+", "kritik")]
ORNEK = re.compile(r"example|xxxx|your[-_]|placeholder|<[^>]*>|\$\{|user:pass|:password@|0000000|1234567890", re.I)

def gizliler(metin, url):
    """Sayfa ve betiklerde acikta kalan anahtarlar. Kanitta degerin yalnizca basi durur."""
    for ad, k, onem in GIZLI:
        for m in list(re.finditer(k, metin))[:5]:
            if ORNEK.search(m[0]) or (ad == "OpenAI anahtarı" and (m[0].startswith("sk-ant-") or not re.search(r"\d", m[0]) or not re.search(r"[A-Z]", m[0]))): continue
            yield bulgu("gizli-" + ad, "A04", onem, f"Açıkta gizli bilgi: {ad}", url, "Değer herkese gönderilen dosyada duruyor; bulan kişi adınıza kullanabilir.", "Değeri hemen iptal edip yenile; yalnızca sunucuda, gizli bilgi deposunda tut.", f"{m[0][:12]}… ({len(m[0])} karakter)")

def haritalar(ist, g):
    """Acik kaynak haritalari ozgun kaynak kodu verir."""
    n = 0
    for y in g.sayfa:
        if "javascript" not in y.b("content-type") or n >= 6: continue
        m = re.search(r"[#@] ?sourceMappingURL=([^\s*]+\.map)", y.metin[-600:]); n += bool(m)
        z = m and ist.iste(urljoin(y.url, m[1])) if m and urlsplit(urljoin(y.url, m[1])).netloc == g.host else None
        if not z or z.durum != 200 or not re.search(r'"sources"\s*:', z.metin): continue
        t = z.metin; dolu = '"sourcesContent"' in t
        yield bulgu("kaynak-haritasi", "A02", "dusuk" if dolu else "bilgi", "Kaynak haritası herkese açık", z.url, "Uygulamanın özgün kaynak kodu okunabiliyor." if dolu else "Özgün dosya adları görünüyor.", "Canlı derlemede kaynak haritası üretme ya da dışarıya kapat.", ", ".join(re.findall(r'"((?:webpack://|\.\.?/|src/)[^"]{1,120})"', t[:200000])[:15]))
        yield from gizliler(t, z.url)

_env = lambda b: re.search(rb"(?m)^[A-Z][A-Z0-9_]{2,}\s*=", b) and b"<html" not in b[:500].lower() and b"{" not in b[:1]
DOSYA = [("/.git/HEAD", lambda b: re.match(rb"ref: refs/|[0-9a-f]{40}\s*$", b), "yuksek", "Git deposu açıkta", "Kaynak kod ve geçmiş indirilebilir."), ("/.env", _env, "kritik", "Ortam dosyası (.env) açıkta", "Parola ve anahtarlar okunabilir."),
    ("/.svn/wc.db", lambda b: b[:15] == b"SQLite format 3", "yuksek", "SVN deposu açıkta", "Kaynak kod indirilebilir."), ("/.DS_Store", lambda b: b[4:8] == b"Bud1", "dusuk", ".DS_Store açıkta", "Klasördeki dosya adları görünür."),
    ("/.htpasswd", lambda b: re.match(rb"[\w.-]+:(\$|\{SHA)", b), "kritik", ".htpasswd açıkta", "Parola özetleri okunabilir."), ("/web.config", lambda b: b"<configuration" in b[:500], "yuksek", "web.config açıkta", "Sunucu ayarları okunabilir."),
    ("/wp-config.php.bak", lambda b: b"DB_PASSWORD" in b, "kritik", "WordPress ayar yedeği açıkta", "Veritabanı parolası okunabilir."), ("/config.php.bak", lambda b: b"<?php" in b[:200], "yuksek", "PHP ayar yedeği açıkta", "Kaynak kod okunabilir."),
    ("/backup.sql", lambda b: re.search(rb"CREATE TABLE|INSERT INTO", b[:200000]), "kritik", "Veritabanı yedeği açıkta", "Bütün veriler indirilebilir."), ("/dump.sql", lambda b: re.search(rb"CREATE TABLE|INSERT INTO", b[:200000]), "kritik", "Veritabanı yedeği açıkta", "Bütün veriler indirilebilir."),
    ("/phpinfo.php", lambda b: b"PHP Version" in b and b"phpinfo" in b, "orta", "phpinfo açıkta", "Sunucu ayarları ve ortam değişkenleri görünür."), ("/server-status", lambda b: b"Apache Server Status" in b, "orta", "Apache server-status açıkta", "Başka kullanıcıların istekleri görünür."),
    ("/actuator/env", lambda b: b'"propertySources"' in b, "yuksek", "Spring actuator/env açıkta", "Uygulama ayarları okunabilir."), ("/actuator", lambda b: b'"_links"' in b and b"actuator" in b, "orta", "Spring actuator açıkta", "Yönetim uçları dışarıya açık."),
    ("/elmah.axd", lambda b: b"Error Log for" in b, "yuksek", "ELMAH hata günlüğü açıkta", "Hatalar ve oturum çerezleri okunabilir."), ("/metrics", lambda b: b[:200].startswith(b"# HELP") or b"\n# TYPE " in b[:3000], "dusuk", "Ölçüm ucu (/metrics) açıkta", "İç yapı ve yük bilgisi görünür."),
    ("/openapi.json", lambda b: re.search(rb'"(openapi|swagger)"\s*:', b[:3000]), "bilgi", "API tanımı herkese açık", "Bütün API uçları listeleniyor."), ("/swagger.json", lambda b: re.search(rb'"(openapi|swagger)"\s*:', b[:3000]), "bilgi", "API tanımı herkese açık", "Bütün API uçları listeleniyor."),
    ("/v3/api-docs", lambda b: re.search(rb'"openapi"\s*:', b[:3000]), "bilgi", "API tanımı herkese açık", "Bütün API uçları listeleniyor."), ("/graphql?query=%7B__schema%7BqueryType%7Bname%7D%7D%7D", lambda b: b'"__schema"' in b and b'"queryType"' in b, "dusuk", "GraphQL şeması herkese açık", "Bütün sorgu ve tipler listelenebilir.")]

def gizle(b):
    """Kanitta parola degeri birakma."""
    m = b[:1500].decode("utf-8", "replace"); m = re.sub(r"(?m)^(\s*[\w.-]+\s*[=:]\s*).+$", r"\1…", m); return "".join(c if c.isprintable() or c == "\n" else "." for c in m)

def dosyalar(ist, kok):
    for yol, sinama, onem, b, a in DOSYA:
        y = ist.iste(urljoin(kok, yol))
        if y and y.durum == 200 and sinama(y.govde): yield bulgu("dosya" + yol.split("?")[0], "A02", onem, b, y.url, a, "Dosyayı web kökünden kaldır ya da erişimi kapat; içinde parola varsa değiştir.", gizle(y.govde))

def yontemler(ist, kok):
    r = "temren" + secrets.token_hex(4); y = ist.iste(kok, "TRACE", ek={"X-Temren": r}, oturum=False)
    if y and y.durum == 200 and r in y.metin and "message/http" in y.b("content-type"): yield bulgu("trace", "A02", "dusuk", "TRACE yöntemi açık", kok, "Sunucu istek başlıklarını geri yansıtıyor.", "TRACE yöntemini kapat (TraceEnable off).", y.metin[:400])

def cors(ist, url):
    k = f"https://{secrets.token_hex(4)}.temren.invalid"
    for o in (k, "null"):
        y = ist.iste(url, ek={"Origin": o})
        if y and y.b("access-control-allow-origin") == o:
            c = y.b("access-control-allow-credentials").lower() == "true"
            yield bulgu("cors", "A01", "yuksek" if c else "dusuk", "CORS her siteye izin veriyor", url, f"Sunucu gelen Origin değerini ({o}) aynen onaylıyor" + (" ve çerez gönderilmesine izin veriyor; başka bir site kullanıcının verisini okuyabilir." if c else "."), "İzin verilen kaynakları sabit bir listeyle sınırla.", f"Origin: {o}\nAccess-Control-Allow-Origin: {o}\nAccess-Control-Allow-Credentials: {y.b('access-control-allow-credentials') or '-'}"); return
