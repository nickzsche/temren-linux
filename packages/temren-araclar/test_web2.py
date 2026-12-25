#!/usr/bin/env python3
"""temren web: tarayici, JSON, OpenAPI, giris, kalici XSS testleri. Yalnizca 127.0.0.x kullanir."""
import contextlib, html, http.server, io, json, os, random, re, secrets, sys, tempfile, threading, unittest
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit
B = Path(__file__).parent; sys.path.insert(0, str(B / "files/usr/lib/temren/araclar"))
from temren_arac import cli, proje
from temren_arac.web import apitanim, gezgin, tarayici
from temren_arac.web.aktif import Denetci, Dinleyici
from temren_arac.web.istemci import Istemci

UYE = {"ali": "dogru-parola"}; ISTEK = []
SPA = """<html><body><div id=a></div><input id=ara type=text><button id=yeni>Yeni</button><button id=sil>Hesabı sil</button><img src="http://127.0.0.2:%d/izleme.png">
<script src="/kod.js"></script></body></html>"""
KOD = """const k='/ap'+'i/';fetch(k+'urunler?ara=');fetch('http://127.0.0.2:%d/disari');fetch(k+'silinecek/delete');new WebSocket('ws://127.0.0.2:%d/soket');
function ciz(){const q=decodeURIComponent((location.hash.split('ad=')[1]||''));if(location.hash.startsWith('#/kotu'))document.getElementById('a').innerHTML='Ad: '+q;else if(location.hash.startsWith('#/iyi'))document.getElementById('a').textContent='Ad: '+q;}
onhashchange=ciz;ciz();document.getElementById('ara').addEventListener('keydown',e=>{if(e.key=='Enter')location.hash='#/kotu?ad='+e.target.value});
document.getElementById('yeni').onclick=()=>{fetch(k+'kullanici',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ad:'ali',yas:5,ic:{x:[1]}})});location.hash='#/iyi?ad=a'};
document.getElementById('sil').onclick=()=>fetch(k+'hesap-sil-dugmesi')"""
API = {"openapi": "3.0.0", "servers": [{"url": "/api"}], "paths": {"/oge/{no}": {"get": {"parameters": [{"name": "no", "in": "path", "schema": {"type": "integer"}}]}, "delete": {}}, "/ara": {"get": {"parameters": [{"name": "s", "in": "query", "schema": {"type": "string", "example": "elma"}}]}},
    "/kisi": {"post": {"requestBody": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/K"}}}}}}}, "components": {"schemas": {"K": {"type": "object", "properties": {"eposta": {"type": "string", "format": "email"}, "yas": {"type": "integer"}, "ust": {"$ref": "#/components/schemas/K"}}}}}}

class Site(http.server.BaseHTTPRequestHandler):
    yorum, oturum, dusur, say = [], set(), 0, {}; kilitli = False
    def log_message(s, *a): pass
    def yaz(s, g, d=200, tur="text/html; charset=utf-8", **b):
        g = json.dumps(g).encode() if isinstance(g, (dict, list)) else g.encode(); s.send_response(d); s.send_header("Content-Type", "application/json" if tur == "json" else tur); s.send_header("Content-Length", str(len(g)))
        for k, v in b.items(): s.send_header(k.replace("_", "-"), v)
        s.end_headers(); s.wfile.write(g)
    def do_GET(s): s.isle("")
    def do_POST(s): s.isle(s.rfile.read(int(s.headers.get("Content-Length", 0))).decode())
    def isle(s, g):
        p = urlsplit(s.path); q = dict(parse_qsl(p.query, keep_blank_values=True)); y = p.path; P = s.server.server_address[1]; ISTEK.append((s.command, s.path, g, s.server.server_address[0])); f = dict(parse_qsl(g, keep_blank_values=True)); C = type(s)
        try: j = json.loads(g)
        except ValueError: j = {}
        ot = re.search(r"o=(\w+)", s.headers.get("Cookie", "")); ot = ot and ot[1] in C.oturum
        with contextlib.suppress(BrokenPipeError, ConnectionError):
            if y == "/spa": return s.yaz(SPA % P)
            if y == "/kod.js": return s.yaz(KOD % (P, P), tur="application/javascript")
            if y == "/api/urunler": return s.yaz({"error": "SQLITE_ERROR: near \"x\": syntax error"} if "'" in q.get("ara", "") else [], 500 if "'" in q.get("ara", "") else 200, "json")
            if y == "/api/kullanici": return s.yaz({"ok": 1}, tur="json")
            if y in ("/api/giris", "/api/giris2"):                   # ilki MongoDB gibi islec kabul eder
                e, r = j.get("e"), "e0"
                if y.endswith("2") and not isinstance(e, str): return s.yaz({"hata": "geçersiz"}, 400, "json")
                ok = e in UYE if isinstance(e, str) else isinstance(e, dict) and any(all((v != x if o == "$ne" else v == x) for o, x in e.items()) for v in UYE)
                return s.yaz({"jeton": "x" * 50, "ad": "ali"} if ok else {"hata": "yok", "aranan": e}, 200 if ok else 401, "json")
            if m := re.fullmatch(r"/oge/([^/]+)", y): v = unquote(m[1]); return s.yaz("<p>Bulunan: " + v) if v.isdigit() or v.startswith("5") else s.yaz("yok", 404)
            if y == "/defter": return s.yaz('<form method=post action=/defter-yaz><input name=metin></form><form method=post action=/defter2-yaz><input name=metin2></form><a href="/oge/5">o</a><a href="/liste">l</a>')
            if y in ("/defter-yaz", "/defter2-yaz"): C.yorum.append(f.get("metin") if "metin" in f else html.escape(f.get("metin2", ""))); return s.yaz("", 302, Location="/defter")
            if y == "/liste": return s.yaz("<ul>" + "".join(f"<li>{x}</li>" for x in C.yorum))
            if y in ("/giris", "/giris-guvenli"):
                form = f'<form method=post><input type=hidden name=jeton value={secrets.token_hex(8)}><input name=kul><input type=password name=par><button name=b>Giriş</button></form>'
                if s.command == "GET": return s.yaz(form)
                if not f.get("jeton"): return s.yaz("jeton yok", 400)
                k = f.get("kul")
                if y.endswith("guvenli"):
                    C.say[k] = C.say.get(k, 0) + 1
                    return s.yaz("Hatalı bilgiler" + form, 429 if C.say[k] > 5 else 200)
                if UYE.get(k) == f.get("par"): o = secrets.token_hex(8); C.oturum.add(o); return s.yaz("", 302, Location="/panel", Set_Cookie=f"o={o}; HttpOnly; SameSite=Lax")
                return s.yaz(("Parola yanlış" if k in UYE else "Böyle bir kullanıcı yok, önce kayıt olman gerekiyor") + form)
            if y.startswith("/panel"):
                if not ot: return s.yaz("", 302, Location="/giris")
                if y == "/panel/2": C.oturum.clear(); return s.yaz("ikinci sayfa <a href=/panel/uc?q=a>3</a>")     # oturum burada duser
                if y == "/panel/uc": return s.yaz("<html>gizli arama " + q.get("q", "") + "</html>")
                return s.yaz("Hoş geldin <a href=/panel/2>2</a>")
            if y == "/harita": return s.yaz("<script src=/paket.js></script><script src=/paket2.js></script>")
            if y == "/paket.js": return s.yaz('const a="' + "sk_" + "live_" + "aB3" * 9 + '";k="mongodb://user:pass@ornek";\n//# sourceMappingURL=paket.js.map', tur="application/javascript")
            if y == "/paket2.js": return s.yaz('const a="sk-bu-bir-css-sinifi-adidir-ve-uzun-ama-anahtar-degildir";', tur="application/javascript")
            if y == "/paket.js.map": return s.yaz({"version": 3, "sources": ["webpack://x/src/gizli.ts"], "sourcesContent": ["const k='" + "AK" + "IA" + "Q3EGRTYUIOPLKJHG" + "'"]}, tur="json")
            if y == "/barindirma": return s.yaz(f"<link rel=canonical href='https://{html.escape(s.headers.get('X-Forwarded-Host') or 'ornek.com')}/'>")
            if y == "/hesaplar": return s.yaz("<form method=post action=/hgiris><input name=kul><input type=password name=par></form>")
            if y == "/hgiris": return s.yaz("", 302, Location="/benim", Set_Cookie=f"h={f['kul'].split('@')[0]}; HttpOnly") if f.get("par") == "p" else s.yaz("<form><input type=password name=x></form>", 403)
            if y in ("/benim", "/fatura/7", "/fatura2/7"):
                h = re.search(r"h=(\w+)", s.headers.get("Cookie", ""))
                if not h: return s.yaz("giriş yap", 401)
                if y == "/fatura/7": return s.yaz("Fatura: birinci@x.com 100 TL")          # sahibi denetlenmiyor
                if y == "/fatura2/7": return s.yaz("Fatura: birinci@x.com") if h[1] == "birinci" else s.yaz("yasak", 403)
                return s.yaz(f"Merhaba {h[1]}@x.com <a href=/fatura/7>f</a><a href=/fatura2/7>g</a>")
            return s.yaz("yok", 404)

class Taban(unittest.TestCase):
    def setUp(s):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup); s.t = Path(t.name); os.environ.update(TEMREN_PROJELER=t.name + "/P", XDG_CONFIG_HOME=t.name + "/c"); s.S = type("S", (Site,), {"yorum": [], "oturum": set(), "say": {}})
        a = Dinleyici(("127.0.0.1", 0), s.S); s.port = a.server_address[1]; b = Dinleyici(("127.0.0.2", s.port), s.S)
        for x in (a, b): threading.Thread(target=x.serve_forever, daemon=True).start(); s.addCleanup(x.server_close); s.addCleanup(x.shutdown)
        s.u = f"http://127.0.0.1:{s.port}"; proje.yeni("w", ["127.0.0.1"]); ISTEK.clear()
    def kos(s, *a):
        o = io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o): r = cli.main(list(a))
        d = sorted((s.t/"P/w/web").glob("*.json")); return r, o.getvalue(), {(b["kural"], urlsplit(b["url"]).path, b["param"]) for b in json.loads(d[-1].read_text("utf-8"))["bulgular"]} if d else set()
    def tara(s, yol, *a): r, o, k = s.kos("web", "tara", s.u + yol, "--hiz", "5000", *a); s.assertEqual(r, 0, o); return o, k

class Yeni(Taban):
    def test_kalici_ve_yol(s):
        o, k = s.tara("/defter", "--aktif", "--form"); s.assertIn(("xss-kalici", "/defter-yaz", "metin"), k); s.assertNotIn("/defter2-yaz", {x[1] for x in k if x[0].startswith("xss")}); s.assertTrue(any(x[0] == "xss" and x[2] == "yol:oge" for x in k), k)
        n = len(s.S.yorum); s.tara("/defter", "--aktif"); s.assertEqual(len(s.S.yorum), n)          # --form yoksa POST yok
    def test_openapi_ve_nosql(s):
        d = json.loads(json.dumps(API)); d["paths"] = {"/giris": {"post": {"requestBody": {"content": {"application/json": {"example": {"e": "kimse", "n": 1}}}}}}, "/giris2": {"post": {"requestBody": {"content": {"application/json": {"example": {"e": "kimse"}}}}}}}
        (s.t/"a.json").write_text(json.dumps(d)); o, k = s.tara("/defter", "--aktif", "--form", "--openapi", str(s.t/"a.json")); s.assertIn(("nosql", "/api/giris", "e"), k); s.assertNotIn("/api/giris2", {x[1] for x in k if x[0] == "nosql"})
        n, a, atla = apitanim.noktalar(API, "http://x/"); s.assertEqual(a, ["http://x/api/oge/1", "http://x/api/ara?s=elma"]); s.assertEqual(atla, ["DELETE /oge/{no}"]); j = next(x for x in n if x.yontem == "POST"); s.assertEqual(j.alan[0], ("eposta", "deneme@example.com")); s.assertEqual(json.loads(j.istek(1, "x")["govde"])["yas"], "x"); s.assertEqual(json.loads(j.istek()["govde"])["yas"], 1)
    def test_oturum(s):
        (s.t/"p").write_text("dogru-parola\n"); o, k = s.tara("/panel", "--aktif", "--giris", "/giris", "--kullanici", "ali", "--parola", f"@{s.t/'p'}"); s.assertIn("Giriş yapıldı", o); s.assertIn(("xss", "/panel/uc", "q"), k)       # oturum dusunce yeniden girer
        (s.t/"p").write_text("yanlis"); s.assertEqual(s.kos("web", "tara", s.u + "/panel", "--giris", "/giris", "--kullanici", "ali", "--parola", f"@{s.t/'p'}")[0], 2); s.assertEqual(s.kos("web", "tara", s.u, "--giris", "/giris", "--kullanici", "a", "--parola", "acik")[0], 2)
        s.assertNotIn("dogru-parola", "".join(f.read_text("utf-8") for f in (s.t/"P").rglob("*.json")))
    def test_gizli_harita_host(s):
        o, k = s.tara("/harita"); d = {x[0] for x in k}; s.assertLessEqual({"gizli-Stripe gizli anahtarı", "gizli-AWS erişim anahtarı", "kaynak-haritasi"}, d); s.assertFalse({x for x in d if "OpenAI" in x or "Parolalı" in x}); s.assertNotIn("aB3" * 9, "".join(f.read_text("utf-8") for f in (s.t/"P").rglob("*.json")))
        o, k = s.tara("/barindirma", "--aktif"); s.assertIn("host-basligi", {x[0] for x in k}); s.assertNotIn("host-basligi", {x[0] for x in s.tara("/harita", "--aktif")[1]})
    def test_fark_sarif_esik(s):
        r, o, _ = s.kos("web", "tara", s.u + "/harita", "--hiz", "5000", "--sarif", str(s.t/"a.sarif"), "--esik", "kritik"); s.assertEqual(r, 3, o); v = json.loads((s.t/"a.sarif").read_text("utf-8")); s.assertEqual(v["version"], "2.1.0"); c = v["runs"][0]; s.assertEqual({x["ruleId"] for x in c["results"]}, {x["id"] for x in c["tool"]["driver"]["rules"]})
        s.assertEqual(s.kos("web", "fark")[0], 2); f = next((s.t/"P/w/web").glob("*.json")); d = json.loads(f.read_text("utf-8")); d["bulgular"] = [{**d["bulgular"][0], "anahtar": "eski", "baslik": "Eski sorun"}] + [b for b in d["bulgular"] if "Stripe" not in b["baslik"]]; (f.parent/"0.json").write_text(json.dumps(d))
        r, o, _ = s.kos("web", "fark"); s.assertEqual(r, 0, o); s.assertRegex(o, r"Yeni: 1\n.*Stripe"); s.assertRegex(o, r"Artık görünmüyor: 1\n.*Eski sorun"); s.assertEqual(s.kos("web", "tara", s.u + "/barindirma", "--hiz", "5000", "--esik", "kritik")[0], 0)
    def test_erisim_girisli(s):
        (s.t/"p").write_text("p"); a = ["--giris", "/hesaplar", "--a-kullanici", "birinci@x.com", "--a-parola", f"@{s.t/'p'}", "--b-kullanici", "ikinci@x.com", "--b-parola", f"@{s.t/'p'}", "--hiz", "5000"]; r, o, _ = s.kos("web", "erisim", s.u + "/benim", *a); s.assertEqual(r, 0, o)
        s.assertRegex(o, r"Yüksek.*B hesabıyla.*\n.*/fatura/7"); s.assertNotRegex(o, r"(?m)^ {8}\S*/fatura2/7"); s.assertNotIn("Kritik", o); a[3] = "ikinci@x.com"; s.assertEqual(s.kos("web", "erisim", s.u + "/benim", *a)[0], 2)
    def test_giris(s):
        g = lambda y, *a: s.kos("web", "giris", s.u + y, "--kullanici", "ali", "--evet", "--hiz", "5000", *a)
        r, o, _ = g("/giris"); s.assertEqual(r, 0, o); s.assertIn("deneme sınırı yok", o); s.assertIn("var olduğunu belli ediyor", o); r, o, _ = g("/giris-guvenli"); s.assertEqual(r, 0, o); s.assertIn("Sınır ya da yavaşlatma görüldü", o); s.assertNotIn("belli ediyor", o)
        s.assertEqual(g("/giris", "--sayi", "5000")[0], 2); s.assertEqual(g("/giris", "--json", '{"a":"b"}')[0], 2); s.assertEqual(s.kos("web", "giris", "http://127.0.0.2/", "--kullanici", "a", "--evet")[0], 2)

class Rastgele(unittest.TestCase):
    def test_degisken_sayfa(s):
        """Her istekte degisen sayfalar enjeksiyon sanilmamali."""
        class Y(http.server.BaseHTTPRequestHandler):
            def log_message(i, *a): pass
            def do_GET(i):
                i.rfile.read(int(i.headers.get("Content-Length", 0))); g = {"a": lambda: "\n".join(f"<li>{random.random()}</li>" for _ in range(random.randint(3, 12))), "b": lambda: random.choice(("tamam", "bekleyin lütfen")), "c": lambda: "<p>x</p>" * random.randint(1, 4)}[i.path[1]]().encode()
                i.send_response(random.choice((200, 200, 200, 404)) if i.path[1] == "c" else 200); i.send_header("Content-Type", "text/html"); i.send_header("Content-Length", str(len(g))); i.end_headers(); i.wfile.write(g)
            do_POST = do_GET
        h = Dinleyici(("127.0.0.1", 0), Y); threading.Thread(target=h.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{h.server_address[1]}/"
        with tempfile.TemporaryDirectory() as t:
            os.environ.update(TEMREN_PROJELER=t + "/P", XDG_CONFIG_HOME=t + "/c"); p = proje.yeni("r", ["127.0.0.1"])
            for k in range(90): n = gezgin.JsonNokta(u + "abc"[k%3], "POST", {"id": 3}, "") if k % 2 else gezgin.Nokta(u + "abc"[k%3], "GET", [("id", "3")], ""); s.assertEqual([b["kural"] for b in Denetci(Istemci(p, 1e6, encok_istek=10**6)).dene(n)], [])
        h.shutdown(); h.server_close()

@unittest.skipUnless(tarayici.bul(), "Chromium yok")
class Ekran(Taban):
    def test_spa(s):
        o, k = s.tara("/spa", "--aktif", "--tarayici"); s.assertIn(("sql", "/api/urunler", "ara"), k); s.assertIn(("xss-dom", "/spa#/kotu", "ad"), {(a, urlsplit(b).path if a != "xss-dom" else "/spa#/kotu", c) for a, b, c in k})
        s.assertFalse([x for x in ISTEK if x[3] != "127.0.0.1"], "kapsam disina istek"); s.assertFalse([x for x in ISTEK if "delete" in x[1] or "sil-dugmesi" in x[1]]); s.assertFalse([x for x in ISTEK if x[0] == "POST"], "--form yokken POST"); s.assertIn("1 POST/PUT", o)
        n = sum(a == "xss-dom" for a, _, _ in k); s.assertEqual(n, 1, "guvenli ikizde yanlis alarm")
    def test_giris(s):
        (s.t/"p").write_text("dogru-parola"); o, k = s.tara("/panel", "--tarayici", "--giris", "/giris", "--kullanici", "ali", "--parola", f"@{s.t/'p'}"); s.assertIn("Giriş yapıldı", o); s.assertTrue(any(x[1].startswith("/panel/uc") for x in ISTEK))
if __name__ == "__main__": unittest.main()
