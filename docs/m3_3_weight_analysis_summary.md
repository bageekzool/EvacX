# M3.3 — Senaryo ve Amaç Fonksiyonu Ağırlık Analizi

## 1. Proje Bilgileri

**Proje Adı:** Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu

**Ders:** Optimizasyon

**Geliştirme Aşaması:** M3.3 — Senaryo ve Ağırlık Analizi

**Tarih:** 05.12.2026

## 2. Aşamanın Amacı

Bu aşamanın amacı, optimizasyon modelinde kullanılan amaç fonksiyonu ağırlıklarının çözüm seçimi üzerindeki etkisini incelemektir.

Önceki aşamalarda mesafe bileşeni için 0,4 ve risk bileşeni için 0,6 ağırlıkları kullanılmıştır. Bu aşamada farklı ağırlık kombinasyonları değerlendirilerek çözüm seçiminin ağırlıklara duyarlılığı araştırılmıştır.

Ayrıca ağırlıklı toplam yönteminin Pareto etkin çözümleri belirleme kapasitesi ve matematiksel sınırlılıkları incelenmiştir.

## 3. Geliştirilen Dosyalar

| Dosya | Görevi |
|---|---|
| src/weight_analysis.py | Ağırlık kombinasyonlarının oluşturulması |
| tests/test_weight_analysis.py | Ağırlık modeli testleri |
| src/multi_objective_evaluation.py | Çok amaçlı çözüm değerlendirmesi |
| tests/test_multi_objective_evaluation.py | Pareto ve çözüm seçimi testleri |
| experiments/controlled_weight_experiments.py | Kontrollü sentetik deneyler |
| experiments/weight_sensitivity_benchmark.py | Geniş kapsamlı duyarlılık deneyleri |
| experiments/weight_tradeoff_analysis.py | Sürekli ağırlık aralığı analizi |
| experiments/visualize_weight_analysis.py | Bilimsel görselleştirmeler |

## 4. Matematiksel Model

Ağırlıklı amaç fonksiyonu aşağıdaki şekilde tanımlanmıştır:

Z(x) = αD(x) + βR(x)

Ağırlık kısıtları:

- α + β = 1
- 0 ≤ α ≤ 1
- 0 ≤ β ≤ 1

Burada D ve R, minimize edilmek istenen iki amaç bileşenini ifade etmektedir.

Ağırlıklar sabit tutulduğunda amaç fonksiyonu doğrusal ağırlıklı toplam biçimindedir.

Deneylerde ağırlıklar değiştirilirken aday çözümlerin amaç bileşenleri sabit tutulmuştur.

## 5. Ağırlık Kombinasyonları

İlk değerlendirmede 11 farklı ağırlık kombinasyonu oluşturulmuştur.

| Mesafe Ağırlığı | Risk Ağırlığı |
|---:|---:|
| 0,0 | 1,0 |
| 0,1 | 0,9 |
| 0,2 | 0,8 |
| 0,3 | 0,7 |
| 0,4 | 0,6 |
| 0,5 | 0,5 |
| 0,6 | 0,4 |
| 0,7 | 0,3 |
| 0,8 | 0,2 |
| 0,9 | 0,1 |
| 1,0 | 0,0 |

Daha kapsamlı deneylerde 21 ve 101 ağırlıktan oluşan iç içe ağırlık ızgaraları da kullanılmıştır.

## 6. Kontrollü Sentetik Deneyler

Beş farklı matematiksel problem oluşturulmuş ve 11 ağırlık kombinasyonu altında değerlendirilmiştir.

| Problem | Pareto Çözümü | Bulunan Çözüm | Kapsama |
|---|---:|---:|---:|
| Balanced Trade-off | 3 | 3 | %100 |
| Dominant Solution | 1 | 1 | %100 |
| Conflicting Objectives | 4 | 4 | %100 |
| Unsupported Pareto Point | 3 | 2 | %66,67 |
| Equal Objective Values | 2 | 2 | %100 |
| Toplam | 13 | 12 | %92,31 |

Toplam 16 aday çözüm ve 55 ağırlıklı amaç fonksiyonu değerlendirmesi gerçekleştirilmiştir.

Referans hesaplamalar ile geliştirilen değerlendirme bileşeninin sonuçları arasında herhangi bir amaç fonksiyonu hatası gözlenmemiştir.

Kapsama hesabında seçilen tek çözüm yerine ilgili ağırlık altında optimal olan Pareto çözüm kimliklerinin tamamı dikkate alınmıştır.

