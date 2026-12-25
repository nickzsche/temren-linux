"""Temren Merkez: arac bulucu ve baslatici (GTK 3)."""
import os, shlex, shutil, sys
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango
from .arama import ara, araclar, kategori_adi
from .ortak import Hata, sade
from .sistem import eksik_araclar
from .web.tarayici import bul
from . import proje

CSS = b".sol row{padding:7px 12px} .sol row:selected{background:#b8481a;color:#fff} .arac{padding:9px 14px} .soluk{opacity:.65}"\
    b" headerbar entry, headerbar entry:focus{background:#10161c;color:#e6e9ec;border:1px solid #2b3641;box-shadow:none} headerbar entry:focus{border-color:#e8622a} headerbar entry image{color:#9aa5b1}"

def terminalde(komut):
    """Komutu yeni terminalde calistirir; bitince pencere kapanmaz."""
    ic = f'{komut}; echo; printf "Kapatmak için Enter"; read _'
    for t, k in (("xfce4-terminal", ["-x"]), ("x-terminal-emulator", ["-e"])):
        if shutil.which(t): GLib.spawn_async([shutil.which(t), *k, "sh", "-c", ic], flags=GLib.SpawnFlags.DEFAULT); return
    raise GLib.Error("Terminal bulunamadı")

