# FU Türkçe v0.116 ekipman incelemesi

Kaynak Frackin’ Universe 6.5.8, `bb58383c0d16c1152e3439e606b39ff82288b586`.

| Denetlenen kapsam | Başlangıç | Etkin katalog | Ayrı tutulan |
|---|---:|---:|---:|
| Silah, zırh ve aktif ekipman | 2.307 | 2.306 | 1 |
| Malzeme, tüketilebilir ve diğer eşyalar | 1.802 | 1.749 | 53 |
| Kategori etiketleri | 56 | 56 | 0 |

4.111 katalog alanı 2.096 dosyaya ait. 182 kategori kimliği oyun verisinde aynı kalır. Bunların görünen adları `items/categories.config` üzerinden çevrilir. Örneğin `mechPart` kimliği Mech Parçası olarak görünür. Altı alet türünde FU ortak Yükseltilebilir Alet etiketini kullanır. Eski Konsol işlemleri aynı yamaya ayrı koşullarla eklenir.

## Sözlük ve oynanış

- Breach Tabancası ve Breach Püskürtücü yükseltmelerinde envanter adı ve yükseltme simgesi korunur.
- X'ian Soğanı envanter, zırh seti ve S.A.I.L. iletisinde aynı adla geçer. İletinin önceki incelemesi `v116-references.json` üzerinden doğrulanır.
- Vurgusuz araştırma ve radyo cümleleri Kancalı Atıcı, Cıva ve Zırhlı Küre adlarıyla eşleştirildi.
- Kaynakta yalnızca `Replace` yazan dört renkli kostüm parçası yuvalarına göre adlandırıldı. Gizemli Glif ve eski ışık sensörü Gizemli Sembol ayrı nesnelerdir.
- Sekiz karma satır sonu deseni ve 23 kurulu paket yazımı yalnızca doğrulanan dosya, alan ve metin değerinde eşleşir. Bilinmeyen bir karşılık değiştirilmez.
- 26 eski üretim eşyasının 53 alanı `tools/v116_inactive.json` içinde saklanır. v0.19 dışlama kuralı korunur. Eski kayıtlar ve üçüncü taraf modlar bu eşyalara başvurabilir.
- `fu_defaultunlockdiagnoser.activeitem` içindeki `/strings/logString` sadece geliştirici günlüğüne gider. Türkçe karşılığı “Soruna yol açabilecek varsayılan açılımlar” olarak kaydedildi. Oyuncu bildirimleri ayrı alanlardır.

## Tekrarlanabilir denetim

`tools/generate_v116.py --source <FU>` kaynak, kapsam, biçim, sözlük, görev ve araştırma bağlantılarını denetler. `tools/check_sources.py --source <FU>` geçmiş sürümleri de doğrular. Yeni testler `tools/tests/test_v116.py` içindedir.

Yerel Steam kurulumunda chestojuice, pechajuice, akkimariacid, centensianliquid, ferron ve ironfilings için hedef dosyalar yok. Altı koşullu yamanın kaynak metinleri FU üzerinde denetlenebilir. Bu kurulumda oyun içi karşılıkları görüntülenemez.

## Ekipman kartları

Katalog dışındaki 47 kart şablonunun 252 başlığı `tools/v116_tooltips.json` içinde ayrı tutulur. Her işlem yalnızca tam kaynak veya tanınan Türkçe karşılık eşleştiğinde çalışır. On farklı paket yazımı kapsanır. Eşya alanı yüzdesine bu başlıklar eklenmez.

FU sürümüne sabitlenmiş 15 eşya oluşturma betiği sınıf, kullanım, nadirlik ve saldırı etiketlerini gösterir. Betikler `raw_runtime_overrides.json` üzerinden kaynak hash’iyle doğrulanır. Aynı betiklere müdahale eden modlarla yükleme sırası önemlidir. Yeni FU sürümüne geçerken bu betikleri tekrar doğrula.

Özel eşya oluşturma betiği veya mevcut kart verisi olmayan 2.078 eşya için `v116_rarities.json` içindeki nadirlik değeri korunur. Türkçe metin yalnızca kartta gösterilir. 256 eşya için tek ve çift el kullanımı aynı biçimde doğrulanır. Eşyanın kendi kart verisi varsa bu işlem atlanır.
