# 1. Hafta Geliştirme Özeti

## Proje Başlığı

**Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu**

## 1. Birinci Haftanın Amacı

Birinci haftanın temel amacı, tekrar üretilebilir bir geliştirme ortamı oluşturmak, gerçek bir şehre ait yönlü yol ağını hazırlamak, optimizasyon probleminin matematiksel modelini oluşturmak ve rota optimizasyonu algoritmalarını bağımsız olarak geliştirerek doğrulamaktır.

## 2. Geliştirme Ortamı ve Kullanılan Teknolojiler

- İşletim sistemi: Windows
- Programlama dili: Python 3.11.9
- Geliştirme ortamı: Visual Studio Code
- Terminal: PowerShell
- Sürüm kontrol sistemi: Git
- OSMnx
- NetworkX
- NumPy
- Pandas
- Matplotlib
- Pytest

## 3. Gerçek Yol Ağı

Proje kapsamında Kırşehir şehir merkezine ait gerçek yol ağı kullanılmıştır. Yol ağı verileri OpenStreetMap üzerinden elde edilmiştir.

**Yol ağının özellikleri:**

- Şehir: Kırşehir, Türkiye
- Veri kaynağı: OpenStreetMap
- Düğüm sayısı: 784
- Yönlü kenar sayısı: 2134
- En büyük güçlü bağlı bileşen: 770 düğüm
- Geçersiz kenar uzunluğu sayısı: 0
- Ek paralel kenar sayısı: 7
- Graf türü: MultiDiGraph (Yönlü Çoklu Graf)

Hazırlanan yol ağı, GraphML formatında yerel olarak saklanmaktadır.

## 4. Matematiksel Optimizasyon Modeli

Projenin matematiksel modeli, yol uzunluğunu ve afet kaynaklı sentetik riskleri birlikte değerlendirerek toplam rota maliyetini en aza indirmek amacıyla oluşturulmuştur.

### 4.1. Optimizasyon Probleminin Sınıflandırılması

- İkili tamsayılı doğrusal programlama (BILP)
- Kısıtlamalı optimizasyon
- Çok değişkenli optimizasyon
- Minimizasyon problemi

### 4.2. Amaç Fonksiyonu

Minimize Z(t) = Σ[cₑ(t) × xₑ]

Her bir kenarın maliyeti aşağıdaki denklem kullanılarak hesaplanmaktadır:

cₑ(t) = (dₑ / D_ref) × (α + β × rₑ(t))

Burada:

- dₑ: Kenarın metre cinsinden uzunluğu
- D_ref: Normalizasyon için kullanılan referans mesafe
- rₑ(t): Kenarın t anındaki sentetik risk değeri
- α: Mesafe ağırlığı
- β: Risk ağırlığı
- xₑ: Kenarın seçilip seçilmediğini belirleyen ikili karar değişkeni
- cₑ(t): Kenarın t anındaki toplam maliyeti
- Z(t): Seçilen rotanın toplam amaç fonksiyonu değeri

### 4.3. Varsayılan Deneysel Parametreler

| Parametre | Değer |
|---|---:|
| Mesafe ağırlığı (α) | 0,4 |
| Risk ağırlığı (β) | 0,6 |
| Referans mesafe | 100 metre |
| İzin verilen maksimum sentetik kenar riski | 0,8 |

Mesafe ve risk ağırlıklarının toplamı 1'e eşittir.

### 4.4. Matematiksel Kısıtlar

- Akış korunumu kısıtı
- Yol kullanılabilirliği kısıtı
- Maksimum sentetik risk kısıtı
- İkili karar değişkeni kısıtı
- Yol ağındaki yönlere uyma koşulu

Bu kısıtlar, oluşturulan rotanın matematiksel model kapsamında geçerli ve kullanılabilir olmasını sağlamak amacıyla uygulanmaktadır.

## 5. Geliştirilen Rota Optimizasyonu Algoritmaları

### 5.1. Dijkstra Algoritması

Öncelik kuyruğu kullanılarak bağımsız bir Dijkstra algoritması geliştirilmiştir.

Geliştirilen algoritma aşağıdaki durumları desteklemektedir:

- Negatif olmayan kenar maliyetleri
- Yönlü yol ağları
- Paralel kenarlar
- Kullanıma kapalı yollar
- Sıfır maliyetli kenarlar
- Ulaşılamayan hedef düğümler

