# Plan First için yayın ve büyüme planı

0.5.0 sürümünde 1.000 iki dilli rehber, beş planlama modülü, üç şablon ve tek modelde iki yerel deney var. Gerçek kullanıcılarla çok adımlı testler sırada.

## İlk beş dakika

Kullanıcı, GitHub sayfasından örneği indirir. “Disk dolu” yazınca hem disk alanı hem inode sayısını kontrol edebileceğini görür. Kaynak bağlantısını inceleyebilir ve teşhis planını kopyalayabilir. “İşime yaradı” seçimi yalnızca isteğe bağlı yıldız davetini gösterir. Uygulama bir GitHub hesabına bağlanmaz ve kullanıcı adına yıldız vermez.

## GitHub için hazır içerik

- İngilizce giriş ve Türkçe kullanım belgeleri `README.md` ve `README.tr.md` dosyalarında. Ekran görüntüleri `docs` klasöründe.
- GitHub Pages için `docs/index.html` tek başına çalışır. Yayın kararı verildiğinde depoda seçilen dalın `/docs` dizini kaynak olarak kullanılabilir. Gerçek depo adresi girilmeden bağlantı varsayılmaz.
- Önerilen kısa açıklama «Find the next check before coding. Search 1,000 bilingual guides, inspect local code and compare token use with a Python CLI or MCP.»
- Önerilen konular `developer-tools`, `mcp`, `linux`, `ubuntu`, `coding-assistant`, `turkish`, `godot` ve `offline`.

## Yayın öncesi kontrol

- Kaynak deposu [mmustafatasoy/atasoy-plan-first](https://github.com/mmustafatasoy/atasoy-plan-first). MIT lisansı pakete dahildir.
- Gönüllü yıldız davetinin hedefi depoyla aynı olmalı. Çatallarda varsayılan depo adını ve tanıtım sayfasındaki bağlantıları güncelle.
- Ubuntu 22.04, 24.04 ve 26.04 üzerinde dağıtımla gelen araçları ve komut seçeneklerini ayrı ayrı doğrula. Erişilemeyen komutları açıkça belirt.
- Kaynak ZIP, kurulabilir Python wheel ve çevrimdışı HTML örneğini aynı sürümle sun. Her iddiaya tekrar çalıştırılabilir bir deney ekle.
- İlk örneklerde “Disk doluyken boş alan neden var?”, “Paket kilidini hangi işlem tutuyor?” ve “Yanlış Python ortamını nasıl bulurum?” sorularını göster.

## Konu kapsamını genişletme

| Aşama | İçerik hedefi | Geçiş ölçütü |
|---|---|---|
| 100 rehber tamamlandı | Sistem, ağ, donanım ve yazılım geliştirme | İki dil, kaynak ve her rehber için bir örnek sorgu |
| 300 rehber tamamlandı | Docker, CI, Git, Python, Node.js, Android, Godot ve web tasarımı | Otomatik sorgu ve içerik kontrolleri geçti. Farklı cihazlarda saha testleri bekliyor. |
| 1.000 rehber tamamlandı | Linux yönetimi, programlama, web, mobil ve oyun geliştirme | Otomatik içerik ve arama kontrolleri geçti. Tüm komutların farklı ortamlarda sınanması sürüyor. |
| 1.000 üzeri | Topluluk paketleri ve yeni diller | Tekrarlanan girdileri engelleyen doğrulama, sorumlu bakımcı ve geriye dönük uyumluluk |

Bir komutun farklı yazımları, tercümeler ve yerel paket adları ayrı birer çözüm sayılmaz.

## Bir sonraki aşama

- Bağımsız bir soru setinde yanlış önerileri ve sonuç bulunamayan soruları birlikte yayımla. Aramanın gelişiminde kullanılan örnekleri bu puana katma.
- Kendi projesine ait kayıtları paylaşmadan önce temizleyebilen kullanıcılarla çevrimdışı kontrol listelerini dene. Yeni bir başlık eklendiğinde doğrulama adımı ve kaynak iste.
- İngilizce ve Türkçe aynı konuyu kapsayan katkılara öncelik ver. Filtreleri, kopyalamayı ve paneli düşük donanımlı telefonda dene.
- Gerçek kullanıcı ve model verisi olmadan tasarruf yüzdesi veya yıldız hedefi için başarı sözü verme.

## Başarıyı ölçme

Her sürümde 30 ayrı gerçek sorunu aynı model sürümünde eşleştirilmiş koşullarda dene. En az üç tekrar kullan. Doğru ilk kontrol oranı, çözüme ulaşma oranı, izinsiz değişiklik sayısı, toplam token medyanı ve tekrar deneme sayısını birlikte yayımla. Ham kullanıcı günlüklerini paylaşma. Yıldız ve katkı sayılarını ayrı izle. Yıldız için ödül veya erişim şartı koyma.

## Kısa tanıtım metni

> Atasoy Plan First, kod asistanının önce kanıt toplamasına yardım eder. Linux ve geliştirme sorunlarına yönelik kısa kontrol planlarına göz at, kendi belgelerinde çevrimdışı ara ve yalnızca ilgili kod satırlarını getir. İşine yaradıysa yıldız verebilir veya eksik bir rehber önerebilirsin.