## 7. Ağırlıklı Toplam Yönteminin Sınırlılığı

Aşağıdaki üç aday çözüm değerlendirilmiştir.

| Çözüm | D | R |
|---|---:|---:|
| A | 1 | 9 |
| B | 6 | 6 |
| C | 9 | 1 |

Üç çözüm de Pareto etkindir.

Ağırlıklı amaç fonksiyonları şu şekildedir:

Z(A) = 9 − 8α

Z(B) = 6

Z(C) = 1 + 8α

B çözümünün A çözümünden daha yüksek maliyetli olmaması için α ≤ 0,375 koşulu sağlanmalıdır.

B çözümünün C çözümünden daha yüksek maliyetli olmaması için α ≥ 0,625 koşulu sağlanmalıdır.

Bu iki koşul aynı anda sağlanamadığından B çözümü hiçbir ağırlık kombinasyonu altında optimal olmamaktadır.

Bu örnek, ağırlıklı toplam yönteminin ayrık çok amaçlı optimizasyon problemlerinde bütün Pareto etkin çözümleri belirleyemeyebileceğini göstermektedir.

## 8. Geniş Kapsamlı Deney Tasarımı

Dört farklı sentetik problem örüntüsü kullanılmıştır.

| Örüntü | Açıklama |
|---|---|
| Independent | Amaç bileşenlerinin bağımsız üretilmesi |
| Positive Correlation | Amaç bileşenleri arasında pozitif ilişki |
| Convex Trade-off | Dışbükey amaç ödünleşimi |
| Concave Trade-off | İçbükey amaç ödünleşimi |

Deney parametreleri:

| Parametre | Değer |
|---|---:|
| Örüntü sayısı | 4 |
| Örüntü başına problem | 100 |
| Toplam problem | 400 |
| Problem başına aday çözüm | 20 |
| Toplam aday çözüm | 8.000 |
| Ağırlık ızgaraları | 11, 21, 101 |
| Problem-ızgara değerlendirmesi | 1.200 |
| Toplam ağırlık değerlendirmesi | 53.200 |
| Rastgelelik tohumu | 42 |

Her problem aynı aday çözüm kümesi kullanılarak üç farklı ağırlık ızgarasında değerlendirilmiştir.

## 9. Genel Duyarlılık Sonuçları

| Ağırlık Sayısı | Pareto Çözümü | Bulunan | Bulunamayan | Toplam Kapsama |
|---:|---:|---:|---:|---:|
| 11 | 4.576 | 1.389 | 3.187 | %30,35 |
| 21 | 4.576 | 1.780 | 2.796 | %38,90 |
| 101 | 4.576 | 2.525 | 2.051 | %55,18 |

Ağırlık sayısının 11'den 101'e çıkarılmasıyla 1.136 ek Pareto çözümü belirlenmiştir.

Toplam kapsama oranı yaklaşık 24,83 yüzde puan artmıştır.

Bununla birlikte en yoğun ağırlık ızgarasında dahi bütün Pareto çözümlerine ulaşılamamıştır.

## 10. Örüntülere Göre Kapsama Sonuçları

| Örüntü | 11 Ağırlık | 21 Ağırlık | 101 Ağırlık |
|---|---:|---:|---:|
| Independent | %74,81 | %76,06 | %76,56 |
| Positive Correlation | %97,14 | %97,14 | %97,14 |
| Convex Trade-off | %35,95 | %55,25 | %92,40 |
| Concave Trade-off | %10,00 | %10,00 | %10,00 |

Ağırlık ızgarasının yoğunlaştırılması özellikle dışbükey ödünleşim örüntüsünde etkili olmuştur.

İçbükey ödünleşim örüntüsünde ise ağırlık sayısının artırılması kapsama oranını değiştirmemiştir.

## 11. Tamamen Kapsanan Problemler

| Ağırlık Sayısı | Tam Kapsanan | Kısmen Kapsanan |
|---:|---:|---:|
| 11 | 138 | 262 |
| 21 | 141 | 259 |
| 101 | 160 | 240 |

101 ağırlık kullanılan deneylerde 400 problemin 160'ında bütün Pareto etkin çözüm kimlikleri belirlenmiştir.

## 12. Sürekli Ağırlık Aralığı Analizi

Ağırlık ızgarasında bulunamayan çözümlerin nedenlerini belirlemek amacıyla sürekli ağırlık aralığı analizi gerçekleştirilmiştir.

