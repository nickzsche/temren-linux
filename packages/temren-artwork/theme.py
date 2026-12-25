#!/usr/bin/env python3
"""Arc-Dark -> Temren-Dark ve Papirus -> Temren ikon temasi. Kullanim: theme.py KAYNAK_KOK HEDEF_KOK [AD KAYNAK_TEMA VURGU ZEMIN_TONU|acik KLASOR UST_IKON]"""
import colorsys, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image
S, R = Path(sys.argv[1]), Path(sys.argv[2]); AD, KAYNAK, VURGU, ZEMIN, KLASOR, UST = sys.argv[3:9] if len(sys.argv) > 3 else ("Temren-Dark", "Arc-Dark", None, "0.585", "deeporange", "Papirus-Dark")
SRC = S/"usr/share/themes"/KAYNAK; DST = R/"usr/share/themes"/AD; IKON = "Temren" if VURGU is None else AD; ACIK = ZEMIN == "acik"
VH, VS, VL = 0.049, .81, .86
if VURGU: VH, l, VS = colorsys.rgb_to_hls(*(int(VURGU[i:i+2], 16)/255 for i in (0, 2, 4))); VL = l/.604      # Arc mavisinin acikligi .604

def conv(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
    if s > .45 and .5 < h < .68 and l > .2:            # mavi vurgu -> bakir
        h, s, l = VH, VS, min(l*VL, .97) if not ACIK or l < .8 else l
    elif not ACIK and s < .3 and l < .45:                           # gri zemin -> antrasit
        h, s, l = float(ZEMIN), min(s*1.3, .28) * (1 if VURGU is None or ZEMIN == '0.585' else .6), l*.44
    return tuple(round(c*255) for c in colorsys.hls_to_rgb(h, l, s))

def css(t):
    def hx(m):
        v = m[1]; v = "".join(c*2 for c in v) if len(v) == 3 else v
        return "#%02x%02x%02x" % conv(*(int(v[i:i+2], 16) for i in (0, 2, 4)))
    t = re.sub(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", hx, t)
    def fn(m):
        c = conv(*(int(x) for x in m.group(2, 3, 4))); return "%s(%d, %d, %d" % (m[1], *c)
    return re.sub(r"(rgba?)\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", fn, t)

def png(p):
    im = Image.open(p).convert("RGBA"); cache = {}
    def f(px):
        if px not in cache: cache[px] = (*conv(*px[:3]), px[3]) if px[3] else px
        return cache[px]
    im.putdata([f(px) for px in im.getdata()]); im.save(p)

def fix(p):
    if p.suffix == ".png": png(p)
    elif p.suffix in (".css", ".svg", ".rc", ".xpm") or p.name in ("gtkrc", "themerc"):
        p.write_text(css(p.read_text(errors="surrogateescape")), errors="surrogateescape")

shutil.rmtree(DST, ignore_errors=True); DST.mkdir()
for d in ("gtk-2.0", "gtk-3.0", "gtk-4.0", "xfwm4"):
    if (SRC/d).exists(): shutil.copytree(SRC/d, DST/d)      # sembolik baglari gercek dosyaya cevirir
for p in DST.rglob("*"):
    if p.is_file() and p.suffix != ".gresource": fix(p)
for v in ("gtk-3.0", "gtk-4.0"):
    g = DST/v/"gtk.gresource"
    if not g.exists(): continue
    names = subprocess.check_output(["gresource", "list", g], text=True).split()
    new = f"/org/temren/{v}"; old = "/org/gnome/arc-theme"
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); xml = [f'<gresources><gresource prefix="{new}">']
        for n in names:
            rel = n[len(old)+1:]; o = t/rel; o.parent.mkdir(parents=True, exist_ok=True)
            o.write_bytes(subprocess.check_output(["gresource", "extract", g, n])); fix(o)
            if o.suffix == ".css": o.write_text(o.read_text().replace(old, new))
            xml.append(f"<file>{rel}</file>")
        (t/"t.xml").write_text("\n".join(xml) + "</gresource></gresources>")
        subprocess.check_call(["glib-compile-resources", "--sourcedir", t, "--target", g, t/"t.xml"])
    for c in DST.glob(f"{v}/*.css"): c.write_text(c.read_text().replace(old, new))
(DST/"index.theme").write_text("[Desktop Entry]\nType=X-GNOME-Metatheme\nName=%s\nEncoding=UTF-8\n\n[X-GNOME-Metatheme]\nGtkTheme=%s\nMetacityTheme=%s\nIconTheme=%s\n" % (AD, AD, AD, IKON))

ic = R/"usr/share/icons"; T = ic/IKON; shutil.rmtree(T, ignore_errors=True); T.mkdir()
dirs, n = [], 0
for sz in ("16x16", "22x22", "24x24", "32x32", "48x48", "64x64"):
    s = S/"usr/share/icons/Papirus"/sz/"places"
    if not s.is_dir(): continue
    o = T/sz/"places"; o.mkdir(parents=True); dirs.append(sz)
    for f in sorted(os.listdir(s)):
        # Papirus'un varsayilan (mavi) klasorune cozulen her adi secilen renge baglar: folder, folder-publicshare, folder-home, inode-directory...
        m = re.match(r"(folder|user)-blue(-.*)?\.svg$", os.path.basename(os.path.realpath(s/f))); q = re.match(r"(folder|user)-%s(-.*)?\.svg$" % KLASOR, f)
        if q: nm, hedef = q[1] + (q[2] or "") + ".svg", f
        elif m and not re.match(r"(folder|user)-blue", f): nm, hedef = f, f"{m[1]}-{KLASOR}{m[2] or ''}.svg"
        else: continue
        if (s/hedef).exists() and not (o/nm).is_symlink(): (o/nm).symlink_to(f"/usr/share/icons/Papirus/{sz}/places/{hedef}"); n += 1
    if not (o/"folder.svg").is_symlink(): (o/"folder.svg").symlink_to(f"/usr/share/icons/Papirus/{sz}/places/folder-{KLASOR}.svg")
assert n > 100, f"Papirus {KLASOR} klasorleri bulunamadi"
idx = "[Icon Theme]\nName=%s\nInherits=%s,Papirus,Adwaita,hicolor\nDirectories=" % (IKON, UST) + ",".join(f"{d}/places" for d in dirs) + "\n"
for d in dirs: idx += f"\n[{d}/places]\nContext=Places\nSize={d.split('x')[0]}\nType=Fixed\n"
(T/"index.theme").write_text(idx); print("tema tamam, klasor ikonu:", n)
