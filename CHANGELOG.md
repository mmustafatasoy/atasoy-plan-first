# Atasoy Plan First 0.5.0

[English instructions](README.md) · [Türkçe kullanım](README.tr.md) · [Çevrimdışı rehber](demo.html)

## 0.5.0

- 300 rehber korundu. Linux yönetiminde 240, programlamada 240 ve tasarımda 220 yeni rehberle toplam 1.000 iki dilli başlığa ulaşıldı.
- Türkçe aramaya seçili ekler, teknik eş anlamlılar ve yaygın yazım hataları eklendi. [50 soruluk deneme](benchmarks/search-tr.json) ilk üçte 27’den 34’e çıktı.
- `context --focus` ve MCP `project_excerpt` ile yalnızca eşleşen satırları isteyebilirsin. [İki yerel model deneyi](benchmarks/README.md) kısa dosyalardaki artışı ve yanlış yanıtları da gösterir.
- `defense` yerel ayar özetinde 13 ölçüt inceler. `template` ile portföy, tarayıcı oyunu ve Godot 4 projesi oluşturabilirsin.
- [Çevrimdışı tanıtım sayfası](docs/index.html) dil seçimi, rehber araması, ölçüm raporu, şablonlar ve kurulum komutları içerir.
- Doğrulama ortamı Python 3.12, Chromium ve Godot 4.8. MCP 1.29.0 ve pydantic-settings 2.15.0 ile `lifespan` alanı için başlangıç uyarısı görüldü. Testlerde yerel bağlantı ve araç çağrıları tamamlandı.

## 0.4.0

- Önceki 100 rehberin kaynak dosyaları korundu. 65 sistem yönetimi, 70 yazılım mühendisliği ve 65 web, erişilebilirlik, oyun ve mobil geliştirme konusu eklendi. Toplam 300 rehberin her biri Türkçe ve İngilizce.
- `brief` ile en çok üç modülü birleştir. `diagnose` ile hata belirtisini ölçümlerle karşılaştır. `memory` ile yalnızca açıkça seçtiğin notları sakla. `route` yerel fiyat ve yetenek tablosundan öneri verir. `usage` eşleştirilmiş denemeleri raporlar.
- `defense` örnek HTTPS ayar dosyasıyla çevrimdışı çalışır. Alan adı eşleşmesini denetler. Sahipliği doğrulamaz ve siteye bağlanmaz.
- Kısa sorgularda aynı rehbere dönmek için doğrudan kimliği kullan. Uzun sorularda yakın ifadeler ve seyrek geçen ortak sözcükler öne çıkar. Zayıf eşleşmeler olası konu olarak işaretlenir. Anahtar sözcükler ve hazır kurallar her doğal ifadeyi anlayamaz.
- MCP stdio sunucusunda varsayılan beş araç var. Proje, belge dizini, notlar, model tablosu ve kullanım raporu açılırsa toplam 13 araç listelenir. Not silme ve HTTPS ayar kontrolü komut satırıyla sınırlı.
- Gönüllü yıldız daveti korunuyor. Depo bağlantısı yayıncı tarafından seçilene kadar GitHub bağlantısı üretilmez.

### Doğrulama · Verification

Python 3.12 ve MCP SDK 1.29.0 ile 90 test geçti. SDK yüklenirken Pydantic ayar bağımlılığı `lifespan` tanımına ilişkin uyarı verdi. Stdio oturumunda tüm araçlar çağrıldı. Katalogdaki 2.036 ayrı arama ifadesi, 300 örnek soru ve geliştirmede kullanılan 34 ek soru Python ve HTML aramalarında beklenen ilk sonucu verdi. Bunlar genel doğruluk tahmini için kullanılamaz.

Node.js ile kılavuz filtreleri, örnek proje turu, dört ölçüm durumu, dil değişimi, panel içe aktarma ve hatalı CSV kontrolleri çalıştırıldı. Testte tarayıcı nesneleri taklit edildi. Gerçek cihazlarda ekran görüntüsü doğrulaması yapılmadı. Her kılavuzdaki komut her ortamda çalıştırılmadı. Paneldeki sekiz çift deneme kurgusaldır. Gerçek token tasarrufu ölçülmedi.

The 0.4.0 CLI and optional local MCP server support composable plans, opt-in notes, error assessment, model suggestions and paired usage reports. The offline HTTPS review is CLI-only. Use the English README for the commands and data boundaries. Passing regression fixtures do not measure independent search accuracy or token savings.

### Yeni soru denemesi · Fresh question check

Arama kurallarını sabitledikten sonra beş paketten dörder başlık seçildi. Geliştirmeye katılan bir ajan 10 Türkçe ve 10 İngilizce soruyu eşleştirmeden önce yazdı. Bağımsız kullanıcı testi yapılmadı. Beklenen başlık ve ilk üç öneri [örnek dosyada](examples/search-sample.json) yer alıyor. `python3 -m tools.evaluate_search` ile denemeyi tekrarlayabilirsin.

