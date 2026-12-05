# M3.2 — Gelişmiş Dinamik Karar Politikası ve Denge Analizi

## 1. Proje Bilgileri

**Proje Adı:** Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu

**Ders:** Optimizasyon

**Geliştirme Aşaması:** M3.2 — Gelişmiş Karar Politikası Değerlendirmesi

**Tarih:** 05.12.2026

## 2. Aşamanın Amacı

Bu aşamanın amacı, önceki geliştirme aşamalarında oluşturulan iyileştirme eşiğine dayalı karar politikasını genişletmek ve değişen çözüm uygunluğu koşulları altında değerlendirmektir.

Önceki deneylerde çözüm maliyetlerinin zamanla değiştiği, ancak aday çözümlerin her zaman kullanılabilir olduğu varsayılmıştır.

Bu aşamada aday çözümlerin geçici olarak kullanılamadığı, tekrar kullanılabilir hâle geldiği ve hiçbir uygun çözümün bulunmadığı durumlar da değerlendirilmiştir.

Temel araştırma konusu, çözüm kalitesi ile karar kararlılığı arasındaki dengedir.

## 3. Geliştirilen Dosyalar

| Dosya | Görevi |
|---|---|
| src/feasibility_selection.py | Uygunluk durumuna bağlı çözüm seçimi |
| tests/test_feasibility_selection.py | Çözüm seçimi testleri |
| src/advanced_temporal_policy.py | Gelişmiş zamansal karar değerlendirmesi |
| tests/test_advanced_temporal_policy.py | Zamansal politika testleri |
| experiments/advanced_temporal_demo.py | Örnek bütünleşme deneyi |
| experiments/advanced_policy_benchmark.py | Karşılaştırmalı politika deneyleri |
| experiments/advanced_policy_tradeoff.py | Kalite ve kararlılık denge analizi |
| experiments/visualize_advanced_policy.py | Bilimsel görselleştirmeler |

## 4. Karar Politikaları

Çalışmada iki temel karar politikası değerlendirilmiştir.

### 4.1. Always Best

Her zamansal durumda mevcut uygun çözümler arasından en düşük maliyetli çözüm seçilmektedir.

Maliyetlerin eşit olduğu durumlarda gereksiz değişikliklerin önlenmesi amacıyla mevcut uygun çözüm korunmaktadır. Sayısal karşılaştırmalarda kullanılan toleranslar dikkate alınmaktadır.

### 4.2. Threshold Based

Mevcut çözüm uygunluğunu koruduğu sürece alternatif çözümün maliyet avantajı belirlenen iyileştirme eşiğiyle karşılaştırılmaktadır.

Yeterli iyileştirme sağlanmadığında mevcut çözüm korunmaktadır.

Mevcut çözüm kullanılamaz hâle geldiğinde uygun adaylar arasından en düşük maliyetli çözüm seçilmektedir.

Hiçbir uygun çözüm bulunmadığında sistem çözüm bulunamadığını kaydetmektedir.

## 5. Zamansal Olayların Sınıflandırılması

| Olay | Açıklama |
|---|---|
| Initial Selection | İlk çözümün seçilmesi |
| Retained | Mevcut çözümün korunması |
| Voluntary Switch | Maliyet iyileştirmesi nedeniyle çözüm değişimi |
| Forced Switch | Önceki çözümün kullanılamaması nedeniyle değişim |
| Solution Loss | Uygun çözüm kalmaması |
| Solution Recovery | Uygun çözümün tekrar ortaya çıkması |
| Unavailable | Uygun çözüm bulunmayan durumun devam etmesi veya başlangıçta oluşması |

Çözüm değişimleri ile çözüm kaybı ve yeniden çözüm bulunması olayları ayrı ölçütler olarak değerlendirilmiştir.

## 6. İlk Bütünleşme Deneyi

Sekiz zamansal durumdan oluşan örnek bir matematiksel problem üzerinde iki karar politikası karşılaştırılmıştır.

| Ölçüt | Always Best | Threshold %5 |
|---|---:|---:|
| Zamansal durum | 8 | 8 |
| Uygun çözüm bulunan durum | 7 | 7 |
| Çözüm bulunmayan durum | 1 | 1 |
| Çözüm bulunabilirliği | %87,5 | %87,5 |
| İsteğe bağlı değişim | 2 | 1 |
| Zorunlu değişim | 0 | 1 |
| Toplam çözüm değişimi | 2 | 2 |
| Çözüm kaybı | 1 | 1 |
| Yeniden çözüm bulunması | 1 | 1 |
| Toplam seçilen maliyet | 58,5 | 59,0 |
| Toplam amaç fonksiyonu farkı | 0 | 0,5 |
| Göreli toplam fark | %0 | %0,8547 |

