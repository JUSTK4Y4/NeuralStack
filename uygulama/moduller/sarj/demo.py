# uygulama/moduller/sarj/demo.py
# Bölüm 7: Şarj modülünün tek başına çalışan gösterimi
# Çalıştırma: python -m uygulama.moduller.sarj.demo

from uygulama.moduller.sarj.temel import SarjOturumu
from uygulama.moduller.sarj.uygulamalar import (
    HizliSarjOturumu,
    NormalSarjOturumu,
    EvSarjOturumu,
    SarjIstasyonu,
)
from uygulama.moduller.sarj.servis import SarjServisi
from uygulama.moduller.sarj.hatalar import SarjHatasi


def baslik(metin):
    print()
    print("=" * 60)
    print(f"  {metin}")
    print("=" * 60)


def istasyonlari_hazirla(servis):
    baslik("1) İstasyonlar")
    istasyonlar = [
        SarjIstasyonu("IS-01", "Çorum Merkez", 2, ["DC", "AC"]),
        SarjIstasyonu("IS-02", "Sungurlu", 3, "AC"),
        SarjIstasyonu("EV-01", "Filo Garajı", 2, "EV"),
    ]
    for istasyon in istasyonlar:
        servis.istasyon_ekle(istasyon)
        print(f"  + {istasyon}")


def araclari_kaydet(servis):
    baslik("2) Araçlar")
    # arac_no, kapasite (kWh), batarya (%), tüketim (kWh/100 km)
    araclar = [("EA-001", 60, 20, 18), ("EA-002", 75, 45, 20), ("EA-003", 50, 10, 16)]
    for arac_no, kapasite, seviye, tuketim in araclar:
        servis.arac_kaydet(arac_no, kapasite, seviye, tuketim)
        print(f"  + {arac_no}: {kapasite} kWh, %{seviye}, menzil {servis.menzil_km(arac_no)} km")


def sarj_islemleri_goster(servis):
    baslik("3) Şarj işlemleri")
    # Türe göre doğru sınıf servis içinde seçilir
    istekler = [("EA-001", "DC", 80, {}), ("EA-002", "AC", 90, {}),
                ("EA-003", "EV", 100, {"baslama_saati": 23})]
    for arac_no, tur, hedef, ek in istekler:
        oturum = servis.sarj_baslat(arac_no, tur, hedef, **ek)
        print(f"  Başladı: {oturum}  (~{oturum.tahmini_sure_dk()} dk)")

    print("\n  İstasyon doluluğu:")
    for satir in servis.istasyon_raporu():
        print(f"    {satir['istasyon_no']}: {satir['dolu_soket']}/{satir['soket_sayisi']} "
              f"(%{satir['doluluk_orani']})")

    print()
    for oturum in servis.oturum_deposu.aktif_oturumlar():
        ucret = servis.sarj_bitir(oturum.oturum_no)
        print(f"  Bitti: {oturum.oturum_no} {oturum.arac_no} -> %{oturum.hedef_seviye}, "
              f"ücret {ucret:.2f} TL")


def cok_bicimlilik_goster():
    baslik("7) Çok biçimlilik: aynı enerji, üç farklı tür")
    # Üçü de 60 kWh bataryada %20 -> %80 (36 kWh)
    oturumlar = [
        HizliSarjOturumu("EA-009", "IS-01", 60, 20, 80),
        NormalSarjOturumu("EA-009", "IS-02", 60, 20, 80),
        EvSarjOturumu("EA-009", "EV-01", 60, 20, 80, baslama_saati=23),
    ]
    for oturum in oturumlar:
        # Aynı metot çağrısı, her sınıfta farklı sonuç
        print(f"  {oturum.oturum_turu():<12} güç {oturum.guc_kw():>5} kW | "
              f"süre {oturum.tahmini_sure_dk():>3} dk | ücret {oturum.ucret_hesapla():>7.2f} TL")


def sefer_baglantisi_goster(servis):
    baslik("4) Sefer bağlantısı (sefer modülünün kullandığı metotlar)")
    # EA-001: 60 kWh, %80 dolu, 100 km'de 18 kWh harcıyor
    arac_no, mesafe, tuketim = "EA-001", 300, 18
    print(f"  {arac_no} menzil: {servis.menzil_km(arac_no)} km, hedef yol: {mesafe} km")
    print(f"  Yeterli mi? {servis.yeterli_menzil_var_mi(arac_no, mesafe)}")
    print(f"  Eksik enerji: {servis.gereken_kwh(arac_no, mesafe)} kWh")

    oturum = servis.sefer_icin_sarj_et(arac_no, 100)
    print(f"  Sefer öncesi şarj: {oturum}")
    print(f"  Yeni menzil: {servis.menzil_km(arac_no)} km")

    # Sefer bitince harcanan enerji düşülür
    harcanan = mesafe * tuketim / 100
    kalan = servis.enerji_tuket(arac_no, harcanan)
    print(f"  {mesafe} km sonra {harcanan:g} kWh harcandı, kalan batarya %{kalan:g}")


def hata_yonetimi_goster(servis):
    baslik("5) Hata yönetimi")
    # Her hata SarjHatasi'ndan türediği için tek except yeterli
    denemeler = [
        ("Kayıtsız araç", lambda: servis.sarj_baslat("EA-404", "DC", 80)),
        ("Bilinmeyen tür", lambda: servis.sarj_baslat("EA-001", "XY", 90)),
        ("Hedef > %100", lambda: servis.sarj_baslat("EA-001", "AC", 150)),
        ("Hatalı istasyon", lambda: SarjIstasyonu("IS-99", "Test", 0, "AC")),
        ("Bitmiş oturumu iptal", lambda: servis.sarj_iptal("SO-0001")),
    ]
    for ad, islem in denemeler:
        try:
            islem()
            print(f"  {ad}: (hata beklenirken çalıştı)")
        except SarjHatasi as hata:
            print(f"  {ad:<22} -> {type(hata).__name__}: {hata}")


def raporlari_goster(servis):
    baslik("6) Araç raporları")
    for arac_no in servis.kayitli_araclar():
        rapor = servis.arac_raporu(arac_no)
        print(f"  {arac_no}: %{rapor['batarya_seviyesi']:g} | {rapor['sarj_sayisi']} şarj | "
              f"{rapor['toplam_enerji_kwh']} kWh | {rapor['toplam_ucret']:.2f} TL | "
              f"{rapor['tur_dagilimi']}")
    print(f"\n  Filo toplam şarj ücreti: {servis.toplam_ucret():.2f} TL")
    print(f"  {servis!r}")


def calistir():
    # Numaralar her çalıştırmada SO-0001'den başlasın
    SarjOturumu.sayaclari_sifirla()
    SarjIstasyonu.sayaci_sifirla()
    servis = SarjServisi()

    istasyonlari_hazirla(servis)
    araclari_kaydet(servis)
    sarj_islemleri_goster(servis)
    sefer_baglantisi_goster(servis)
    hata_yonetimi_goster(servis)
    raporlari_goster(servis)
    # Ayrı nesnelerle çalışır, servisteki kayıtları etkilemez
    cok_bicimlilik_goster()
    return servis


if __name__ == "__main__":
    calistir()
