# Ölçümler · Diagnostic facts

`--facts` accepts a JSON object. Only include observations from the affected process, filesystem, build or device. Use non-negative integers and JSON booleans. Unknown fields are rejected. Omit measurements you did not take.

Aynı olaya ait değerleri JSON olarak gönder. Sayılar negatif olmayan tam sayı olmalı. Mantıksal alanlar için `true` ve `false` kullan. Ölçmediğin alanı boş bırakmak için o anahtarı hiç ekleme.

| Signal | Optional facts | Kontrol / Check |
|---|---|---|
| ENOSPC | bytes_free, inodes_free | Aynı dosya sistemindeki boş bayt ve inode / Free bytes and inodes on the target filesystem |
| ModuleNotFoundError | same_environment, module_visible | Kurulum ve çalışma ortamı, modül görünürlüğü / Same interpreter environment and module visibility |
| EADDRINUSE | port_occupied | Aynı uç noktanın kullanımı / Listener on the same endpoint |
| APT lock | lock_held | Paket kilidi tutuluyor mu / Active package lock |
| Gradle JVM | actual_java, required_java | Çalışan ve gereken Java ana sürümü / Running and required Java major |
| INSTALL_FAILED_OLDER_SDK | device_api, min_sdk | Cihaz ve paket API düzeyleri / Device and minimum API levels |
| INSTALL_FAILED_VERSION_DOWNGRADE | new_code, installed_code | Yeni ve kurulu sürüm kodu / New and installed version codes |
| OOMKilled | oom_recorded | Aynı işleme ait kayıt / Matching memory kill event |
| EROFS | mount_read_only | Hedef salt okunur mu / Target mount is read-only |

EBADENGINE, access errors, DNS, TabError, SQLITE_CORRUPT and exec format errors provide hypotheses without typed measurements. These six groups need separate checks. A guide match alone cannot confirm a cause.

Diğer altı belirti grubu için ayrı ölçüm alanı yoktur. Node sürümü, erişim, DNS, girinti, SQLite tutarlılığı veya çalıştırılabilir dosya biçimi ilgili rehberle doğrulanır.
