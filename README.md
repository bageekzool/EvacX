# Afet Tahliye Optimizasyonu

## Proje Basligi

Coklu Afet Senaryolarinda Dinamik ve Risk Duyarli Arac Tahliye Rotasi Optimizasyonu

## Project Title

Dynamic and Risk-Aware Vehicle Evacuation Route Optimization Under Multiple Disaster Scenarios

## Projenin Amaci

Gercek sehir yol aglari uzerinde sentetik afet senaryolarinda
mesafe, risk ve yol kapanmalarini dikkate alan bir arac
tahliye rotasi optimizasyon sistemi gelistirmek.

## Temel Bilesenler

- OpenStreetMap ve OSMnx ile gercek yol agi
- Yonlu ve agirlikli graf modeli
- Dijkstra algoritmasi
- A* algoritmasi
- Risk ve mesafe tabanli maliyet fonksiyonu
- Sentetik yangin ve sel senaryolari
- Dinamik yeniden rota planlama
- Karsilastirmali performans deneyleri
- Harita ve sonuc gorsellestirme

## Ozgun Katki Hedefi

Risk duyarli dinamik yeniden planlama politikasi gelistirmek
ve standart yeniden planlama yontemleriyle karsilastirmak.

## Gelistirme Ortami

- Python 3.11.9
- Windows
- PowerShell
- Visual Studio Code

## Kurulum

    py -3.11 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

## Testler

    python -m pytest tests/ -v

## Proje Durumu

Gelistirme asamasinda.

## Sinirlamalar

Bu proje egitim ve akademik arastirma amacli bir simulasyondur.
Gercek afetlerde tahliye veya navigasyon sistemi olarak kullanilamaz.

## Veri Kaynagi

OpenStreetMap contributors
https://www.openstreetmap.org/copyright
