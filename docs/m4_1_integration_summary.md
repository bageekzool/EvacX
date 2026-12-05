# M4.1 — Nihai Sistem Bütünleşmesi ve Görselleştirme

## 1. Proje Bilgileri

**Proje Adı:** Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu

**Ders:** Optimizasyon

**Geliştirme Aşaması:** M4.1 — Final Integration & Visualization

**Tarih:** 05.12.2026

## 2. Aşamanın Amacı

Bu aşamada önceki geliştirme süreçlerinde oluşturulan risk modellerinin, senaryo yönetiminin, matematiksel optimizasyon modelinin, arama algoritmalarının ve dinamik karar politikalarının bütünleşik bir deney akışında çalışması amaçlanmıştır.

Geliştirilen bileşenlerin birlikte çalışabilirliği kontrollü sentetik ağ deneyleriyle değerlendirilmiştir.

## 3. Sistem Envanteri

Mevcut yazılım modülleri, yapılandırma dosyaları ve yol ağı verileri incelenmiştir.

Önceki simülasyon motorunun doğrusal risk modelini kullandığı belirlenmiş ve farklı sentetik afet türlerinin desteklenmesi amacıyla yeni bir çoklu afet değerlendirme modülü geliştirilmiştir.

Önceki simülasyon motoru korunmuş ve mevcut yazılım bileşenlerinde gereksiz değişiklik yapılmamıştır.

## 4. Geliştirilen Dosyalar

| Dosya | Görevi |
|---|---|
| experiments/final_graph_validation.py | Yol ağı verilerinin doğrulanması |
| src/multi_hazard_engine.py | Çoklu afet modeli değerlendirmesi |
| experiments/multi_hazard_integration.py | Risk modeli ve ağ maliyeti bütünleşmesi |
| experiments/final_integrated_simulation.py | Bütünleşik sentetik ağ simülasyonu |
| experiments/visualize_final_simulation.py | Simülasyon sonuçlarının görselleştirilmesi |

## 5. Kırşehir Yol Ağı Doğrulaması

Önceki aşamalarda OpenStreetMap ve OSMnx kullanılarak elde edilen Kırşehir yol ağı yeniden kontrol edilmiştir.

| Ölçüt | Sonuç |
|---|---:|
| Graf türü | MultiDiGraph |
| Düğüm sayısı | 784 |
| Yönlü kenar sayısı | 2.134 |
| Zayıf bağlı bileşen | 4 |
| Güçlü bağlı bileşen | 14 |
| En büyük zayıf bağlı bileşen | 780 |
| En büyük güçlü bağlı bileşen | 770 |
| En büyük güçlü bağlı bileşen oranı | %98,21 |
| Başlangıçta kullanılabilir kenar | 2.134 |
| Geçersiz koordinat | 0 |
| Geçersiz uzunluk | 0 |
| Geçersiz maliyet | 0 |
| Geçersiz risk değeri | 0 |
| Geçersiz durum bilgisi | 0 |

Yol ağı dosyalarının SHA-256 değerleri hesaplanmış ve doğrulama sonuçları kaydedilmiştir.

Bu doğrulama verilerin yapısal ve sayısal özelliklerini kapsamaktadır. Gerçek afet koşullarındaki yol güvenliği değerlendirilmemiştir.

## 6. Çoklu Afet Modeli

İki farklı sentetik risk modeli ortak bir değerlendirme modülü içerisinde birleştirilmiştir.

### 6.1. Doğrusal Risk Modeli

Yangın senaryoları için doğrusal azalan sentetik risk fonksiyonu kullanılmıştır.

r(d,t) = I(t) × max(0, 1 − d/R)

### 6.2. Kuvvet Tabanlı Risk Modeli

Sel senaryoları için kuvvet tabanlı sentetik risk fonksiyonu kullanılmıştır.

r(d,t) = I(t) × max(0, 1 − d/R)ᵖ

Deneylerde p = 2 olarak belirlenmiştir.

Burada I(t) zamana bağlı sentetik risk şiddetini, d örnek uzaklık değerini ve R modelin etki yarıçapı parametresini ifade etmektedir.

Her iki fonksiyon da matematiksel deney modelleridir. Fiziksel yangın veya sel yayılım modelleri değildir.

## 7. Afet Senaryoları

| Senaryo | Adım Sayısı |
|---|---:|
| fire_increasing_v1 | 7 |
| fire_recovery_v1 | 7 |
| fire_fluctuating_v1 | 7 |
| flood_increasing_v1 | 7 |
| flood_recovery_v1 | 7 |
| flood_fluctuating_v1 | 7 |
| Toplam | 42 |

