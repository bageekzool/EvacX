# M3.4 — Sistem Bütünleşmesi ve Performans Değerlendirmesi

## 1. Proje Bilgileri

**Proje Adı:** Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu

**Ders:** Optimizasyon

**Geliştirme Aşaması:** M3.4 — Performans Değerlendirmesi

**Tarih:** 05.12.2026

## 2. Aşamanın Amacı

Bu aşamanın amacı, önceki geliştirme aşamalarında oluşturulan yazılım bileşenlerinin bütünleşmeye uygunluğunu incelemek, sentetik deneylerde birlikte çalışmalarını doğrulamak ve karar mekanizmasının hesaplama performansını değerlendirmektir.

Performans değerlendirmesinde çalışma süresi, bellek kullanımı, karar işleme kapasitesi, çözüm değişim sayısı ve amaç fonksiyonu farkı dikkate alınmıştır.

## 3. Geliştirilen Dosyalar

| Dosya | Görevi |
|---|---|
| experiments/system_integration_audit.py | Sistem bileşenlerinin denetlenmesi |
| experiments/integrated_simulation_validation.py | Bütünleşik sentetik deneylerin doğrulanması |
| experiments/system_performance_benchmark.py | Çalışma süresi ve bellek ölçümleri |
| experiments/system_performance_analysis.py | Karşılaştırmalı performans analizi |
| experiments/visualize_system_performance.py | Bilimsel performans grafikleri |

## 4. Sistem Bütünleşme Denetimi

Öncelikle yazılım ortamı, geliştirilen modüller, programlama arayüzleri ve önceki deneylerin arşivleri kontrol edilmiştir.

| Denetim Ölçütü | Sonuç |
|---|---:|
| Python sürümü | 3.11.9 |
| Kontrol edilen modül | 20 |
| Doğrulanan programlama arayüzü | 36 |
| Deney özeti | 8 |
| SHA-256 özeti hesaplanan arşiv dosyası | 46 |
| Toplam denetim | 116 |
| Başarılı denetim | 116 |
| Başarısız denetim | 0 |

Bütün modüller başarıyla içe aktarılmış ve gerekli programlama arayüzlerinin mevcut olduğu doğrulanmıştır.

Arşiv dosyaları için SHA-256 özetleri hesaplanarak bir referans dosya listesi oluşturulmuştur.

Bu denetim, tek başına bileşenlerin işlevsel bütünleşmesini kanıtlamamaktadır.

## 5. Bütünleşik Sentetik Simülasyon

Senaryo yükleme, risk modeli değerlendirmesi, ağırlıklı amaç fonksiyonu ve zamana bağlı karar politikaları bir deney akışı içerisinde birleştirilmiştir.

Deneylerde iki sentetik afet türüne ait üçer senaryo kullanılmıştır.

| Parametre | Değer |
|---|---:|
| Sentetik afet türü | 2 |
| Senaryo sayısı | 6 |
| Senaryo başına zaman adımı | 7 |
| Aday çözüm sayısı | 5 |
| Ağırlık kombinasyonu | 11 |
| Karar politikası | 3 |
| Girdi kaydı | 2.310 |
| Politika değerlendirmesi | 198 |
| Karar kaydı | 1.386 |

Aday çözümlerin kullanılabilirliği kontrollü biçimde değiştirilerek çözüm kaybı ve çözümün yeniden kullanılabilir olması durumları incelenmiştir.

## 6. Karar Politikaları

Üç farklı karar politikası karşılaştırılmıştır.

**Always Best:** Her zaman adımında mevcut çözümden kesin olarak daha düşük maliyetli, kullanılabilir bir çözüm bulunduğunda en iyi çözüm seçilir.

**Threshold 0%:** İyileşme eşiğinin sıfır olarak tanımlandığı referans eşik politikasıdır.

**Threshold 5%:** Mevcut çözüm kullanılabilir durumdaysa çözüm değişimi için en az %5 göreli iyileşme aranır. Mevcut çözüm kullanılamaz duruma geldiğinde uygun alternatif seçilir.

## 7. Bütünleşik Simülasyon Sonuçları

