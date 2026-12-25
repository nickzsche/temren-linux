# Temren Linux 2026.4.3 (Bozkır)

Debian ailesinden, Kali rolling deposunu kullanan, XFCE masaüstlü siber güvenlik dağıtımı.
En az 55 GB disk ve 2 GB RAM ister (4 GB+ önerilir). Canlı çalışır, Calamares ile diske kurulur. BIOS ve UEFI destekler.

## ISO
| Sürüm | Kimin için |
|---|---|
| **hafif** | küçük indirme; masaüstü, `kali-linux-default` ve en çok kullanılan araçlar. `temren tamamla` ile tam sürüme dönüşür |
| **full** | bütün araçlar, internetsiz kullanım |

Dosyalar: `D:\temren-linux\temren-linux-2026.4.3-*-amd64.iso`, yanlarında SHA256.

- **USB'ye yazma:** Rufus'ta **DD Image** modu, balenaEtcher ya da Ventoy. Rufus'un FAT32'li ISO modu kullanılmaz: sıkıştırılmış sistem dosyası 4 GB'tan büyük.
- **Canlı oturum:** kullanıcı `temren`, parola `temren`.
- **Kurulum:** masaüstündeki "Temren Linux'u Kur".
- **Secure Boot kapalı olmalı.** Önyükleyici imzalı değil.
- **Disk şifreleme:** parola açılışta GRUB'da **ABD klavye düzeniyle** sorulur. Türkçe harf ve düzene göre yeri değişen simge kullanma.
- **Ağ servisleri** (ssh, veritabanları vb.) kapalı gelir: `sudo systemctl enable --now ssh`.
- **Güncelleme:** `sudo apt update && sudo apt full-upgrade`.

## Paket deposu
Adres: https://nickzsche.github.io/temren-linux

| Paket | İçerik |
|---|---|
| `temren-desktop` | aşağıdakileri çeken üst paket |
| `temren-archive-keyring` | imza anahtarı ve apt kaynağı |
| `temren-artwork` | duvar kâğıtları, GTK/ikon/GRUB/Plymouth temaları |
| `temren-settings` | sistem kimliği, XFCE düzeni, giriş ekranı, servis politikası |
| `temren-araclar` | `temren` komutu ve Temren Merkez uygulaması |
| `temren-temalar` | beş ek tema ve on duvar kâğıdı |
| `temren-ek-araclar` | aşağıdaki ek araçları çeken üst paket |
| `temren-gau`, `temren-x8`, `temren-capa`, `temren-floss`, `temren-hayabusa`, `temren-interactsh`, `temren-cyberchef` | Kali deposunda olmayan araçların resmî sürümleri |
| `temren-volatility3` | Volatility 3 (`vol`, `volshell`) |

2026.4 ile kurulmuş sisteme eklemek için:

```
curl -fLO https://nickzsche.github.io/temren-linux/temren-archive-keyring.deb
sudo dpkg -i temren-archive-keyring.deb
sudo apt update && sudo apt install temren-desktop temren-volatility3
```

2026.4 imajındaki eski Volatility kopyası bundan sonra gereksizdir: `sudo rm -rf /opt/pipx /usr/local/bin/vol /usr/local/bin/volshell`

### Temren'in kendi araçları
Menüde ve dock'ta **Temren Merkez**: araçları Türkçe arar, kategoriye göre listeler, açar.

| Komut | İş |
|---|---|
| `temren ara kablosuz` | kurulu araçlarda arar (`--depo` ile depoda da) |
| `temren proje yeni AD --hedef 10.0.0.0/24 --haric 10.0.0.5 --izin "…"` | test projesi açar |
| `temren tara` | yalnızca kapsamdaki hedefleri nmap ile tarar; kapsam dışını reddeder |
| `temren sonuc --fark` | iki tarama arasındaki değişiklik |
| `temren bulgu ekle "…" --onem yuksek --kanit ekran.png` | bulgu ve SHA256'lı kanıt |
| `temren rapor` | tek dosyalık HTML rapor |
| `temren kayit` | terminal oturumunu projeye kaydeder |
| `temren denetle` | bu bilgisayarın güvenlik ayarlarına bakar |
| `temren tamamla` | hafif sürümde eksik olan bütün araçları kurar |
| `temren guncelle` | ne kaldırılacağını gösterip günceller |
| `temren kutu olustur`, `temren kutu kur PAKET` | AUR için Arch kutusu |

Kapsam denetimi yalnızca `temren tara` ve `temren web` için geçerlidir; nmap'i ya da başka bir aracı doğrudan çalıştırırsan devreye girmez.

### Temalar
Menüde **Görünüm**, terminalde `temren tema`. Pencere, klasör ikonları, duvar kâğıdı ve terminal renkleri birlikte değişir.

| Tema | Renk |
|---|---|
| Bozkır (varsayılan) | bakır |
| Gökbörü | çelik mavisi |
| Ergenekon | yeşil |
| Kızılelma | kırmızı |
| Tulpar | mor |
| Ayaz | açık renk, buz mavisi |

