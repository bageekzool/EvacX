# M2.1 — Risk Modelleme Aşaması Geliştirme Özeti

## Proje Başlığı

**Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu**

## 1. Aşamanın Amacı

Bu aşamanın amacı, birinci haftada geliştirilen rota optimizasyonu motoruna sentetik risk modelleme yeteneği kazandırmaktır.

Yol ağındaki kenarlara mekânsal risk değerleri atanması, bu değerlere bağlı olarak kenar maliyetlerinin güncellenmesi ve matematiksel kısıtların yeniden değerlendirilmesi hedeflenmiştir.

## 2. Geliştirilen Bileşenler

| Dosya | Görevi |
|---|---|
| src/risk_model.py | Matematiksel risk değerlerinin hesaplanması |
| src/risk_assignment.py | Kenar maliyetlerinin ve kısıtlarının güncellenmesi |
| src/spatial_risk.py | Risk değerlerinin mekânsal olarak kenarlara atanması |
| experiments/risk_assignment_demo.py | Risk modeli ve optimizasyon motoru entegrasyonu |
| experiments/spatial_risk_demo.py | Sentetik yol ağı üzerinde mekânsal doğrulama |
| experiments/risk_model_benchmark.py | Gerçek yol ağı üzerinde deneysel değerlendirme |
| experiments/visualize_risk_model.py | Deneysel sonuçların görselleştirilmesi |

## 3. Matematiksel Risk Modeli

Sentetik risk değerlerinin hesaplanmasında doğrusal mekânsal azalma modeli kullanılmıştır.

rₑ(t) = I(t) × max(0, 1 − δₑ / R(t))

Burada:

- rₑ(t): Kenarın t anındaki sentetik risk değeri
- I(t): Risk kaynağının şiddeti
- δₑ: Kenarın temsil noktası ile risk kaynağı arasındaki mesafe
- R(t): Sentetik etki yarıçapı
- t: Simülasyon zaman adımı

Risk değerleri [0,1] aralığında tutulmaktadır.

Birden fazla risk kaynağı bulunması durumunda maksimum değer birleştirme yöntemi kullanılmaktadır.

rₑ = max(rₑ₁, rₑ₂, ..., rₑₘ)

Bu yöntem, risk kaynaklarının fiziksel etkileşimlerini temsil etmemektedir.

## 4. Mekânsal Risk Atama Yöntemi

Her kenar için başlangıç ve bitiş düğümlerinin koordinatları kullanılarak yaklaşık bir orta nokta hesaplanmıştır.

Risk kaynağı ile bu nokta arasındaki mesafe Haversine yöntemi kullanılarak belirlenmiştir.

Tekrarlanan hesaplamaları azaltmak amacıyla kenarların orta noktaları önbelleğe alınmıştır.

Gerçek yol ağı üzerinde:

- Önbelleğe alınan düğüm sayısı: 784
- Önbelleğe alınan kenar sayısı: 2134
- Mesafe hesaplama yöntemi: Haversine
- Kenar temsil yöntemi: Uç noktaların orta noktası
- Risk birleştirme yöntemi: Maksimum değer

## 5. Matematiksel Optimizasyon Modeli ile Entegrasyon

Risk değerleri değiştiğinde kenar maliyetleri aşağıdaki fonksiyon kullanılarak yeniden hesaplanmaktadır:

cₑ(t) = (dₑ / D_ref) × (α + β × rₑ(t))

Kullanılan deneysel parametreler:

- Mesafe ağırlığı: 0,4
- Risk ağırlığı: 0,6
- Referans mesafe: 100 metre
- Maksimum sentetik kenar riski: 0,8

Kenarların kullanılabilirliği ve maksimum risk kısıtı dikkate alınarak optimizasyon için uygun kenarlar belirlenmektedir.

Her deneysel ağ durumu, temel yol ağı üzerinden bağımsız olarak oluşturulmaktadır. Böylece orijinal ağın yapısı ve özellikleri korunmaktadır.

## 6. Sentetik Ağ Üzerinde Entegrasyon Deneyi

Beş düğüm ve beş yönlü kenardan oluşan sentetik bir ağ kullanılmıştır.

Başlangıç koşullarında:

- Seçilen rota: S → A → Q
- Toplam mesafe: 200 metre
- Amaç fonksiyonu değeri: 0,80

Risk değerleri güncellendikten sonra:

- Seçilen rota: S → B → C → Q
- Toplam mesafe: 300 metre
- Amaç fonksiyonu değeri: 1,38

Güncellenmiş risk koşullarında ilk rotanın amaç fonksiyonu değeri 1,64, ikinci rotanın değeri ise 1,38 olarak hesaplanmıştır.

İkinci rota, aynı deneysel koşullar altında amaç fonksiyonu değerini yaklaşık %15,85 oranında azaltmıştır.

Bu deney, optimizasyon motorunun yalnızca mesafeyi değil, sentetik risk değerlerini de dikkate aldığını göstermektedir.

## 7. Sentetik Mekânsal Ağ Deneyi

Mekânsal risk modelini değerlendirmek amacıyla 100 düğüm ve 360 yönlü kenardan oluşan düzenli bir sentetik ağ kullanılmıştır.

| Etki yarıçapı | Etkilenen kenar | Uygun olmayan kenar | Ortalama risk |
|---:|---:|---:|---:|
| 100 m | 8 | 0 | 0,009867 |
| 200 m | 32 | 0 | 0,036552 |
| 300 m | 104 | 8 | 0,084208 |
| 400 m | 160 | 8 | 0,150741 |
| 500 m | 240 | 8 | 0,235216 |

