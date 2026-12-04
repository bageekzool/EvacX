# M2.3 — Dinamik Çözüm Seçimi ve Karar Politikası

## 1. Proje Bilgileri

**Proje Adı:** Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu

**Ders:** Optimizasyon

**Geliştirme Aşaması:** M2.3 — Dinamik Karar Politikası

**Değerlendirme Türü:** Sentetik ve zamana bağlı optimizasyon deneyleri

**Tarih:** 05.12.2026

## 2. Aşamanın Amacı

Bu aşamanın amacı, zaman içerisinde maliyetleri değişen optimizasyon problemlerinde mevcut çözümün korunması ile yeni bir çözümün seçilmesi arasındaki ilişkinin incelenmesidir.

Her zaman en düşük maliyetli çözümün seçilmesi, amaç fonksiyonu açısından avantaj sağlayabilir. Ancak küçük maliyet değişimleri nedeniyle çözümün sık sık değiştirilmesi, çözüm kararlılığını azaltabilir.

Bu nedenle belirli bir iyileşme eşiğine dayanan karar politikası geliştirilmiş ve referans politika ile karşılaştırılmıştır.

Bu aşamadaki deneyler önceden tanımlanmış sentetik çözüm maliyetleri üzerinde gerçekleştirilmiştir.

## 3. Geliştirilen Yazılım Bileşenleri

| Dosya | Görevi |
|---|---|
| src/route_evaluator.py | Mevcut çözümün geçerliliğini ve maliyetini değerlendirmek |
| src/decision_policy.py | İki çözüm arasındaki göreli iyileşmeyi hesaplamak |
| src/solution_selection.py | Karar politikasına göre çözüm seçmek |
| src/temporal_policy.py | Zamana bağlı çözüm seçimlerini değerlendirmek |
| src/synthetic_cost_generator.py | Tekrarlanabilir sentetik maliyet verileri üretmek |
| experiments/temporal_policy_demo.py | İlk karşılaştırmalı zaman serisi deneyini gerçekleştirmek |
| experiments/policy_sensitivity_benchmark.py | Geniş kapsamlı duyarlılık analizi gerçekleştirmek |
| experiments/visualize_policy_sensitivity.py | Deney sonuçlarını görselleştirmek |

Bu bileşenler modüler bir yapıda geliştirilmiştir. Çözüm değerlendirme, karar verme, veri üretimi ve deneysel analiz işlemleri birbirinden ayrılmıştır.

## 4. Matematiksel Model

Dinamik optimizasyon probleminde t zaman adımındaki önceki çözümün güncel maliyeti Z_old(t), en iyi aday çözümün maliyeti ise Z_best(t) ile gösterilmektedir.

Önceki çözümün maliyeti pozitif olduğunda göreli iyileşme şu şekilde hesaplanmaktadır:

Delta(t) = [Z_old(t) - Z_best(t)] / Z_old(t)

İyileşme eşiği theta ile gösterilmektedir.

Karar politikasında amaç fonksiyonunda gerçek bir iyileşmenin bulunması ve bu iyileşmenin belirlenen eşiği karşılaması incelenmektedir.

Sayısal hesaplamalarda kayan nokta hassasiyetinden kaynaklanan küçük farklar için tolerans kullanılmaktadır. Sıfır maliyetli çözümler ayrıca ele alınmaktadır.

## 5. Karşılaştırılan Politikalar

### 5.1. Always Best

Her zaman adımında mevcut geçerli çözümler arasındaki en düşük maliyetli aday değerlendirilir.

Sayısal tolerans kapsamında eşit kabul edilen maliyetlerde önceki çözüm korunur.

Bu politika referans yöntem olarak kullanılmıştır.

### 5.2. Threshold Based

Bu yaklaşım, pozitif maliyetli ve geçerli çözümler arasında göreli iyileşmenin belirlenen eşik değerine ulaşıp ulaşmadığını dikkate almaktadır.

