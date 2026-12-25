"""Kurulu guvenlik araclarini Turkce ya da Ingilizce arar."""
import glob, os
from .ortak import Hata, bakir, cikti, kalin, sade, soluk, tablo

DIZIN = os.environ.get("TEMREN_UYGULAMALAR", "/usr/share/applications")
KATEGORI = {
    "reconnaissance": "Keşif", "network-information": "Ağ bilgisi", "network-information-dns": "DNS", "host-information": "Sunucu bilgisi",
    "identity-information": "Kimlik bilgisi (OSINT)", "vulnerability-scanning": "Zafiyet tarama", "web-scanning": "Web tarama",
    "web-vulnerability-scanning": "Web zafiyet tarama", "resource-development": "Sızma hazırlığı ve exploit", "initial-access": "İlk erişim", "execution": "Çalıştırma",
    "persistence": "Kalıcılık", "privilege-escalation": "Yetki yükseltme", "defense-evasion": "Savunma atlatma", "credential-access": "Kimlik bilgisi elde etme",
    "brute-force": "Kaba kuvvet", "password-cracking": "Parola kırma", "password-profiling-wordlists": "Parola listeleri", "hash-identification": "Özet (hash) tanıma",
    "os-credential-dumping": "Sistemden parola çıkarma", "pass-the-hash": "Pass-the-Hash", "kerberoasting": "Kerberoasting", "keylogger": "Tuş kaydı",
    "unsecured-credentials": "Korumasız parolalar", "discovery": "Sistem ve ağ keşfi", "account-discovery": "Hesap keşfi", "active-directory": "Active Directory",
    "network-service-discovery": "Servis keşfi", "network-share-discovery": "Paylaşım keşfi", "remote-system-discovery": "Uzak sistem keşfi",
    "process-discovery": "Süreç keşfi", "system-network-configuration-discovery": "Ağ yapılandırması keşfi", "network-security-appliances": "Güvenlik cihazları",
    "network-sniffing": "Ağ dinleme", "lateral-movement": "Yanal hareket", "collection": "Veri toplama", "command-and-control": "Komuta kontrol",
    "protocol-tunneling": "Tünelleme", "application-layer-protocol": "Uygulama katmanı protokolleri", "non-application-layer-protocol": "Alt katman protokolleri",
    "exfiltration": "Veri çıkarma", "impact": "Etki ve dayanıklılık testi", "forensics": "Adli bilişim", "digital-forensics": "Dijital adli inceleme",
    "forensic-carving-tools": "Dosya kurtarma", "forensic-imaging-tools": "Disk imajı alma", "pdf-forensics-tools": "PDF inceleme", "sleuth-kit-suite": "Sleuth Kit",
    "wifi": "Kablosuz ağ", "wifi-credential-access": "Kablosuz parola", "bluetooth": "Bluetooth", "nfc": "NFC", "radio-frequency": "Radyo (SDR)",
    "voip": "VoIP", "voip-credential-access": "VoIP parola", "databases": "Veritabanı", "cisco-tools": "Cisco", "smtp": "SMTP", "snmp": "SNMP", "ssl-tls": "SSL / TLS",
    "identify": "Savunma: tanımla", "protect": "Savunma: koru", "detect": "Savunma: tespit et", "respond": "Savunma: müdahale et", "recover": "Savunma: kurtar",
    "reporting-tools": "Raporlama", "system-services": "Sistem servisleri", "services-and-other-tools": "Diğer araçlar", "laboratories": "Alıştırma ortamları",
}
BILINEN = {"aircrack-ng", "bettercap", "binwalk", "bloodhound", "burpsuite", "ettercap-graphical", "ffuf", "ghidra", "gobuster", "hashcat", "hydra", "john", "maltego", "metasploit-framework",
           "netexec", "nikto", "nmap", "nuclei", "radare2", "responder", "sqlmap", "steghide", "testdisk", "theharvester", "wifite", "wireshark", "wpscan", "zaproxy", "autopsy", "amass", "crunch", "kismet"}
GIZLI = {"kali-offsec-links", "usual-applications"}
ESANLAM = {
    "parola": ["password", "credential", "passwd"], "sifre": ["password", "credential", "encrypt", "crypt"], "kirma": ["crack"], "kirici": ["crack"], "ozet": ["hash"],
    "kablosuz": ["wireless", "wifi", "wi-fi", "802.11"], "ag": ["network"], "tarama": ["scan"], "tarayici": ["scanner", "browser"], "tara": ["scan"],
    "zafiyet": ["vulnerab"], "acik": ["vulnerab", "open"], "istismar": ["exploit"], "somuru": ["exploit"], "trafik": ["traffic", "packet", "sniff"],
    "dinleme": ["sniff", "capture"], "paket": ["packet"], "veritabani": ["database", "sql"], "dosya": ["file"], "kurtarma": ["recover", "carv", "undelete"],
    "bellek": ["memory"], "disk": ["disk", "forensic imag"], "imaj": ["imag"], "adli": ["forensic"], "bilisim": ["forensic"], "tersine": ["reverse", "disassembl", "decompil"],
    "muhendislik": ["reverse", "social engineer"], "sosyal": ["social"], "kaynak": ["source"], "alan": ["domain"], "altalan": ["subdomain"], "adi": ["name"],
    "dizin": ["directory", "director"], "kesif": ["discover", "recon", "enumerat"], "rapor": ["report"], "vekil": ["proxy"], "tunel": ["tunnel"], "kelime": ["wordlist"],
    "liste": ["wordlist", "list"], "radyo": ["radio", "sdr"], "telefon": ["phone", "voip", "android"], "mobil": ["android", "mobile"], "yetki": ["privilege"],
    "yukseltme": ["escalat"], "gizleme": ["stegan", "hid"], "sahte": ["spoof", "rogue", "fake"], "oltalama": ["phish"], "zararli": ["malware"], "yazilim": ["software", "firmware"],
    "sertifika": ["certificate", "ssl", "tls"], "sunucu": ["server"], "guvenlik": ["security"], "denetim": ["audit"], "web": ["web", "http"], "anonim": ["anonym", "tor"],
}