| Dil / Language | İlk sırada / First | İlk üçte / Top three | Sonuç yok / No match |
|---|---|---|---|
| Türkçe | 3/10 | 5/10 | 3/10 |
| English | 9/10 | 9/10 | 1/10 |
| Toplam / Total | 12/20 | 14/20 | 4/20 |

This small internal sample was written after freezing search changes. It tests ranking, not issue resolution. It is now public test material. Use fresh queries for future estimates. The main gap was Turkish conversational phrasing.

## 0.3.0

- İlk 39 rehber korundu. 31 Linux ve Ubuntu konusu ile 30 geliştirme konusu eklendi. Türkçe ve İngilizce toplam 100 farklı rehber var.
- `analyze` komutu seçilen projede 24 dil kategorisini ve 40 uzantıyı tanır. `plan --root` kısa bir proje özeti ekler.
- Değişmeyen yapılandırmaların sınıflandırması önbellekten alınır. Yeni, değişen veya silinen dosyalar yeniden taramada dikkate alınır.
- `guard`, aynı koşullarda peş peşe bildirilen iki eşleşen hatadan sonra ilgili adımın planını durdurur. Başka süreçlerin çalışmasını kendiliğinden engellemez.
- MCP sunucusuna `project_analysis` ve `retry_guard` eklendi. Proje ve belge dizini etkinleştirildiğinde yedi araç sunulur.
- Türkçe karakterlerin arama sırasında hatalı bölünmesi giderildi. Katalogdaki genel ifadeler uygulama belleğinde hazırlanır. Kullanıcının sorgusu bu dizine eklenmez.

#### Yeni soru denemesi · Fresh question check

Arama kurallarını sabitledikten sonra beş paketten dörder başlık seçildi. Geliştirmeye katılan bir ajan 10 Türkçe ve 10 İngilizce soruyu eşleştirmeden önce yazdı. Bağımsız kullanıcı testi yapılmadı. Beklenen başlık ve ilk üç öneri [örnek dosyada](examples/search-sample.json) yer alıyor. `python3 -m tools.evaluate_search` ile denemeyi tekrarlayabilirsin.

| Dil / Language | İlk sırada / First | İlk üçte / Top three | Sonuç yok / No match |
|---|---|---|---|
| Türkçe | 3/10 | 5/10 | 3/10 |
| English | 9/10 | 9/10 | 1/10 |
| Toplam / Total | 12/20 | 14/20 | 4/20 |

This small internal sample was written after freezing search changes. It tests ranking, not issue resolution. It is now public test material. Use fresh queries for future estimates. The main gap was Turkish conversational phrasing.

## 0.3.0 yerel doğrulaması

Python 3.12 ile Debian 13 ortamında 65 test geçti. MCP stdio testleri Python SDK 1.29.0 ile çalıştı. Bağımlılıklardan biri başlangıçta `lifespan` alanı için Pydantic uyarısı üretti. Araç çağrıları tamamlandı. Testler birden çok işletim sisteminde tekrarlanmadı.

| Deneme | Sonuç |
|---|---|
| Rehber sorguları | 797 kayıtlı ifade ve her konu için bir örnek soru beklenen rehbere ulaştı |
| Akıllı önbellek | İki dosya incelendi. Tekrar taramasında ikisi de önbellekten geldi. Biri değiştiğinde yalnız o dosya yeniden sınıflandırıldı. |
| Tekrar denetimi | İkinci eşleşen hata engeli etkinleştirdi. Sonraki aynı plan için çıkış kodu 3 alındı. |
| Belge araması | 5.000 yapay belge içinde 100 sorgu beklenen dosyayı buldu. |
| Paket kurulumu | Temel Python paketi dış bağımlılık olmadan ayrı bir sanal ortama kuruldu. |

Bu sonuçlar hazırlanmış test verisiyle elde edildi. Gerçek kullanıcı sorunları için çözüm oranı veya token tasarruf yüzdesi ölçülmedi. Önerilen her tanı komutu fiziksel Ubuntu cihazlarında çalıştırılmadı. HTML arama işlevi Node.js ile denetlendi. Farklı tarayıcı ve ekranlarda görsel doğrulama yapılmadı.

## Reproduce from source

```bash
python3 -m unittest discover -s tests -v
python3 -m tools.feature_demo
python3 -m tools.scale_check
python3 -m tools.build_demo
node tools/check_demo.cjs
node tools/check_dashboard.cjs
```

Install the optional MCP extra before running the full suite. Without it, the two transport tests are skipped. Node.js is used for the two offline HTML checks.
