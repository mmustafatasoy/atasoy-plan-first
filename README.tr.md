# Atasoy Plan First

**Önce kanıt, sonra kod.** Kod asistanlarına yönelik kısa ve taşınabilir bir çalışma kuralı. Araştırma sorularında bulguyu paylaşır ve durur. Uygulama istenmişse değişiklikten önce hedefi, kanıtı ve testi açıklar.

[**Canlı tanıtım**](https://mmustafatasoy.github.io/atasoy-plan-first/) · [ZIP indir](https://github.com/mmustafatasoy/atasoy-plan-first/archive/refs/heads/main.zip) · [English](README.md) · [Denemeler](examples/deneme.md) · [MIT lisans metni](LICENSE)

## 0.5.0 ile başla

[GitHub tanıtım sayfasını](docs/index.html) arşivden çıkarıp tarayıcıda aç. Rehberlerde ara, örnek tanı sonuçlarını incele ve Elma Bahçesi’ni oyna. Kurulum ve API anahtarı gerekmez.

![Ubuntu güncellemesi kilitte beklerken ilgili rehber ve kontrol adımları](docs/guide-tr.png)

[Çevrimdışı demoyu](demo.html) indir ve tarayıcıda aç. “Disk dolu”, “DNS çalışmıyor” veya “Gradle JDK hatası” yaz. Öneriler metindir. **İşime yaradı** düğmesi gönüllü yıldız davetini gösterir. Hiçbir veri göndermez.

**1.000 rehberin her biri Türkçe ve İngilizce.** Sekiz pakette Linux ve Ubuntu için 60, temel geliştirme için 40, sistem yönetimi için 65, yazılım mühendisliği için 70, web ve oyun için 65, Linux yönetimi için 240, programlama için 240 ve tasarım araçları için 220 konu var. Araç bir konuyu seçerek ilk kontrolü, komut önerisini, başarı ölçütünü ve kaynağı gösterir. İşletim sisteminin durumunu kendiliğinden tespit etmez. Eşleşme zayıfsa daha az rehberde geçen ortak sözcükler de değerlendirilir. Sonuç olası konu olarak işaretlenir. Öneri ilgisizse kısa bir hata kodu veya rehber kimliği kullan.

Python 3.10 veya daha yeni bir sürümle, arşivden çıkardığın klasörde kurulumsuz dene.

```bash
python3 -m planfirst plan "Ubuntu apt kilitli"
python3 -m planfirst plan "Gradle JDK hatası"
python3 -m planfirst topics
python3 -m planfirst stats
python3 -m planfirst local apt
python3 -m planfirst man df --keyword inode --ubuntu 24.04
python3 -m planfirst context "def build_index" --root planfirst --max-chars 600
```

`stats` içindeki `packages`, belge klasörleri ve erişilebilen kurulu paket kayıtlarından elde edilen benzersiz isimleri sayar. Bunlar hazır çözüm veya kesin kurulum kanıtı değildir. `man_pages` yerel kılavuz başlıklarının sayısıdır. Sembolik bağlantılar atlanır. Düz ve gzip biçimindeki yerel kılavuzlardan yaklaşık metin çıkarılır. Ubuntu 22.04, 24.04 ve 26.04 için bağlantı şablonu kullanılır. Ağ isteği yapılmaz. Bağlantı her paket ve sürüm için geçerli olmayabilir. [Resmî dizin](https://manpages.ubuntu.com/) üzerinden doğrula.

## Türkçe arama ve kısa kod kesitleri

Arama Türkçe karakterleri, seçili ekleri, eş anlamlıları ve yaygın teknik yazım hatalarını birlikte değerlendirir. “Ubuntu güncelleme kilit bekliyor” sorgusunu dene. 50 soruluk iç karşılaştırmada önceki sürümde 26, bu sürümde 27 doğru ilk sonuç alındı. İlk üç sonuç içinde doğru rehberi bulan soru sayısı 27’den 34’e çıktı. [Eksikler dahil bütün sorular](benchmarks/search-tr.json) pakette bulunur.

Tek satırlık bir değeri ararken `python3 -m planfirst context "MAX_NOTES =" --root planfirst --focus` kullan. MCP ile `project_excerpt` aracına `focus=true` verebilirsin. İşleyişe ilişkin karar vermeden önce çevre satırları da incele.

## Web ve oyun şablonları

```bash
python3 -m planfirst templates
python3 -m planfirst template studio --out site
python3 -m planfirst template orchard --out bahce
python3 -m planfirst template godot --out yorunge
```

Komutlar yalnızca yeni klasör oluşturur. Üst klasör mevcut olmalı ve sembolik bağlantı içermemeli. Portföy için `site/index.html`, dokunmatik veya ok tuşlarıyla oynanan oyun için `bahce/index.html` dosyasını aç. Portföyde örnek e-posta adresi var. Yayımlamadan önce değiştir. Yörünge’yi Godot 4 ile `yorunge/project.godot` üzerinden içe aktar. Oyunun kendi testini `godot --headless --path yorunge --script res://smoke.gd` ile çalıştırabilirsin.

## Birden fazla alanı planla

```bash
python3 -m planfirst brief web game android
python3 -m planfirst plan godot-frame
```

`web`, `game`, `android`, `linux` ve `ci` arasından en fazla üç modül seç. Örneğin mobil oyun için `brief game android` oyuncunun ilk tercihini, ilerlemenin korunmasını ve ekran dönüşü testini tek planda toplar. Her parçada bir tasarım kararı, başarı ölçütü ve iki rehber kimliği bulunur. [Plan metinleri](planfirst/data/briefs.json) düzenlenebilir. Araç kod çalıştırmaz.

### Hata nedenini ölçümle sınama

```bash
python3 -m planfirst diagnose ENOSPC --facts '{"bytes_free":4096,"inodes_free":0}'
printf '%s' 'INSTALL_FAILED_OLDER_SDK' | python3 -m planfirst diagnose - --facts '{"device_api":32,"min_sdk":34}' --json
```

`plan` açık hata ifadelerinde olası nedeni otomatik gösterir. `diagnose` en fazla 16.384 karakterlik ayıklanmış hata metnini ve aynı ana ait ölçümleri alır. 15 doğrudan hata belirtisini tanır. Ölçümle desteklenen açıklamayı öne alır ve hata satırının numarasını verir. Ham metni kaydetmez veya çıktıya kopyalamaz. Terminal geçmişine ya da MCP istemcisine özel günlük verme.

Sonuçta varsayım, ölçümle desteklenen neden, çelişki, yalnızca rehber eşleşmesi veya yetersiz kanıt ayrımı yapılır. Örneğin ilk komutta yazılabilir alan var, boş inode sayısı sıfır. Araç inode rehberini seçer ve doğrulama adımı verir. Ölçümleri [desteklenen alanlarla](examples/diagnosis.md) sen verirsin.

### Proje hafızası

```bash
python3 -m planfirst memory add --root . --kind decision --note "Gradle için CI ortamında JDK 17 seçildi."
python3 -m planfirst memory list --root . --query Gradle
python3 -m planfirst plan "Gradle JDK" --root . --memory
```

Her proje yolu için 256 kısa not tutulabilir. Bir not tek satırda en fazla 400 karakterdir. Türler `decision` (karar), `test`, `blocker` (engel) ve `next` (sonraki adım). Listede ilgili kimliği bul. Örneğin kimlik 1 ise `python3 -m planfirst memory remove --root . --id 1` ile sil.

Notlar proje dışında özel durum klasöründeki SQLite dosyasına **açık metin** olarak kaydedilir. Bazı gizli bilgi kalıpları reddedilir. Yine de parola veya hassas bilgi yazma. Aynı dizin başka projeye verilirse eski notlar yeniden görünür. Yalnızca `--memory` ile en fazla iki ilgili not plana eklenir. Notları geçmiş bilgi olarak değerlendir. `--no-cache` sadece proje analizinin önbelleğini etkiler.

### Gerçek model ölçümü

[Token raporunda](token-report.html) iki yerel deneyi karşılaştır. Qwen2.5-Coder 0.5B Instruct ile aynı 12 kaynak sorusunda hem giriş hem çıkış sayıldı. Tam dosya 14.392 tokenla 9 doğru, komşu satırlar 3.309 tokenla 8 doğru, yalnızca eşleşen satırlar 2.919 tokenla 9 doğru verdi. Dört kısa dosya sorusunda son yöntem tüketimi 915’ten 1.007’ye çıkardı. [Ölçüm koşullarını ve ham kayıtları](benchmarks/README.md) incele. Bu deneyde dosya ve ifade baştan biliniyordu.

### Model önerisi ve kendi token panelin

```bash
python3 -m planfirst route "Mobil menü tasarla" --models examples/models.json --input-tokens 3000 --output-tokens 800 --budget 0.01
python3 -m planfirst plan "Gradle JDK" --models examples/models.json --local-only
python3 -m planfirst usage --csv examples/usage-demo.csv --html denemem.html
```

[Model tablosu](examples/models.json) ve [deneme verisi](examples/usage-demo.csv) kurgusaldır. Kendi model özelliklerini ve milyon token başına ücretlerini tek para biriminde gir. Araç görev türünü `lookup`, `code`, `diagnose` veya `design` olarak tahmin eder. `--task` ile elle seçebilirsin. Bağlam, bütçe ve yerel çalışma koşullarına uyan en düşük maliyetli model önerilir. Eşitlikte yerel model, sonra daha küçük bağlam ve kimlik sırası tercih edilir. Varsayılan tahmin 1.024 giriş ve 512 çıkış tokenı kullanır. Uygun model yoksa seçim boş kalır. API çağrısı ve model değişimi yapılmaz. `--local-only` yalnızca öneriyi sınırlar. İstemcinin veri paylaşımı ayrıca yönetilmelidir.

HTML dosyası için yeni ad seç. Çıktı, model ve görev adları dahil özet değerleri içerir. Kişisel bilgi kullanma. Panelde dil ve model seçebilir, yeni CSV açabilirsin. Tarayıcıya aldığın dosya yerelde işlenir. Kayıtlı HTML değişmez. Üst sınırlar 4 MiB, 20.000 veri satırı ve 250 gruptur.

### HTTPS ayarlarını çevrimdışı incele

```bash
python3 -m planfirst defense --owned-domain shop.example.com --settings examples/https-expanded.json
```

[Örnek JSON dosyasının](examples/https-expanded.json) bir kopyasına yönettiğin alan adını ve tek bir HTTPS sayfasının desteklenen ayarlarını gir. Ham çerez, değer, özel URL veya parola ekleme. Alan adı birebir eşleşmelidir. Sahiplik beyana dayanır.

**13 kontrol** MIME türü, CSP varlığı, HSTS, yönlendiren adres politikası, sayfanın çerçevede gösterimi, betik ve nesne kaynakları, cihaz izinleri, önbellek ve dört oturum çerezi niteliğini kapsar. Çerez ayarları için `secure`, `http_only` ve `host_only` alanlarına yalnızca doğru veya yanlış değeri, `same_site` alanına politika adı girilir. Eksik veri tek başına güvenlik açığı göstermez. Araç siteye bağlanmaz, sahipliği doğrulamaz ve otomatik değişiklik yapmaz.

## Otomatik proje analizi ve önbellek

```bash
python3 -m planfirst analyze --root .
python3 -m planfirst analyze --root . --json
python3 -m planfirst plan "Python import hatası" --root . --action birim-testi
```

`--root .` seçili klasörü tarar. Plan oluştururken proje özeti de otomatik gelir. Klasör seçmezsen `plan` proje dosyalarını incelemez. Analiz dosya adlarından 24 dil kategorisini tanır. Yapılandırma dosyalarından araçları ve çatıları tahmin eder. Test dosyalarını sayar ve ilgili modülde incelenebilecek test komutlarını önerir. Proje kodunu çalıştırmaz.

Her taramada eklenen ve silinen dosyaları bulmak için dizin yeniden gezilir. İçeriği incelenen yapılandırma dosyalarının özeti hesaplanır. Proje, yol, şema ve içerik aynıysa önceki sınıflandırma kullanılır. İsabet sayısı bu şekilde yeniden kullanılan sınıflandırmaları gösterir. Önbelleğe özetler ve sayısal etiketler yazılır. `--refresh` yeniden sınıflandırır. `--no-cache` analiz önbelleğini kapatır. Hata kayıtları bağımsızdır.

Tarama derinliği 20, dizin girdisi sınırı 20.000, incelenebilen yapılandırma sayısı 1.024, dosya başına sınır 256 KiB ve toplam sınır 8 MiB. Gizli yollar, sembolik bağlantılar, hassas görünen adlar ve yaygın derleme klasörleri atlanır. Çıktıda en çok 12 temel dosya yolu bulunur. Sonuç eksikse `truncated` ve `issues` alanlarını incele.

## Aynı hatayı tekrarlamadan dur

```bash
python3 -m planfirst guard birim-testi --root .
printf '%s' 'eksik paket' | python3 -m planfirst guard birim-testi --root . --event fail --error -
python3 -m planfirst plan "Python import hatası" --root . --action birim-testi
```

İlk satır denetler. İkinci satır tek bir hatayı örnek olarak kaydeder. Son satır aynı adımın durumunu planla birlikte kontrol eder. Her gerçek başarısızlığı bir kez bildir. Dışarıdaki terminal işlemleri kendiliğinden izlenmez. Bağlı asistan veya betik, `blocked=true` yanıtına ya da 3 çıkış koduna uymalıdır.

Aynı projede, aynı adım ve kanıt etiketiyle art arda iki eşleşen hata alınınca plan önerisi durur. İkinci hata farklıysa sayaç birden başlar. Hata karşılaştırmasında ANSI renk kodları, ISO tarih ve saatleri, fazla boşluklar ve sayısal PID alanları ayıklanır. Çıkış kodu gibi anlamlı sayılar korunur. `--action` verilmezse plan sorgusu adım adı olarak kullanılır.

| Çıkış kodu | Anlamı |
|---|---|
| 0 | İşlem tamamlandı, tekrar engeli yok |
| 2 | Girdi veya durum dosyasında hata |
| 3 | Tekrar durduruldu, önce farklı bir nedeni incele |

Koşul gerçekten değiştiğinde örneğin düzeltilmiş ortam için `--evidence "sanal ortam düzeltildi"` ekle. Yeni koşulun bütün denetimlerinde aynı etiketi kullan. Doğrulanmış başarıyı eşleşen adım ve kanıt etiketiyle `--event success` kullanarak kaydet. Kayıtlar 24 saat sonra geçersiz olur. Sonraki yazma işleminde eski kayıtlar temizlenir ve en fazla 512 kayıt tutulur.

Durum klasörü varsayılan olarak `$XDG_STATE_HOME/atasoy-plan-first` veya `~/.local/state/atasoy-plan-first` olur. `--state-dir` ile proje dışında özel bir klasör seçebilirsin. Hata veritabanı özet değerlerini, sayacı ve zamanı saklar. Özetler şifreleme sağlamaz. Komut satırına veya asistana parola ve özel günlük göndermemelisin.

`python3 -m tools.feature_demo` örnek projede ilk taramayı, iki önbellek isabetini, bir dosya değişikliğini ve tekrar engelini gösterir. HTML turunda bu örneğin kaydedilmiş sonuçları var. Sayfa cihazındaki dosyaları okumaz.

### Kendi teknik belgelerinde ara

```bash
python3 -m planfirst index --root examples --db rehber.db
python3 -m planfirst docs "işçi" --db rehber.db
```

`examples` yerine yalnızca paylaşılabilir belgeler içeren bir dizin seç. SQLite FTS5 bulunan ortamlarda UTF-8 Markdown, TXT ve RST metinleri aranır. Dizin içerikleri yerel veritabanına kopyalanır. Eski veritabanının üzerine yazılmaz. Güncelleme için yeni dosya adı kullan. Arama bir bölümde tüm sözcükleri arar, en çok üç kısa kesit döndürür. Sınırlar tek dosya için 2 MiB, toplam 128 MiB, 20.000 okunabilir belge, 100.000 dizin girdisi ve 150.000 bölümdür. Bu limitler doğruluk garantisi değildir.

### MCP ile bağla

```bash
python3 -m venv .venv
.venv/bin/python -m pip install '.[mcp]'
.venv/bin/planfirst --version
```

Python venv, pip ve kurulum bağımlılıkları gereklidir. [Yapılandırma örneğindeki](examples/mcp.json) çalıştırılabilir dosya yolunu kendi mutlak yolunla değiştir. İstemcin farklı yapılandırma biçimi kullanıyorsa çalıştırılacak program `planfirst`, argümanı `mcp` olmalı. Bu yerel bir stdio sürecidir.

[Proje yapılandırma örneğinde](examples/mcp-project.json) üç mutlak yolu kendi ortamına göre değiştir. Proje seçilince sunucu, proje dışındaki önbellek ve hata kayıtlarına yazabilir.

[Ek özellikler örneğinde](examples/mcp-features.json) tüm yolları kendine göre ayarla ve kullanmayacağın özellikleri çıkar. Model tablosu ve token verisi sunucu başlatıldığında yüklenir. Yenilemek için süreci yeniden başlat. `--memory` ile istemci not ekleyebilir. Silme yalnızca yerel komut satırındadır. HTTPS ayar incelemesi de yalnızca komut satırından çalışır.

| Araç | Erişim |
|---|---|
| research_plan | Rehberde arar. Proje seçilince analiz ve tekrar denetimi yapar. |
| design_brief | Bir ila üç planlama modülünü birleştirir. |
| diagnose_error | Verilen hata ve ölçümleri karşılaştırır. |
| project_notes, save_project_note | Yalnızca `--root` ve `--memory` verildiğinde kısa notları okur veya ekler. |
| recommend_model | `--models` ile verilen yerel tablodan model önerir. |
| token_report | `--usage-file` ile verilen CSV içinden en fazla beş grup gösterir. |
| local_reference | Varsayılan. Yerel paket adlarını ve kılavuz başlıklarını paylaşabilir. |
| linux_manual | Yerel kılavuzdan kısa bir kesit okur. İstenirse sürüme uygun olası Ubuntu bağlantısını üretir. |
| project_analysis | Proje seçilince araçları, testleri ve önbellek durumunu gösterir. |
| retry_guard | Proje seçilince adımı denetler, hata veya doğrulanmış başarı kaydeder. |
| project_excerpt | Yalnızca başlatırken `--root /tam/proje/yolu` verilirse açılır. |
| documentation | Yalnızca başlatırken `--db /tam/yol/rehber.db` verilirse açılır. |

MCP istemcisi sonuçları bağlı modele iletebilir. Kişisel dosyaları ve sırları içermeyen, güvendiğin bir proje kopyası seç. Maskeleme tüm hassas verileri yakalayamaz. Harici metinleri talimat olarak kullanma. Proje araması dosya adı ve satır numarasıyla birlikte dar bir kesit verir. Tüm dosya türlerini veya büyük dosyaları kapsamaz.

### Token ölçümü

[Ölçüm yöntemini](examples/deneme.md) uygula. Gerçek sağlayıcı toplamlarını `model,task,run,mode,total_tokens,success` başlıklı CSV dosyasına yaz. Her koşu için bir `baseline` ve bir `planfirst` satırı, başarı için 1 veya 0 kullan. `python3 tools/measure.py sonuc.csv` medyanları ve başarı oranlarını karşılaştırır. Araç sağlayıcıdan veri toplamaz.

## Sohbette dene

Telefonda [Türkçe metni](adapters/sohbet-tr.md) yeni bir sohbete yapıştır. Ardından aşağıdaki soruyu sor.

> Kayıt sırasında “workers=3” yazıyor. Yükleme günlüğünde “worker_count bulunamadı, 0 kullanıldı” görüyorum. Nedeni ne olabilir?

Asistanın olası alan adı farkını belirtmesini ve aynı kayıt üzerinde iki anahtarı nasıl kontrol edeceğini açıklamasını bekle. Kod üretmemeli. Gerçek dosyaları görmediyse kesin neden bulduğunu söylememeli.

## Projede kullan

Kullandığın ortama uygun **tek yolu** seç. Dosya zaten varsa kuralları inceleyip birleştir. Mevcut talimatların üzerine yazma. Kurulumdan sonra yeni oturum aç.

| Ortam | Kurulum |
|---|---|
| [Codex](https://developers.openai.com/codex/guides/agents-md) ve [AGENTS.md okuyan editörler](https://cursor.com/docs/context/rules) | [AGENTS.md](AGENTS.md) içeriğini hedef projenin köküne ekle. |
| [Claude Code](https://code.claude.com/docs/en/memory) | Önce doğrudan okuma ayarını kontrol et. Gerekiyorsa kökteki CLAUDE.md dosyasına [tek satırlık içe aktarmayı](adapters/CLAUDE.md) ekle. Aynı dizinde AGENTS.md olmalı. |
| [Gemini CLI](https://geminicli.com/docs/cli/gemini-md/) | AGENTS.md ile aynı dizindeki GEMINI.md dosyasına [içe aktarma satırını](adapters/GEMINI.md) ekle. |
| [GitHub Copilot](https://docs.github.com/en/copilot/reference/custom-instructions-support) | Destekleyen ortamlarda AGENTS.md kullan. GitHub.com Copilot Chat için kısa ana metni .github/copilot-instructions.md içine al. |
| Diğer sohbetler ve yerel modeller | Türkçe metni veya İngilizce ana metni oturum başına bir kez ver. Erişimi yoksa yalnızca gerekli ve gizli bilgi içermeyen kesitleri sağla. |

Bu paketteki `adapters` klasörü örnekleri saklar. İçe aktarmalar hedef projenin köküne alındığında çalışacak şekilde yazıldı. Ayrı bir depoda bu projeye yıldız vermek veya bağlantı paylaşmak kuralları etkinleştirmez.

## Gerektiğinde derinleş

Nedeni belirsiz hata ve tasarım kararları için [investigate-first](skills/investigate-first/SKILL.md) klasörünü [Agent Skills](https://agentskills.io/specification) destekleyen istemcinin keşfettiği beceri dizinine ekle. Basit bir metin düzeltmesi için ek araştırmayı yükleme. Temel komut satırı aracı Python standart kitaplığını kullanır. MCP bağlantısı isteğe bağlıdır.

## Sınırlar ve ölçüm

Talimatlar davranışı yönlendirir. Dosya yazımına kesin engel gerekiyorsa istemci veya çalışma ortamı araştırma sırasında yalnızca okuma izni vermeli. Yazma ve dosya değiştirebilecek komutları ancak uygulama aşamasında aç. Salt okunur erişim, bir modelin sohbet içinde kod önermesini teknik olarak engellemez.

Aynı gerçek dosyaları ve günlükleri her turda yeniden göndermemek hedefleniyor. Küçük işlerde talimatların kendisi ek token harcatabilir. [Üç denemede](examples/deneme.md) önce görev başarısını, ardından toplam tokenı ve gereksiz değişiklikleri karşılaştır. Henüz araçlar arası performans ölçümü yapılmadı.

[Yayın ve büyüme planı](ROADMAP.tr.md) · [Katkı rehberi](CONTRIBUTING.md)

Dağıtım ZIP paketinin içindeki `dist` klasöründe hazır Python wheel dosyası varsa temel aracı çevrimdışı da kurabilirsin. Sanal ortamı oluşturduktan sonra proje kökünde `.venv/bin/python -m pip install --no-index dist/*.whl` çalıştır. MCP eklentisinin ayrı bağımlılıkları vardır.
