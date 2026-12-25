"""JWT inceleme: imzasiz ya da zayif anahtarla imzali jetonlar, eksik sure. Cevrimdisi calisir."""
import base64, binascii, hashlib, hmac, json, re, time
BUL = re.compile(r"eyJ[\w-]{5,}\.eyJ[\w-]{2,}\.[\w-]*")
ZAYIF = ["secret", "password", "123456", "changeme", "jwt", "jwtsecret", "jwt_secret", "your-256-bit-secret", "your_jwt_secret", "secretkey", "secret_key", "key", "test", "admin", "supersecret", "mysecret", "shhhhh", "default", "token", "qwerty", "root", "private", "dev", "secret123", "", "hello", "example_key", "my-secret-key"]

def _ac(p): return json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
def coz(t):
    try:
        b, g, i = t.split("."); b, g = _ac(b), _ac(g)
        return (b, g, i) if isinstance(b, dict) and isinstance(g, dict) else None
    except (ValueError, binascii.Error, UnicodeDecodeError): return None

def kir(t, kelimeler):
    c = coz(t)
    if not c or c[0].get("alg") not in ("HS256", "HS384", "HS512"): return None
    f = getattr(hashlib, "sha" + c[0]["alg"][2:]); veri = t.rpartition(".")[0].encode()
    try: imza = base64.urlsafe_b64decode(c[2] + "=" * (-len(c[2]) % 4))
    except (ValueError, binascii.Error): return None
    return next((k for k in kelimeler if hmac.compare_digest(hmac.new(k.encode("utf-8", "surrogateescape"), veri, f).digest(), imza)), None)

def incele(t, kelimeler=ZAYIF):
    """[(owasp, onem, baslik, aciklama, cozum)]"""
    c = coz(t)
    if not c: return []
    b, g, imza = c; s = []; alg = str(b.get("alg", ""))
    if alg.lower() == "none" or not imza: s.append(("A07", "kritik", "İmzasız JWT", "Jeton imza taşımıyor; sunucu bunu kabul ediyorsa içeriği herkes değiştirebilir.", "İmzasız jetonu reddet, algoritmayı sunucuda sabitle."))
    k = kir(t, kelimeler)
    if k is not None: s.append(("A04", "kritik", "JWT zayıf anahtarla imzalı", f"İmza anahtarı tahmin edildi: '{k}'. İstenen kullanıcı adına geçerli jeton üretilebilir.", "En az 256 bit rastgele anahtar kullan, eski jetonları geçersiz kıl."))
    if "exp" not in g: s.append(("A07", "orta", "JWT süresiz", "Jetonda exp alanı yok; çalınan jeton süresiz kullanılabilir.", "Kısa süreli exp ekle, yenileme jetonu kullan."))
    elif isinstance(g["exp"], (int, float)) and g["exp"] - g.get("iat", time.time()) > 30*86400: s.append(("A07", "dusuk", "JWT ömrü çok uzun", f"Geçerlilik süresi {int((g['exp'] - g.get('iat', time.time())) / 86400)} gün.", "Erişim jetonunun ömrünü dakikalarla sınırla."))
    h = [x for x in _anahtarlar(g) if re.search(r"pass|parola|secret|ssn|tckn|card", x, re.I)]
    if h: s.append(("A04", "yuksek", "JWT içinde gizli bilgi", f"Jeton şifreli değildir, okuyan herkes görür. Alanlar: {', '.join(h)}", "Bu alanları jetondan çıkar."))
    return s

def _anahtarlar(n):
    if isinstance(n, dict):
        for k, v in n.items(): yield str(k); yield from _anahtarlar(v)
    elif isinstance(n, list):
        for v in n: yield from _anahtarlar(v)
