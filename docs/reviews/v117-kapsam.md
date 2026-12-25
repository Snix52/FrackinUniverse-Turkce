# FU Türkçe v0.117.0 Beta kapsamı

Frackin’ Universe 6.5.8 kaynak sürümü `bb58383c0d16c1152e3439e606b39ff82288b586` temel alındı. Dünya, dekorasyon ve gemi nesneleri grubundaki 3.108 dosyanın bekleyen 14.121 alanı kapsam dışında tutuldu. Bu alanların hiçbiri Türkçe kataloğuna eklenmedi.

## Eklenen çeviriler

| Bölüm | Alan |
|---|---:|
| Kitap sayfaları | 732 |
| Kitap başlıkları ve tanıtımları | 554 |
| Durum etkileri | 735 |
| Arayüz, sinematikler, S.A.I.L ve diğer metinler | 460 |
| Mürettebat | 179 |
| Irklar | 118 |
| Bölge metinleri | 16 |
| **Toplam** | **2.794** |

Katalog 37.225 alandan 40.019 alana çıktı. Ayrıca 27 Lua dosyasında oyuncuya gösterilen 144 metin Türkçeleştirildi. Bunlar tabloya dahil değil. İlk taslaklarda yerel bir çeviri modelinden yararlanıldı. Kitap sayfaları doğrudan İngilizce kaynakla karşılaştırılarak yeniden çevrildi.

Irk açıklamalarındaki geri tepme etkisi artık ekipmandaki adla eşleşiyor. Kadim eşya tariflerindeki malzeme adları envanterdeki adlarıyla denetleniyor. 440 telsiz ve araç uyarısı bağlantısının yöneldiği 85 ayrı mesajın Türkçe karşılığı doğrulandı. İki Türkçe temel oyun yamasında tespit edilen 41 farklı yazım için uyumluluk kuralları eklendi.

## Taramanın kalan 576 kaydı

Tarayıcı 14.697 kaydı işaretliyor. Dünya nesneleri çıkarılınca kalan 576 kayıt aşağıdaki gruplara ayrılıyor.

| Kayıt | Adet | Yapılan işlem |
|---|---:|---|
| Telsiz ve araç uyarısı bağlantıları | 440 | Türkçe metne giden oyun kimlikleri korundu. |
| Deneme mesajı ve gemi kategorisi | 2 | Teknik anahtarlar korundu. Gemi kategorisinin görünen etiketi Türkçe. |
| Özel adlar veya iki dilde aynı yazılan ifadeler | 73 | S.A.I.L gibi adlar korundu. |
| Kurmaca dil | 7 | Özgün söyleyiş korundu. |
| Devre dışı ekipman ve sarf malzemeleri | 53 | Türkçe metinler `tools/v116_inactive.json` dosyasında saklanıyor. İçerik etkinleştirilmedi. |
| Tanılama günlüğü | 1 | Yalnızca `sb.logInfo` çağrısına giden geliştirici kaydı korundu. |

Bağlam taramasından gelen 313 alan, yukarıdaki 2.794 çeviriye dahildir. Ayrı inceleme listesinde 2.736 veri alanı ve 46 Lua eşleşmesi var. Bu liste oyun kimlikleri, animasyon komutları, biçim değişkenleri, özel adlar ve harita düzenleyici kayıtları gibi adayları da içeriyor. Ayrıca zindan klasöründe saptanan altı dekor nesnesinin 12 alanı dünya nesnesi sayılarak kapsam dışında bırakıldı. Otomatik tarama, oyundaki her olası ekranı kapsamaz.