`temren tema sec tulpar`, `temren tema duvar 5`, `temren tema duvar ~/resim.jpg`, `temren tema ikon Numix-Circle`

### OWASP Top 10 (2025): `temren web`
| Komut | İş |
|---|---|
| `temren web tara https://site` | siteyi gezer, edilgen denetim yapar |
| `… --aktif` | adres parametrelerinde SQL, NoSQL, komut, şablon, XSS, dosya yolu, başlık enjeksiyonu ve açık yönlendirme dener |
| `… --aktif --form` | formları ve JSON gövdelerini de dener, kalıcı XSS arar; **sitede kayıt oluşturabilir** |
| `… --tarayici` | Chromium ile gezer: JavaScript siteleri, arka plan istekleri, tarayıcıda doğrulanmış ve DOM XSS |
| `… --openapi openapi.json` | API tanımındaki bütün uçları dener |
| `… --giris /login --kullanici ali` | giriş yapar (parolayı sorar), oturum düşerse yeniler |
| `temren web giris https://site/login --kullanici ali` | kendi hesabınla giriş denemesi sınırına ve hesap adı sızmasına bakar |
| `… --aktif --zaman` | süre tabanlı kör denemeler |
| `… --aktif --geri-cagri IP:PORT` | SSRF |
| `… --baslik @oturum.txt --kaydet` | oturumla tarar, bulguları projeye ekler |
| `temren web erisim https://site --giris /login --a-kullanici ali@x.com --b-kullanici veli@x.com --tarayici` | bir hesabın verisi diğerine ya da oturumsuz görünüyor mu |
| `temren web fark` | son iki tarama arasında yeni çıkan ve artık görünmeyen bulgular |
| `… --sarif sonuc.sarif --esik yuksek` | otomatik derleme için: SARIF çıktısı; kesin ve yüksek bulguda çıkış kodu 3 |
| `temren web bagimlilik KLASÖR` | kilit dosyalarındaki bilinen açıklar (ad ve sürümler osv.dev'e gönderilir) |
| `temren web jwt JETON` | JWT inceler, çevrimdışı |
| `temren web liste` | elle yapılacak denetimler ve kapsam |

- Güvensiz tasarım (A06) ve günlükleme (A09) otomatik denetlenemez, yalnızca elle denetim listesinde yer alır.
- `--tarayici` da her adresi bulamaz; eksik kalanları `--liste` ya da `--openapi` ile ver.
- Çıkış, silme, parola değiştirme ve ödeme gibi görünen adresler hiç istenmez, kayıtta listelenir.
- Bulgu çıkmaması sitenin güvenli olduğunu göstermez.

### Paket ekleme ya da güncelleme
`packages/AD/` klasörü açıp pull request gönder:

| Dosya | İş |
|---|---|
| `control` | ad, sürüm, bağımlılıklar, açıklama (zorunlu) |
| `copyright` | lisans (zorunlu) |
| `files/` | sisteme aynen kopyalanacak dosyalar |
| `build` | `$DESTDIR` içine dosya üreten betik; indirilen dosyanın SHA256'sı sabitlenmeli |
| `build-depends` | `build` için gereken Debian paketleri |
| `postinst`, `prerm`, … | kurulum ve kaldırma betikleri |

- Yerel deneme (Debian 13): `sudo bash tools/build-package.sh AD debs`
- `main` dalına giren paketi GitHub Actions derler, imzalar, yayımlar ve temiz bir Kali'de kurup dener.
- **Her değişiklikte `control` içindeki `Version` artırılmalı.** Aynı sürüm ikinci kez yayımlanmaz, eskisi korunur.

## Yeniden derleme
WSL'de `temren-build` adlı Debian ortamı (E:\wsl\temren-build), çalışma alanı `/work`.

| Betik | İş |
|---|---|
| `build/simulate.sh`, `build/fetch.sh` | paketleri çözer, indirir |
| `build/10-rootfs.sh base` / `tools` | masaüstü tabanı / tüm araçlar |
| `build/again.sh core` / `full` | kimlik ve ayarlar + ISO |
| `build/40-…`, `41-…`, `42-…` | sanal makinede Calamares kurulumu ve denetim |
| `build/50-test-tools.sh` | araçları sanal makine içinde dener |

- Paket listesi: `config/packages/`
- Yalnızca canlı imaja giren dosyalar: `config/overlay/`
- Kurulu sisteme paketle gelen dosyalar: `packages/`
- Görseller: `branding/art/` (Codex ile üretildi)

## Bilinmesi gerekenler
- Güvenlik araçları ve sistem Kali'nin deposundan, Temren'e özgü paketler kendi depomuzdan güncellenir.
- `kali-linux-everything` listesinden çıkarılanlar: `kali-linux-wsl`, Kali duvar kâğıtları, `android-sdk`.
- "Kali" OffSec'in tescilli markasıdır. Dağıtımı herkese açık yayımlamadan önce OffSec'in marka kurallarına bak.
- Araçları yalnızca sana ait ya da yazılı izin aldığın sistemlerde kullan.