Bu örnekte iyileştirme eşiğine dayalı politika, isteğe bağlı değişim sayısını azaltmış ancak toplam çözüm değişimi sayısını azaltmamıştır.

Bu nedenle politikanın her problemde üstün olacağı varsayılmamıştır.

## 7. Karşılaştırmalı Deney Tasarımı

Dört farklı sentetik çözüm uygunluğu örüntüsü oluşturulmuştur.

| Örüntü | Açıklama |
|---|---|
| Always Available | Aday çözümlerin her zaman kullanılabilir olması |
| Independent Availability | Adayların kullanılabilirliğinin bağımsız olarak değişmesi |
| Persistent Unavailability | Kullanılamama durumunun birden fazla adım boyunca devam edebilmesi |
| Global Interruption | Belirli zaman aralıklarında hiçbir çözümün bulunmaması |

Deney parametreleri aşağıdaki şekilde belirlenmiştir.

| Parametre | Değer |
|---|---:|
| Örüntü sayısı | 4 |
| Örüntü başına deney | 100 |
| Toplam problem | 400 |
| Problem başına zaman adımı | 50 |
| Aday çözüm sayısı | 5 |
| Politika sayısı | 8 |
| Rastgelelik tohumu | 42 |
| Politika değerlendirmesi | 3.200 |
| Girdi durumu | 20.000 |
| Zamansal karar değerlendirmesi | 160.000 |

Karşılaştırmalarda %0, %1, %2,5, %5, %10, %15 ve %20 iyileştirme eşikleri kullanılmıştır.

Her problem için aynı girdiler üzerinde farklı politikalar çalıştırılmıştır.

## 8. Genel Deney Sonuçları

| Politika | Toplam Değişim | Değişim Azalması | Göreli Toplam Amaç Farkı |
|---|---:|---:|---:|
| Always Best | 3.906 | %0 | %0 |
| Threshold %0 | 3.906 | %0 | %0 |
| Threshold %1 | 3.703 | %5,20 | %0,0069 |
| Threshold %2,5 | 3.439 | %11,96 | %0,0388 |
| Threshold %5 | 3.138 | %19,66 | %0,1476 |
| Threshold %10 | 2.698 | %30,93 | %0,5267 |
| Threshold %15 | 2.437 | %37,61 | %1,0416 |
| Threshold %20 | 2.242 | %42,60 | %1,8083 |

İncelenen deneylerde iyileştirme eşiği arttıkça toplam çözüm değişimi sayısı azalmış, buna karşılık toplam amaç fonksiyonu farkı artmıştır.

Threshold %0 politikası, referans politika ile aynı seçim dizilerini üretmiştir.

## 9. Yüzde Beş İyileştirme Eşiğinin Değerlendirilmesi

| Ölçüt | Sonuç |
|---|---:|
| Referans değişim sayısı | 3.906 |
| Threshold %5 değişim sayısı | 3.138 |
| Önlenen net değişim | 768 |
| Toplam değişim azalması | %19,6621 |
| Göreli toplam amaç farkı | %0,147553 |
| En yüksek deneysel adım farkı | %5,251073 |
| En yüksek deney toplam farkı | %0,671956 |
| Yüzde 95'lik deney farkı | %0,364401 |

Bu sonuçlara göre %5 iyileştirme eşiği, incelenen sentetik veri kümesinde düşük bir toplam amaç fonksiyonu farkı karşılığında çözüm değişimlerini azaltmıştır.

Bununla birlikte %5 değerinin tüm problemlerde en iyi eşik olduğu sonucuna varılmamıştır.

## 10. Örüntülere Göre Karşılaştırma

| Örüntü | Referans Değişim | Threshold %5 | Azalma | Amaç Farkı |
|---|---:|---:|---:|---:|
| Always Available | 551 | 338 | %38,66 | %0,1694 |
| Independent Availability | 1.537 | 1.365 | %11,19 | %0,1225 |
| Persistent Unavailability | 1.072 | 880 | %17,91 | %0,1453 |
| Global Interruption | 746 | 555 | %25,60 | %0,1554 |

Karar politikasının etkinliğinin aday çözümlerin kullanılabilirlik örüntüsüne bağlı olarak değiştiği görülmüştür.

## 11. İsteğe Bağlı ve Zorunlu Değişimler

| Ölçüt | Always Best | Threshold %5 |
|---|---:|---:|
| İsteğe bağlı değişim | 2.641 | 1.867 |
| Zorunlu değişim | 1.265 | 1.271 |
| Toplam değişim | 3.906 | 3.138 |