def _oku(yol):
    b, icinde = {}, False
    try:
        with open(yol, encoding="utf-8", errors="replace") as d:
            for s in d:
                s = s.strip()
                if s.startswith("["): icinde = s == "[Desktop Entry]"
                elif icinde and "=" in s:
                    k, v = s.split("=", 1); b.setdefault(k.strip(), v.strip())
    except OSError: return None
    return b

def araclar(dizin=None):
    """Kali menusundeki kurulu araclar."""
    liste = []
    for yol in sorted(glob.glob(os.path.join(dizin or DIZIN, "*.desktop"))):
        b = _oku(yol)
        if not b or "X-Kali-Package" not in b or b.get("NoDisplay") == "true" or not b.get("Name"): continue
        kat = [k[5:] for k in b.get("Categories", "").split(";") if k.startswith("kali-")]
        if not kat or set(kat) <= GIZLI: continue
        liste.append({"ad": b["Name"], "aciklama": b.get("Comment", ""), "paket": b["X-Kali-Package"], "ikon": b.get("Icon", ""), "kategori": [k for k in kat if k not in GIZLI], "yol": yol})
    return sorted(liste, key=lambda a: sade(a["ad"]))

def kategori_adi(k): return KATEGORI.get(k, k.replace("-", " ").capitalize())

def _puan(arac, kelimeler):
    ad, pk, ac = sade(arac["ad"]), sade(arac["paket"]), sade(arac["aciklama"])
    kt = " ".join(sade(k.replace("-", " ") + " " + kategori_adi(k)) for k in arac["kategori"]); toplam = 0
    for k in kelimeler:
        p = 0
        for i, x in enumerate([k, *ESANLAM.get(k, [])]):
            asil = i == 0
            if asil and x in (ad, pk): p = max(p, 100)
            elif asil and (ad.startswith(x) or pk.startswith(x)): p = max(p, 60)
            elif len(x) > 2 and (x in ad or x in pk): p = max(p, 40 if asil else 25)
            if any(w.startswith(x) for w in ac.replace("/", " ").split()) or (" " in x and x in ac): p = max(p, 20)
            if any(w.startswith(x) for w in kt.split()): p = max(p, 15)
        if not p: return 0
        toplam += p
    for k in arac["kategori"]:      # sorgu bir kategorinin adiysa o kategori one gecer
        w = sade(kategori_adi(k)).split()
        if all(any(x.startswith(q) for x in w) for q in kelimeler): return toplam + 50
    return toplam

def ara(metin, liste):
    k = sade(metin).split()
    if not k: return list(liste)
    b = [((p := _puan(a, k)) and p + 12*(a["paket"] in BILINEN), a) for a in liste]
    return [a for p, a in sorted(((p, a) for p, a in b if p), key=lambda t: -t[0])]

def komut_ara(a):
    liste = araclar()
    if a.kategoriler:
        say = {}
        for x in liste:
            for k in x["kategori"]: say[k] = say.get(k, 0) + 1
        return tablo(["KATEGORİ", "ANAHTAR", "ARAÇ"], [[kategori_adi(k), k, n] for k, n in sorted(say.items(), key=lambda t: sade(kategori_adi(t[0])))])
    if a.kategori:
        s = sade(a.kategori)
        liste = [x for x in liste if any(s == k or s in sade(kategori_adi(k)) for k in x["kategori"])]
        if not liste: raise Hata(f"'{a.kategori}' kategorisi yok. Liste: temren ara --kategoriler")
    metin = " ".join(a.kelime)
    if not metin and not a.kategori: raise Hata("Ne arayayım? Örnek: temren ara kablosuz")
    sonuc = ara(metin, liste)
    if sonuc:
        tablo(["ARAÇ", "PAKET", "AÇIKLAMA"], [[x["ad"], x["paket"], x["aciklama"] or kategori_adi(x["kategori"][0])] for x in sonuc[:a.sayi]])
        if len(sonuc) > a.sayi: print(soluk(f"… {len(sonuc)-a.sayi} araç daha. Hepsi: --sayi {len(sonuc)}"))
    else: print("Menüde eşleşen araç yok.")
    if a.depo or not sonuc:
        kelime = [x for x in sade(metin).split()]
        if not kelime: return
        desen = [ESANLAM[k][0] if k in ESANLAM else k for k in kelime]
        c = cikti(["apt-cache", "search", "--", *desen]) or ""
        satir = [s.split(" - ", 1) for s in c.splitlines() if " - " in s]
        if not satir: print("Depoda da bulunamadı." if cikti(["apt-cache", "stats"]) else "Paket listesi okunamadı."); return
        kurulu = set((cikti(["dpkg-query", "-Wf", "${db:Status-Status} ${Package}\\n"]) or "").splitlines())
        print("\n" + kalin(f"Depoda: {' '.join(desen)}"))
        tablo(["PAKET", "DURUM", "AÇIKLAMA"], [[p, "kurulu" if f"installed {p}" in kurulu else "-", d] for p, d in satir[:a.sayi]])
        print(soluk("Kurmak için: sudo apt install PAKET"))
