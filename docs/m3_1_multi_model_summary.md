# M3.1 — Çoklu Sentetik Risk Modeli ve Duyarlılık Analizi

## 1. Proje Bilgileri

**Proje Adı:** Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu

**Ders:** Optimizasyon

**Geliştirme Aşaması:** M3.1 — Ek Afet Senaryosu ve Model Karşılaştırması

**Tarih:** 05.12.2026

## 2. Aşamanın Amacı

Bu aşamanın amacı, önceki geliştirme aşamalarında kullanılan doğrusal risk modeline alternatif bir matematiksel model eklemek ve farklı model parametrelerinin sonuçlar üzerindeki etkisini incelemektir.

Mevcut yazılım altyapısı korunarak yeni risk modeli, ek senaryo tanımları ve çoklu model değerlendirme bileşenleri geliştirilmiştir.

Çalışmada kullanılan yangın ve sel senaryoları sentetik deney kategorileridir. Gerçek afet verileri veya fiziksel afet yayılım modelleri kullanılmamıştır.

## 3. Geliştirilen Dosyalar

| Dosya | Görevi |
|---|---|
| src/alternative_risk_model.py | Alternatif matematiksel risk modeli |
| tests/test_alternative_risk_model.py | Alternatif model testleri |
| configs/flood_scenarios.json | Ek sentetik senaryo tanımları |
| src/multi_scenario_loader.py | Çoklu senaryo yönetimi |
| tests/test_multi_scenario_loader.py | Senaryo yükleme ve doğrulama testleri |
| src/multi_model_evaluation.py | Çoklu model değerlendirme bileşeni |
| tests/test_multi_model_evaluation.py | Model bütünleşme testleri |
| experiments/multi_model_demo.py | Model karşılaştırma deneyleri |
| experiments/multi_model_sensitivity.py | Parametre duyarlılık analizi |
| experiments/visualize_multi_model_sensitivity.py | Bilimsel görselleştirmeler |

## 4. Matematiksel Model

Önceki aşamalarda geliştirilen doğrusal model, uzaklık arttıkça doğrusal olarak azalan normalize edilmiş bir risk değeri üretmektedir.

Alternatif modelde ise bu ilişki pozitif bir üs parametresi kullanılarak genişletilmiştir.

Modelin temel ifadesi:

r(d) = I × max(0, 1 − d/R)^p

Burada:

- d: Sentetik uzaklık değeri.
- R: Pozitif etki yarıçapı parametresi.
- I: 0 ile 1 arasındaki sentetik yoğunluk değeri.
- p: Pozitif şekil parametresi.
- r(d): Normalize edilmiş model çıktısı.

Şekil parametresi 1 olduğunda alternatif model doğrusal modelle aynı matematiksel davranışı göstermektedir.

Şekil parametresi 1'den büyük olduğunda model çıktısı doğrusal modele göre azalmakta, 0 ile 1 arasında olduğunda ise artmaktadır.

## 5. Optimizasyon Modeliyle İlişkisi

Alternatif risk fonksiyonunda üs işlemi bulunmasına rağmen mevcut optimizasyon modelinin karar değişkenlerine göre doğrusal yapısı değişmemektedir.

Risk değerleri optimizasyon işleminden önce hesaplanan sabit katsayılar olarak ele alındığında amaç fonksiyonu doğrusal kalmaktadır.

Bu aşamada alternatif modelin ağ optimizasyonuyla doğrudan bütünleşmesi gerçekleştirilmemiştir.

## 6. Alternatif Modelin Doğrulanması

Alternatif risk modeli için toplam 74 yazılım testi geliştirilmiştir.

| Test Grubu | Başarılı Test |
|---|---:|
| Merkez değerleri | 12 |
| Etki yarıçapı dışındaki değerler | 12 |
| Doğrusal model eşdeğerliği | 24 |
| Monotonluk | 5 |
| Bilinen matematiksel değerler | 4 |
| Geçersiz parametreler | 15 |
| Parametre türü ve değişmezlik | 2 |
| Toplam | 74 |

Tüm testler başarılı olmuştur.

## 7. Çoklu Senaryo Tanımları

Önceki aşamada oluşturulan üç sentetik yangın senaryosuna üç ek sentetik sel senaryosu eklenmiştir.

| Senaryo | Sentetik yoğunluk değerleri |
|---|---|
| Increasing | 0, 0.2, 0.4, 0.6, 0.8, 0.9, 1 |
| Recovery | 0.1, 0.4, 0.7, 1, 0.6, 0.3, 0 |
| Fluctuating | 0.2, 0.8, 0.3, 1, 0.5, 0.9, 0.1 |

Her iki senaryo kategorisinde aynı yoğunluk dizileri kullanılmıştır.

Böylece matematiksel model farklılıklarının etkisi, yoğunluk dizilerindeki farklılıklardan bağımsız olarak incelenmiştir.