Threshold %5 politikası 774 isteğe bağlı değişimi önlemiştir. Buna karşılık zorunlu değişim sayısı altı artmıştır.

Sonuç olarak toplam 768 değişim önlenmiştir.

Bu bulgu, yalnızca toplam değişim sayısının değil, değişim türlerinin de değerlendirilmesi gerektiğini göstermektedir.

## 12. Çözüm Bulunabilirliği

Tüm politikalar için 20.000 zamansal durumun 19.395'inde en az bir uygun çözüm bulunmuştur.

Çözüm bulunabilirliği %96,975 olarak hesaplanmıştır.

605 durumda uygun çözüm bulunamamıştır.

Her politika için 303 çözüm kaybı ve 303 yeniden çözüm bulunması olayı kaydedilmiştir.

Bu deneylerde çözüm bulunabilirliği girdi verileri tarafından belirlenmektedir. Karar politikası mevcut uygun çözümler arasından seçim yapmaktadır ve yeni uygun çözümler üretmemektedir.

## 13. İkili Deney Karşılaştırmaları

| Politika | Daha Az Değişim | Eşit Değişim | Daha Fazla Değişim |
|---|---:|---:|---:|
| Threshold %1 | 95 | 305 | 0 |
| Threshold %2,5 | 191 | 209 | 0 |
| Threshold %5 | 243 | 157 | 0 |
| Threshold %10 | 294 | 106 | 0 |
| Threshold %15 | 318 | 82 | 0 |
| Threshold %20 | 326 | 74 | 0 |

Threshold %5 politikası 400 problemin 243'ünde referans politikadan daha az değişim üretmiştir.

157 problemde değişim sayıları eşit bulunmuştur.

İncelenen deneylerde daha fazla değişim üreten bir örnek gözlenmemiştir. Ancak bu sonuç bütün olası problemler için matematiksel üstünlük kanıtı değildir.

## 14. Teorik Amaç Fonksiyonu Farkı

İyileştirme eşiği θ ile gösterildiğinde, pozitif optimum maliyet ve 0 ≤ θ < 1 koşulları altında, önceki çözümün korunmasından kaynaklanan teorik göreli fark sınırı şu şekilde ifade edilebilir:

G ≤ θ / (1 − θ)

Yüzdelik gösterimde bu değer 100 ile çarpılmaktadır.

| İyileştirme Eşiği | Teorik Sınır | Gözlenen En Yüksek Adım Farkı |
|---|---:|---:|
| %1 | %1,0101 | %1,0096 |
| %2,5 | %2,5641 | %2,5635 |
| %5 | %5,2632 | %5,2511 |
| %10 | %11,1111 | %11,1037 |
| %15 | %17,6471 | %17,6432 |
| %20 | %25,0000 | %24,9880 |

Sayısal karşılaştırma toleransları dikkate alınarak yapılan kontrollerde teorik sınırın aşılmadığı görülmüştür.

## 15. Pareto Analizi

Çözüm değişim sayısı ve göreli toplam amaç fonksiyonu farkı, birlikte değerlendirilmiştir.

%0 eşikli politika referans politikayla aynı sonuçları ürettiği için Pareto analizinde tekrar eden nokta olarak çıkarılmıştır.

Geriye kalan yedi farklı politika genel Pareto cephesinde yer almıştır.

Bu sonuç, değerlendirilen politikalar arasında her iki ölçüte göre aynı anda en iyi olan tek bir seçeneğin bulunmadığını göstermektedir.

## 16. Amaç Farkı Kısıtına Göre Seçim

| İzin Verilen Toplam Amaç Farkı | Seçilen Eşik | Değişim Azalması |
|---:|---:|---:|
| %0,00 | Always Best | %0 |
| %0,01 | %1 | %5,20 |
| %0,05 | %2,5 | %11,96 |
| %0,10 | %2,5 | %11,96 |
| %0,15 | %5 | %19,66 |
| %0,20 | %5 | %19,66 |
| %0,25 | %5 | %19,66 |
| %0,50 | %5 | %19,66 |
| %0,75 | %10 | %30,93 |
| %1,00 | %10 | %30,93 |
| %1,50 | %15 | %37,61 |
| %2,00 | %20 | %42,60 |

Toplam beş analiz kapsamı ve 12 farklı amaç farkı sınırı üzerinden 60 değerlendirme gerçekleştirilmiştir.

Değerlendirilen seçeneklerin tamamı ilgili deneysel kısıtı sağlamıştır.

Örnek olarak %0,20 toplam amaç farkı sınırı altında %5 iyileştirme eşiği seçilmiştir.

Bu sınır bir deney tasarımı tercihidir ve gerçek afet koşulları için belirlenmiş bir güvenlik sınırı değildir.