| Ölçüt | Always Best | Threshold 0% | Threshold 5% |
|---|---:|---:|---:|
| Değerlendirme | 66 | 66 | 66 |
| Zaman adımı | 462 | 462 | 462 |
| Çözüm bulunan adım | 396 | 396 | 396 |
| Toplam çözüm değişimi | 105 | 105 | 99 |
| İsteğe bağlı değişim | 40 | 40 | 33 |
| Zorunlu değişim | 65 | 65 | 66 |
| Çözüm kaybı | 66 | 66 | 66 |
| Çözümün yeniden bulunması | 66 | 66 | 66 |
| Toplam amaç değeri | 1.359,1518 | 1.359,1518 | 1.359,6406 |
| Göreli amaç farkı | ≈ %0 | ≈ %0 | %0,03596 |

%5 eşik politikasında toplam çözüm değişimi sayısı %5,71 oranında azalmıştır.

Hesaplanan maksimum sayısal fark yaklaşık 1,78 × 10⁻¹⁵ olup belirlenen sayısal toleransın altında kalmıştır.

Sıfır eşik politikası ile Always Best politikası arasında gerçekleştirilen 66 karar dizisi karşılaştırmasının tamamı başarılı olmuştur.

## 8. Performans Deneyi Tasarımı

Karar motorunun farklı problem boyutlarındaki çalışma performansı değerlendirilmiştir.

| Problem Boyutu | Zaman Adımı | Aday Çözüm | Aday-Adım Çifti |
|---|---:|---:|---:|
| Small | 50 | 5 | 250 |
| Medium | 250 | 20 | 5.000 |
| Large | 1.000 | 100 | 100.000 |

Her problem boyutu için 10 sentetik problem üretilmiş ve üç karar politikası değerlendirilmiştir.

| Deney Parametresi | Değer |
|---|---:|
| Toplam problem | 30 |
| Politika-problem değerlendirmesi | 90 |
| Zaman ölçümü tekrarı | 5 |
| Toplam zaman ölçümü | 450 |
| Bellek ölçümü | 90 |
| Isınma çalıştırması | 90 |
| Rastgelelik tohumu | 42 |

Çalışma süresi ölçümlerinde perf_counter_ns kullanılmıştır.

Bellek ölçümleri tracemalloc ile çalışma süresi ölçümlerinden ayrı olarak gerçekleştirilmiştir.

Girdi üretimi, sonuç doğrulaması ve dosya işlemleri zaman ölçümlerine dahil edilmemiştir.

## 9. Karşılaşılan Teknik Sorun ve Çözümü

Performans deneyinin ilk çalıştırılmasında sıfır optimal amaç değeri için göreli amaç farkı hesaplanırken ZeroDivisionError hatası oluşmuştur.

Bu durum, önceki deneylerde kullanılan sıfır değerli amaç bileşenlerinden kaynaklanmıştır.

Doğrulama bileşeni güncellenerek optimal değerin pozitif olduğu durumlarda göreli fark kontrolü, sıfır olduğu durumlarda ise mutlak fark kontrolü uygulanmıştır.

Düzeltmeden sonra önceki 1.386 karar başarıyla yeniden doğrulanmış ve performans deneyinin tamamı çalıştırılmıştır.

Temel optimizasyon algoritmalarında değişiklik yapılmamıştır.

## 10. Çalışma Süresi Sonuçları

Aşağıdaki değerler her problem için beş tekrar üzerinden hesaplanan medyan çalışma sürelerinin grup ortalamalarıdır.

| Problem Boyutu | Always Best | Threshold 0% | Threshold 5% |
|---|---:|---:|---:|
| Small | 1,868 ms | 1,833 ms | 1,791 ms |
| Medium | 12,278 ms | 12,190 ms | 12,779 ms |
| Large | 110,467 ms | 111,303 ms | 111,390 ms |

Karar politikalarının çalışma sürelerinin birbirine yakın olduğu gözlenmiştir.

%5 eşik politikasının bütün problem boyutlarında daha hızlı olduğu yönünde bir sonuç elde edilmemiştir.

## 11. Bellek Performansı

| Problem Boyutu | Always Best | Threshold 0% | Threshold 5% |
|---|---:|---:|---:|
| Small | 22,40 KiB | 22,40 KiB | 22,48 KiB |
| Medium | 171,13 KiB | 171,13 KiB | 171,38 KiB |
| Large | 3.499,28 KiB | 3.499,28 KiB | 3.499,89 KiB |

En büyük problem boyutunda %5 eşik politikasının ortalama tepe Python bellek tahsisi yaklaşık 3,42 MiB olarak ölçülmüştür.

Bu ölçüm toplam işletim sistemi süreç belleğini değil, tracemalloc tarafından izlenen Python bellek tahsislerini ifade etmektedir.

