# M2.4 — Bütünleşik Deneyler ve Referans Çözüm Doğrulaması

## 1. Proje Bilgileri

**Proje Adı:** Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu

**Ders:** Optimizasyon

**Geliştirme Aşaması:** M2.4 — Bütünleşik Deneyler

**Tarih:** 05.12.2026

## 2. Aşamanın Amacı

Bu aşamanın amacı, projenin önceki geliştirme aşamalarında oluşturulan matematiksel modelin, optimizasyon algoritmalarının, zamansal simülasyon bileşenlerinin ve çözüm değerlendirme mekanizmalarının uyumluluğunu incelemektir.

Bu kapsamda mevcut deney sonuçları doğrulanmış, fonksiyonel bütünleşme testleri gerçekleştirilmiş ve farklı özelliklere sahip sentetik çizgeler üzerinde optimizasyon algoritmaları karşılaştırılmıştır.

Deneyler akademik ve sentetik bir değerlendirme ortamında gerçekleştirilmiştir.

## 3. Geliştirilen Dosyalar

| Dosya | Görevi |
|---|---|
| experiments/integration_readiness.py | Bütünleşme öncesi hazırlık kontrolü |
| experiments/integrated_result_validation.py | Önceki deney sonuçlarının doğrulanması |
| tests/test_functional_integration.py | Fonksiyonel bütünleşme testleri |
| experiments/reference_validation_benchmark.py | Referans çözümlerle karşılaştırmalı deneyler |
| experiments/reference_performance_analysis.py | Ayrıntılı performans analizi |
| experiments/visualize_reference_performance.py | Bilimsel görselleştirmeler |

Önceki aşamalarda geliştirilen temel optimizasyon bileşenleri yeniden yazılmamış, mevcut bileşenler kullanılarak doğrulama altyapısı genişletilmiştir.

## 4. Bütünleşme Hazırlık Kontrolü

İlk olarak proje dosyalarının, yazılım arayüzlerinin ve önceki deney sonuçlarının kullanılabilirliği kontrol edilmiştir.

| Kontrol | Başarılı | Başarısız |
|---|---:|---:|
| Gerekli dosyalar | 29 | 0 |
| Yazılım arayüzleri | 31 | 0 |
| Önceki deney kontrolleri | 8 | 0 |
| Mevcut yazılım testleri | 657 | 0 |

Tüm hazırlık kontrolleri başarılı olmuştur.

Bu kontrol bileşenlerin mevcut olduğunu göstermektedir. Fonksiyonel doğruluk ayrıca sonraki deneylerde incelenmiştir.

## 5. Önceki Deney Sonuçlarının Doğrulanması

M2.2 aşamasında elde edilen zamansal optimizasyon sonuçları yeniden incelenmiştir.

| Ölçüt | Sonuç |
|---|---:|
| Zamansal ağ durumu | 21 |
| Optimizasyon problemi | 210 |
| Arama sonucu | 630 |
| Ulaşılabilir problem | 210 |
| Ulaşılamayan problem | 0 |
| Karar politikası arayüz kontrolü | 140 |
| En yüksek amaç fonksiyonu hatası | 0 |

Dijkstra, A* Original ve A* Cached algoritmalarının kayıtlı sonuçları referans çözüm değerleriyle karşılaştırılmıştır.

Bu aşamada yeni ağ aramaları gerçekleştirilmemiştir. Mevcut deney verilerinin tutarlılığı ve karar politikası arayüzlerinin davranışı değerlendirilmiştir.

## 6. Fonksiyonel Bütünleşme Testleri

Dört düğüm ve beş yönlü kenardan oluşan küçük bir sentetik çizge üzerinde fonksiyonel testler gerçekleştirilmiştir.

| Test Grubu | Başarılı Test |
|---|---:|
| Temel referans çözüm | 3 |
| Zamansal referans çözüm | 15 |
| Ulaşılamayan çözüm | 3 |
| Paralel kenar tutarlılığı | 3 |
| Sıfır kenarlı çözüm | 3 |
| Zamansal durum doğrulaması | 5 |
| Amaç fonksiyonu doğrulaması | 5 |
| Karar politikası uyumluluğu | 14 |
| Toplam | 51 |

Bu testler sonucunda çizge yapısının korunması, zamansal durumların bağımsızlığı, amaç fonksiyonunun doğruluğu ve arama sonuçlarının referans yöntemle uyumu doğrulanmıştır.

Karar politikası bileşenleri soyut maliyet değerleri üzerinden ayrıca test edilmiştir.

