# M2.2 — Zamana Bağlı Sentetik Afet Simülasyonu Geliştirme Özeti

## Proje Başlığı

**Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu**

## 1. Aşamanın Amacı

Bu aşamanın temel amacı, M2.1 kapsamında geliştirilen mekânsal risk modeline zaman boyutu kazandırmak ve yol ağındaki sentetik risklerin farklı simülasyon adımlarında otomatik olarak güncellenmesini sağlamaktır.

Geliştirilen sistemin değişen risk koşulları altında matematiksel kısıtları koruması ve optimizasyon algoritmalarının doğru sonuçlar üretmeye devam etmesi hedeflenmiştir.

## 2. Geliştirilen Bileşenler

| Dosya | Görevi |
|---|---|
| configs/fire_scenarios.json | Sentetik senaryo tanımları |
| src/scenario_timeline.py | Zaman adımlarının yönetilmesi |
| src/scenario_loader.py | Senaryoların okunması ve doğrulanması |
| src/simulation_engine.py | Zamana bağlı ağ durumlarının oluşturulması |
| experiments/simulation_demo.py | Zamansal simülasyonun deneysel doğrulanması |
| experiments/temporal_optimization_benchmark.py | Değişen ağ durumlarında algoritmaların karşılaştırılması |
| experiments/visualize_temporal_simulation.py | Deneysel sonuçların görselleştirilmesi |

## 3. Zamansal Simülasyon Modeli

Simülasyon, ayrık zaman adımları kullanılarak oluşturulmuştur.

t ∈ {0, 1, 2, ..., T}

Her zaman adımında senaryoya ait sentetik risk kaynağı şiddeti belirlenmektedir.

I(t) ∈ [0,1]

Kenarların zamana bağlı risk değerleri aşağıdaki model kullanılarak hesaplanmaktadır:

rₑ(t) = I(t) × max(0, 1 − δₑ / R)

Burada:

- t: Simülasyon zaman adımı
- I(t): Risk kaynağının zamana bağlı şiddeti
- δₑ: Risk kaynağı ile kenarın temsil noktası arasındaki mesafe
- R: Sabit sentetik etki yarıçapı
- rₑ(t): Kenarın t anındaki sentetik risk değeri

Bu aşamada zamanın etkisini ayrı olarak değerlendirmek amacıyla etki yarıçapı sabit tutulmuş, risk kaynağının şiddeti değiştirilmiştir.

## 4. Sentetik Senaryo Tasarımı

Farklı zamansal değişim davranışlarını değerlendirmek amacıyla üç sentetik senaryo oluşturulmuştur.

### 4.1. Artan Risk Senaryosu (Increasing)

Risk kaynağı şiddetinin zamanla monoton olarak arttığı deneysel senaryodur.

Şiddet değerleri:

0,0 — 0,2 — 0,4 — 0,6 — 0,8 — 0,9 — 1,0

### 4.2. İyileşme Senaryosu (Recovery)

Risk kaynağı şiddetinin önce arttığı, daha sonra azalarak sıfıra ulaştığı senaryodur.

Şiddet değerleri:

0,1 — 0,4 — 0,7 — 1,0 — 0,6 — 0,3 — 0,0

### 4.3. Dalgalanan Risk Senaryosu (Fluctuating)

Risk kaynağı şiddetinin farklı zaman adımlarında artıp azaldığı senaryodur.

Şiddet değerleri:

0,2 — 0,8 — 0,3 — 1,0 — 0,5 — 0,9 — 0,1

### 4.4. Senaryo Özellikleri

| Senaryo | Zaman adımı | Ortalama şiddet |
|---|---:|---:|
| Increasing | 7 | 0,557143 |
| Recovery | 7 | 0,442857 |
| Fluctuating | 7 | 0,542857 |
| Toplam | 21 | — |

Senaryolar JSON formatında saklanmaktadır. Böylece Python kaynak kodu değiştirilmeden yeni deneysel senaryolar tanımlanabilmektedir.

## 5. Zamansal Simülasyon Motoru

Her zaman adımında aşağıdaki işlemler gerçekleştirilmektedir:

1. Senaryoya ait şiddet değerinin alınması.
2. Mekânsal risk değerlerinin hesaplanması.
3. Kenar maliyetlerinin güncellenmesi.
4. Maksimum risk ve yol kullanılabilirliği kısıtlarının değerlendirilmesi.
5. Yeni ağ durumunun oluşturulması.
6. İstatistiksel sonuçların kaydedilmesi.

Her ağ durumu temel yol ağı üzerinden bağımsız olarak oluşturulmaktadır.

Bu yaklaşım sayesinde önceki zaman adımlarındaki risk değerlerinin sonraki durumlara hatalı şekilde aktarılması önlenmektedir.

