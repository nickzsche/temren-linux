"""Yerel sistem denetimi, guncelleme ve Arch kutusu."""
import glob, os, re, shutil, stat, time
from .ortak import Hata, calistir, cikti, kalin, renk, soluk, sor, temiz, var, yetkili

KUTU, IMAJ = "temren-arch", "docker.io/library/archlinux:latest"

def acik_portlar(metin):
    """ss -Hlntu ciktisindan, yalnizca bu makineye bagli olmayan dinleyiciler."""
    s = set()
    for x in metin.splitlines():
        k = x.split()
        if len(k) < 5: continue
        adres, _, port = k[4].rpartition(":"); adres = adres.strip("[]").split("%")[0]
        if not (adres.startswith("127.") or adres in ("::1", "::ffff:127.0.0.1")) and not (k[0] == "udp" and port in ("68", "546")): s.add(f"{port}/{k[0]}")
    return sorted(s, key=lambda p: int(p.split("/")[0]) if p.split("/")[0].isdigit() else 0)

def plan(metin):
    """apt-get -s ciktisi -> (guncellenecek/kurulacak, kaldirilacak)"""
    return re.findall(r"^Inst (\S+)", metin, re.M), re.findall(r"^(?:Remv|Purg) (\S+)", metin, re.M)

def yeniden_gerek(modul="/lib/modules"):
    return not os.path.isdir(os.path.join(modul, os.uname().release)) or os.path.exists("/run/reboot-required")

def denetimler():
    """(durum, baslik, ayrinti) uretir. durum: iyi | uyari | bilgi"""
    canli = os.path.isdir("/run/live/medium")
    if canli: yield "bilgi", "Canlı oturum", "Parola herkesçe bilinir ve değişiklikler kalıcı değildir."
    ss = cikti(["ss", "-Hlntu"])
    if ss is None: yield "bilgi", "Dinleyen portlar", "ss çalışmadı, denetlenemedi."
    else:
        p = acik_portlar(ss); yield ("uyari", "Dışarıya açık port", ", ".join(p) + "  (süreçler: sudo ss -lntup)") if p else ("iyi", "Dışarıya açık port yok", "")
    try: ufw = re.search(r"^ENABLED=yes", open("/etc/ufw/ufw.conf").read(), re.M)
    except OSError: ufw = None
    yield ("iyi", "Güvenlik duvarı açık", "ufw") if ufw else ("bilgi", "Güvenlik duvarı kapalı", "Gelen bağlantıları kesmek için: sudo ufw enable. Ters bağlantı bekleyen araçlarda portu ayrıca açman gerekir.")
    if (cikti(["systemctl", "is-active", "ssh"]) or "").strip() == "active":
        a = "".join(open(f, errors="replace").read() for f in ["/etc/ssh/sshd_config", *glob.glob("/etc/ssh/sshd_config.d/*.conf")] if os.access(f, os.R_OK))
        yield ("iyi", "SSH parola ile girişe kapalı", "") if re.search(r"^\s*PasswordAuthentication\s+no", a, re.M | re.I) else ("uyari", "SSH parola ile girişe açık", "Anahtar kullan: PasswordAuthentication no")
        if re.search(r"^\s*PermitRootLogin\s+yes", a, re.M | re.I): yield "uyari", "SSH ile root girişi açık", "PermitRootLogin no"
    if not canli:
        t = cikti(["lsblk", "-snro", "TYPE", (cikti(["findmnt", "-nvo", "SOURCE", "/"]) or "").strip() or "yok"])
        yield ("bilgi", "Disk şifrelemesi", "Belirlenemedi.") if t is None else ("iyi", "Disk şifreli", "") if "crypt" in t.split() else ("uyari", "Disk şifreli değil", "Bilgisayar çalınırsa proje dosyaları okunabilir. Şifreleme kurulumda seçilir.")
        m = stat.S_IMODE(os.stat(os.path.expanduser("~")).st_mode)
        yield ("uyari", "Ev klasörü başkalarına açık", f"chmod 700 ~  (şu an {m:o})") if m & 0o007 else ("iyi", "Ev klasörü başkalarına kapalı", "")
    b = [s.split()[0] for s in (cikti(["systemctl", "--failed", "--no-legend", "--plain"]) or "").splitlines() if s.split()]
    yield ("uyari", "Çalışmayan servis", ", ".join(b)) if b else ("iyi", "Çalışmayan servis yok", "")
    g = [f for f in ["/etc/apt/sources.list", *glob.glob("/etc/apt/sources.list.d/*")] if os.access(f, os.R_OK) and re.search(r"^[^#\n]*trusted\s*[=:]\s*yes", open(f, errors="replace").read(), re.M | re.I)]
    yield ("uyari", "İmzası denetlenmeyen apt kaynağı", ", ".join(g)) if g else ("iyi", "Bütün apt kaynakları imza denetimli", "")
    l = glob.glob("/var/lib/apt/lists/*InRelease"); gun = int((time.time() - max(map(os.path.getmtime, l))) / 86400) if l else None
    if gun is None: yield "bilgi", "Güncellemeler", "Paket listesi hiç indirilmemiş: temren guncelle"
    else:
        s = cikti(["apt-get", "-s", "full-upgrade"]); n = len(plan(s)[0]) if s is not None else None
        yield ("bilgi", "Güncellemeler", "Hesaplanamadı.") if n is None else ("uyari" if n or gun > 14 else "iyi", f"{n} paket güncellenebilir" if n else "Sistem güncel", f"Liste {gun} gün önce indirildi." if gun else "")
    if not canli and yeniden_gerek(): yield "uyari", "Yeniden başlatma gerekli", "Yeni çekirdek ya da kitaplık kuruldu."
    d = shutil.disk_usage("/"); y = d.used * 100 // (d.used + d.free)
    yield ("uyari" if y >= 90 else "iyi"), f"Disk %{y} dolu", f"{d.free >> 30} GB boş"