Proje genelindeki başarılı test sayısı 657'den 708'e yükselmiştir.

## 7. Referans Doğrulama Deneyinin Tasarımı

Dört farklı sentetik çizge türü kullanılmıştır:

- Connected: Bağlantılı çizgeler.
- Disconnected: Birbirinden ayrılmış bileşenler içeren çizgeler.
- Parallel Edges: Paralel kenarların yoğun olarak bulunduğu çizgeler.
- Zero Cost: Amaç fonksiyonu maliyetlerinin sıfır olduğu çizgeler.

| Deney Parametresi | Değer |
|---|---:|
| Çizge türü | 4 |
| Tür başına çizge | 10 |
| Toplam çizge | 40 |
| Çizge başına düğüm | 30 |
| Çizge başına problem | 5 |
| Toplam problem | 200 |
| Algoritma sayısı | 3 |
| Toplam arama | 600 |
| Rastgelelik tohumu | 42 |

Connected, Disconnected ve Zero Cost türlerinde çizge başına 120 yönlü kenar bulunmaktadır.

Parallel Edges türünde ise çizge başına 180 yönlü kenar bulunmaktadır.

## 8. Bağımsız Referans Yöntemi

Referans çözümün oluşturulmasında NetworkX kütüphanesinden yararlanılmıştır.

Kenarların amaç fonksiyonu maliyetleri ve uygunluk koşulları bağımsız olarak yeniden hesaplanmıştır.

Paralel kenarların bulunduğu durumlarda aynı yönlü düğüm çifti arasındaki en düşük maliyetli uygun kenar referans çizgeye aktarılmıştır.

Arama algoritmalarının sonuçları bu referans çizge üzerinde hesaplanan en düşük maliyet değerleriyle karşılaştırılmıştır.

Çözümün geçerliliği, düğüm sırası, kenar bağlantıları, kenar anahtarları ve toplam maliyet değerleri ayrıca kontrol edilmiştir.

## 9. Referans Doğrulama Sonuçları

| Çizge Türü | Problem | Ulaşılabilir | Ulaşılamayan |
|---|---:|---:|---:|
| Connected | 50 | 50 | 0 |
| Disconnected | 50 | 30 | 20 |
| Parallel Edges | 50 | 50 | 0 |
| Zero Cost | 50 | 50 | 0 |
| Toplam | 200 | 180 | 20 |

Üç algoritma da 200 problemin tamamında referans çözümle uyumlu sonuç vermiştir.

Toplam 600 aramanın tamamı doğrulama kontrollerinden geçmiştir.

En yüksek amaç fonksiyonu farkı 8,881784197 × 10^-16 olarak hesaplanmıştır.

Bu değer kayan nokta hesaplamalarının hassasiyetinden kaynaklanan çok küçük bir farktır ve belirlenen 10^-8 doğrulama toleransının altındadır.

Herhangi bir kısıt ihlali veya doğrulama hatası gözlenmemiştir.

## 10. Genel Algoritma Performansı

| Ölçüt | Dijkstra | A* Original | A* Cached |
|---|---:|---:|---:|
| Arama sayısı | 200 | 200 | 200 |
| Ulaşılabilir problem | 180 | 180 | 180 |
| Ulaşılamayan problem | 20 | 20 | 20 |
| Ortalama süre (ms) | 0,100986 | 0,292540 | 0,211651 |
| Medyan süre (ms) | 0,093900 | 0,278850 | 0,197900 |
| Ortalama genişletilen düğüm | 14,605 | 13,755 | 13,755 |
| Ortalama incelenen kenar | 62,01 | 57,94 | 57,94 |
| Doğrulama hatası | 0 | 0 | 0 |

İncelenen küçük sentetik çizgelerde Dijkstra ortalama çalışma süresi bakımından en düşük değeri elde etmiştir.

A* algoritmaları ise Dijkstra'ya göre ortalama genişletilen düğüm sayısını %5,82, incelenen kenar sayısını %6,56 azaltmıştır.

Coğrafi önbellek kullanımı A* algoritmasının çalışma süresini azaltmış, ancak genişletilen düğüm ve incelenen kenar sayılarını değiştirmemiştir.

## 11. Çizge Türlerine Göre Performans

Ortalama arama süreleri milisaniye cinsinden aşağıda verilmiştir.

| Çizge Türü | Dijkstra | A* Original | A* Cached |
|---|---:|---:|---:|
| Connected | 0,115610 | 0,282184 | 0,228420 |
| Disconnected | 0,080880 | 0,258294 | 0,177164 |
| Parallel Edges | 0,110046 | 0,347134 | 0,231714 |
| Zero Cost | 0,097408 | 0,282548 | 0,209304 |