Bir i çözümünün j çözümüne göre optimal olabilmesi için aşağıdaki eşitsizliğin sağlanması gerekir:

αDᵢ + (1 − α)Rᵢ ≤ αDⱼ + (1 − α)Rⱼ

Düzenleme sonucunda:

α[(Dᵢ − Dⱼ) − (Rᵢ − Rⱼ)] ≤ Rⱼ − Rᵢ

Her aday için bütün rakip çözümlerden gelen eşitsizliklerin [0,1] ağırlık aralığıyla kesişimi hesaplanmıştır.

Kesişimi bulunan Pareto çözümleri ağırlıklı toplam yöntemiyle desteklenen çözümler olarak sınıflandırılmıştır.

Hesaplamalarda sayısal tolerans kullanılmıştır.

## 13. Pareto Çözümlerinin Sınıflandırılması

| Sınıf | Çözüm Sayısı | Oran |
|---|---:|---:|
| 101 ağırlıkla bulunan | 2.525 | %55,18 |
| Izgara çözünürlüğü nedeniyle bulunamayan | 152 | %3,32 |
| Ağırlıklı toplamla desteklenmeyen | 1.899 | %41,50 |
| Toplam | 4.576 | %100 |

Toplam 2.677 Pareto çözümünün ağırlıklı toplam yöntemiyle desteklendiği belirlenmiştir.

101 ağırlıktan oluşan ızgara, desteklenen çözümlerin %94,32'sini kapsamaktadır.

İncelenen problemler için sürekli ağırlık alanında ulaşılabilecek toplam Pareto kapsama oranı yaklaşık %58,50 olarak hesaplanmıştır.

## 14. Örüntülere Göre Analitik Sonuçlar

| Örüntü | Pareto | Desteklenen | Desteklenmeyen | Izgara Nedeniyle Bulunamayan |
|---|---:|---:|---:|---:|
| Independent | 401 | 307 | 94 | 0 |
| Positive Correlation | 175 | 170 | 5 | 0 |
| Convex Trade-off | 2.000 | 2.000 | 0 | 152 |
| Concave Trade-off | 2.000 | 200 | 1.800 | 0 |
| Toplam | 4.576 | 2.677 | 1.899 | 152 |

Dışbükey örüntüde bulunan bütün Pareto çözümlerinin ağırlıklı toplam yöntemiyle desteklendiği görülmüştür.

İçbükey örüntüde ise 1.800 çözümün hiçbir ağırlık kombinasyonu altında optimal olmadığı belirlenmiştir.

Bu sonuçlar, ağırlık ızgarasının yetersiz çözünürlüğü ile yöntemin yapısal sınırlılığının birbirinden ayrılması gerektiğini göstermektedir.

## 15. Temel Ağırlık Ayarının Değerlendirilmesi

Mesafe ağırlığı 0,4 ve risk ağırlığı 0,6 olan temel ayar, 400 sentetik problem üzerinde değerlendirilmiştir.

| Örüntü | Ortalama D | Ortalama R | Ortalama Z |
|---|---:|---:|---:|
| Independent | 4,6631 | 3,5391 | 3,9887 |
| Positive Correlation | 2,3914 | 1,2310 | 1,6951 |
| Convex Trade-off | 13,6899 | 3,1116 | 7,3429 |
| Concave Trade-off | 18,7652 | 4,9535 | 10,4782 |

400 seçimin tamamının Pareto etkin olduğu doğrulanmıştır.

Ancak bu sonuç, 0,4 ve 0,6 ağırlıklarının bütün problemler için en uygun ağırlıklar olduğunu kanıtlamamaktadır.

Bu değerler proje kapsamında deneysel referans ayar olarak korunmuştur.

## 16. Bilimsel Görselleştirmeler

Sekiz bilimsel grafik 300 DPI çözünürlükte oluşturulmuştur.

### Şekil 1 — Ağırlık Sayısına Göre Pareto Kapsaması

![Grid Coverage](m3_3_results/figures/01_grid_coverage.png)

### Şekil 2 — Örüntülere Göre Kapsama

![Pattern Coverage](m3_3_results/figures/02_pattern_coverage.png)

### Şekil 3 — Pareto Çözümlerinin Sınıflandırılması

![Pareto Classification](m3_3_results/figures/03_pareto_classification.png)

### Şekil 4 — Deneysel ve Analitik Kapsama Sınırları