Amaç, çözüm kalitesi ile çözüm kararlılığı arasındaki ilişkiyi deneysel olarak incelemektir.

Bu aşamada politika yalnızca soyut optimizasyon problemleri üzerinde değerlendirilmiştir.

## 6. İlk Zamansal Deney

İlk deneyde üç çözüm ve yedi zaman adımından oluşan bir problem kullanılmıştır.

İyileşme eşiği %5 olarak belirlenmiştir.

| Performans Ölçütü | Always Best | Threshold Based |
|---|---:|---:|
| Zaman adımı | 7 | 7 |
| Çözüm değişim sayısı | 4 | 3 |
| Toplam amaç fonksiyonu değeri | 63,4 | 63,8 |
| Toplam maliyet farkı | 0 | 0,4 |
| Göreli toplam maliyet farkı | %0 | %0,6309 |

Bu deneyde çözüm değişim sayısı %25 oranında azalmıştır.

Ancak tek bir problem üzerinden genel bir sonuca ulaşmak mümkün olmadığından daha kapsamlı deneyler gerçekleştirilmiştir.

## 7. Sentetik Veri Üretimi

Dört farklı maliyet değişim örüntüsü oluşturulmuştur.

- **Stable:** Küçük ve sınırlı maliyet değişimleri.
- **Gradual:** Zaman içerisinde kademeli maliyet değişimleri.
- **Fluctuating:** Sık ve düzensiz maliyet değişimleri.
- **Abrupt:** Belirli zamanlarda ani maliyet değişimleri.

Üretilen maliyetler 1 ile 100 arasında sınırlandırılmıştır.

Rastgele veri üretiminde sabit başlangıç değerleri kullanılarak deneylerin tekrarlanabilir olması sağlanmıştır.

## 8. Geniş Kapsamlı Deney Tasarımı

| Deney Parametresi | Değer |
|---|---:|
| Maliyet değişim örüntüsü | 4 |
| Örüntü başına deney | 100 |
| Toplam problem | 400 |
| Problem başına zaman adımı | 50 |
| Zaman adımı başına çözüm | 5 |
| Politika yapılandırması | 8 |
| Toplam politika değerlendirmesi | 3.200 |
| Toplam zamansal seçim kaydı | 160.000 |
| Ana rastgelelik tohumu | 42 |

İncelenen iyileşme eşikleri:

%0, %1, %2,5, %5, %10, %15 ve %20.

Always Best politikası referans yöntem olarak değerlendirmeye dahil edilmiştir.

Politikaların adil bir şekilde karşılaştırılması için her problemde aynı maliyet verileri kullanılmıştır.

Dört maliyet örüntüsünde aynı 100 rastgelelik tohumu kullanıldığından, örüntüler arasındaki 400 problem tamamen bağımsız örnekler olarak değerlendirilmemelidir.

## 9. Performans Ölçütleri

Deneylerde aşağıdaki ölçütler kullanılmıştır:

- Çözüm değişim sayısı
- Çözüm değişim oranı
- Referansa göre değişim sayısındaki azalma
- Toplam amaç fonksiyonu değeri
- Göreli toplam amaç fonksiyonu farkı
- Deney başına ortalama ve medyan fark
- Yüzde 95'lik dilim (P95)
- En yüksek deney farkı
- En yüksek tek adımlık fark
- Politika değerlendirme süresi
- Win/Tie/Loss karşılaştırması

Win/Tie/Loss ölçütü yalnızca çözüm değişim sayısını karşılaştırmaktadır. Genel performans üstünlüğü anlamına gelmemektedir.

## 10. Genel Deney Sonuçları

| Politika | Değişim Sayısı | Değişim Azalması | Göreli Toplam Fark |
|---|---:|---:|---:|
| Always Best | 2340 | %0 | %0 |
| Threshold 0 | 2340 | %0 | %0 |
| Threshold 1 | 2052 | %12,3077 | %0,00996 |
| Threshold 2.5 | 1802 | %22,9915 | %0,04994 |
| Threshold 5 | 1483 | %36,6239 | %0,16493 |
| Threshold 10 | 1157 | %50,5556 | %0,48488 |
| Threshold 15 | 1039 | %55,5983 | %0,83475 |
| Threshold 20 | 926 | %60,4274 | %1,43188 |

