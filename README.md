## EvacX - React ve FastAPI

### Projenin Amaci

EvacX, coklu afet senaryolarinda dinamik ve risk
duyarli optimizasyon modellerinin akademik olarak
incelenmesi icin gelistirilmistir.

### Kullanilan Teknolojiler

- Frontend: React, TypeScript, Vite
- Backend: Python, FastAPI, Uvicorn
- Harita: Leaflet, React Leaflet, OpenStreetMap
- Optimizasyon: Dijkstra, A*, Binary Integer Linear Programming
- Matematiksel dogrulama: SciPy / HiGHS, NetworkX
- Test: pytest, TypeScript, oxlint

### Kurulum

Python 3.11 ve uyumlu bir Node.js LTS surumu gereklidir.

Proje ana klasorunde:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-react.txt
npm.cmd --prefix frontend ci
```

### Backend Calistirma

Terminal 1:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### Frontend Calistirma

Terminal 2:

```powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Uygulama: http://127.0.0.1:5173

API dokumantasyonu: http://127.0.0.1:8000/docs

### Uygulama Modulleri

- Kirsehir: Kayitli cografi ag ve akademik senaryolar
- Dinamik Optimizasyon: 400 dugumlu sentetik deney agi
- Analizler: Algoritma, olcek ve MILP karsilastirmalari
- Senaryolar: Alti sentetik afet senaryosu
- Duyarlilik Analizi: Uc parametre, yedi deney

### Testler

```powershell
python -m pytest tests/ -q
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run lint
python -m pip check
```

### Veri Gereksinimleri

Cografi gosterim icin data/processed klasorundeki
GraphML dosyalari gereklidir. Bu dosyalar teslim
paketine dahil edilmelidir.

### Sinirlamalar

Risk verileri sentetiktir. Zaman adimlari gercek
zamanli afet tahmini degildir.

Uygulama akademik deney ve model dogrulama amaclidir.
Gercek afet kosullarinda dogrulanmamistir ve gercek
tahliye veya navigasyon hizmeti olarak kullanilamaz.

Onceki Streamlit arayuzu yedek olarak korunmustur.

---

# Afet Tahliye Optimizasyonu

## Proje Başlığı

Çoklu Afet Senaryolarında Dinamik ve Risk Duyarlı Araç Tahliye Rotası Optimizasyonu

## Project Title

Dynamic and Risk-Aware Vehicle Evacuation Route Optimization Under Multiple Disaster Scenarios

## Projenin Amacı

Bu proje, gerçek şehir yol ağları ve sentetik afet
senaryoları kullanılarak mesafe ve risk faktörlerinin
optimizasyon sonuçları üzerindeki etkisini incelemek
amacıyla geliştirilmiştir.

Çalışmada farklı optimizasyon yöntemleri karşılaştırılmış,
değişen risk koşulları altında dinamik karar politikaları
değerlendirilmiştir.

## Matematiksel Model

- 0-1 Tam Sayılı Doğrusal Programlama
- Ağırlıklı amaç fonksiyonu
- Mesafe ve risk tabanlı maliyet modeli
- Akış dengesi kısıtları
- Risk ve uygunluk kısıtları
- İkili karar değişkenleri

## Kullanılan Optimizasyon Yöntemleri

- Dijkstra
- A*
- Tam Sayılı Doğrusal Programlama (SciPy / HiGHS)

## Dinamik Karar Politikaları

- Always Best
- Threshold Based

## Sentetik Afet Senaryoları

Yangın ve sel için üç farklı senaryo tanımlanmıştır:

- Artan Risk
- İyileşen Risk
- Dalgalanan Risk

Toplam altı senaryo bulunmaktadır.

## Kullanılan Veri Setleri

| Veri seti | Düğüm | Kenar |
|---|---:|---:|
| Sentetik ağ | 400 | 1520 |
| Kırşehir V1 | 784 | 2134 |
| Kırşehir V2 | 3960 | 11271 |

Gerçek yol ağı verileri OpenStreetMap üzerinden
OSMnx kullanılarak elde edilmiştir.

Afet ve risk değerleri sentetik olarak üretilmiştir.

## Kullanılan Teknolojiler

- Python 3.11.9
- NetworkX
- OSMnx
- NumPy
- SciPy
- Pandas
- GeoPandas
- Matplotlib
- Plotly
- Folium
- Streamlit
- Pytest
- Git

## Proje Klasör Yapısı

    AfetTahliyeOptimizasyonu/
    ├── app/
    ├── configs/
    ├── data/
    │   ├── raw/
    │   ├── processed/
    │   └── scenarios/
    ├── docs/
    ├── experiments/
    ├── reports/
    ├── src/
    ├── tests/
    ├── requirements.txt
    └── README.md

## Kurulum

Windows PowerShell üzerinden:

    py -3.11 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m pip check

## Uygulamanın Çalıştırılması

    python -m streamlit run app/main.py --server.address localhost

Uygulama yerel tarayıcı üzerinden görüntülenebilir.

Harita altlıklarının görüntülenmesi internet bağlantısı
gerektirebilir. CARTO API anahtarı zorunlu değildir;
OpenStreetMap harita seçeneği kullanılabilir.

## Testlerin Çalıştırılması

    python -m pytest tests/ -q

Son doğrulamada 1280 otomatik test başarıyla tamamlanmıştır.

## Deneysel Çalışmalar

- Referans algoritma karşılaştırmaları
- Üç farklı problem ölçeğinde performans analizi
- Dinamik risk senaryoları
- Amaç fonksiyonu ağırlıklarının duyarlılık analizi
- Karar politikalarının karşılaştırılması
- Tam sayılı programlama modelinin doğrulanması
- Çözüm süresi ve genişletilen düğüm sayısı analizi

## Özgün Katkı

Risk değerlerinin zamana bağlı olarak değiştiği koşullarda,
eşik tabanlı karar politikasının çözüm değişimleri ve amaç
fonksiyonu üzerindeki etkisinin incelenmesi amaçlanmıştır.

## Modelin Sınırlılıkları

- Afet senaryoları gerçek afet verilerine dayanmamaktadır.
- Risk modelleri basitleştirilmiş matematiksel modellerdir.
- Gerçek zamanlı trafik verileri kullanılmamaktadır.
- Araçların fiziksel hareketi modellenmemektedir.
- Çok araçlı trafik ve yol kapasitesi modellenmemektedir.
- Zaman adımları fiziksel zaman birimine karşılık gelmemektedir.

Bu uygulama yalnızca eğitim ve akademik araştırma amaçlıdır.
Gerçek afetlerde tahliye veya navigasyon amacıyla
kullanılmamalıdır.

## Veri Kaynağı

© OpenStreetMap contributors

https://www.openstreetmap.org/copyright