## 12. Karar İşleme Kapasitesi

| Problem Boyutu | Always Best | Threshold 5% |
|---|---:|---:|
| Small | 28.948,42 karar/s | 29.769,80 karar/s |
| Medium | 21.071,51 karar/s | 20.449,55 karar/s |
| Large | 9.183,67 karar/s | 9.113,71 karar/s |

Problem boyutu arttıkça saniyede işlenen karar sayısının azaldığı görülmüştür.

## 13. Eşleştirilmiş Performans Karşılaştırması

Aynı sentetik problem üzerinde çalışan politikaların medyan çalışma süreleri karşılaştırılmıştır.

| Problem Boyutu | Threshold 5% Daha Hızlı | Daha Yavaş | Ortalama Göreli Zaman Değişimi |
|---|---:|---:|---:|
| Small | 5 | 5 | −%2,62 |
| Medium | 3 | 7 | +%5,02 |
| Large | 4 | 6 | +%0,81 |
| Toplam | 12 | 18 | — |

Toplam 60 eşleştirilmiş karşılaştırma gerçekleştirilmiştir. Bu karşılaştırmalar sıfır eşik ve %5 eşik politikalarının Always Best politikasına göre değerlendirilmesini kapsamaktadır.

İstatistiksel anlamlılık testi yapılmadığından çalışma süresi farklılıkları betimsel sonuçlar olarak değerlendirilmiştir.

## 14. Ölçeklenebilirlik

%5 eşik politikasının küçük problemden büyük probleme geçişteki performans değişimi aşağıda verilmiştir.

| Ölçüt | Artış Katsayısı |
|---|---:|
| Zaman adımı | 20 |
| Aday çözüm sayısı | 20 |
| Aday-adım çifti | 400 |
| Ortalama çalışma süresi | 62,20 |
| Ortalama tepe Python bellek tahsisi | 155,72 |

Bu sonuçlar incelenen problem boyutlarındaki gözlemsel ölçeklenebilirlik davranışını göstermektedir.

Zaman adımı ve aday çözüm sayısı birlikte artırıldığından sonuçlar algoritmanın teorik zaman veya bellek karmaşıklığını bağımsız biçimde belirlemek için yeterli değildir.

## 15. Çözüm Değişimlerinin Karşılaştırılması

| Problem Boyutu | Always Best | Threshold 5% | Azalma |
|---|---:|---:|---:|
| Small | 130 | 101 | %22,31 |
| Medium | 691 | 602 | %12,88 |
| Large | 4.727 | 4.483 | %5,16 |
| Toplam | 5.548 | 5.186 | %6,52 |

%5 eşik politikası toplam 362 çözüm değişiminin önüne geçmiştir.

30 problemin 26'sında çözüm değişimi sayısı azalmış, dört problemde aynı kalmış ve hiçbir problemde artmamıştır.

Bu sonuç yalnızca incelenen deney kümesi için geçerlidir.

## 16. Amaç Fonksiyonu Kalitesi

| Ölçüt | Always Best | Threshold 0% | Threshold 5% |
|---|---:|---:|---:|
| Problem sayısı | 30 | 30 | 30 |
| Toplam zaman adımı | 13.000 | 13.000 | 13.000 |
| Toplam çözüm değişimi | 5.548 | 5.548 | 5.186 |
| Toplam seçilen amaç değeri | 32.354,2430 | 32.354,2430 | 32.401,7455 |
| Toplam optimal amaç değeri | 32.354,2430 | 32.354,2430 | 32.354,2430 |
| Mutlak amaç farkı | 0 | 0 | 47,5025 |
| Göreli toplam amaç farkı | %0 | %0 | %0,14682 |

%5 eşik politikası toplam çözüm değişimlerini %6,5249 azaltırken toplam amaç fonksiyonu değerinde yaklaşık %0,1468 artış oluşturmuştur.

## 17. Problem Boyutuna Göre Amaç Farkı

| Problem Boyutu | Göreli Toplam Fark | En Yüksek Problem Bazlı Fark |
|---|---:|---:|
| Small | %0,18953 | %0,53567 |
| Medium | %0,17811 | %0,34059 |
| Large | %0,10187 | %0,15780 |

Eşik tabanlı yaklaşımın temel amacı çözüm değişimlerinin azaltılması ile amaç fonksiyonu kalitesi arasında bir denge oluşturmaktır.

## 18. Önceki Deneylerle Karşılaştırma

