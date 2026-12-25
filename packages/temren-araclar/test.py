#!/usr/bin/env python3
"""temren araclarinin testleri. Yerel aga ya da internete cikmaz (yalnizca 127.0.0.1)."""
import contextlib, datetime as dt, io, os, socket, sys, tempfile, threading, unittest
from pathlib import Path
B = Path(__file__).parent; sys.path.insert(0, str(B / "files/usr/lib/temren/araclar"))
from temren_arac import arama, cli, proje, rapor, sistem, tarama, tema
from temren_arac.ortak import Hata, sade, temiz

class Taban(unittest.TestCase):
    def setUp(s):
        t = tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup); s.t = Path(t.name)
        for k, v in (("TEMREN_PROJELER", s.t/"P"), ("XDG_CONFIG_HOME", s.t/"c")): os.environ[k] = str(v)
    def kos(s, *a):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e): r = cli.main(list(a))
        return r, o.getvalue() + e.getvalue()

class Kapsam(Taban):
    def p(s, h, x=()): return proje.yeni("t", h, x)
    def test_ag(s):
        p = s.p(["10.0.0.0/24", "*.ornek.com", "tek.net"], ["10.0.0.5", "gizli.ornek.com", "10.0.0.128/25"])
        y = lambda a: []; s.assertEqual(p.denetle("10.0.0.7", lambda a: ["10.0.0.9"]), ("10.0.0.7", []))
        with s.assertRaises(Hata): p.denetle("10.0.0.0/24", y)      # haric ad cozulemiyorsa durur
        s.assertEqual(p.denetle("10.0.0.0/24", lambda a: ["10.0.0.9", "192.168.1.1"]), ("10.0.0.0/24", ["10.0.0.5/32", "10.0.0.9", "10.0.0.128/25"]))
        s.assertEqual(p.denetle("A.Ornek.com.", lambda a: [])[0], "a.ornek.com")
        for h in ("10.0.0.5", "10.0.0.200", "10.0.1.1", "10.0.0.0/23", "0.0.0.0/0", "ornek.com", "kotuornek.com", "gizli.ornek.com", "x.tek.net", "::1", "*.ornek.com"):
            with s.subTest(h), s.assertRaises(Hata): p.denetle(h, lambda a: [])
    def test_ad_haric_adrese_cozulurse(s):
        with s.assertRaises(Hata): s.p(["ornek.com"], ["10.0.0.5"]).denetle("ornek.com", lambda a: ["10.0.0.5"])
    def test_gecersiz(s):
        for h in ("-iL/etc/passwd", "--script=x", "a b", "a;id", "$(id)", "", "10.0.0.256", "10.0.0.1-50", "a/../b", "-oN", "10.0.0"):
            with s.subTest(h), s.assertRaises(Hata): proje.hedef_coz(h)
    def test_sure(s):
        p = proje.yeni("s", ["10.0.0.1"], bitis="2026-01-10"); p.sure_denetle(dt.date(2026, 1, 10))
        with s.assertRaises(Hata): p.sure_denetle(dt.date(2026, 1, 11))
        s.assertEqual(s.kos("tara")[0], 2)
    def test_ad(s):
        for a in ("../x", "/etc", "", ".gizli", "a/b", "x."):
            with s.subTest(a), s.assertRaises(Hata): proje.yeni(a, ["10.0.0.1"])

class Tarama(Taban):
    XML = '<nmaprun><host><status state="up"/><address addr="10.0.0.1"/><hostnames><hostname name="a"/></hostnames><ports>%s</ports></host><host><status state="down"/><address addr="10.0.0.2"/></host></nmaprun>'
    P = '<port protocol="tcp" portid="%d"><state state="%s"/><service name="%s"/></port>'
    def test_oku_fark(s):
        e, y = s.t/"e.xml", s.t/"y.xml"; e.write_text(s.XML % (s.P % (22, "open", "ssh") + s.P % (80, "open", "http") + s.P % (81, "closed", "x"))); y.write_text(s.XML % (s.P % (22, "open", "telnet") + s.P % (443, "open", "https")))
        o = tarama.oku(e); s.assertEqual(list(o), ["10.0.0.1"]); s.assertEqual(set(o["10.0.0.1"]["port"]), {("tcp", 22), ("tcp", 80)})
        s.assertEqual([(f[0], f[3]) for f in tarama.fark(o, tarama.oku(y))], [("~", 22), ("-", 80), ("+", 443)])
        e.write_text("<nmaprun>");
        with s.assertRaises(Hata): tarama.oku(e)
    def test_haric_nmape_gider(s):
        k = tarama.komut_kur("10.0.0.0/24", ["10.0.0.5/32"], "normal", s.t/"x"); s.assertEqual(k[k.index("--exclude")+1], "10.0.0.5/32"); s.assertEqual(k[-2:], ["--", "10.0.0.0/24"]); s.assertIn("-6", tarama.komut_kur("::1", [], "normal", s.t/"x"))
    def test_gercek_nmap(s):
        d = socket.create_server(("127.0.0.1", 8080)); s.addCleanup(d.close)
        def sun():
            with contextlib.suppress(OSError):
                while True:
                    with contextlib.suppress(ConnectionError), d.accept()[0] as b: b.sendall(b"SSH-2.0-OpenSSH_9.9\r\n")
        threading.Thread(target=sun, daemon=True).start()
        s.kos("proje", "yeni", "yerel", "--hedef", "127.0.0.1")
        s.assertEqual(s.kos("tara", "127.0.0.2")[0], 2); s.assertFalse(list((s.t/"P/yerel/tarama").iterdir()))
        s.assertEqual(s.kos("tara", "-p", "hizli")[0], 0); r, o = s.kos("sonuc"); s.assertEqual(r, 0); s.assertIn("8080/tcp", o); s.assertIn("OpenSSH", o)