Deney sonuçlarında iyileşme eşiği yükseldikçe toplam çözüm değişim sayısının azaldığı, ancak amaç fonksiyonu farkının arttığı görülmüştür.

Bu ilişki incelenen deney kümesi için geçerlidir ve tüm dinamik optimizasyon problemleri için genel bir garanti oluşturmamaktadır.

## 11. Örüntülere Göre Sonuçlar

Aşağıdaki tabloda referans yönteme göre çözüm değişim sayısındaki azalma oranları verilmiştir.

| Eşik | Stable | Gradual | Fluctuating | Abrupt |
|---|---:|---:|---:|---:|
| %1 | %25,82 | %16,78 | %2,64 | %5,87 |
| %2,5 | %48,48 | %29,53 | %4,40 | %12,17 |
| %5 | %76,49 | %35,57 | %10,22 | %18,04 |
| %10 | %97,32 | %40,94 | %21,98 | %26,74 |
| %15 | %100 | %42,28 | %29,78 | %31,74 |
| %20 | %100 | %42,28 | %37,80 | %40,43 |

Politikanın etkisinin maliyet değişim örüntüsüne bağlı olduğu görülmektedir.

Özellikle Stable örüntüsünde çözüm değişimlerinin azaltılması konusunda daha yüksek oranlar elde edilmiştir.

Fluctuating ve Abrupt örüntülerinde ise çözüm değişimlerinin azaltılması ile amaç fonksiyonu kalitesinin korunması arasındaki ilişki daha belirgin hale gelmektedir.

## 12. İstatistiksel Değerlendirme

| Eşik | Ortalama Deney Farkı | P95 | En Yüksek Deney Farkı | En Yüksek Adım Farkı |
|---|---:|---:|---:|---:|
| %1 | %0,00796 | %0,04668 | %0,14924 | %1,00402 |
| %2,5 | %0,03986 | %0,18924 | %0,39421 | %2,56112 |
| %5 | %0,13773 | %0,60775 | %1,18142 | %5,26268 |
| %10 | %0,43023 | %1,45615 | %3,72700 | %11,10403 |
| %15 | %0,80109 | %2,61041 | %5,11005 | %17,64443 |
| %20 | %1,41059 | %4,67211 | %8,37763 | %24,99342 |

Yalnızca ortalama değerlerin incelenmesi yeterli değildir. En kötü durumlar ve maliyet farklarının dağılımı da dikkate alınmalıdır.

P95 ölçütü, deneylerde gözlenen göreli maliyet farklarının yüzde 95'lik dilimini göstermektedir.

Bu aşamada betimsel istatistikler kullanılmıştır. Güven aralıkları ve istatistiksel anlamlılık testleri henüz hesaplanmamıştır.

## 13. Teorik Amaç Fonksiyonu Farkı

Pozitif maliyetli soyut optimizasyon modelinde, iyileşme oranı ile en iyi çözüme göre göreli farkın paydaları birbirinden farklıdır.

Göreli amaç fonksiyonu farkı:

G = (Z_selected - Z_best) / Z_best

0 <= theta < 1 koşulu altında, ideal aritmetik ve belirtilen model varsayımları için teorik üst sınır:

G_max = theta / (1 - theta)

| Eşik | Teorik Üst Sınır | Gözlenen En Yüksek Fark |
|---|---:|---:|
| %1 | %1,0101 | %1,0040 |
| %2,5 | %2,5641 | %2,5611 |
| %5 | %5,2632 | %5,2627 |
| %10 | %11,1111 | %11,1040 |
| %15 | %17,6471 | %17,6444 |
| %20 | %25,0000 | %24,9934 |

