"""Ortak yardimcilar: hata, renk, tablo, komut calistirma."""
import os, shutil, subprocess, sys, unicodedata

class Hata(Exception):
    """Kullaniciya gosterilecek, beklenen hata."""

def renk(metin, kod):
    if not sys.stdout.isatty() or os.environ.get("NO_COLOR"): return str(metin)
    return f"\033[{kod}m{metin}\033[0m"
kalin = lambda m: renk(m, "1")
bakir = lambda m: renk(m, "38;5;208")
soluk = lambda m: renk(m, "2")

def temiz(metin):
    """Taranan sistemden gelen metindeki denetim karakterlerini atar (terminale kacis dizisi sizmasin)."""
    return "".join(c if c.isprintable() else " " for c in str(metin))

def sade(metin):
    """Arama icin: kucuk harf, Turkce harfler ve aksanlar sadelestirilmis."""
    m = str(metin).replace("İ", "i").replace("I", "i").lower().replace("ı", "i")
    return "".join(c for c in unicodedata.normalize("NFKD", m) if not unicodedata.combining(c))

def tablo(basliklar, satirlar):
    satirlar = [[temiz(h) for h in s] for s in satirlar]
    if not satirlar: return
    en = [max(len(s[i]) for s in [basliklar, *satirlar]) for i in range(len(basliklar))]
    kalan = shutil.get_terminal_size((120, 24)).columns - sum(en[:-1]) - 2*(len(en)-1)
    en[-1] = min(en[-1], max(kalan, 20))
    def yaz(s): return "  ".join((h if len(h) <= e else h[:e-1] + "…").ljust(e) for h, e in zip(s, en)).rstrip()
    print(kalin(yaz(basliklar)))
    for s in satirlar: print(yaz(s))

def var(komut): return shutil.which(komut) is not None

def calistir(komut):
    """Komutu kullanicinin terminalinde calistirir, cikis kodunu dondurur."""
    print(soluk("$ " + " ".join(komut)), flush=True)
    try: return subprocess.call(komut)
    except FileNotFoundError: raise Hata(f"{komut[0]} kurulu değil") from None

def cikti(komut, **ek):
    """Komutun ciktisini metin olarak dondurur; komut yoksa ya da basarisizsa None."""
    try: s = subprocess.run(komut, capture_output=True, text=True, errors="replace", env={**os.environ, "LC_ALL": "C.UTF-8"}, **ek)
    except (FileNotFoundError, subprocess.TimeoutExpired): return None
    return s.stdout if s.returncode == 0 else None

def yetkili(komut): return komut if os.geteuid() == 0 else ["sudo", *komut]

def sor(soru):
    if not sys.stdin.isatty(): raise Hata("Onay gerekiyor. Soru sorulmasın istiyorsan --evet ekle.")
    return input(f"{soru} [e/H] ").strip().lower() in ("e", "evet")