![Coverage Limits](m3_3_results/figures/04_coverage_limits.png)

### Şekil 5 — Amaç Bileşenlerinin Ağırlık Duyarlılığı

![Objective Sensitivity](m3_3_results/figures/05_objective_sensitivity.png)

### Şekil 6 — Optimal Ağırlık Aralıkları

![Weight Intervals](m3_3_results/figures/06_weight_intervals.png)

### Şekil 7 — Tamamen Kapsanan Problemler

![Fully Covered Problems](m3_3_results/figures/07_fully_covered_problems.png)

### Şekil 8 — Temel Ağırlık Ayarı

![Default Weights](m3_3_results/figures/08_default_weights.png)

## 17. Yazılım Testleri ve Deneysel Doğrulama

| Aşama | Yeni Test | Toplam Başarılı Test |
|---|---:|---:|
| M3.2 | — | 983 |
| M3.3.1 | 55 | 1.038 |
| M3.3.2 | 61 | 1.099 |
| M3.3.3 | 0 | 1.099 |
| M3.3.4 | 0 | 1.099 |
| M3.3.5 | 0 | 1.099 |

Bu aşamada toplam 116 yeni yazılım testi geliştirilmiştir.

53.200 ağırlık değerlendirmesinde maksimum amaç fonksiyonu hatası 0 olarak kaydedilmiştir.

800 iç içe ızgara kapsama kontrolü ve 13.728 analitik kapsama karşılaştırması başarıyla tamamlanmıştır.

Bu deneysel doğrulamalar Pytest test sayısından ayrı olarak değerlendirilmiştir.

## 18. Bilimsel Bulgular

- Ağırlık değişimleri optimal çözüm seçimini etkileyebilmektedir.
- Ağırlıklı toplam yöntemiyle seçilen çözümlerin tamamı incelenen deneylerde Pareto etkin bulunmuştur.
- Ağırlık ızgarasının yoğunlaştırılması Pareto kapsamasını artırabilmektedir.
- Kapsama artışı problemin amaç uzayındaki geometrik yapısına bağlıdır.
- Desteklenmeyen Pareto çözümleri yalnızca ağırlık sayısını artırarak elde edilememektedir.
- Temel ağırlık ayarının seçimi kullanıcı tercihleri ve problem amaçlarıyla ilişkilidir.

## 19. Sınırlılıklar

- Deneyler sentetik ve sonlu aday çözüm kümeleri üzerinde gerçekleştirilmiştir.
- Aynı problemler farklı ağırlık ızgaralarında tekrar değerlendirildiğinden bütün değerlendirmeler birbirinden bağımsız değildir.
- Farklı örüntülerde aynı rastgelelik tohumları kullanılmıştır.
- Sürekli ağırlık aralığı analizinde sayısal tolerans bulunmaktadır.
- İstatistiksel anlamlılık analizi gerçekleştirilmemiştir.
- Gerçek yol ağı üzerinde bütünleşik ağırlık duyarlılığı değerlendirmesi bu aşamada yapılmamıştır.
- Risk bileşenleri gerçek afet tehlikesinin fiziksel ölçümleri değildir.
- Ağırlık ayarları gerçek tahliye koşulları için güvenlik garantisi sağlamamaktadır.

## 20. Sonuç

M3.3 aşamasında amaç fonksiyonu ağırlıklarının oluşturulması, çok amaçlı çözüm değerlendirmesi, Pareto analizi ve ağırlık duyarlılığı deneyleri tamamlanmıştır.

400 sentetik problem üzerinde toplam 53.200 ağırlık değerlendirmesi gerçekleştirilmiştir.

101 ağırlık kullanıldığında Pareto kapsama oranı %55,18 olarak hesaplanmıştır. Sürekli ağırlık aralığı analiziyle incelenen problemler için ağırlıklı toplam yönteminin ulaşabileceği kapsama oranının yaklaşık %58,50 olduğu belirlenmiştir.

Toplam 1.899 Pareto çözümünün yöntem tarafından desteklenmediği, 152 çözümün ise ağırlık ızgarasının çözünürlüğü nedeniyle bulunamadığı görülmüştür.

Proje genelindeki başarılı yazılım testi sayısı 1.099'a, oluşturulan bilimsel grafik sayısı 61'e ulaşmıştır.

M3.3 aşamasının sentetik ağırlık duyarlılığı ve çok amaçlı optimizasyon değerlendirmesi kapsamı tamamlanmıştır.