Deneylerde gözlenen en yüksek tek adımlık farkların tamamı teorik üst sınır içerisinde kalmıştır.

Bu sınır, kullanılan soyut maliyet modeline ilişkindir. Gerçek afet koşullarındaki güvenlik veya tahliye başarısı için bir garanti değildir.

## 14. Pareto Analizi

Deneylerde iki performans ölçütü birlikte değerlendirilmiştir:

- Toplam çözüm değişim sayısının azaltılması.
- Göreli toplam amaç fonksiyonu farkının azaltılması.

İncelenen sekiz politika yapılandırmasının tamamı elde edilen toplam sonuçlar bakımından Pareto cephesinde yer almıştır.

Always Best ile Threshold 0 aynı sonuçları verdiğinden yedi farklı Pareto noktası bulunmaktadır.

Belirli bir eşik değerinin tüm ölçütler açısından en iyi olduğu sonucuna ulaşılmamıştır.

## 15. Win/Tie/Loss Analizi

| Eşik | Daha Az Değişim | Eşit Değişim | Daha Fazla Değişim |
|---|---:|---:|---:|
| %1 | 82 | 318 | 0 |
| %2,5 | 114 | 286 | 0 |
| %5 | 154 | 246 | 0 |
| %10 | 192 | 208 | 0 |
| %15 | 213 | 187 | 0 |
| %20 | 231 | 169 | 0 |

İncelenen deney kümesinde eşik tabanlı politikaların hiçbirinde referans politikaya göre daha yüksek çözüm değişim sayısı gözlenmemiştir.

Bu bulgu deneysel bir sonuçtur ve matematiksel olarak tüm olası problemlere genellenmemiştir.

## 16. Çalışma Süresi Analizi

| Politika | Ortalama Süre (ms) | Medyan Süre (ms) |
|---|---:|---:|
| Always Best | 0,9881 | 0,8644 |
| Threshold 0 | 0,9788 | 0,8605 |
| Threshold 1 | 0,9723 | 0,8638 |
| Threshold 2.5 | 0,9689 | 0,8629 |
| Threshold 5 | 0,9725 | 0,8681 |
| Threshold 10 | 0,9902 | 0,8682 |
| Threshold 15 | 1,0308 | 0,8603 |
| Threshold 20 | 0,9870 | 0,8665 |

Ölçülen süreler 50 zaman adımından oluşan bir politika değerlendirmesine aittir.

Tüm deneylerin tamamlanma süresi yaklaşık 11,513 saniyedir.

Politikaların çalışma süreleri birbirine oldukça yakındır. Bu nedenle eşik tabanlı politikanın hesaplama açısından kesin olarak daha hızlı olduğu ileri sürülmemektedir.

## 17. Yazılım Testleri

| Test Dosyası | Başarılı Test Sayısı |
|---|---:|
| test_route_evaluator.py | 35 |
| test_decision_policy.py | 42 |
| test_solution_selection.py | 41 |
| test_temporal_policy.py | 35 |
| test_synthetic_cost_generator.py | 70 |
| M2.3 aşamasındaki toplam yeni test | 223 |
| Önceki aşamalardaki testler | 434 |
| Proje genelindeki toplam başarılı test | 657 |
| Başarısız test | 0 |

Ayrıca 3.200 politika değerlendirmesi ve 160.000 zamansal seçim kaydı için deneysel doğrulama işlemleri gerçekleştirilmiştir.

Deneysel doğrulamalarda hata gözlenmemiştir.

## 18. Bilimsel Görselleştirmeler

Bu aşamada sekiz bilimsel grafik oluşturulmuş ve 300 DPI çözünürlükte kaydedilmiştir.

### Şekil 1 — Çözüm Değişimlerinin Azalması

![Solution Switch Reduction](m2_3_results/figures/01_switch_reduction.png)

### Şekil 2 — Amaç Fonksiyonu Farkı

![Objective Gap](m2_3_results/figures/02_objective_gap.png)

### Şekil 3 — Pareto Cephesi