class Pencere(Gtk.ApplicationWindow):
    def __init__(s, app):
        super().__init__(application=app, title="Temren Merkez", default_width=1160, default_height=640, icon_name="temren-merkez")
        s.hepsi = araclar(); s.kat = None
        b = Gtk.HeaderBar(show_close_button=True, title="Temren Merkez"); s.set_titlebar(b)
        for ad, k in (("Güncelle", "temren guncelle"), ("Sistemi denetle", "temren denetle")):
            d = Gtk.Button(label=ad); d.connect("clicked", lambda _, k=k: s.dene(lambda: terminalde(k))); b.pack_start(d)
        d = Gtk.Button(label="Arch kutusu"); d.set_tooltip_text("AUR paketleri için Arch ortamı; yoksa kurar"); b.pack_start(d)
        d.connect("clicked", lambda _: s.dene(lambda: terminalde("temren kutu olustur && temren kutu gir")))
        d = Gtk.Button(label="Web testi"); d.set_tooltip_text("OWASP Top 10 denetimi"); b.pack_start(d); d.connect("clicked", lambda _: s.web())
        if len(eksik_araclar()) > 25:
            d = Gtk.Button(label="Bütün araçları kur"); d.get_style_context().add_class("suggested-action"); d.set_tooltip_text("Hafif sürümü tam sürüme çevirir"); b.pack_end(d); d.connect("clicked", lambda _: s.dene(lambda: terminalde("temren tamamla")))
        s.giris = Gtk.SearchEntry(placeholder_text="Araç ara: kablosuz, parola, nmap…", width_chars=32); b.pack_end(s.giris)
        s.giris.connect("search-changed", lambda _: s.doldur()); s.giris.connect("activate", lambda _: s.ilk())
        s.sol = Gtk.ListBox(); s.sol.get_style_context().add_class("sol"); say = {}
        for a in s.hepsi:
            for k in a["kategori"]: say[k] = say.get(k, 0) + 1
        for k, ad, n in [(None, "Bütün araçlar", len(s.hepsi)), *sorted(((k, kategori_adi(k), n) for k, n in say.items()), key=lambda t: sade(t[1]))]:
            r = Gtk.ListBoxRow(); r.kat = k; h = Gtk.Box(spacing=8); h.pack_start(Gtk.Label(label=ad, xalign=0, ellipsize=Pango.EllipsizeMode.END), True, True, 0)
            l = Gtk.Label(label=str(n)); l.get_style_context().add_class("soluk"); h.pack_end(l, False, False, 0); r.add(h); s.sol.add(r)
        s.liste = Gtk.ListBox(activate_on_single_click=False); s.liste.connect("row-activated", lambda _, r: s.ac(r.arac))
        bos = Gtk.Label(label="Eşleşen araç yok.\nTerminalde depoya da bakabilirsin: temren ara --depo KELİME", justify=Gtk.Justification.CENTER); bos.show(); s.liste.set_placeholder(bos)
        s.sol.connect("row-selected", s.secildi)
        p = Gtk.Paned(position=270)
        for w, f in ((s.sol, p.pack1), (s.liste, p.pack2)):
            k = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER); k.add(w); f(k, w is s.liste, False)
        s.durum = Gtk.Label(xalign=0, margin=8); s.durum.get_style_context().add_class("soluk")
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); v.pack_start(p, True, True, 0); v.pack_end(s.durum, False, False, 0); s.add(v)
        s.sol.select_row(s.sol.get_row_at_index(0)); s.giris.grab_focus()
    def secildi(s, _, r):
        if r: s.kat = r.kat; s.doldur()
    def doldur(s):
        for c in s.liste.get_children(): c.destroy()
        l = ara(s.giris.get_text(), [a for a in s.hepsi if s.kat is None or s.kat in a["kategori"]])
        for a in l:
            r = Gtk.ListBoxRow(); r.arac = a; h = Gtk.Box(spacing=12); h.get_style_context().add_class("arac")
            i = a["ikon"]; g = Gtk.Image.new_from_icon_name(i if i and Gtk.IconTheme.get_default().has_icon(i) else "utilities-terminal", Gtk.IconSize.DND); g.set_pixel_size(32); h.pack_start(g, False, False, 0)
            v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); t = Gtk.Label(xalign=0); t.set_markup(f"<b>{GLib.markup_escape_text(a['ad'])}</b>"); v.pack_start(t, False, False, 0)
            c = Gtk.Label(label=a["aciklama"] or kategori_adi(a["kategori"][0]), xalign=0, ellipsize=Pango.EllipsizeMode.END); c.get_style_context().add_class("soluk"); v.pack_start(c, False, False, 0)
            h.pack_start(v, True, True, 0); d = Gtk.Button(label="Aç", valign=Gtk.Align.CENTER); d.connect("clicked", lambda _, a=a: s.ac(a)); h.pack_end(d, False, False, 0); r.add(h); s.liste.add(r)
        s.liste.show_all(); s.durum.set_text(f"{len(l)} araç. Açmak için çift tıkla ya da Enter'a bas.")
    def web(s):
        """Web testi penceresi: proje yoksa olusturur, komutu terminalde calistirir."""
        try: p = proje.etkin()
        except Hata: p = None
        d = Gtk.Dialog(title="Web testi", transient_for=s, modal=True, default_width=460); d.add_buttons("Vazgeç", Gtk.ResponseType.CANCEL, "Başlat", Gtk.ResponseType.OK); d.set_default_response(Gtk.ResponseType.OK)
        k = d.get_content_area(); k.set_spacing(8); k.set_border_width(14); a = Gtk.Entry(placeholder_text="https://site.ornek.com", activates_default=True); k.add(Gtk.Label(label="Adres", xalign=0)); k.add(a)
        sec = {}
        for ad, m, ac in (("--aktif", "Enjeksiyon dene (zararsız işaretlerle)", True), ("--tarayici", "Tarayıcıyla gez (JavaScript siteleri)" + ("" if bul() else "; önce: sudo apt install chromium"), bool(bul())), ("--form", "Formları da gönder (sitede kayıt oluşturabilir)", False), ("--kaydet", "Bulguları projeye ekle", True)): sec[ad] = Gtk.CheckButton(label=m, active=ac); k.add(sec[ad])
        izin = Gtk.CheckButton(label="Bu site benim ya da test için yazılı iznim var"); k.add(izin)
        k.add(Gtk.Label(label=f"Proje: {p.b['ad']}. Adres kapsamda değilse eklenir." if p else "Seçili proje yok; adres için yeni proje açılır.", xalign=0, wrap=True)); u = Gtk.Label(xalign=0, wrap=True); k.add(u); d.show_all()
        while d.run() == Gtk.ResponseType.OK:
            try:
                if not izin.get_active(): raise Hata("Başlatmak için izin kutusunu işaretle.")
                from urllib.parse import urlsplit
                from .web.komut import _url
                adres = a.get_text().strip()
                if not adres: raise Hata("Adres yaz.")
                h = urlsplit(_url(adres)).hostname
                if p is None: p = proje.yeni(h.replace(":", "-"), [h], izin="Temren Merkez'de onaylandı")
                try: p.denetle(h)
                except Hata:
                    if h in p.b["haric"]: raise
                    p.b["hedefler"].append(h); p.denetle(h); p.yaz()
                p.sure_denetle(); terminalde(shlex.join(["temren", "web", "tara", adres, *[x for x, c in sec.items() if c.get_active()]])); break
            except (Hata, GLib.Error) as e: u.set_text(str(e))
        d.destroy()
    def ilk(s):
        r = s.liste.get_row_at_index(0)
        if r: s.ac(r.arac)
    def ac(s, a):
        def f():
            u = Gio.DesktopAppInfo.new_from_filename(a["yol"])
            if not u or not u.launch([], s.get_display().get_app_launch_context()): raise GLib.Error(f"{a['ad']} açılamadı")
            s.durum.set_text(f"{a['ad']} açılıyor…")
        s.dene(f)
    def dene(s, f):
        try: f()
        except GLib.Error as e:
            d = Gtk.MessageDialog(transient_for=s, modal=True, message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE, text="Açılamadı", secondary_text=e.message); d.run(); d.destroy()

def main():
    app = Gtk.Application(application_id="io.github.nickzsche.TemrenMerkez")
    def etkinles(a):
        w = a.get_active_window()
        if not w:
            c = Gtk.CssProvider(); c.load_from_data(CSS); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), c, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION); w = Pencere(a); w.show_all()
        w.present()
        if "--web" in sys.argv: sys.argv.remove("--web"); GLib.idle_add(lambda: w.web() and False)
    app.connect("activate", etkinles); return app.run(sys.argv[:1])