Senaryolar artan, yükseldikten sonra azalan ve dalgalanan sentetik risk profillerinden oluşmaktadır.

## 8. Çoklu Afet Bütünleşme Deneyi

Risk modellerinin ağ maliyetlerine doğru biçimde aktarılıp aktarılmadığını incelemek amacıyla kontrollü sentetik bir yönlü çoklu graf kullanılmıştır.

| Ölçüt | Sonuç |
|---|---:|
| Sentetik düğüm | 5 |
| Sentetik kenar | 7 |
| Afet türü | 2 |
| Risk modeli | 2 |
| Senaryo | 6 |
| Zaman durumu | 42 |
| Kenar değerlendirmesi | 294 |
| Maksimum risk hesaplama hatası | 0 |
| Maksimum maliyet farkı | 1,11 × 10⁻¹⁶ |
| Doğrulama hatası | 0 |

Paralel kenarların değerlendirilmesi ve başlangıç grafının korunması başarıyla doğrulanmıştır.

## 9. Bütünleşik Simülasyon Mimarisi

Bütünleşik deney akışı aşağıdaki bileşenlerden oluşmaktadır:

1. Sentetik senaryonun yüklenmesi.
2. Zaman adımına ait risk değerlerinin hesaplanması.
3. Ağ maliyetlerinin ve kullanılabilirlik durumlarının güncellenmesi.
4. Dijkstra ve A* algoritmalarının çalıştırılması.
5. Sonuçların NetworkX referans çözümüyle karşılaştırılması.
6. Önceki çözümün güncel koşullarda değerlendirilmesi.
7. Dinamik karar politikasının uygulanması.
8. Sonuçların kaydedilmesi ve görselleştirilmesi.

## 10. Matematiksel Model ve Ağırlıklar

Amaç fonksiyonu normalize edilmiş mesafe ve risk maliyetlerinin ağırlıklı toplamından oluşmaktadır.

Z = αD + βR

α + β = 1

Deneylerde üç farklı ağırlık yapılandırması kullanılmıştır.

| Yapılandırma | Mesafe Ağırlığı | Risk Ağırlığı |
|---|---:|---:|
| Distance Priority | 0,80 | 0,20 |
| Default | 0,40 | 0,60 |
| Risk Priority | 0,20 | 0,80 |

Aynı sentetik risk koşullarında farklı ağırlıkların çözüm seçimlerine etkisi değerlendirilmiştir.

## 11. Bütünleşik Deney Tasarımı

| Parametre | Değer |
|---|---:|
| Senaryo sayısı | 6 |
| Ağırlık yapılandırması | 3 |
| Senaryo başına zaman adımı | 7 |
| Arama algoritması | 2 |
| Karar politikası | 3 |
| Toplam ağ durumu | 126 |
| Arama değerlendirmesi | 252 |
| Politika kararı | 378 |

Bütün deneyler kontrollü sentetik ağ üzerinde gerçekleştirilmiştir.

## 12. Arama Algoritmalarının Doğrulanması

Dijkstra ve A* algoritmalarının elde ettiği amaç fonksiyonu değerleri NetworkX referans sonuçlarıyla karşılaştırılmıştır.

252 arama değerlendirmesinin tamamı başarıyla doğrulanmıştır.

Maksimum amaç fonksiyonu hatası sıfır olarak hesaplanmıştır.

Sentetik ağda coğrafi koordinatlar bulunmadığı için A* algoritması sıfır sezgisel fonksiyon ile değerlendirilmiştir. Bu deney A* algoritmasının hız üstünlüğünü göstermek amacıyla kullanılmamıştır.

## 13. Dinamik Karar Politikası Sonuçları

| Ölçüt | Always Best | Threshold 0% | Threshold 5% |
|---|---:|---:|---:|
| Zaman durumu | 126 | 126 | 126 |
| Çözüm bulunan durum | 126 | 126 | 126 |
| Çözüm değişimi | 26 | 26 | 20 |
| Toplam amaç değeri | 207,478333 | 207,478333 | 208,089444 |
| Mutlak amaç farkı | 0 | 0 | 0,611111 |
| Göreli toplam amaç farkı | %0 | %0 | %0,294542 |

%5 eşik politikası toplam çözüm değişimi sayısını altı adet azaltmıştır.

Çözüm değişimi azalma oranı:

(26 − 20) / 26 × 100 = %23,0769

Bu azalma karşılığında toplam amaç fonksiyonu değerinde yaklaşık %0,2945 artış gözlenmiştir.

Sıfır eşik politikası ile Always Best politikası arasındaki 126 eşdeğerlik kontrolünün tamamı başarıyla sonuçlanmıştır.

## 14. Önceki Deneylerle Karşılaştırma

| Deney | Çözüm Değişimi Azalması | Göreli Amaç Farkı |
|---|---:|---:|
| M2.3 | %36,62 | %0,1649 |
| M3.2 | %19,66 | %0,1476 |
| M3.4.2 | %5,71 | %0,0360 |
| M3.4.3 | %6,52 | %0,1468 |
| M4.1.4 | %23,08 | %0,2945 |

Deneylerin giriş verileri ve problem yapıları farklıdır. Bu sonuçlar doğrudan bir performans sıralaması olarak değerlendirilmemelidir.

Bütünleşik deney, eşik tabanlı politikanın sentetik bir ağ üzerinde çözüm değişimlerini azaltabildiğini göstermektedir.

## 15. Bilimsel Görselleştirmeler

Deney sonuçlarından altı grafik 300 DPI çözünürlükte oluşturulmuştur.

### Şekil 1 — Sentetik Ağ Yapısı

![Synthetic Network](m4_1_results/figures/01_synthetic_network.png)

### Şekil 2 — Zamana Bağlı Amaç Fonksiyonu

![Temporal Objective](m4_1_results/figures/02_temporal_objective.png)

### Şekil 3 — Arama Algoritmalarının Karşılaştırılması

![Algorithm Comparison](m4_1_results/figures/03_algorithm_comparison.png)

### Şekil 4 — Dinamik Karar Politikaları

![Dynamic Policy Comparison](m4_1_results/figures/04_dynamic_policy_comparison.png)

### Şekil 5 — Ağırlık Yapılandırmalarının Karşılaştırılması

![Weight Comparison](m4_1_results/figures/05_weight_comparison.png)

### Şekil 6 — Sentetik Afet Türlerinin Karşılaştırılması

![Hazard Comparison](m4_1_results/figures/06_hazard_comparison.png)

## 16. Doğrulama Sonuçları

| Ölçüt | Sonuç |
|---|---:|
| Başarılı Pytest testi | 1.099 |
| Risk ve kenar değerlendirmesi | 294 |
| Bütünleşik ağ durumu | 126 |
| Arama değerlendirmesi | 252 |
| Politika kararı | 378 |
| Eşdeğerlik kontrolü | 126 |
| Yeni grafik | 6 |
| Proje genelindeki grafik sayısı | 75 |

Mevcut yazılım testlerinin tamamı başarıyla çalıştırılmıştır.

Deneysel doğrulama sayıları ile Pytest test sayıları farklı değerlendirme kategorileridir.

## 17. Sınırlılıklar

- Bütünleşik deneyler kontrollü sentetik ağ üzerinde gerçekleştirilmiştir.
- Kırşehir yol ağı yapısal olarak doğrulanmış, ancak çoklu afet ve karar politikası bileşenleriyle uçtan uca bütünleşmesi henüz doğrulanmamıştır.
- Afet modelleri gerçek fiziksel yayılım süreçlerini temsil etmemektedir.
- Başlangıç ve hedef noktaları deney boyunca sabittir.
- Fiziksel araç hareketi simüle edilmemiştir.
- Gerçek zamanlı afet verileri kullanılmamıştır.
- Görsellerin dosya olarak okunabilirliği programatik olarak kontrol edilmiştir.
- Gerçek afet koşullarında güvenli tahliye garantisi verilmemektedir.

## 18. Sonuç

M4.1 aşamasında iki sentetik risk modeli, altı senaryo, ağırlıklı optimizasyon modeli, Dijkstra ve A* algoritmaları ile dinamik karar politikaları kontrollü bir sentetik ağ deneyinde birleştirilmiştir.

252 arama değerlendirmesi ve 378 politika kararı başarıyla doğrulanmıştır.

%5 eşik politikası incelenen deneylerde çözüm değişimlerini %23,08 azaltırken toplam amaç fonksiyonu değerinde %0,2945 artış oluşturmuştur.

Bir sonraki aşamada bütünleşik eğitim simülasyonunun kullanıcı arayüzü geliştirilecek ve sistemin nihai kullanım akışı oluşturulacaktır.