## 6. Sentetik Ağ Üzerinde Simülasyon Deneyi

### 6.1. Deney Tasarımı

- Ağ türü: Düzenli sentetik graf
- Düğüm sayısı: 100
- Yönlü kenar sayısı: 360
- Sentetik etki yarıçapı: 300 metre
- Senaryo sayısı: 3
- Senaryo başına zaman adımı: 7
- Toplam ağ durumu: 21
- Hesaplanan toplam kenar risk değeri: 7560

### 6.2. Simülasyon Sonuçları

| Senaryo | Maksimum etkilenen kenar | Maksimum uygun olmayan kenar | Maksimum ortalama risk |
|---|---:|---:|---:|
| Increasing | 104 | 8 | 0,084208 |
| Recovery | 104 | 8 | 0,084208 |
| Fluctuating | 104 | 8 | 0,084208 |

Üç senaryoda da maksimum şiddet değeri 1 olduğundan ve aynı mekânsal parametreler kullanıldığından maksimum risk sonuçları eşit çıkmıştır.

Senaryolar arasındaki temel farklılık, risk değerlerinin zaman içerisindeki değişim biçimidir.

### 6.3. Ağ Durumu Oluşturma Performansı

| Senaryo | Ortalama oluşturma süresi |
|---|---:|
| Increasing | 8,532543 ms |
| Recovery | 7,582314 ms |
| Fluctuating | 6,871157 ms |

Bu süreler mevcut deney koşullarına ait ölçümlerdir ve tek başına gerçek zamanlı çalışma garantisi oluşturmamaktadır.

## 7. Zamana Bağlı Optimizasyon Deneyi

### 7.1. Deney Tasarımı

- Senaryo sayısı: 3
- Toplam ağ durumu: 21
- Her ağ durumu için başlangıç-hedef çifti: 10
- Rastgelelik tohumu: 42
- Toplam optimizasyon durumu: 210
- Karşılaştırılan algoritma sayısı: 3
- Ölçülen toplam arama işlemi: 630
- Referans algoritma: NetworkX Dijkstra

### 7.2. Doğrulama Sonuçları

| Ölçüt | Sonuç |
|---|---:|
| Başarılı arama işlemi | 630/630 |
| Referans çözümlerle uyum | %100 |
| Maksimum amaç fonksiyonu hatası | 0,0 |
| Kısıt ihlali | 0 |
| Ulaşılamayan başlangıç-hedef çifti | 0 |
| Temel ağın korunması | Başarılı |

Değişen risk koşulları altında üç algoritmanın da test edilen optimizasyon durumlarında referans algoritmayla aynı amaç fonksiyonu değerlerini ürettiği doğrulanmıştır.

## 8. Kenar Uygunluğu Değişimlerinin Analizi

| Senaryo | Yeni uygun olmayan kenar olayları | Yeniden uygun hâle gelen kenar olayları |
|---|---:|---:|
| Increasing | 8 | 0 |
| Recovery | 8 | 8 |
| Fluctuating | 8 | 8 |
| Toplam | 24 | 16 |

Bu değerler benzersiz kenar sayılarını değil, ardışık zaman adımları arasındaki uygunluk değişimi olaylarını ifade etmektedir.

Risk değerlerinin azalması durumunda daha önce risk kısıtı nedeniyle uygun olmayan kenarların yeniden optimizasyon için uygun hâle gelebildiği doğrulanmıştır.

## 9. Rota Değişimlerinin Analizi

Dijkstra algoritması için gözlemlenen rota değişimleri:

| Senaryo | Rota değişim sayısı |
|---|---:|
| Increasing | 6 |
| Recovery | 7 |
| Fluctuating | 2 |
| Toplam | 15 |

Her algoritma için ardışık ağ durumları arasında toplam 180 rota karşılaştırması gerçekleştirilmiştir.

Her üç algoritmada da 15 rota değişimi gözlemlenmiştir.

Rota değişim oranı:

15 / 180 × 100 = %8,33

Bu sonuç, ağ durumunun değişmesinin her zaman optimal rotanın değişmesini gerektirmediğini göstermektedir.

Ancak gözlemlenen rota değişimleri henüz dinamik yeniden planlama kararlarını temsil etmemektedir. Eşit maliyetli alternatif rotalar da rota değişimine neden olabilmektedir.

## 10. Algoritma Performanslarının Karşılaştırılması

| Algoritma | Ortalama çalışma süresi (ms) | Ortalama genişletilen düğüm | Ortalama incelenen kenar |
|---|---:|---:|---:|
| Dijkstra | 1,003620 | 54,7286 | 197,2476 |
| Orijinal A* | 2,044509 | 16,8714 | 60,10 |
| Önbellek destekli A* | 1,354401 | 16,8714 | 60,10 |