def komut_denetle(a):
    im = {"iyi": renk("✓", "32"), "uyari": renk("!", "33;1"), "bilgi": renk("i", "36")}; n = 0
    for d, b, x in denetimler():
        n += d == "uyari"; print(f" {im[d]} {kalin(b) if d == 'uyari' else b}" + (soluk(f"  {temiz(x)}") if x else ""))
    print(f"\n{n} uyarı." if n else "\nUyarı yok."); return 1 if n and a.kati else 0

def komut_guncelle(a):
    if calistir(yetkili(["apt-get", "update"])): raise Hata("Paket listesi indirilemedi.")
    s = cikti(["apt-get", "-s", "full-upgrade"])
    if s is None: raise Hata("Güncelleme planı çıkarılamadı. Bak: sudo apt-get -f install")
    yeni, sil = plan(s)
    if not yeni and not sil: print("Sistem güncel."); return 0
    print(f"\n{kalin(len(yeni))} paket güncellenecek ya da kurulacak.")
    if sil: print(renk(f"{len(sil)} paket KALDIRILACAK: ", "33;1") + ", ".join(sil))
    if a.goster: return 0
    if sil and a.evet and not a.kaldirmaya_izin: raise Hata("Kaldırılacak paket var; --evet ile birlikte --kaldirmaya-izin de gerekir.")
    if not a.evet and not sor("Devam edilsin mi?"): print("Vazgeçildi."); return 0
    k = calistir(yetkili(["apt-get", "-y", "full-upgrade"]))
    if k: raise Hata("Güncelleme tamamlanamadı; yukarıdaki apt çıktısına bak.")
    print("Güncellendi." + (" Yeniden başlatman gerekiyor." if yeniden_gerek() else "")); return 0

def _kutu_var(): return any(len(s.split("|")) > 1 and s.split("|")[1].strip() == KUTU for s in (cikti(["distrobox", "list", "--no-color"]) or "").splitlines())
def _icinde(*k): return ["distrobox", "enter", "--name", KUTU, "--", *k]

YAY = "set -e; command -v yay >/dev/null && exit 0; d=$(mktemp -d); trap 'rm -rf \"$d\"' EXIT; git clone --depth 1 https://aur.archlinux.org/yay-bin.git \"$d/yay\"; cd \"$d/yay\"; makepkg -si --noconfirm"

def komut_kutu(a):
    if os.geteuid() == 0: raise Hata("Kutu normal kullanıcıyla kullanılır, sudo ile değil.")
    for p in ("distrobox", "podman"):
        if not var(p): raise Hata("Önce gerekenleri kur: sudo apt install distrobox podman")
    paket = getattr(a, "paket", None) or []
    for p in paket:
        if not re.fullmatch(r"[A-Za-z0-9@_][A-Za-z0-9@._+-]*", p): raise Hata(f"Geçersiz paket adı: {temiz(p)}")
    if a.is_ == "olustur":
        if not _kutu_var():
            print("Arch Linux indiriliyor (yaklaşık 1 GB yer ister).")
            if calistir(["distrobox", "create", "--yes", "--name", KUTU, "--image", IMAJ, "--additional-packages", "base-devel git"]): raise Hata("Kutu oluşturulamadı.")
        if calistir(_icinde("sh", "-c", YAY)): raise Hata("yay kurulamadı. Tekrar dene: temren kutu olustur")
        print("Arch kutusu hazır. AUR paketi kurmak için: temren kutu kur PAKET\n" + kalin("Dikkat: ") + "Kutu güvenlik duvarı değildir; içindeki programlar ev klasörünü görür. AUR paketlerini kurmadan önce PKGBUILD dosyasına bak."); return 0
    if not _kutu_var(): raise Hata("Arch kutusu yok. Oluştur: temren kutu olustur")
    if a.is_ == "gir": return calistir(["distrobox", "enter", "--name", KUTU])
    if a.is_ == "kur": return calistir(_icinde("yay", "-S", "--needed", "--", *paket))
    if a.is_ == "guncelle": return calistir(_icinde("yay", "-Syu"))
    if a.is_ == "menu": return calistir(_icinde("distrobox-export", "--app", paket[0]))
    if a.is_ == "sil":
        if a.evet or sor("Arch kutusu ve içine kurulanlar silinsin mi? Ev klasörün etkilenmez."): return calistir(["distrobox", "rm", "--force", KUTU])
