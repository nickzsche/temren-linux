"""temren komutu."""
import argparse, sys
from . import arama, proje, rapor, sistem, tarama, tema
from .ortak import Hata, renk
from .web import komut as web, kurallar

_TR = {"usage: ": "kullanım: ", "positional arguments": "komutlar ve değerler", "options": "seçenekler", "show this help message and exit": "bu yardımı gösterir",
       "the following arguments are required: %s": "eksik: %s", "unrecognized arguments: %s": "bilinmeyen: %s", "expected one argument": "bir değer gerekli", "%(prog)s: error: %(message)s\n": "%(prog)s: hata: %(message)s\n",
       "argument %(argument_name)s: %(message)s": "%(argument_name)s: %(message)s", "invalid choice: %(value)r (choose from %(choices)s)": "geçersiz: %(value)r (seçenekler: %(choices)s)", "invalid %(type)s value: %(value)r": "geçersiz değer: %(value)r"}
argparse._ = lambda m: _TR.get(m, m)

def ayristirici():
    a = argparse.ArgumentParser(prog="temren", description="Temren Linux araçları", epilog="Yalnızca sana ait ya da yazılı izin aldığın sistemleri test et."); a._optionals.title = "seçenekler"
    k = a.add_subparsers(dest="komut", metavar="KOMUT", required=True)
    def ekle(ust, ad, yardim, islev=None):
        x = ust.add_parser(ad, help=yardim, description=yardim)
        if islev: x.set_defaults(islev=islev)
        return x
    x = ekle(k, "ara", "kurulu araçlarda Türkçe ya da İngilizce arar", arama.komut_ara)
    x.add_argument("kelime", nargs="*"); x.add_argument("-k", "--kategori"); x.add_argument("--kategoriler", action="store_true", help="kategorileri listeler")
    x.add_argument("-d", "--depo", action="store_true", help="paket deposunda da arar"); x.add_argument("-n", "--sayi", type=int, default=25)
    p = ekle(k, "proje", "test projesi: kapsam, izin, tarih"); p.set_defaults(islev=proje.komut_proje); s = p.add_subparsers(dest="is_", metavar="İŞ", required=True)
    for ad, y in (("yeni", "proje oluşturur ve seçer"), ("duzenle", "seçili projeyi değiştirir")):
        x = ekle(s, ad, y)
        if ad == "yeni": x.add_argument("ad")
        else: x.add_argument("--cikar", action="append", default=[], metavar="HEDEF", help="listeden çıkarır")
        x.add_argument("--hedef", action="append", default=[], metavar="HEDEF", help="IP, ağ (10.0.0.0/24), ad ya da *.ornek.com"); x.add_argument("--haric", action="append", default=[], metavar="HEDEF", help="taranmayacak hedef")
        x.add_argument("--izin", default="", help="yazılı iznin kaydı"); x.add_argument("--musteri", default=""); x.add_argument("--bitis", help="YYYY-AA-GG; sonrasında tarama yapılmaz")
    ekle(s, "liste", "projeleri listeler"); ekle(s, "bilgi", "seçili projeyi gösterir"); ekle(s, "sec", "proje seçer").add_argument("ad")
    x = ekle(k, "tara", "kapsamdaki hedefleri nmap ile tarar", tarama.komut_tara); x.add_argument("hedef", nargs="*", help="boşsa projenin bütün hedefleri")
    x.add_argument("-p", "--profil", choices=list(tarama.PROFIL), default="normal"); x.add_argument("--goster", action="store_true", help="komutu yazar, çalıştırmaz")
    ekle(k, "sonuc", "bulunan açık portlar", tarama.komut_sonuc).add_argument("--fark", action="store_true", help="son iki taramayı karşılaştırır")
    web.ekle(k, ekle)
    p = ekle(k, "bulgu", "bulgu ve kanıt kaydı"); p.set_defaults(islev=proje.komut_bulgu); s = p.add_subparsers(dest="is_", metavar="İŞ", required=True)
    x = ekle(s, "ekle", "bulgu ekler"); x.add_argument("baslik"); x.add_argument("--onem", choices=proje.ONEM, required=True); x.add_argument("--host", default=""); x.add_argument("--aciklama", default=""); x.add_argument("--cozum", default=""); x.add_argument("--owasp", default="", choices=list(kurallar.OWASP), metavar="A01…A10")
    x.add_argument("--kanit", action="append", default=[], metavar="DOSYA", help="projeye kopyalanır, SHA256'sı kaydedilir")
    ekle(s, "liste", "bulguları listeler"); x = ekle(s, "sil", "bulgu siler"); x.add_argument("no", type=int); x.add_argument("--evet", action="store_true")
    ekle(k, "rapor", "projeden HTML rapor üretir", rapor.komut_rapor).add_argument("--ac", action="store_true", help="tarayıcıda açar")
    ekle(k, "kayit", "terminal oturumunu projeye kaydeder", tarama.komut_kayit)
    ekle(k, "denetle", "bu bilgisayarın güvenlik ayarlarına bakar, bir şey değiştirmez", sistem.komut_denetle).add_argument("--kati", action="store_true", help="uyarı varsa çıkış kodu 1 olur")
    x = ekle(k, "guncelle", "ne değişeceğini gösterip sistemi günceller", sistem.komut_guncelle); x.add_argument("--goster", action="store_true", help="yalnızca planı gösterir"); x.add_argument("--evet", action="store_true"); x.add_argument("--kaldirmaya-izin", action="store_true")
    x = ekle(k, "tamamla", "hafif sürümü tam sürüme çevirir: bütün araçları kurar", sistem.komut_tamamla); x.add_argument("--goster", action="store_true", help="yalnızca boyutu gösterir"); x.add_argument("--evet", action="store_true")
    p = ekle(k, "tema", "masaüstü teması, duvar kâğıdı ve ikonlar", tema.komut_tema); s = p.add_subparsers(dest="is_", metavar="İŞ")
    ekle(s, "liste", "temaları listeler"); x = ekle(s, "sec", "temayı uygular"); x.add_argument("ad"); x.add_argument("--duvarsiz", action="store_true", help="duvar kâğıdına dokunmaz")
    ekle(s, "duvar", "duvar kâğıtlarını listeler ya da değiştirir").add_argument("secim", nargs="?", metavar="NO|DOSYA"); ekle(s, "ikon", "ikon temalarını listeler ya da değiştirir").add_argument("ad", nargs="?")
    p = ekle(k, "kutu", "AUR paketleri için Arch Linux kutusu"); p.set_defaults(islev=sistem.komut_kutu); s = p.add_subparsers(dest="is_", metavar="İŞ", required=True)
    ekle(s, "olustur", "kutuyu kurar"); ekle(s, "gir", "kutuda terminal açar"); ekle(s, "kur", "AUR ya da Arch paketi kurar").add_argument("paket", nargs="+")
    ekle(s, "menu", "kutudaki uygulamayı Temren menüsüne ekler").add_argument("paket", nargs=1); ekle(s, "guncelle", "kutuyu günceller"); ekle(s, "sil", "kutuyu siler").add_argument("--evet", action="store_true")
    return a

def main(arg=None):
    a = ayristirici().parse_args(arg)
    try: return a.islev(a) or 0
    except Hata as e: print(renk("Hata: ", "31;1") + str(e), file=sys.stderr); return 2
    except KeyboardInterrupt: print("\nDurduruldu.", file=sys.stderr); return 130
    except BrokenPipeError: sys.stderr.close(); return 141
