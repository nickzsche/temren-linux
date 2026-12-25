"""OWASP Top 10:2025 basliklari ve elle yapilacak denetimler."""
OWASP = {"A01": "Bozuk erişim denetimi", "A02": "Hatalı güvenlik yapılandırması", "A03": "Yazılım tedarik zinciri sorunları", "A04": "Kriptografi hataları", "A05": "Enjeksiyon",
         "A06": "Güvensiz tasarım", "A07": "Kimlik doğrulama hataları", "A08": "Yazılım ya da veri bütünlüğü hataları", "A09": "Günlükleme ve uyarı eksikleri", "A10": "Olağandışı durumların yanlış ele alınması"}
OTO = {"A01": "CORS, CSRF belirtisi, açık yönlendirme, SSRF (--geri-cagri), hesaplar arası erişim (web erisim)", "A02": "güvenlik başlıkları, çerez ayarları, açıkta kalan dosyalar, dizin listesi, TRACE",
       "A03": "sürümü bilinen JavaScript kitaplıkları (--osv), kilit dosyaları (web bagimlilik)", "A04": "TLS sürümü, sertifika, şifresiz HTTP, JWT imzası", "A05": "SQL, NoSQL, komut, şablon, XSS (yansıyan, kalıcı, DOM), dosya yolu, başlık enjeksiyonu",
       "A07": "oturum kimliğinin adreste olması, JWT ayarları, giriş denemesi sınırı (web giris)", "A08": "bütünlük denetimsiz dış betik, seri hale getirilmiş nesne", "A10": "hata ayrıntısı sızması, 500 yanıtları"}
ELLE = {
    "A01-1": "Başka kullanıcının kayıt numarasını (id) yazınca verisi görünüyor mu?", "A01-2": "Normal kullanıcı yönetici adreslerini ve API uçlarını doğrudan çağırabiliyor mu?",
    "A01-3": "GET engellenirken POST, PUT, DELETE ya da başka yöntem geçiyor mu?", "A02-1": "Varsayılan hesap ve parolalar kapatılmış mı?", "A02-2": "Bulut depolama ve yönetim panelleri dışarıya kapalı mı?",
    "A03-1": "Bileşen listesi (SBOM) tutuluyor ve düzenli taranıyor mu?", "A03-2": "Derleme hattına ve paket yayımlamaya kimler erişebiliyor, onay var mı?",
    "A04-1": "Parolalar Argon2, scrypt ya da bcrypt ile mi saklanıyor?", "A04-2": "Anahtarlar kodda değil, ayrı bir gizli bilgi deposunda mı?",
    "A05-1": "JSON, XML, başlık ve dosya adı alanlarında da enjeksiyon denendi mi?", "A05-2": "Kaydedilip sonra gösterilen alanlarda (yorum, profil) XSS var mı?",
    "A06-1": "Ödeme, sepet ve onay adımları atlanabiliyor ya da sırası değiştirilebiliyor mu?", "A06-2": "Eksi adet, sıfır fiyat gibi mantıksız değerler reddediliyor mu?", "A06-3": "Aynı istek aynı anda çok kez gönderilince sınırlar aşılıyor mu?",
    "A07-1": "Çok sayıda hatalı girişten sonra yavaşlatma ya da kilit var mı?", "A07-2": "Giriş ve parola sıfırlama yanıtları hangi hesabın var olduğunu belli ediyor mu?", "A07-3": "Çıkış yapınca ve parola değişince eski oturum geçersiz oluyor mu?", "A07-4": "Yönetici hesaplarında ikinci adım doğrulama var mı?",
    "A08-1": "Güncellemeler ve eklentiler imzaları denetlenerek mi kuruluyor?", "A08-2": "İstemciden gelen nesneler (çerez, gizli alan) değiştirilince sunucu fark ediyor mu?",
    "A09-1": "Bu taramanın istekleri (User-Agent: temren-web) sunucu günlüklerinde görünüyor mu?", "A09-2": "Tarama sırasında kimseye uyarı gitti mi?", "A09-3": "Günlüklere parola, oturum kimliği ya da kart bilgisi yazılıyor mu?",
    "A10-1": "Bağlı servis (veritabanı, ödeme) kapalıyken işlem güvenli biçimde duruyor mu?", "A10-2": "Yarıda kalan işlem geri alınıyor mu?",
}
DURUM = {"gecti": "Geçti", "kaldi": "Kaldı", "uygulanamaz": "Uygulanamaz"}