![Pareto Front](m2_3_results/figures/03_pareto_front.png)

### Şekil 4 — Maliyet Örüntülerine Göre Karşılaştırma

![Pattern Comparison](m2_3_results/figures/04_pattern_comparison.png)

### Şekil 5 — Maliyet Farklarının Dağılımı

![Gap Distribution](m2_3_results/figures/05_gap_distribution.png)

### Şekil 6 — Win/Tie/Loss Analizi

![Win Tie Loss](m2_3_results/figures/06_win_tie_loss.png)

### Şekil 7 — Çalışma Süresi Karşılaştırması

![Runtime Comparison](m2_3_results/figures/07_runtime_comparison.png)

### Şekil 8 — Teorik ve Deneysel Üst Sınır

![Theoretical Gap Bound](m2_3_results/figures/08_theoretical_gap_bound.png)

## 19. Bilimsel Katkı

Bu aşamada, dinamik optimizasyon problemlerinde çözüm kararlılığı ile amaç fonksiyonu kalitesi arasındaki ilişkinin incelenmesini sağlayan modüler bir karar politikası geliştirilmiştir.

Geliştirilen yaklaşım farklı maliyet değişim örüntüleri ve farklı iyileşme eşikleri altında deneysel olarak değerlendirilmiştir.

Örneğin %5 iyileşme eşiği kullanıldığında, incelenen deney kümesinde toplam çözüm değişim sayısı %36,62 oranında azalırken göreli toplam amaç fonksiyonu farkı %0,16493 olarak hesaplanmıştır.

Bu sonuç, sentetik optimizasyon problemlerinde çözüm kalitesi ile kararlılık arasında ölçülebilir bir ödünleşim bulunduğunu göstermektedir.

Yaklaşımın literatürdeki yöntemlerden tamamen farklı veya özgün olduğu henüz kanıtlanmamıştır.

## 20. Sınırlılıklar

- Deneyler sentetik maliyet verileri üzerinde gerçekleştirilmiştir.
- Her zaman adımında aday çözümlerin maliyetleri önceden bilinmektedir.
- Çözüm değişimlerinin azaltılması, arama algoritmasının daha az çalıştırıldığı anlamına gelmemektedir.
- Gerçek araç hareketi bu deneylerde modellenmemiştir.
- Politikanın yol ağı üzerindeki zamansal simülasyonla tam entegrasyonu henüz tamamlanmamıştır.
- Geçersiz veya ulaşılamayan çözümlerin dinamik yönetimi bu deneylerin kapsamı dışındadır.
- İstatistiksel güven aralıkları hesaplanmamıştır.
- Gerçek afet verileriyle saha doğrulaması yapılmamıştır.
- Sonuçlar gerçek afet durumlarında kullanılabilecek bir tahliye güvenliği garantisi sunmamaktadır.

## 21. Sonuç

M2.3 aşamasında dinamik çözüm seçimine yönelik matematiksel değerlendirme bileşenleri, eşik tabanlı karar politikası, zamansal deney altyapısı ve geniş kapsamlı duyarlılık analizi tamamlanmıştır.

Toplam 400 sentetik problem üzerinde sekiz politika yapılandırması değerlendirilmiş, 3.200 deneysel değerlendirme ve 160.000 zamansal seçim kaydı elde edilmiştir.

Proje genelindeki 657 yazılım testinin tamamı başarıyla sonuçlanmıştır.

Sekiz bilimsel grafik oluşturulmuştur.

Elde edilen sonuçlar, incelenen soyut optimizasyon problemlerinde çözüm kararlılığı ile amaç fonksiyonu kalitesi arasındaki ödünleşimi ortaya koymaktadır.

M2.3 aşamasının soyut politika değerlendirme kapsamı tamamlanmıştır. Yol ağı tabanlı dinamik simülasyonla tam entegrasyon ve diğer afet senaryolarının değerlendirilmesi sonraki geliştirme çalışmalarının kapsamındadır.