Toplam altı senaryo ve 42 zamansal durum tanımlanmıştır.

Çoklu senaryo yönetimi için geliştirilen 37 yazılım testinin tamamı başarılı olmuştur.

## 8. Çoklu Model Değerlendirmesi

Model seçimi, senaryonun tanımlanan kategorisine bağlı olarak gerçekleştirilmiştir.

Sentetik yangın kategorisinde doğrusal model, sentetik sel kategorisinde ise alternatif üs modeli kullanılmıştır.

İlk bütünleşme deneyinde etki yarıçapı 300 ve alternatif modelin şekil parametresi 2 olarak belirlenmiştir.

| Deney Parametresi | Değer |
|---|---:|
| Matematiksel model | 2 |
| Senaryo | 6 |
| Zamansal durum | 42 |
| Durum başına örnek | 41 |
| Toplam örnek değerlendirmesi | 1.722 |
| İkili zamansal karşılaştırma | 21 |
| En yüksek formül hatası | 0 |
| Doğrulama hatası | 0 |

Bu bileşen için geliştirilen 75 yazılım testinin tamamı başarılı olmuştur.

## 9. İlk Model Karşılaştırması

Sentetik yoğunluğun 1 olduğu durumda aşağıdaki sonuçlar elde edilmiştir.

| Ölçüt | Değer |
|---|---:|
| Doğrusal model ortalaması | 0,378049 |
| Alternatif model ortalaması | 0,256233 |
| Ortalama mutlak fark | 0,121816 |
| En yüksek örnek farkı | 0,250000 |

Belirlenen deney koşullarında alternatif modelin ortalama çıktısı doğrusal modele göre yaklaşık %32,22 daha düşük bulunmuştur.

Bu sonuç gerçek afetlerin tehlike düzeyleri hakkında bir karşılaştırma değildir. Fark, seçilen matematiksel fonksiyonların özelliklerinden kaynaklanmaktadır.

## 10. Duyarlılık Analizi Tasarımı

Modelin farklı parametre değerleri altındaki davranışını değerlendirmek için kapsamlı bir duyarlılık analizi gerçekleştirilmiştir.

| Parametre | Değerler |
|---|---|
| Şekil parametresi | 0.5, 1, 1.5, 2, 3, 4 |
| Sentetik yarıçap | 100, 200, 300, 400, 500 |
| Zamansal örüntü | Increasing, Recovery, Fluctuating |
| Örüntü başına adım | 7 |
| Durum başına örnek | 61 |

Örnek uzaklıklar 0 ile 600 arasında, 10 birim aralıklarla oluşturulmuştur.

Deney kapsamında 30 parametre kombinasyonu, 630 zamansal değerlendirme durumu ve 38.430 ikili örnek kaydı üretilmiştir.

Deney deterministik olduğundan rastgelelik tohumu kullanılmasına gerek duyulmamıştır.

## 11. Şekil Parametresi Duyarlılığı

| Şekil Parametresi | Ortalama Doğrusal Değer | Ortalama Alternatif Değer | Göreli Değişim |
|---:|---:|---:|---:|
| 0,5 | 0,130679 | 0,172492 | +%32,00 |
| 1,0 | 0,130679 | 0,130679 | %0,00 |
| 1,5 | 0,130679 | 0,105432 | −%19,32 |
| 2,0 | 0,130679 | 0,088589 | −%32,21 |
| 3,0 | 0,130679 | 0,067544 | −%48,31 |
| 4,0 | 0,130679 | 0,054929 | −%57,97 |

Şekil parametresinin artmasıyla alternatif modelin ortalama çıktısının azaldığı gözlenmiştir.

Bu sonuç modelin matematiksel yapısıyla uyumludur.

Şekil parametresi 1 olduğunda doğrusal modelle tam eşdeğerlik sağlanmıştır.

## 12. Yarıçap Duyarlılığı

| Sentetik Yarıçap | Doğrusal Model Ortalaması | Alternatif Model Ortalaması |
|---:|---:|---:|
| 100 | 0,046370 | 0,037272 |
| 200 | 0,088525 | 0,070256 |
| 300 | 0,130679 | 0,103268 |
| 400 | 0,172834 | 0,136286 |
| 500 | 0,214988 | 0,169305 |

Alternatif model ortalamaları altı farklı şekil parametresi üzerinden hesaplanmıştır.

Belirlenen örnekleme aralığında yarıçap parametresi arttıkça her iki modelin ortalama değerleri yükselmiştir.

Bu artış matematiksel modelin özelliklerini göstermekte olup gerçek afetlerin yayılım mesafelerini temsil etmemektedir.

## 13. Matematiksel Doğrulama Sonuçları

| Doğrulama | Başarılı | Başarısız |
|---|---:|---:|
| Doğrusal model eşdeğerliği | 105 | 0 |
| Şekil parametresi monotonluğu | 105 | 0 |
| Yarıçap parametresi monotonluğu | 126 | 0 |