### 5.2. Orijinal A* Algoritması

A* algoritması bağımsız olarak geliştirilmiş ve aşağıdaki değerlendirme fonksiyonu kullanılmıştır:

f(n) = g(n) + h(n)

Burada g(n), başlangıç düğümünden mevcut düğüme kadar olan gerçek maliyeti; h(n) ise hedef düğüme ulaşmak için kalan tahmini maliyeti ifade etmektedir.

Coğrafi sezgisel fonksiyon, kullanılabilir kenarların maliyetlerinden elde edilen bir alt sınır katsayısı kullanılarak ölçeklendirilmiştir.

### 5.3. Önbellek Destekli A* Algoritması (Cached A*)

A* algoritmasının çalışma performansını artırmak amacıyla coğrafi ön işleme ve önbellekleme yöntemleri uygulanmıştır.

Düğümler arasındaki sabit coğrafi mesafeler önceden hesaplanarak saklanmaktadır. Böylece her arama işleminde aynı mesafelerin tekrar hesaplanması önlenmektedir.

Sezgisel fonksiyon katsayısı ise güncel kenar maliyetleri ve yol kullanılabilirliği dikkate alınarak yeniden hesaplanmaktadır.

## 6. Temel Performans Karşılaştırması (Baseline Benchmark)

Dijkstra ve A* algoritmaları, Kırşehir'in gerçek yol ağı üzerinde karşılaştırılmıştır. Elde edilen sonuçların doğruluğu, NetworkX kütüphanesinin Dijkstra algoritması kullanılarak kontrol edilmiştir.

### 6.1. Deney Tasarımı

- Başlangıç-hedef düğüm çifti sayısı: 100
- Rastgelelik tohumu (Random Seed): 42
- Algoritma başına tekrar sayısı: 5
- Ölçülen toplam arama işlemi: 1000
- Referans algoritma: NetworkX Dijkstra

### 6.2. Deney Sonuçları

| Değerlendirme ölçütü | Sonuç |
|---|---:|
| Dijkstra başarılı çözüm sayısı | 100/100 |
| A* başarılı çözüm sayısı | 100/100 |
| Her iki algoritmanın optimal çözüm sayısı | 100/100 |
| Kısıt ihlali sayısı | 0 |
| Maksimum amaç fonksiyonu farkı | 0 |

### 6.3. Ortalama Genişletilen Düğüm Sayısı

| Algoritma | Ortalama düğüm sayısı |
|---|---:|
| Dijkstra | 371,42 |
| A* | 95,06 |

A* algoritması, Dijkstra algoritmasına kıyasla genişletilen düğüm sayısını %74,4063 oranında azaltmıştır.

## 7. Performans Analizi (Performance Profiling)

A* algoritmasının çalışma süresini etkileyen işlemleri belirlemek amacıyla ayrıntılı performans analizi gerçekleştirilmiştir.

### 7.1. Deney Tasarımı

- Deney sayısı: 30
- Her deney için tekrar sayısı: 5

### 7.2. Performans Analizi Sonuçları

| Ölçüt | Sonuç |
|---|---:|
| A* ortalama toplam çalışma süresi | 9,743060 ms |
| Sezgisel fonksiyon hazırlama süresi | 7,090667 ms |
| Diğer işlemlerin ortalama süresi | 2,610310 ms |
| Sezgisel fonksiyon hazırlığının ortalama süre içindeki payı | %73,277285 |

Gerçekleştirilen analiz sonucunda, A* algoritmasının çalışma süresindeki en büyük ölçülen maliyetin sezgisel fonksiyonun hazırlanmasından kaynaklandığı belirlenmiştir.

## 8. Coğrafi Önbellekleme Yönteminin Doğrulanması

Sezgisel fonksiyonun hazırlanması sırasında tekrar eden coğrafi mesafe hesaplamalarını azaltmak amacıyla Geographic Cache bileşeni geliştirilmiştir.

### 8.1. Doğrulama Sonuçları

- Önbelleğe alınan düğüm sayısı: 784
- Önbelleğe alınan kenar sayısı: 2134
- Test edilen hedef düğüm sayısı: 10
- Kontrol edilen sezgisel fonksiyon değeri: 7840
- Maksimum sezgisel fonksiyon farkı: 0,0

