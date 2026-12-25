"""Projeden tek dosyalik HTML rapor. Tarayicidan PDF olarak yazdirilabilir."""
import base64, datetime as dt, html, mimetypes
from .ortak import cikti, soluk
from .proje import ONEM, ONEM_AD, etkin, sirali
from .tarama import birlesik
from .web.komut import kapsam
from .web.kurallar import DURUM, ELLE, OWASP

RENK = {"kritik": "#8e1b1b", "yuksek": "#c2410c", "orta": "#a16207", "dusuk": "#1d6f5c", "bilgi": "#475569"}
RESIM = {"image/png", "image/jpeg", "image/gif", "image/webp"}
CSS = """body{font:15px/1.55 Inter,system-ui,sans-serif;color:#1c232b;max-width:860px;margin:40px auto;padding:0 20px}h1{margin-bottom:0}h2{margin-top:36px;border-bottom:2px solid #b8481a;padding-bottom:4px}
table{border-collapse:collapse;width:100%;margin:10px 0}td,th{border:1px solid #d5dae0;padding:6px 9px;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:#f1f3f5;overflow-wrap:normal}
.o{color:#fff;padding:2px 9px;border-radius:3px;font-size:13px;white-space:nowrap}.b{break-inside:avoid;margin:26px 0}.m{white-space:pre-wrap;overflow-wrap:anywhere}img{max-width:100%;border:1px solid #d5dae0}code{font-size:12px;overflow-wrap:anywhere}@media print{body{margin:0;max-width:none}.o{print-color-adjust:exact}}"""

def uret(p):
    b, h = p.b, lambda m: html.escape(str(m)); bl = sirali(p); s, bozuk = birlesik(p)
    et = lambda o: f'<span class="o" style="background:{RENK[o]}">{ONEM_AD[o]}</span>'
    y = [f'<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{h(b["ad"])} güvenlik testi raporu</title><style>{CSS}</style></head><body>',
         f'<h1>{h(b["ad"])}</h1><p>Güvenlik testi raporu, {dt.date.today():%d.%m.%Y}</p><h2>Kapsam</h2><table>']
    for ad, d in (("Müşteri", b.get("musteri")), ("İzin", b.get("izin")), ("Tarih", f'{b["baslangic"]} – {b.get("bitis") or dt.date.today()}'), ("Hedefler", ", ".join(b["hedefler"])), ("Hariç tutulanlar", ", ".join(b["haric"]))):
        if d: y.append(f"<tr><th>{ad}</th><td>{h(d)}</td></tr>")
    y.append("</table><h2>Özet</h2>")
    if bl:
        y.append("<table><tr>" + "".join(f"<th>{ONEM_AD[o]}</th>" for o in ONEM) + "</tr><tr>" + "".join(f"<td>{sum(x['onem'] == o for x in bl)}</td>" for o in ONEM) + "</tr></table>")
        y.append("<table><tr><th>No</th><th>Önem</th><th>Bulgu</th><th>Sunucu</th></tr>" + "".join(f'<tr><td>{x["no"]}</td><td>{et(x["onem"])}</td><td><a href="#b{x["no"]}">{h(x["baslik"])}</a></td><td>{h(x["host"] or "-")}</td></tr>' for x in bl) + "</table><h2>Bulgular</h2>")
    else: y.append("<p>Kayıtlı bulgu yok.</p>")
    for x in bl:
        y.append(f'<div class="b" id="b{x["no"]}"><h3>#{x["no"]} {h(x["baslik"])} {et(x["onem"])}</h3>')
        if x.get("owasp"): y.append(f'<p>OWASP {h(x["owasp"])}:2025 {h(OWASP.get(x["owasp"], ""))}</p>')
        for ad, k in (("Sunucu", "host"), ("Açıklama", "aciklama"), ("Çözüm önerisi", "cozum")):
            if x.get(k): y.append(f'<p><strong>{ad}</strong></p><div class="m">{h(x[k])}</div>')
        for k in x["kanit"]:
            f = p.yol / "kanit" / k["dosya"]; t = mimetypes.guess_type(f.name)[0]
            if not f.is_file(): y.append(f'<p>Kanıt dosyası bulunamadı: {h(k["dosya"])}</p>'); continue
            if t in RESIM and f.stat().st_size < 8 << 20: y.append(f'<p><img alt="{h(k["dosya"])}" src="data:{t};base64,{base64.b64encode(f.read_bytes()).decode()}"></p>')
            y.append(f'<p>Kanıt: {h(k["dosya"])}<br><code>SHA256 {h(k["sha256"])}</code></p>')
        y.append("</div>")
    k, d = kapsam(p), b.get("owasp", {})
    if d or any(x["oto"] or x["bulgu"] for x in k.values()):
        y.append("<h2>OWASP Top 10:2025</h2><table><tr><th>Başlık</th><th>Otomatik denetim</th><th>Elle denetim</th><th>Bulgu</th></tr>" + "".join(f'<tr><td>{o} {OWASP[o]}</td><td>{"yapıldı" if x["oto"] else "yapılmadı"}</td><td>{x["elle"][0]}/{x["elle"][1]}</td><td>{x["bulgu"]}</td></tr>' for o, x in k.items()) + "</table><p>Bulgu olmaması açık olmadığı anlamına gelmez; yalnızca belirtilen denetimler yapılmıştır.</p>")
        if d: y.append("<table><tr><th>Madde</th><th>Soru</th><th>Sonuç</th><th>Not</th></tr>" + "".join(f'<tr><td>{h(m)}</td><td>{h(ELLE.get(m, ""))}</td><td>{h(DURUM.get(e["durum"], e["durum"]))}</td><td>{h(e.get("not", ""))}</td></tr>' for m, e in sorted(d.items())) + "</table>")
    satir = [f'<tr><td>{h(a)}</td><td>{h(d["ad"] or "-")}</td><td>{n}/{h(pr)}</td><td>{h(v or "-")}</td></tr>' for a, d in s.items() for (pr, n), v in sorted(d["port"].items(), key=lambda t: t[0][::-1])]
    if satir: y.append("<h2>Açık portlar</h2><p>Projedeki taramaların birleşimi.</p><table><tr><th>Adres</th><th>Ad</th><th>Port</th><th>Servis</th></tr>" + "".join(satir) + "</table>")
    if bozuk: y.append(f'<p>Okunamayan taramalar: {h(", ".join(bozuk))}</p>')
    return "".join(y) + "</body></html>"

def komut_rapor(a):
    p = etkin(); f = p.yol / "rapor" / f"rapor-{dt.datetime.now():%Y%m%d-%H%M%S}.html"; f.write_text(uret(p), "utf-8"); print(f"Rapor hazır: {f}")
    print(soluk("PDF için tarayıcıda aç, Ctrl+P ile yazdır."))
    if a.ac: cikti(["xdg-open", str(f)])