Dijkstra dört çizge türünde de ortalama çalışma süresi bakımından daha düşük değerler elde etmiştir.

Zero Cost çizgelerinde üç algoritma da aynı ortalama düğüm genişletme ve kenar inceleme sayılarına sahiptir. Bu sonuç, sezgisel fonksiyonun sıfır değerine indirgenmesiyle uyumludur.

## 12. Ulaşılabilirlik Durumuna Göre Performans

| Problem Türü | Algoritma | Ortalama Süre (ms) | Ortalama Genişletilen Düğüm |
|---|---|---:|---:|
| Ulaşılabilir | Dijkstra | 0,101512 | 14,5611 |
| Ulaşılabilir | A* Original | 0,294020 | 13,6167 |
| Ulaşılabilir | A* Cached | 0,213473 | 13,6167 |
| Ulaşılamayan | Dijkstra | 0,096255 | 15 |
| Ulaşılamayan | A* Original | 0,279220 | 15 |
| Ulaşılamayan | A* Cached | 0,195245 | 15 |

Ulaşılamayan 20 problemde algoritmaların tamamı ortalama 15 düğüm genişletmiş ve 60 kenar incelemiştir.

Bu sonuçlar, deneyde kullanılan ayrık çizgelerin yapısıyla ilişkilidir ve tüm çizge türlerine genellenmemelidir.

## 13. İkili Performans Karşılaştırması

Toplam 200 problem için üç algoritma çifti ve üç performans ölçütü değerlendirilmiştir.

Böylece mevcut deney verilerinden 1.800 ikili karşılaştırma kaydı oluşturulmuştur.

| Karşılaştırma | Ölçüt | Win | Tie | Loss |
|---|---|---:|---:|---:|
| A* Original / Dijkstra | Süre | 3 | 0 | 197 |
| A* Original / Dijkstra | Düğüm | 89 | 111 | 0 |
| A* Original / Dijkstra | Kenar | 89 | 111 | 0 |
| A* Cached / Dijkstra | Süre | 3 | 0 | 197 |
| A* Cached / Dijkstra | Düğüm | 89 | 111 | 0 |
| A* Cached / Dijkstra | Kenar | 89 | 111 | 0 |
| A* Cached / A* Original | Süre | 189 | 0 | 11 |
| A* Cached / A* Original | Düğüm | 0 | 200 | 0 |
| A* Cached / A* Original | Kenar | 0 | 200 | 0 |

Win, karşılaştırılan aday algoritmanın ilgili ölçütte daha düşük değer elde etmesini ifade etmektedir.

Bu sonuçlar genel algoritma üstünlüğü veya istatistiksel anlamlılık göstergesi olarak değerlendirilmemelidir.

## 14. Önbellek Maliyeti Analizi

Coğrafi önbelleğin oluşturulması için gereken süre, arama süresinden ayrı olarak ölçülmüştür.

| Ölçüt | Toplam Süre (ms) |
|---|---:|
| Dijkstra | 20,1972 |
| A* Original | 58,5080 |
| A* Cached — arama | 42,3301 |
| Önbellek oluşturma | 6,1715 |
| A* Cached — oluşturma dahil | 48,5016 |

Önbellek kullanımı yalnızca arama süresi dikkate alındığında %27,65 oranında iyileşme sağlamıştır.

Önbellek oluşturma maliyeti dahil edildiğinde ise A* Original yöntemine göre toplam süre %17,10 oranında azalmıştır.

40 çizgenin 38'inde oluşturma maliyeti dahil edildiğinde A* Cached, A* Original yönteminden daha düşük toplam süre elde etmiştir.

Ancak oluşturma maliyeti dahil edildiğinde hiçbir çizgede Dijkstra'nın toplam süresinden daha düşük bir değer elde edilmemiştir.

## 15. Önbellek Başabaş Noktası

Önbelleğin oluşturulması için gereken maliyetin kaç arama işleminden sonra karşılanabileceği yaklaşık olarak hesaplanmıştır.

Başabaş noktası, önbellek oluşturma süresinin arama başına ortalama süre kazancına bölünmesi ve sonucun yukarı yuvarlanmasıyla elde edilmiştir.

| Ölçüt | Sonuç |
|---|---:|
| Değerlendirilen çizge | 40 |
| Başabaş tahmini yapılabilen çizge | 39 |
| Tahmin yapılamayan çizge | 1 |
| Medyan tahmini arama sayısı | 2 |

