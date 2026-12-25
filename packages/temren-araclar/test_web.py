#!/usr/bin/env python3
"""temren web testleri: acikli ve guvenli ikiz sayfalar. Yalnizca 127.0.0.x kullanir."""
import base64, contextlib, hashlib, hmac, html, http.server, io, json, os, random, re, shlex, socket, sqlite3, subprocess, sys, tempfile, threading, time, traceback, unittest, urllib.request
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit
B = Path(__file__).parent; sys.path.insert(0, str(B / "files/usr/lib/temren/araclar"))
from temren_arac import cli, proje
from temren_arac.web import bagimlilik, gezgin, jwt, komut
from temren_arac.web.istemci import temizle_url
from temren_arac.web.aktif import Dinleyici

def jeton(g, k, alg="HS256"):
    e = lambda x: base64.urlsafe_b64encode(x).rstrip(b"=").decode(); a = e(json.dumps({"alg": alg}).encode()) + "." + e(json.dumps(g).encode())
    return a + "." + ("" if alg == "none" else e(hmac.new(k.encode(), a.encode(), hashlib.sha256).digest()))

ISTEKLER = []
class Site(http.server.BaseHTTPRequestHandler):
    vt = sqlite3.connect(":memory:", check_same_thread=False); kilit = threading.Lock()
    def log_message(s, *a): pass
    def yaz(s, g, d=200, tur="text/html; charset=utf-8", **b):
        g = g.encode() if isinstance(g, str) else g; s.send_response(d); s.send_header("Content-Type", tur); s.send_header("Content-Length", str(len(g)))
        for k, v in b.items(): s.send_header(k.replace("_", "-"), v)
        s.end_headers(); s.wfile.write(g)
    def sorgu(s, q, p=()):
        with s.kilit: return s.vt.execute(q, p).fetchall()
    def do_POST(s): s.isle(dict(parse_qsl(s.rfile.read(int(s.headers.get("Content-Length", 0))).decode(), keep_blank_values=True)))
    def do_GET(s): s.isle({})
    def isle(s, form):
        p = urlsplit(s.path); q = dict(parse_qsl(p.query, keep_blank_values=True)) | form; y = p.path; ISTEKLER.append((s.command, s.path, s.headers.get("User-Agent", ""), s.server.server_address[0])); S = lambda b: f"<html><body><h1>Dükkan</h1>\n<p>menü</p>\n<p>üst</p>\n{b}\n<p>alt</p>\n<p>iletişim</p>\n</body></html>"
        liste = lambda r: S("\n".join(f"<li>{html.escape(str(x[0]))}</li>" for x in r) or "<p>sonuç yok</p>")
        try:
            if y == "/": return s.yaz(S("".join(f'<a href="{x}">x</a>\n' for x in ("/ara?q=elma", "/ara2?q=elma", "/urun?id=1", "/urun2?id=1", "/hatali?ad=elma", "/hatali2?ad=elma", "/filtre?q=elma", "/degisken?id=3", "/dosya?ad=a.txt", "/dosya2?ad=a.txt", "/git?url=/ara2", "/git2?url=/ara2", "/ping?host=yerel", "/ping2?host=yerel", "/sablon?ad=ali", "/baslik?dil=tr", "/sayi?n=5", "/sayi2?n=5", "/getir?url=/x", "/cikis?x=1", "/hesap/sil?id=1", "/disari", "http://127.0.0.2:%d/gizli?q=1" % s.server.server_address[1], "/uygulama.js")) + '<script src="https://cdn.ornek.net/jquery-1.12.4.min.js"></script><form method="post" action="/yorum"><input name="metin"><input type="submit" name="gonder"></form><form method="get" action="/ara3"><input name="k"></form>'), Set_Cookie="PHPSESSID=abcdef123456; Path=/", Server="Apache/2.4.1")
            if y in ("/ara", "/ara3"): return s.yaz(S("Aranan: " + (q.get("q") or q.get("k", ""))))
            if y == "/ara2": return s.yaz(S("Aranan: " + html.escape(q.get("q", ""))))
            if y == "/urun":
                try: return s.yaz(liste(s.sorgu("SELECT ad FROM urun WHERE id=" + q["id"])))
                except sqlite3.Error: return s.yaz(S("bir sorun oldu"))
            if y == "/urun2": return s.yaz(liste(s.sorgu("SELECT ad FROM urun WHERE id=?", (q.get("id"),))))
            if y == "/hatali": return s.yaz(liste(s.sorgu(f"SELECT ad FROM urun WHERE ad='{q['ad']}'")))
            if y == "/hatali2": return s.yaz(S("sqlite hatası sayfası" if q.get("ad") == "elma" else "aranan bulunamadı"))
            if y == "/filtre": return s.yaz(liste(s.sorgu("SELECT ad FROM urun WHERE ad LIKE ?", (f"%{q.get('q')}%",))))
            if y == "/degisken": return s.yaz(S("\n".join(f"<li>{random.random()}</li>" for _ in range(random.randint(3, 30)))))
            if y == "/dosya": return s.yaz(open(os.path.join("/tmp", q["ad"])).read() if ".." in q["ad"] or q["ad"].startswith("/") else "içerik", tur="text/plain")
            if y == "/dosya2": return s.yaz("içerik: " + os.path.basename(q.get("ad", "")), tur="text/plain")
            if y == "/git": return s.yaz("", 302, Location=q["url"])
            if y == "/git2": return s.yaz("", 302, Location=q.get("url") if re.fullmatch(r"/\w+", q.get("url", "")) else "/")
            if y in ("/ping", "/ping2"): return s.yaz(S("<pre>" + html.escape(subprocess.run("echo ping " + (q["host"] if y == "/ping" else shlex.quote(q.get("host", "").replace("\0", ""))), shell=True, capture_output=True, text=True).stdout) + "</pre>"))
            if y == "/sablon": return s.yaz(S(re.sub(r"\{\{(\d+)\*(\d+)\}\}", lambda m: str(int(m[1])*int(m[2])), html.escape(q["ad"]))))
            if y == "/baslik": s.wfile.write(f"HTTP/1.0 200 OK\r\nContent-Type: text/plain\r\nContent-Language: {q['dil']}\r\n\r\ntamam".encode()); return
            if y == "/sayi": return s.yaz(S(str(int(q["n"]))))
            if y == "/sayi2": return s.yaz(S("ok"), 200) if q.get("n", "").isdigit() else s.yaz(S("geçersiz"), 400)
            if y == "/getir":
                if q["url"].startswith("http://127."):
                    with contextlib.suppress(OSError): urllib.request.urlopen(q["url"], timeout=3).read()
                return s.yaz(S("alındı"))
            if y == "/disari": return s.yaz("", 302, Location=f"http://127.0.0.2:{s.server.server_address[1]}/gizli")
            if y == "/uygulama.js": return s.yaz('/*! jQuery v3.4.1 */ fetch("/api/bilgi?tur=a"); x="/api/sil/5"', tur="application/javascript")
            if y == "/api/bilgi": o = s.headers.get("Origin"); return s.yaz('{"a":1}', tur="application/json", **({"Access_Control_Allow_Origin": o, "Access_Control_Allow_Credentials": "true"} if o else {}))
            if y == "/yorum": return s.yaz(S("Yorum: " + q.get("metin", "")))
            if y == "/.env": return s.yaz("DB_HOST=x\nDB_PASSWORD=cokgizli\n", tur="text/plain")
            if y == "/hesap": k = re.search(r"k=(\w)", s.headers.get("Cookie", "")); return s.yaz(S(f"<a href='/kayit/1'>1</a><a href='/kayit2/1'>2</a>Merhaba {k[1]}") if k else "giriş", 200 if k else 401)
            if y == "/kayit/1": return s.yaz(S("Sahibi: a@ornek.com"))
            if y == "/kayit2/1": return s.yaz(S("Sahibi: a@ornek.com")) if "k=a" in s.headers.get("Cookie", "") else s.yaz("yasak", 403)
            return s.yaz(S("Tek sayfa uygulaması"))                  # her adrese 200: yanlis alarm sinamasi
        except (BrokenPipeError, ConnectionError): pass
        except Exception: s.yaz("<pre>" + html.escape(traceback.format_exc(), False) + "</pre>", 500)