Toplam 630 değerlendirme durumunun tamamı doğrulama kontrollerinden geçmiştir.

En yüksek formül hatası sıfır olarak hesaplanmıştır.

38.430 örnek kaydının oluşturulmasında herhangi bir doğrulama hatası gözlenmemiştir.

Bu kontroller deneysel değerlendirme kayıtlarıdır ve Pytest test sayısına eklenmemiştir.

## 14. Bilimsel Görselleştirmeler

Deney sonuçlarının değerlendirilmesi amacıyla sekiz yeni grafik oluşturulmuştur. Grafikler 300 DPI çözünürlükte kaydedilmiştir.

### Şekil 1 — Matematiksel Model Profilleri

![Model Profiles](m3_1_results/figures/01_model_profiles.png)

### Şekil 2 — Şekil Parametresi Duyarlılığı

![Shape Sensitivity](m3_1_results/figures/02_shape_sensitivity.png)

### Şekil 3 — Yarıçap Parametresi Duyarlılığı

![Radius Sensitivity](m3_1_results/figures/03_radius_sensitivity.png)

### Şekil 4 — Birleşik Parametre Duyarlılığı

![Parameter Heatmap](m3_1_results/figures/04_parameter_heatmap.png)

### Şekil 5 — Göreli Model Farkları

![Relative Change](m3_1_results/figures/05_relative_change.png)

### Şekil 6 — Zamansal Model Karşılaştırması

![Temporal Comparison](m3_1_results/figures/06_temporal_comparison.png)

### Şekil 7 — Mutlak Fark Dağılımı

![Absolute Difference](m3_1_results/figures/07_absolute_difference.png)

### Şekil 8 — Matematiksel Doğrulama Özeti

![Validation Summary](m3_1_results/figures/08_validation_summary.png)

## 15. Yazılım Testlerinin Gelişimi

| Aşama | Yeni Test | Toplam Başarılı Test |
|---|---:|---:|
| M2.4 | — | 708 |
| M3.1.1 | 74 | 782 |
| M3.1.2 | 37 | 819 |
| M3.1.3 | 75 | 894 |
| M3.1.4 | 0 | 894 |
| M3.1.5 | 0 | 894 |

Bu aşamada toplam 186 yeni yazılım testi geliştirilmiştir.

Proje genelindeki 894 testin tamamı başarılı olmuştur.

## 16. Bilimsel Bulgular

Alternatif model, doğrusal modelin daha genel bir matematiksel biçim altında ifade edilebildiğini göstermektedir.

Şekil parametresinin değişmesi model çıktılarını sistematik olarak etkilemektedir.

Yarıçap parametresinin değişimi, sabit örnekleme aralığındaki ortalama model değerlerini değiştirmektedir.

Model değerlendirme bileşeni, farklı sentetik senaryoların aynı yazılım altyapısı altında incelenebilmesini sağlamaktadır.

Elde edilen sonuçlar, model parametrelerinin seçiminin deneysel sonuçlar üzerindeki etkisinin açık biçimde değerlendirilmesi gerektiğini göstermektedir.

## 17. Sınırlılıklar

- Alternatif model fiziksel bir sel modeli değildir.
- Gerçek su seviyesi, yükseklik, yağış veya hidrolojik ölçüm verileri kullanılmamıştır.
- Sentetik yangın ve sel kategorileri aynı zamansal yoğunluk dizilerine sahiptir.
- Model parametreleri gerçek afet verileriyle kalibre edilmemiştir.
- Örnek değerlendirmeleri deterministiktir ve bağımsız istatistiksel deneyler değildir.
- Alternatif modelin ağ optimizasyonu ile doğrudan bütünleşmesi henüz test edilmemiştir.
- Araç hareketi ve gerçek zamanlı tahliye davranışı bu aşamada simüle edilmemiştir.
- Elde edilen sonuçlar gerçek afet ortamlarında güvenlik garantisi sağlamamaktadır.

## 18. Sonuç

M3.1 aşamasında alternatif matematiksel risk modeli geliştirilmiş, ek sentetik senaryolar tanımlanmış ve çoklu model değerlendirme bileşeni oluşturulmuştur.

30 farklı parametre kombinasyonu üzerinde gerçekleştirilen duyarlılık analizinde 630 zamansal durum ve 38.430 ikili örnek kaydı değerlendirilmiştir.

Tüm matematiksel doğrulama kontrolleri başarılı olmuştur.

Projenin toplam başarılı yazılım test sayısı 894'e ulaşmış ve sekiz yeni bilimsel grafik oluşturulmuştur.

M3.1 aşamasının matematiksel model geliştirme ve sentetik karşılaştırma kapsamı tamamlanmıştır. Ağ düzeyindeki bütünleşme ve dinamik karar politikasının daha kapsamlı değerlendirilmesi sonraki çalışmalar arasında yer almaktadır.