Etki yarıçapının artmasıyla etkilenen kenar sayısının ve ortalama risk değerinin azalmadığı doğrulanmıştır.

## 8. Gerçek Yol Ağı Üzerinde Deneysel Değerlendirme

### 8.1. Deney Tasarımı

- Yol ağı düğüm sayısı: 784
- Yönlü kenar sayısı: 2134
- Risk senaryosu sayısı: 5
- Senaryo başına başlangıç-hedef düğüm çifti: 30
- Toplam optimizasyon durumu: 150
- Karşılaştırılan algoritma sayısı: 3
- Toplam ölçülen arama işlemi: 450
- Referans algoritma: NetworkX Dijkstra

Tüm senaryolarda aynı başlangıç-hedef düğüm çiftleri kullanılmıştır.

### 8.2. Risk Senaryolarının Sonuçları

| Yarıçap | Etkilenen kenar | Uygun olmayan kenar | Ortalama risk | Ulaşılabilir çift |
|---:|---:|---:|---:|---:|
| 0 m | 0 | 0 | 0,000000 | 30/30 |
| 100 m | 8 | 0 | 0,000954 | 30/30 |
| 250 m | 102 | 2 | 0,013878 | 30/30 |
| 500 m | 491 | 8 | 0,071642 | 30/30 |
| 750 m | 1099 | 31 | 0,170421 | 30/30 |

750 metrelik sentetik etki yarıçapında yol ağındaki kenarların yaklaşık %51,50'si etkilenmiştir.

### 8.3. Algoritma Performansları

| Algoritma | Ortalama süre (ms) | Genişletilen düğüm | İncelenen kenar |
|---|---:|---:|---:|
| Dijkstra | 6,579927 | 363,6267 | 999,4333 |
| Orijinal A* | 13,374967 | 113,3867 | 312,7600 |
| Önbellek destekli A* | 9,217607 | 113,3867 | 312,7600 |

### 8.4. Ek Deneysel Bulgular

- A* ile genişletilen düğüm sayısındaki azalma: %68,82
- İncelenen kenar sayısındaki azalma: %68,71
- Önbellekleme sonucunda A* çalışma süresindeki azalma: %31,08
- Önbellekleme ile elde edilen hızlanma: 1,451 kat
- Referans çözümlerle uyum: %100
- Maksimum amaç fonksiyonu hatası: 0,0
- Kısıt ihlali: 0
- Temel ağın korunması: Başarılı

Dijkstra algoritması mevcut deney koşullarında ortalama çalışma süresi bakımından en hızlı algoritma olmuştur.

## 9. Otomatik Test Sonuçları

| Test grubu | Başarılı test sayısı |
|---|---:|
| Birinci hafta testleri | 243 |
| Risk modeli | 38 |
| Risk atama ve maliyet güncelleme | 25 |
| Mekânsal risk modeli | 25 |
| **Toplam** | **331** |

Başarısız test sayısı: 0

M2.1 kapsamında toplam 88 yeni otomatik test geliştirilmiştir.

## 10. Oluşturulan Grafikler

Grafik dizini: reports/figures/m2_1/

| Dosya | Açıklama |
|---|---|
| 01_risk_impact.png | Sentetik risklerin yol ağı üzerindeki etkisi |
| 02_risk_intensity.png | Ortalama ve maksimum risk değerleri |
| 03_reachability.png | Risk koşullarında düğüm çiftlerinin ulaşılabilirliği |
| 04_processing_performance.png | Risk hesaplama ve ağ güncelleme süreleri |
| 05_algorithm_runtime.png | Algoritmaların çalışma süreleri |

## 11. Bilimsel Bulgular

Geliştirilen risk modelleme bileşenleri, yol ağı üzerindeki sentetik risklerin otomatik olarak hesaplanmasını ve kenar maliyetlerinin güncellenmesini sağlamaktadır.

Değişen risk koşullarına rağmen üç optimizasyon algoritmasının da referans algoritmayla aynı amaç fonksiyonu değerlerini ürettiği doğrulanmıştır.

Coğrafi önbellekleme yöntemi, değişen maliyet koşullarında da A* algoritmasının çalışma süresini azaltmıştır.

## 12. Sınırlılıklar

- Risk değerleri sentetik olarak üretilmektedir.
- Kullanılan risk modeli fiziksel bir afet yayılım modeli değildir.
- Kenarların tamamı yerine yaklaşık orta noktaları kullanılmaktadır.
- Paralel kenarların farklı geometrik şekilleri mevcut risk atama yönteminde dikkate alınmamaktadır.
- Gerçek yol ağı deneylerinde ulaşılamayan başlangıç-hedef çifti oluşmamıştır.
- Performans ölçümleri her algoritma ve deney durumu için tek çalıştırmaya dayanmaktadır.
- Zamana bağlı afet simülasyonu henüz geliştirilmemiştir.
- Sistem gerçek acil durumlarda kullanım amacıyla doğrulanmamıştır.

## 13. Aşamanın Durumu

M2.1 — Risk Modelleme: TAMAMLANDI

Geliştirilen bileşenler matematiksel doğrulama, otomatik testler ve deneysel değerlendirmelerden başarıyla geçmiştir.

## 14. Sonraki Geliştirme Aşaması

M2.2 — Sentetik Yangın Senaryosu Simülasyonu

Bir sonraki aşamada risk modeline zaman boyutu eklenerek farklı simülasyon adımlarında değişen sentetik risk durumlarının üretilmesi hedeflenmektedir.

Bu sistem akademik araştırma ve simülasyon amaçlıdır.