class Rapor(Taban):
    def test_akis(s):
        s.assertEqual(s.kos("bulgu", "liste")[0], 2)
        r, o = s.kos("proje", "yeni", "Müşteri A", "--hedef", "10.0.0.0/24", "--izin", "S-1"); s.assertEqual(r, 0, o)
        k = s.t/"ekran görüntüsü.png"; k.write_bytes(b"\x89PNG-deneme")
        s.assertEqual(s.kos("bulgu", "ekle", "<script>alert(1)</script>", "--onem", "dusuk", "--kanit", str(k))[0], 0)
        s.assertEqual(s.kos("bulgu", "ekle", "Zayıf parola", "--onem", "kritik", "--host", "10.0.0.3")[0], 0)
        s.assertEqual(s.kos("bulgu", "ekle", "x", "--onem", "orta", "--kanit", "/yok")[0], 2)
        p = proje.etkin(); s.assertEqual([b["onem"] for b in proje.sirali(p)], ["kritik", "dusuk"]); s.assertEqual(len(p.b["bulgular"][0]["kanit"][0]["sha256"]), 64)
        r, o = s.kos("rapor"); s.assertEqual(r, 0, o); h = next((p.yol/"rapor").glob("*.html")).read_text("utf-8")
        s.assertNotIn("<script>", h); s.assertIn("&lt;script&gt;", h); s.assertIn("data:image/png;base64", h); s.assertLess(h.index("Zayıf parola"), h.index("&lt;script&gt;alert"))
        s.assertEqual(s.kos("bulgu", "sil", "1", "--evet")[0], 0); proje.bulgu_ekle(proje.etkin(), "y", "orta"); s.assertEqual([b["no"] for b in proje.etkin().b["bulgular"]], [2, 3])
        s.assertEqual(os.stat(p.yol).st_mode & 0o777, 0o700)

class Arama(Taban):
    def setUp(s):
        super().setUp(); y = lambda ad, ac, k, ek="": (s.t/f"kali-{ad}.desktop").write_text(f"[Desktop Entry]\nName={ad}\nComment={ac}\nCategories={k}\nX-Kali-Package={ad}\n{ek}[Desktop Action x]\nName=yanlis\n")
        y("hydra", "Very fast network logon cracker", "kali-brute-force"); y("john", "Active password cracking tool", "kali-password-cracking"); y("wifite", "Automated wireless auditor", "kali-wifi"); y("nmap", "Network scanner", "kali-discovery"); y("gizli", "x", "kali-wifi", "NoDisplay=true\n")
        s.l = arama.araclar(s.t); s.a = lambda m: [x["ad"] for x in arama.ara(m, s.l)]
    def test_ara(s):
        s.assertEqual(len(s.l), 4); s.assertEqual(s.a("KABLOSUZ"), ["wifite"]); s.assertEqual(s.a("parola kırma")[0], "john"); s.assertEqual(s.a("nmap")[0], "nmap"); s.assertEqual(s.a("yokboyle"), []); s.assertEqual(s.a("kaba kuvvet"), ["hydra"])
    def test_sade(s): s.assertEqual(sade("IŞIK İĞNE ağı"), "isik igne agi"); s.assertNotIn("\x1b", temiz("a\x1b[31mb"))

class Sistem(Taban):
    def test_port(s):
        s.assertEqual(sistem.acik_portlar("tcp LISTEN 0 128 0.0.0.0:22 0.0.0.0:*\ntcp LISTEN 0 1 127.0.0.1:631 0.0.0.0:*\ntcp LISTEN 0 1 [::1]:5432 [::]:*\nudp UNCONN 0 0 0.0.0.0%eth0:68 0.0.0.0:*\ntcp LISTEN 0 1 [::]:22 [::]:*\ntcp LISTEN 0 1 *:8080 *:*"), ["22/tcp", "8080/tcp"])
    def test_tamamla(s):
        s.assertEqual(sistem.boyut("Need to get 1,945 MB/1,945 MB of archives.\nAfter this operation, 10.7 GB of additional disk space will be used."), (1945.0, 10700.0)); (s.t/"l").write_text("# x\nbash\nyok-boyle-paket\n"); s.assertEqual(sistem.eksik_araclar(s.t/"l"), ["yok-boyle-paket"]); s.assertEqual(sistem.eksik_araclar("/yok"), [])
    def test_plan(s): s.assertEqual(sistem.plan("Inst a [1] (2 K)\nConf a\nRemv b [1]\nInst c (1 K)"), (["a", "c"], ["b"]))
    def test_yardim(s):
        for k in ([], ["ara"], ["proje", "yeni"], ["tara"], ["bulgu", "ekle"], ["kutu", "kur"], ["guncelle"]):
            with s.subTest(k), contextlib.redirect_stdout(io.StringIO()) as o, s.assertRaises(SystemExit) as c: cli.main([*k, "-h"])
            s.assertEqual(c.exception.code, 0); s.assertNotIn("usage", o.getvalue())
class Tema(Taban):
    def test_tema(s):
        r, o = s.kos("tema"); s.assertEqual(r, 0); s.assertIn("Gökbörü", o)
        for a in ("Gökbörü", "GOKBORU", "Kızılelma", "ayaz"): s.assertIn(tema._bul(a), tema.TEMA)
        with s.assertRaises(Hata): tema._bul("yok")
        for v in tema.TEMA.values(): s.assertEqual(len(v[7].split(";")), 16)
        s.assertEqual(s.kos("tema", "sec", "yok")[0], 2); os.environ.pop("DISPLAY", None); s.assertEqual(s.kos("tema", "sec", "tulpar")[0], 2)
if __name__ == "__main__": unittest.main()