## 17. Bilimsel Görselleştirmeler

Sekiz grafik oluşturulmuş ve 300 DPI çözünürlükte kaydedilmiştir.

### Şekil 1 — Çözüm Değişimlerinin Azalması

![Switch Reduction](m3_2_results/figures/01_switch_reduction.png)

### Şekil 2 — Amaç Fonksiyonu Farkı

![Objective Gap](m3_2_results/figures/02_objective_gap.png)

### Şekil 3 — Pareto Cephesi

![Pareto Front](m3_2_results/figures/03_pareto_front.png)

### Şekil 4 — Örüntülere Göre Karşılaştırma

![Pattern Comparison](m3_2_results/figures/04_pattern_comparison.png)

### Şekil 5 — Değişim Türlerinin Dağılımı

![Switch Accounting](m3_2_results/figures/05_switch_accounting.png)

### Şekil 6 — İkili Deney Sonuçları

![Paired Outcomes](m3_2_results/figures/06_win_tie_loss.png)

### Şekil 7 — Teorik ve Deneysel Sınırlar

![Theoretical Bounds](m3_2_results/figures/07_theoretical_bounds.png)

### Şekil 8 — Amaç Farkı Kısıtına Göre Seçim

![Budget Selection](m3_2_results/figures/08_budget_selection.png)

## 18. Yazılım Testleri

| Aşama | Yeni Test | Toplam Başarılı Test |
|---|---:|---:|
| M3.1 | — | 894 |
| M3.2.1 | 47 | 941 |
| M3.2.2 | 42 | 983 |
| M3.2.3 | 0 | 983 |
| M3.2.4 | 0 | 983 |
| M3.2.5 | 0 | 983 |

Bu aşamada 89 yeni yazılım testi geliştirilmiştir.

Proje genelindeki 983 testin tamamı başarılı olmuştur.

160.000 zamansal karar değerlendirmesi ayrıca deneysel doğrulama kontrollerinden geçirilmiştir. Bu kontroller Pytest test sayısına dahil edilmemiştir.

## 19. Bilimsel Bulgular

İyileştirme eşiğine dayalı karar politikasının çözüm kalitesi ile karar kararlılığı arasında bir denge oluşturabildiği gözlenmiştir.

Politikanın performansı çözüm uygunluğu örüntülerine bağlı olarak değişmektedir.

Daha az toplam değişim her zaman daha az zorunlu değişim anlamına gelmemektedir.

Teorik amaç fonksiyonu farkı sınırları incelenen deneylerde doğrulanmıştır.

Farklı amaç farkı kısıtları altında farklı politikaların seçilmesi gerektiği görülmüştür.

## 20. Sınırlılıklar

- Deneyler sentetik maliyet değerleri ve uygunluk örüntüleri üzerinden gerçekleştirilmiştir.
- Aynı temel maliyet dizileri farklı uygunluk örüntülerinde kullanıldığından tüm deneyler birbirinden bağımsız değildir.
- İstatistiksel anlamlılık analizi gerçekleştirilmemiştir.
- Eşik seçimi için bağımsız bir test veri kümesi kullanılmamıştır.
- Ağ düzeyinde gelişmiş karar politikası bütünleşmesi henüz test edilmemiştir.
- Araç hareketi ve gerçek zamanlı tahliye süreci simüle edilmemiştir.
- Çözüm değişimlerinin azalması doğrudan algoritma çalışma süresinin azalması anlamına gelmemektedir.
- Elde edilen sonuçlar gerçek afet koşulları için güvenlik veya tahliye başarısı garantisi sağlamamaktadır.

## 21. Sonuç

M3.2 aşamasında uygunluk durumuna duyarlı çözüm seçimi ve gelişmiş zamansal karar politikası bileşenleri geliştirilmiştir.

400 sentetik problem üzerinde 3.200 politika değerlendirmesi ve 160.000 zamansal karar incelemesi gerçekleştirilmiştir.

%5 iyileştirme eşiği, incelenen deneylerde toplam çözüm değişimlerini %19,66 azaltırken göreli toplam amaç fonksiyonu farkı %0,1476 olarak hesaplanmıştır.

Pareto analizi, amaç farkı kısıtına göre politika seçimi ve teorik sınır doğrulaması tamamlanmıştır.

Bu sonuçlar doğrultusunda %5 değeri sonraki deneylerde kullanılmak üzere geçici bir referans eşik olarak belirlenmiştir.

Projenin toplam başarılı yazılım test sayısı 983'e, oluşturulan bilimsel grafik sayısı ise 53'e ulaşmıştır.

Aşamanın sentetik karar politikası geliştirme ve deneysel değerlendirme kapsamı tamamlanmıştır.