Bu değerler mevcut zaman ölçümlerine dayanan tahminlerdir. Gelecekteki aramalarda aynı performansın elde edileceğini garanti etmemektedir.

## 16. Bilimsel Görselleştirmeler

Deney sonuçları sekiz grafik halinde 300 DPI çözünürlükte kaydedilmiştir.

### Şekil 1 — Ulaşılabilirlik Doğrulaması

![Reachability Validation](m2_4_results/figures/01_reachability_validation.png)

### Şekil 2 — Algoritma Çalışma Süreleri

![Algorithm Runtime](m2_4_results/figures/02_algorithm_runtime.png)

### Şekil 3 — Çizge Türlerine Göre Çalışma Süresi

![Runtime by Pattern](m2_4_results/figures/03_runtime_by_pattern.png)

### Şekil 4 — Arama İş Yükü

![Search Effort](m2_4_results/figures/04_search_effort.png)

### Şekil 5 — Çalışma Sürelerinin Dağılımı

![Runtime Distribution](m2_4_results/figures/05_runtime_distribution.png)

### Şekil 6 — İkili Performans Karşılaştırması

![Pairwise Outcomes](m2_4_results/figures/06_pairwise_outcomes.png)

### Şekil 7 — Önbellek Oluşturma Maliyeti

![Cache Overhead](m2_4_results/figures/07_cache_overhead.png)

### Şekil 8 — Önbellek Başabaş Analizi

![Break-Even Analysis](m2_4_results/figures/08_break_even_analysis.png)

## 17. Bilimsel Bulgular

Gerçekleştirilen deneylerde üç optimizasyon algoritmasının da referans çözümlerle uyumlu sonuçlar verdiği görülmüştür.

Sezgisel arama yönteminin daha az düğüm genişletmesi, her durumda daha düşük çalışma süresi elde edileceği anlamına gelmemektedir.

Küçük çizgelerde sezgisel fonksiyonun hazırlanması ve değerlendirilmesi için gereken ek hesaplama maliyeti, düğüm genişletme sayısındaki azalmanın sağladığı kazançtan daha yüksek olabilmektedir.

Coğrafi önbellek kullanımı bu hesaplama maliyetinin bir bölümünü azaltmaktadır.

Elde edilen sonuçlar, algoritma seçiminde yalnızca amaç fonksiyonu doğruluğunun değil, problem boyutunun ve hesaplama maliyetinin de dikkate alınması gerektiğini göstermektedir.

## 18. Sınırlılıklar

- Referans doğrulama deneyleri 30 düğümlü sentetik çizgeler üzerinde gerçekleştirilmiştir.
- Her problem ve algoritma için çalışma süresi bir kez ölçülmüştür.
- İstatistiksel anlamlılık testleri ve güven aralıkları hesaplanmamıştır.
- Aynı çizge üzerinde değerlendirilen problemler tamamen bağımsız deneysel örnekler değildir.
- Başabaş noktası mevcut performans ölçümlerine dayanan yaklaşık bir değerdir.
- Karar politikası, zamansal çizge optimizasyonu ile uçtan uca bütünleşmiş bir araç hareketi simülasyonu olarak değerlendirilmemiştir.
- Deneylerde gerçek zamanlı afet verileri kullanılmamıştır.
- Sonuçlar gerçek afet ortamında tahliye güvenliği garantisi sağlamamaktadır.

## 19. Sonuç

M2.4 aşamasında bütünleşme hazırlık kontrolü, önceki deney sonuçlarının doğrulanması, fonksiyonel bütünleşme testleri, sentetik çizgelerde referans çözüm doğrulaması ve ayrıntılı performans analizi gerçekleştirilmiştir.

40 farklı sentetik çizge üzerinde 200 optimizasyon problemi ve 600 arama işlemi değerlendirilmiştir.

Tüm referans doğrulama kontrolleri başarılı olmuş, herhangi bir kısıt ihlali gözlenmemiştir.

Bu aşamada 51 yeni yazılım testi geliştirilmiş ve doğrulanmış toplam test sayısı 708'e ulaşmıştır.

Ayrıca sekiz bilimsel grafik oluşturulmuştur.

M2.4 aşamasının sentetik doğrulama ve performans değerlendirme kapsamı tamamlanmıştır. Projenin sonraki aşamalarında ek senaryolar, dinamik karar mekanizmasının daha kapsamlı deneysel değerlendirmesi ve nihai sistem bileşenleri ele alınacaktır.