### 8.2. Hazırlık Sürelerinin Karşılaştırılması

| Yöntem | Medyan hazırlık süresi |
|---|---:|
| Orijinal sezgisel fonksiyon | 9,5082 ms |
| Önbellek destekli sezgisel fonksiyon | 4,5601 ms |

Önbellekleme yöntemi sayesinde sezgisel fonksiyonun hazırlanmasında 2,0851 kat hızlanma elde edilmiştir.

Kontrol edilen 7840 sezgisel fonksiyon değerinin tamamı orijinal yöntemle aynı sonucu vermiştir.

## 9. Üç Algoritmanın Nihai Performans Karşılaştırması

Dijkstra, orijinal A* ve önbellek destekli A* algoritmaları aynı deney koşulları altında karşılaştırılmıştır.

### 9.1. Deney Tasarımı

- Deney sayısı: 100
- Her algoritma için tekrar sayısı: 5
- Ölçülen toplam arama işlemi: 1500
- Dönüşümlü algoritma çalıştırma sırası
- Aynı başlangıç ve hedef düğüm çiftleri
- Aynı kenar maliyetleri ve ağ koşulları

### 9.2. Ortalama Çalışma Süreleri

| Algoritma | Ortalama çalışma süresi |
|---|---:|
| Dijkstra | 3,679667 ms |
| Orijinal A* | 7,677744 ms |
| Önbellek destekli A* | 4,912833 ms |

### 9.3. Medyan Çalışma Süreleri

| Algoritma | Medyan çalışma süresi |
|---|---:|
| Dijkstra | 3,741400 ms |
| Orijinal A* | 7,461200 ms |
| Önbellek destekli A* | 4,675250 ms |

### 9.4. Ortalama Genişletilen Düğüm Sayısı

| Algoritma | Düğüm sayısı |
|---|---:|
| Dijkstra | 371,42 |
| Orijinal A* | 95,06 |
| Önbellek destekli A* | 95,06 |

### 9.5. Ortalama İncelenen Kenar Sayısı

| Algoritma | Kenar sayısı |
|---|---:|
| Dijkstra | 1020,87 |
| Orijinal A* | 258,86 |
| Önbellek destekli A* | 258,86 |

### 9.6. Ek Deneysel Bulgular

| Değerlendirme ölçütü | Sonuç |
|---|---:|
| Önbellek ön işleme süresi | 5,443600 ms |
| A* algoritmasındaki hızlanma | 1,562794 kat |
| A* çalışma süresindeki azalma | %36,0120 |
| Önbellek destekli A*'ın orijinal A*'dan hızlı olduğu deneyler | 100/100 |
| Önbellek destekli A*'ın Dijkstra'dan hızlı olduğu deneyler | 15/100 |
| Amaç fonksiyonu değerlerinin uyumu | %100 |
| Kısıt ihlali sayısı | 0 |
| Maksimum amaç fonksiyonu farkı | 0,0 |

## 10. Otomatik Test Sonuçları

Geliştirilen sistemin matematiksel ve yazılımsal doğruluğunu kontrol etmek amacıyla farklı bileşenlere yönelik otomatik testler gerçekleştirilmiştir.

| Test grubu | Başarılı test sayısı |
|---|---:|
| Geliştirme ortamı | 12 |
| Yol ağı | 13 |
| Matematiksel optimizasyon modeli | 44 |
| Matematiksel model ve graf entegrasyonu | 22 |
| Dijkstra algoritması | 49 |
| A* ve sezgisel fonksiyon | 73 |
| Coğrafi önbellekleme | 30 |
| **Toplam** | **243** |

- Başarılı test sayısı: 243
- Başarısız test sayısı: 0
- Test başarı oranı: %100

Bu oran, gerçekleştirilen otomatik testlerin başarı oranını ifade etmektedir.

## 11. Oluşturulan Grafikler

Deneysel sonuçların görsel olarak değerlendirilmesi amacıyla altı farklı grafik hazırlanmıştır.

Grafiklerin bulunduğu dizin:

`reports/figures/week1/`