class Web(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        Site.vt.executescript("CREATE TABLE urun(id INTEGER, ad TEXT); INSERT INTO urun VALUES (1,'elma'),(2,'armut'),(3,'yeşil elma');")
        c.t = tempfile.TemporaryDirectory(); os.environ.update(TEMREN_PROJELER=c.t.name + "/P", XDG_CONFIG_HOME=c.t.name + "/c")
        c.s = Dinleyici(("127.0.0.1", 0), Site); c.port = c.s.server_address[1]; c.s2 = Dinleyici(("127.0.0.2", c.port), Site)
        for x in (c.s, c.s2): threading.Thread(target=x.serve_forever, daemon=True).start()
        c.u = f"http://127.0.0.1:{c.port}/"; proje.yeni("web", ["127.0.0.1"])
        with socket.create_server(("127.0.0.1", 0)) as k: g = k.getsockname()[1]
        c.r, c.o = c.kos("web", "tara", c.u, "--aktif", "--form", "--hiz", "5000", "--geri-cagri", f"127.0.0.1:{g}", "--kaydet"); c.v = json.loads(next(Path(c.t.name, "P/web/web").glob("*.json")).read_text("utf-8")); c.istek = list(ISTEKLER)
        c.k = {(b["kural"], urlsplit(u.split(" ")[0]).path) for b in c.v["bulgular"] for u in [b["url"], *b["diger"]]}
    @classmethod
    def tearDownClass(c): c.s.shutdown(); c.s2.shutdown(); c.s.server_close(); c.s2.server_close(); Site.vt.close(); c.t.cleanup()
    @staticmethod
    def kos(*a):
        o = io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o): r = cli.main(list(a))
        return r, o.getvalue()
    def test_bulunanlar(s):
        s.assertEqual(s.r, 0, s.o)
        for x in (("xss", "/ara"), ("xss", "/ara3"), ("xss", "/yorum"), ("sql", "/urun"), ("sql", "/hatali"), ("dosya-yolu", "/dosya"), ("yonlendirme", "/git"), ("komut", "/ping"), ("sablon", "/sablon"), ("baslik-enj", "/baslik"), ("hata-izi", "/sayi"), ("ssrf", "/getir"), ("cors", "/api/bilgi"), ("dosya/.env", "/.env"), ("csrf", "/yorum")):
            with s.subTest(x): s.assertIn(x, s.k)
        s.assertLessEqual({"baslik-eksik", "surum-sizmasi", "cerez", "sri", "js-surum"}, {k for k, _ in s.k})
    def test_yanlis_alarm(s):
        for k, y in s.k:
            with s.subTest((k, y)): s.assertNotIn(y, ("/ara2", "/urun2", "/hatali2", "/filtre", "/degisken", "/dosya2", "/git2", "/ping2", "/sayi2"))
        s.assertEqual([k for k in s.k if k[0].startswith("dosya/")], [("dosya/.env", "/.env")])
    def test_sinirlar(s):
        s.assertFalse([x for x in s.istek if x[3] != "127.0.0.1"], "kapsam disina istek"); s.assertFalse([x for x in s.istek if re.match(r"/(cikis|hesap/sil|api/sil)", x[1])], "sakincali adrese istek")
        s.assertTrue(all("temren-web/1.3 (" + s.v["kod"] in x[2] for x in s.istek if not re.fullmatch(r"/[0-9a-f]{16}", x[1])))
        s.assertEqual(s.kos("web", "tara", s.u.replace("127.0.0.1", "127.0.0.2"))[0], 2); s.assertEqual(s.kos("web", "tara", "http://ornek.com")[0], 2)
    def test_gizli_ve_kayit(s):
        s.assertNotIn("cokgizli", json.dumps(s.v)); p = proje.etkin(); n = len(p.b["bulgular"]); s.assertGreater(n, 12); s.assertTrue(all(b["owasp"] for b in p.b["bulgular"]))
        komut.kaydet(p, s.v["bulgular"]); s.assertEqual(len(p.b["bulgular"]), n)             # ikinci kez eklenmez
        s.assertEqual(s.kos("web", "liste", "--isaretle", "a07-1", "gecti", "--not", "x<b>")[0], 0); s.assertEqual(s.kos("web", "liste", "--isaretle", "Z1", "gecti")[0], 2); s.assertIn("[Geçti] A07-1", s.kos("web", "liste")[1])
        s.assertEqual(s.kos("rapor")[0], 0); h = max((p.yol/"rapor").glob("*.html")).read_text("utf-8"); s.assertIn("OWASP Top 10:2025", h); s.assertNotRegex(h, r"<t[0-9a-f]{8}>|x<b>")
        s.assertEqual(next(iter((p.yol/"web").glob("*.json"))).stat().st_mode & 0o777, 0o600)
    def test_edilgen(s):
        n = len(ISTEKLER); r, o = s.kos("web", "tara", s.u, "--hiz", "5000"); s.assertEqual(r, 0, o); y = ISTEKLER[n:]; s.assertIn("--aktif", o); s.assertFalse([x for x in y if x[0] == "POST" or "%27" in x[1].split("?")[-1] and "?" in x[1]])
    def test_erisim(s):
        r, o = s.kos("web", "erisim", s.u + "hesap", "--a", "Cookie: k=a", "--b", "Cookie: k=b", "--isaret", "a@ornek.com", "--hiz", "5000"); s.assertEqual(r, 0, o)
        s.assertRegex(o, r"Kritik.*oturum açmadan"); s.assertRegex(o, r"Yüksek.*B hesabıyla"); s.assertNotRegex(o, r"(?m)^        .*kayit2")
        s.assertEqual(s.kos("web", "erisim", s.u + "hesap", "--a", "Cookie: k=a", "--isaret", "yok@x", "--hiz", "5000")[0], 2)