Ek deneysel bulgular:

- A* ile genişletilen düğüm sayısındaki azalma: %69,17
- İncelenen kenar sayısındaki azalma: %69,53
- Önbellekleme ile A* çalışma süresindeki azalma: %33,75
- Önbellekleme ile elde edilen hızlanma: yaklaşık 1,51 kat
- Her algoritmanın başarılı çözüm sayısı: 210/210

Önbellekleme yönteminin zamana bağlı risk koşullarında da A* algoritmasının performansını iyileştirdiği gözlemlenmiştir.

Dijkstra algoritması ise mevcut deney koşullarında ortalama çalışma süresi bakımından en hızlı algoritma olmuştur.

## 11. Otomatik Test Sonuçları

| Test grubu | Başarılı test sayısı |
|---|---:|
| Birinci hafta testleri | 243 |
| M2.1 — Risk modelleme testleri | 88 |
| Zaman çizelgesi testleri | 31 |
| Senaryo yükleme testleri | 39 |
| Simülasyon motoru testleri | 33 |
| Toplam | 434 |

Başarısız test sayısı: 0

M2.2 aşamasında toplam 103 yeni otomatik test geliştirilmiştir.

## 12. Oluşturulan Grafikler

Grafik dizini: reports/figures/m2_2/

| Dosya | Açıklama |
|---|---|
| 01_scenario_intensity.png | Senaryo şiddetlerinin zamansal değişimi |
| 02_temporal_mean_risk.png | Ortalama riskin zamansal değişimi |
| 03_network_impact.png | Risklerin ağ üzerindeki etkisi |
| 04_feasibility_transitions.png | Kenar uygunluğu değişim olayları |
| 05_temporal_path_changes.png | Optimal rota değişimleri |
| 06_algorithm_runtime.png | Algoritmaların çalışma süreleri |
| 07_expanded_nodes.png | Genişletilen düğüm sayılarının karşılaştırılması |

## 13. Bilimsel Bulgular

Geliştirilen zamansal simülasyon motoru, sentetik risk değerlerini farklı zaman adımlarında otomatik olarak hesaplayabilmekte ve yol ağının maliyetlerini güncelleyebilmektedir.

Her ağ durumunun bağımsız olarak oluşturulması sayesinde risklerin azalması durumunda kenarların yeniden kullanılabilir olması sağlanmıştır.

Optimizasyon motorunun değişen sentetik maliyetler ve risk kısıtları altında matematiksel doğruluğunu koruduğu, gerçekleştirilen deneylerle doğrulanmıştır.

Ayrıca her ağ değişikliğinin rota değişikliğiyle sonuçlanmadığı gözlemlenmiştir. Bu bulgu, sonraki aşamada geliştirilecek yeniden planlama politikasının değerlendirilmesi için temel oluşturmaktadır.

## 14. Mevcut Sınırlılıklar

- Kullanılan senaryolar tamamen sentetiktir.
- Fiziksel yangın yayılımı modellenmemektedir.
- Etki yarıçapı bu aşamada sabit tutulmuştur.
- Zaman adımları gerçek dakika veya saniye değerlerini temsil etmemektedir.
- Zamansal optimizasyon deneyleri sentetik graf üzerinde gerçekleştirilmiştir.
- Deneylerde ulaşılamayan başlangıç-hedef çifti oluşmamıştır.
- Araç hareketi henüz simüle edilmemektedir.
- Dinamik yeniden planlama karar mekanizması henüz geliştirilmemiştir.
- Performans ölçümleri her deney durumu için tek çalıştırmaya dayanmaktadır.
- Sistem gerçek afet koşullarında kullanım amacıyla doğrulanmamıştır.

## 15. Aşamanın Durumu

M2.2 — Zamana Bağlı Sentetik Afet Simülasyonu: TAMAMLANDI

Senaryo yönetimi, zamansal simülasyon, risk modelleme entegrasyonu, optimizasyon doğrulaması ve deneysel görselleştirme çalışmaları başarıyla tamamlanmıştır.

## 16. Sonraki Geliştirme Aşaması

M2.3 — Dinamik Yeniden Planlama (Dynamic Replanning)

Bir sonraki aşamada mevcut optimizasyon motorunun üzerine, değişen ağ durumlarını değerlendiren ve yeniden planlama kararları üreten deneysel bir mekanizma geliştirilecektir.

Bu mekanizmanın farklı sentetik koşullar altında doğruluğu, hesaplama maliyeti ve rota değişim davranışı değerlendirilecektir.

Geliştirilen sistem akademik araştırma ve simülasyon amaçlıdır; gerçek acil durumlarda tahliye yönlendirmesi amacıyla kullanılmamalıdır.