| Dosya adı | Açıklama |
|---|---|
| 01_runtime_comparison.png | Ortalama çalışma sürelerinin karşılaştırılması |
| 02_expanded_nodes.png | Genişletilen düğüm sayılarının karşılaştırılması |
| 03_examined_edges.png | İncelenen kenar sayılarının karşılaştırılması |
| 04_astar_profiling.png | A* algoritmasının performans analizi |
| 05_runtime_distribution.png | Çalışma sürelerinin dağılımı |
| 06_test_results.png | Modüllere göre başarılı test sayıları |

Oluşturulan grafikler, proje raporunda ve sunumda deneysel sonuçların değerlendirilmesi amacıyla kullanılacaktır.

## 12. Bilimsel Bulgular ve Değerlendirme

Gerçekleştirilen deneylerde Dijkstra ve A* algoritmalarının optimal amaç fonksiyonu değerlerine ulaştığı gözlemlenmiştir.

A* algoritması, Dijkstra algoritmasına kıyasla genişletilen düğüm ve incelenen kenar sayılarını önemli ölçüde azaltmıştır.

Ancak orijinal A* algoritmasının sezgisel fonksiyon hazırlama maliyeti nedeniyle toplam çalışma süresinin daha yüksek olduğu belirlenmiştir.

Bu sorunu azaltmak amacıyla geliştirilen coğrafi önbellekleme yöntemi, test edilen amaç fonksiyonu değerlerini değiştirmeden A* algoritmasının çalışma süresini %36,0120 oranında azaltmıştır.

Yapılan iyileştirmeye rağmen Dijkstra algoritması, mevcut temel deney koşullarında ortalama çalışma süresi bakımından daha iyi performans göstermiştir.

Elde edilen sonuçlar kullanılan yol ağına, algoritmaların gerçekleştirim biçimine, donanım özelliklerine ve deney koşullarına özgüdür.

## 13. Mevcut Sınırlılıklar

- Gerçek yol ağı üzerinde gerçekleştirilen mevcut deneyler, sentetik risklerin sıfır olduğu başlangıç koşullarına dayanmaktadır.
- Başlangıç ve hedef düğüm çiftleri, yol ağının en büyük güçlü bağlı bileşeni içerisinden seçilmiştir.
- Dinamik afet simülasyonu henüz geliştirilmemiştir.
- Sentetik risk değerleri gerçek afet ölçümleriyle doğrulanmamıştır.
- Bağımsız bir tamsayılı doğrusal programlama (ILP) çözücüsü henüz değerlendirilmemiştir.
- Otomatik testlerin başarılı olması, sistemin gerçek afet koşullarında güvenli kullanım için onaylandığı anlamına gelmemektedir.

## 14. Birinci Hafta Tamamlanan Geliştirme Aşamaları

| Aşama | Açıklama | Durum |
|---|---|---|
| M1.1 | Geliştirme ortamının hazırlanması | Tamamlandı |
| M1.2 | Gerçek yol ağının hazırlanması | Tamamlandı |
| M1.3 | Matematiksel optimizasyon modelinin geliştirilmesi | Tamamlandı |
| M1.4 | Rota optimizasyonu motorunun geliştirilmesi ve değerlendirilmesi | Tamamlandı |

Birinci hafta sonunda projenin temel veri altyapısı, matematiksel optimizasyon modeli ve rota optimizasyonu motoru geliştirilmiş ve deneysel olarak doğrulanmıştır.

## 15. Sonraki Geliştirme Aşaması

İkinci hafta kapsamında aşağıdaki çalışmalar gerçekleştirilecektir:

- Sentetik risk modelinin geliştirilmesi
- Yangın senaryosu simülasyonunun geliştirilmesi
- Dinamik kenar maliyetlerinin hesaplanması ve güncellenmesi
- Dinamik rota yeniden planlama mekanizmasının geliştirilmesi
- Ön simülasyon deneylerinin gerçekleştirilmesi

Bu çalışmalar sonucunda mevcut statik rota optimizasyonu motorunun, zamanla değişen sentetik riskler ve yol kullanılabilirliği koşulları altında çalışabilen dinamik bir optimizasyon sistemine dönüştürülmesi hedeflenmektedir.

**Not:** Geliştirilen sistem akademik araştırma ve simülasyon amaçlıdır. Gerçek afet koşullarında acil durum navigasyonu veya tahliye yönlendirmesi amacıyla kullanılmak üzere doğrulanmamıştır.New-Item -ItemType Directory -Force .\docs\week1_results