class Parca(unittest.TestCase):
    def test_sure(s):
        class Y(http.server.BaseHTTPRequestHandler):
            def log_message(i, *a): pass
            def do_GET(i): time.sleep(4 if "SLEEP%284" in i.path else 0); i.send_response(200); i.send_header("Content-Length", "2"); i.end_headers(); i.wfile.write(b"ok")
        h = Dinleyici(("127.0.0.1", 0), Y); threading.Thread(target=h.serve_forever, daemon=True).start()
        from temren_arac.web.aktif import Denetci; from temren_arac.web.istemci import Istemci
        with tempfile.TemporaryDirectory() as t:
            os.environ.update(TEMREN_PROJELER=t + "/P", XDG_CONFIG_HOME=t + "/c"); i = Istemci(proje.yeni("z", ["127.0.0.1"]), 5000); b = list(Denetci(i, True).dene(gezgin.Nokta(f"http://127.0.0.1:{h.server_address[1]}/", "GET", [("a", "x")], "")))
        h.shutdown(); h.server_close(); s.assertEqual([x["baslik"] for x in b], ["SQL enjeksiyonu (süre tabanlı)"])
    def test_jwt(s):
        t = lambda g, k="uzun-ve-rastgele-bir-anahtar-91", a="HS256": {x[2] for x in jwt.incele(jeton(g, k, a))}; n = int(time.time())
        s.assertEqual(t({"exp": n+600, "iat": n}), set()); s.assertEqual(t({"exp": n+600, "iat": n}, "secret"), {"JWT zayıf anahtarla imzalı"}); s.assertEqual(t({"exp": n+600, "iat": n}, a="none"), {"İmzasız JWT"}); s.assertEqual(t({"password": "x"}), {"JWT süresiz", "JWT içinde gizli bilgi"}); s.assertEqual(jwt.incele("a.b.c"), [])
    def test_sakincali(s):
        for u in ("/logout", "/user/logout.php", "/a?action=delete&id=1", "/log-out", "/cikis", "/sil/5", "/rest/user/change-password", "/parola-degistir"): s.assertTrue(gezgin.SAKINCALI.search(u), u)
        for u in ("/silah", "/dropdown", "/login", "/resettled", "/basil", "/clearance", "/setups-list", "/password"): s.assertFalse(gezgin.SAKINCALI.search(u), u)
    def test_url(s):
        s.assertIsNone(temizle_url("javascript:alert(1)")); s.assertIsNone(temizle_url("http://[x")); s.assertEqual(temizle_url("HTTP://a:b@Ornek.com/x y?q=ş#z"), "http://ornek.com/x%20y?q=%C5%9F")
    def test_kilit(s):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); w = lambda a, m: ((t/a).write_text(m), bagimlilik.oku(t/a))[1]
            s.assertEqual(w("package-lock.json", '{"packages":{"":{"version":"1.0.0"},"node_modules/a/node_modules/@b/c":{"version":"1.2.3"}}}'), ([("npm", "@b/c", "1.2.3")], 0)); s.assertEqual(w("requirements.txt", "Django==3.2.1 # x\nrequests[socks]==2.0\nflask>=1\n-r b\n"), ([("PyPI", "Django", "3.2.1"), ("PyPI", "requests", "2.0")], 1))
            s.assertEqual(w("yarn.lock", '"@b/c@^1.0", "@b/c@^1.1":\n  version "1.2.3"\n\nlodash@^4:\n  version "4.17.1"\n')[0], [("npm", "@b/c", "1.2.3"), ("npm", "lodash", "4.17.1")]); s.assertEqual(w("go.mod", "module x.y/z\ngo 1.22\nrequire (\n\tgithub.com/a/b v1.2.3\n)\n")[0], [("Go", "github.com/a/b", "1.2.3")])
            s.assertEqual(w("poetry.lock", '[[package]]\nname="a"\nversion="1.0"\n')[0], [("PyPI", "a", "1.0")]); s.assertEqual(w("composer.lock", '{"packages":[{"name":"a/b","version":"v1.0"}]}')[0], [("Packagist", "a/b", "1.0")]); s.assertEqual(w("Gemfile.lock", "GEM\n  specs:\n    rails (6.0.0)\n      rack (~> 2.0)\n")[0], [("RubyGems", "rails", "6.0.0")]); s.assertEqual(len(bagimlilik.bul(t)), 7)
        for u, m, b in (("https://c/jquery-1.12.4.min.js", "", ("jquery", "1.12.4")), ("https://c/ajax/libs/jquery/3.4.1/jquery.min.js", "", ("jquery", "3.4.1")), ("https://c/npm/bootstrap@4.0.0/dist/x.js", "", ("bootstrap", "4.0.0")), ("https://c/a.js", "/*! jQuery v3.4.1 | (c)", ("jquery", "3.4.1")), ("https://c/a.js", "x", None)): s.assertEqual(bagimlilik.js_surum(u, m), b)
if __name__ == "__main__": unittest.main()
