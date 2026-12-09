# NeuralStack – Elektrikli Araç Filo Yönetim Sistemi

Hitit Üniversitesi Bilgisayar Mühendisliği – Nesne Yönelimli Programlama dersi projesi (2026-2027 Güz).

## Ekip

| Üye | Modül |
|---|---|
| Orhan Yiğit Yılmaz | Şarj Yönetim Modülü (`uygulama/moduller/sarj`) |
| Ömer Ozan Kaya | Sefer Yönetim Modülü (`uygulama/moduller/sefer`) |

Ekip no: 24 · Proje 1: Elektrikli Araç Filo Yönetim Sistemi

## Bağımlılıklar

- Python **3.10 veya üstü** (3.13 ve 3.14 ile test edildi)
- Ek kütüphane **yoktur**; yalnızca Python'un standart kütüphanesi kullanılır (`abc`, `datetime`, `math`, `json`, `os`, `tempfile`, `unittest`, `io`, `contextlib`).
- Kurulum gerekmez; `pip install` yapılmaz.

## Çalıştırma

Komutlar proje klasöründe (bu README'nin bulunduğu klasörde) çalıştırılır.

```bash
# Entegrasyon senaryosu (iki modül birlikte)
python main.py

# Şarj modülünün demosu
python -m uygulama.moduller.sarj.demo

# Sefer modülünün demosu
python -m uygulama.moduller.sefer.demo

# Bütün testler
python -m unittest discover -s testler -t . -v

# Sadece bir modülün testleri
python -m unittest testler.test_sarj -v
python -m unittest testler.test_sefer -v
```

## Proje yapısı

```
NeuralStack/
├── main.py                     # entegrasyon senaryosu
├── uygulama/moduller/
│   ├── sarj/                   # şarj modülü
│   └── sefer/                  # sefer modülü
└── testler/
    ├── test_sarj.py
    └── test_sefer.py
```

## Entegrasyon senaryosu (`main.py`)

1. Şarj servisine istasyonlar ve araçlar (batarya kapasitesi, seviye, tüketim) kaydedilir.
2. Sefer modülünden şehirler arası, şehir içi ve teslimat seferleri planlanır; her sefer kendi gereken batarya yüzdesini hesaplar.
3. Şarj modülü `sefer_oncesi_hazirla(sefer)` ile bataryayı kontrol eder, yetmiyorsa aracı gereken seviyeye kadar şarj eder.
4. Seferler `baslat(...)` ve `tamamla()` ile yapılır.
5. Şarj modülü `sefer_sonrasi_guncelle(sefer)` ile harcanan enerjiyi bataryadan düşer.
6. Acil durum seferinde batarya yetmez; sefer modülü `YetersizBataryaHatasi` verir, şarj modülü aracı şarj eder ve sefer başlar.
7. Gün sonu raporu yazdırılır.
8. Yarının seferleri `SeferServisi` ile planlanır; aynı saatte aynı araca verilen sefer reddedilir, her aracın şarj ihtiyacı şarj servisindeki batarya seviyesinden hesaplanır ve `SeferRaporu` ile özet yazdırılır.

## Kim neyi yazdı

### Orhan Yiğit Yılmaz – sarj

- `uygulama/moduller/sarj/hatalar.py`: `SarjHatasi` ve alt hata sınıfları
- `uygulama/moduller/sarj/temel.py`: `SarjOturumu` (soyut temel sınıf)
- `uygulama/moduller/sarj/uygulamalar.py`: `HizliSarjOturumu`, `NormalSarjOturumu`, `EvSarjOturumu`, `SarjIstasyonu`
- `uygulama/moduller/sarj/depo.py`: `TemelDepo`, `SarjOturumuDeposu`, `IstasyonDeposu`
- `uygulama/moduller/sarj/servis.py`: `SarjServisi`
- `uygulama/moduller/sarj/demo.py`, `uygulama/moduller/sarj/__init__.py`
- `testler/test_sarj.py`
- `main.py`: bütün adımlar (1-7)

### Ömer Ozan Kaya – sefer

- `uygulama/moduller/sefer/hatalar.py`: `SeferHatasi` ve alt hata sınıfları
- `uygulama/moduller/sefer/temel.py`: `Sefer` (soyut temel sınıf)
- `uygulama/moduller/sefer/uygulamalar.py`: `SehirIciSefer`, `SehirlerArasiSefer`, `TeslimatSeferi`, `AcilDurumSeferi`
- `uygulama/moduller/sefer/depo.py`: `SeferDeposu` (JSON kaydet ve yükle)
- `uygulama/moduller/sefer/servis.py`: `SeferServisi` (planlama, araç çakışması ve sürücü süre kontrolü)
- `uygulama/moduller/sefer/rapor.py`: `SeferRaporu`
- `uygulama/moduller/sefer/demo.py`, `uygulama/moduller/sefer/__init__.py`
- `testler/test_sefer.py`
- `main.py`: adım 8 (yarının sefer planı)