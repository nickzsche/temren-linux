"""Gorunum: tema, duvar kagidi ve ikon secici (GTK 3)."""
import os, sys
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk
from . import tema
from .ortak import Hata

CSS = b".kart{padding:6px;border-radius:6px} .baslik{font-weight:bold} .soluk{opacity:.65}"

class Pencere(Gtk.ApplicationWindow):
    def __init__(s, app):
        super().__init__(application=app, title="Görünüm", default_width=900, default_height=700, icon_name="temren-gorunum"); s.is_ = []
        b = Gtk.HeaderBar(show_close_button=True, title="Görünüm"); s.set_titlebar(b); s.yigin = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE); b.set_custom_title(Gtk.StackSwitcher(stack=s.yigin))
        s.t = s.sayfa("Temalar", 3, 2, 260); s.d = s.sayfa("Duvar kâğıtları", 4, 2, 200)
        for k, v in tema.TEMA.items():
            if tema.kurulu(k): s.kart(s.t, (tema.duvarlar(k) or [None])[0], v[0], v[1], 260, k)
        for y in tema.duvarlar(): s.kart(s.d, y, None, None, 200, y)
        s.t.connect("child-activated", lambda _, c: s.dene(lambda: tema.uygula(c.deger), f"Tema: {tema.TEMA[c.deger][0]}")); s.d.connect("child-activated", lambda _, c: s.dene(lambda: tema.duvar_yap(c.deger), "Duvar kâğıdı değişti"))
        i = Gtk.ListBox(activate_on_single_click=True); k = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER); k.add(i); s.yigin.add_titled(k, "i", "İkonlar")
        for ad in tema.ikon_temalari():
            r = Gtk.ListBoxRow(); r.ad = ad; h = Gtk.Box(spacing=12, margin=8); g = Gtk.IconTheme(); g.set_custom_theme(ad)
            for n in ("folder", "user-home", "utilities-terminal", "firefox-esr", "text-x-generic"):
                m = Gtk.Image(pixel_size=32); m.set_size_request(32, 32); h.pack_start(m, False, False, 0)
                try: p = g.load_icon(n, 32, Gtk.IconLookupFlags.FORCE_SIZE); m.set_from_pixbuf(p)
                except GLib.Error: pass
            h.pack_start(Gtk.Label(label=ad, xalign=0), True, True, 6); r.add(h); i.add(r)
        i.connect("row-activated", lambda _, r: s.dene(lambda: tema._yaz("xsettings", "/Net/IconThemeName", "string", r.ad), f"İkonlar: {r.ad}"))
        f = Gtk.Button(label="Dosyadan seç…"); f.connect("clicked", lambda _: s.dosya()); b.pack_start(f); f.set_tooltip_text("Kendi duvar kâğıdın")
        s.durum = Gtk.Label(xalign=0, margin=8); s.durum.get_style_context().add_class("soluk"); v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); v.pack_start(s.yigin, True, True, 0); v.pack_end(s.durum, False, False, 0); s.add(v)
        e = tema.etkin(); s.durum.set_text(f"Şu anki tema: {tema.TEMA[e][0]}" if e else "Uygulamak için tıkla."); GLib.idle_add(s.yukle)
    def sayfa(s, ad, encok, enaz, _):
        f = Gtk.FlowBox(max_children_per_line=encok, min_children_per_line=enaz, valign=Gtk.Align.START, homogeneous=True, margin=14, row_spacing=10, column_spacing=10, activate_on_single_click=True, selection_mode=Gtk.SelectionMode.SINGLE)
        k = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER); k.add(f); s.yigin.add_titled(k, ad, ad); return f
    def kart(s, f, resim, ad, ac, en, deger):
        c = Gtk.FlowBoxChild(); c.deger = deger; v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); v.get_style_context().add_class("kart"); i = Gtk.Image(); i.set_size_request(en, en*9//16); v.add(i); s.is_.append((i, resim, en))
        for m, k in ((ad, "baslik"), (ac, "soluk")):
            if m: l = Gtk.Label(label=m); l.get_style_context().add_class(k); v.add(l)
        if not ad: c.set_tooltip_text(os.path.basename(resim))
        c.add(v); f.add(c)
    def yukle(s):
        """Kucuk resimler pencere acildiktan sonra tek tek yuklenir."""
        if not s.is_:
            e = tema.etkin(); s.d.unselect_all(); s.t.unselect_all()
            for c in s.t.get_children():
                if c.deger == e: s.t.select_child(c); c.grab_focus()
            return False
        i, r, en = s.is_.pop(0)
        try: r and i.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(r, en, en*9//16, False))
        except GLib.Error: pass
        return True
    def dosya(s):
        d = Gtk.FileChooserDialog(title="Duvar kâğıdı seç", transient_for=s, action=Gtk.FileChooserAction.OPEN); d.add_buttons("Vazgeç", Gtk.ResponseType.CANCEL, "Seç", Gtk.ResponseType.OK); f = Gtk.FileFilter(); f.set_name("Resimler"); f.add_pixbuf_formats(); d.add_filter(f)
        y = d.get_filename() if d.run() == Gtk.ResponseType.OK else None; d.destroy()
        if y: s.dene(lambda: tema.duvar_yap(y), "Duvar kâğıdı değişti")
    def dene(s, f, m):
        try: f(); s.durum.set_text(m)
        except Hata as e: s.durum.set_text(str(e))

def main():
    app = Gtk.Application(application_id="io.github.nickzsche.TemrenGorunum")
    def etkinles(a):
        w = a.get_active_window()
        if not w: c = Gtk.CssProvider(); c.load_from_data(CSS); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), c, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION); w = Pencere(a); w.show_all()
        w.present()
    app.connect("activate", etkinles); return app.run(sys.argv[:1])
