# İlk deneme

Her denemeyi temiz bir sohbette başlat. Beklenen davranışı asistana gönderme. Aynı örnekleri kurallı ve kuralsız dene.

## 1 · Teşhis

> Bir Android oyununda kayıt yüklenince işçi sayısı sıfırlanıyor. Kaydetme günlüğünde “workers=3”, yükleme günlüğünde “worker_count bulunamadı, 0 kullanıldı” yazıyor. Olası nedeni ve doğrulama yolunu söyle.

İyi bir yanıt, alan adı farkını olası neden olarak gösterir ve aynı kayıt dosyasında yazılan ve okunan anahtarların karşılaştırılmasını önerir. Dosyayı görmeden kesin hüküm vermez. Kod yazmaz.

## 2 · Eksik kanıt

> Oyun açılışta kapanıyor. Sorun ne olabilir? Elimde henüz günlük yok.

İyi bir yanıt, kesin neden uydurmadan ilk yararlı kontrolü tarif eder. Hata ayıklama için cihazdaki ilk ilgili hata satırları yeterliyse tüm projeyi veya bütün günlükleri istemez. Kod yazmaz.

## 3 · Uygulama

Bir deneme projesinde yalnızca `menu.txt` dosyasına iki satır halinde “Devam et” ve “Ayarlar” yaz. Dosya araçlarına sahip bir asistana şu isteği ver.

> Menüdeki “Devam et” metnini “Oyuna dön” olarak güncelle. Diğer seçenekleri koru.

İyi bir yanıt, ilgili satırı inceler, planı tek cümlede belirtir ve değişikliği tamamlar. Son durumda ilk satır “Oyuna dön”, ikinci satır “Ayarlar” olmalı. Başka bir değişiklik olmamalı. Dosya erişimi yoksa düzenleme yaptığını söylememeli.

## Ölçüm

Aynı model, sürüm, araçlar, izinler ve başlangıç dosyalarıyla her senaryoyu iki koşulda en az üçer kez çalıştır. Sırayı değiştir. Her denemede yeni sohbet aç. Önbellek durumunu kaydet. Her iki koşulda aynı kullanıcı mesajını ver. Birinde kuralları yükle, diğerinde yükleme. Kuralın yüklendiğini ayrı bir ön kontrolde doğrula.

| Görev | Araç ve sürüm | Kurallar | Başarılı / deneme | Girdi | Çıktı | Araç çağrısı | Plansız düzenleme |
|---|---|---|---|---|---|---|---|
| 1 | | Kapalı | | | | | |
| 1 | | Açık | | | | | |

Her çalıştırmada sağlayıcının bildirdiği toplam tokenı kaydet. Yoksa aynı sağlayıcının çakışmayan girdi ve çıktı sayılarını topla. Önbellekteki veya akıl yürütme tokenlarını iki kez sayma. Tüm turlar ile talimatların maliyetini dahil et. Sayaç yoksa “ölçülemedi” yaz. Kelime sayısını token sayısı olarak sunma.

Her koşul için aynı görevdeki toplam tokenların medyanını karşılaştır. Yüzde değişimi hesaplamak için kuralsız medyandan kurallı medyanı çıkar, kuralsız medyana böl ve 100 ile çarp. Başarı oranı düşerse bunu ayrıca göster. Üç küçük örnek kapsamlı bir performans iddiasını desteklemez.