| Deney | Çözüm Değişimi Azalması | Göreli Amaç Farkı |
|---|---:|---:|
| M2.3 — Temel politika analizi | %36,62 | %0,1649 |
| M3.2 — Kullanılabilirlik temelli politika | %19,66 | %0,1476 |
| M3.4.2 — Bütünleşik sentetik simülasyon | %5,71 | %0,0360 |
| M3.4.3 — Performans deneyi | %6,52 | %0,1468 |

Deneylerin problem yapıları ve giriş verileri farklıdır. Bu nedenle sonuçlar doğrudan bir performans sıralaması olarak değerlendirilmemelidir.

## 19. Bilimsel Görselleştirmeler

Performans sonuçlarına ilişkin sekiz grafik 300 DPI çözünürlükte oluşturulmuştur.

### Şekil 1 — Çalışma Süresi Karşılaştırması

![Runtime Comparison](m3_4_results/figures/01_runtime_comparison.png)

### Şekil 2 — Bellek Karşılaştırması

![Memory Comparison](m3_4_results/figures/02_memory_comparison.png)

### Şekil 3 — Karar İşleme Kapasitesi

![Throughput Comparison](m3_4_results/figures/03_throughput_comparison.png)

### Şekil 4 — Ölçeklenebilirlik

![Scalability](m3_4_results/figures/04_scalability.png)

### Şekil 5 — Eşleştirilmiş Çalışma Süresi Analizi

![Paired Runtime](m3_4_results/figures/05_paired_runtime.png)

### Şekil 6 — Çözüm Değişimlerinin Azaltılması

![Switch Reduction](m3_4_results/figures/06_switch_reduction.png)

### Şekil 7 — Amaç Fonksiyonu Farkı

![Objective Gap](m3_4_results/figures/07_objective_gap.png)

### Şekil 8 — Politika Karşılaştırma Sonuçları

![Policy Outcomes](m3_4_results/figures/08_policy_outcomes.png)

## 20. Yazılım ve Deney Doğrulaması

| Doğrulama | Sonuç |
|---|---:|
| Başarılı Pytest testi | 1.099 |
| Sistem denetimi | 116 |
| Bütünleşik deney kararı | 1.386 |
| Yeniden doğrulanan karar | 1.386 |
| Performans ölçümü | 450 |
| Bellek ölçümü | 90 |
| Eşleştirilmiş karşılaştırma | 60 |
| Yeni grafik | 8 |

Yazılım testleri ile deneysel doğrulamalar ayrı değerlendirme kategorileridir.

M3.4 aşamasında mevcut yazılım testlerinin tamamı başarıyla çalıştırılmıştır.

## 21. Sınırlılıklar

- Performans deneyleri sentetik aday çözüm kümeleri üzerinde gerçekleştirilmiştir.
- Ölçülen süre, karar motorunun çalışma süresidir; bütün tahliye sisteminin uçtan uca çalışma süresi değildir.
- Bellek ölçümleri toplam süreç belleğini kapsamamaktadır.
- İstatistiksel anlamlılık analizi yapılmamıştır.
- Sonuçlar farklı donanımlarda değişebilir.
- Gerçek yol ağı üzerinde bütünleşik uçtan uca doğrulama tamamlanmamıştır.
- Fiziksel araç hareketi simüle edilmemiştir.
- Kullanılan afet risk fonksiyonları fiziksel afet yayılım modelleri değildir.
- Sistem sonuçları gerçek afet koşullarında güvenli tahliye garantisi sağlamamaktadır.

## 22. Sonuç

M3.4 aşamasında sistem denetimi, bütünleşik sentetik simülasyon doğrulaması, karar motorunun çalışma süresi ve bellek performansı değerlendirmesi tamamlanmıştır.

%5 eşik politikası, 30 sentetik problem üzerinde toplam çözüm değişimi sayısını %6,5249 azaltmış ve toplam amaç fonksiyonu değerinde %0,14682 artış oluşturmuştur.

Bu sonuçlar, incelenen deneylerde eşik tabanlı karar mekanizmasının çözüm kararlılığı açısından fayda sağlayabildiğini göstermektedir.

Proje genelinde başarılı yazılım testi sayısı 1.099, oluşturulan bilimsel grafik sayısı 69 olmuştur.

Bir sonraki aşamada sistem bileşenlerinin ağ tabanlı eğitim simülasyonu kapsamında bütünleştirilmesi, nihai görselleştirme ve teslim hazırlıkları gerçekleştirilecektir.