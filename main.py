# main.py
# NeuralStack – Elektrikli Araç Filo Yönetim Sistemi
# Entegrasyon senaryosu: şarj modülü (Orhan) + sefer modülü (Ömer) birlikte çalışır
# Çalıştırma: python main.py

from datetime import datetime

from uygulama.moduller.sarj import SarjServisi, SarjIstasyonu, SarjOturumu
from uygulama.moduller.sefer.temel import Sefer
from uygulama.moduller.sefer.uygulamalar import (
    SehirIciSefer,
    SehirlerArasiSefer,
    TeslimatSeferi,
    AcilDurumSeferi,
)
from uygulama.moduller.sefer.servis import SeferServisi
from uygulama.moduller.sefer.rapor import SeferRaporu
from uygulama.moduller.sefer.hatalar import SeferHatasi, YetersizBataryaHatasi


def baslik(metin):
    print()
    print("=" * 64)
    print(f"  {metin}")
    print("=" * 64)


def filoyu_kur():
    # Adım 1: istasyonlar ve araçlar şarj servisine kaydedilir
    baslik("1) Filo ve şarj istasyonları")
    servis = SarjServisi()
    for istasyon in [SarjIstasyonu("IS-01", "Çorum Merkez", 2, ["DC", "AC"]),
                     SarjIstasyonu("IS-02", "Sungurlu", 3, "AC")]:
        servis.istasyon_ekle(istasyon)
        print(f"  + {istasyon}")

    # arac_no, kapasite (kWh), batarya (%), tüketim (kWh/100 km)
    for arac_no, kapasite, seviye, tuketim in [("EA-001", 60, 25, 20),
                                               ("EA-002", 75, 40, 16),
                                               ("EA-003", 50, 15, 22)]:
        servis.arac_kaydet(arac_no, kapasite, seviye, tuketim)
        print(f"  + {arac_no}: {kapasite} kWh, %{seviye}, menzil {servis.menzil_km(arac_no)} km")
    return servis


def seferleri_planla():
    # Adım 2: sefer modülünden farklı türde seferler oluşturulur
    baslik("2) Planlanan seferler")
    tarih = datetime(2026, 12, 10, 9, 0)
    seferler = [
        SehirlerArasiSefer("EA-001", "Ali Yılmaz", "Çorum", "Ankara", 245, 60, tarih),
        SehirIciSefer("EA-002", "Ayşe Kaya", "Çorum Merkez", "Hitit Üniversitesi", 18, 75,
                      tarih, durak_sayisi=6),
        TeslimatSeferi("EA-003", "Mehmet Demir", "Depo", "Sungurlu", 120, 50, tarih,
                       yuk_kg=400, teslimat_noktalari=["Market", "Eczane"]),
    ]
    for sefer in seferler:
        print(f"  {sefer}")
        print(f"      gereken batarya: %{sefer.gereken_seviye()}, "
              f"enerji: {sefer.gereken_enerji_kwh} kWh, süre: {sefer.tahmini_sure_dk()} dk")
    return seferler


def sefer_oncesi_sarj(servis, seferler):
    # Adım 3: her sefer için batarya kontrol edilir, yetmiyorsa şarj edilir
    baslik("3) Sefer öncesi şarj kontrolü")
    for sefer, tur in zip(seferler, ["DC", "AC", "AC"]):
        once = servis.batarya_seviyesi_getir(sefer.arac_no)
        oturum = servis.sefer_oncesi_hazirla(sefer, tur=tur)
        if oturum is None:
            print(f"  {sefer.arac_no}: %{once:g} yeterli (gereken %{sefer.gereken_seviye()}), şarj yok")
        else:
            print(f"  {sefer.arac_no}: %{once:g} yetmedi -> {oturum.oturum_turu()} ile "
                  f"%{oturum.hedef_seviye}, ücret {oturum.ucret_hesapla():.2f} TL")


def seferleri_yap(servis, seferler):
    # Adım 4: seferler başlatılır ve tamamlanır
    # Adım 5: harcanan enerji şarj servisinde bataryadan düşülür
    baslik("4-5) Seferler ve enerji tüketimi")
    for sefer in seferler:
        sefer.baslat(servis.batarya_seviyesi_getir(sefer.arac_no))
        sefer.tamamla()
        kalan = servis.sefer_sonrasi_guncelle(sefer)
        print(f"  {sefer.sefer_no} {sefer.sefer_turu():<15} {sefer.cikis_yeri} -> "
              f"{sefer.varis_yeri} | ücret {sefer.ucret_hesapla():g} TL | kalan batarya %{kalan:g}")


def acil_durum(servis):
    # Adım 6: batarya yetmezse sefer modülü hata verir, şarj modülü çözer
    baslik("6) Acil durum: yetersiz batarya")
    sefer = AcilDurumSeferi("EA-003", "Zeynep Arslan", "Çorum", "Osmancık", 60, 50,
                            datetime(2026, 12, 10, 18, 0))
    seviye = servis.batarya_seviyesi_getir("EA-003")
    try:
        sefer.baslat(seviye)
    except YetersizBataryaHatasi as hata:
        print(f"  Sefer modülü: {hata}")
        oturum = servis.sefer_oncesi_hazirla(sefer, tur="DC")
        print(f"  Şarj modülü: {oturum}")
        sefer.baslat(servis.batarya_seviyesi_getir("EA-003"))
        print(f"  Sefer başladı: {sefer}")
    sefer.tamamla()
    servis.sefer_sonrasi_guncelle(sefer)


def raporlar(servis):
    # Adım 7: iki modülün ortak sonucu
    baslik("7) Gün sonu raporu")
    for arac_no in servis.kayitli_araclar():
        rapor = servis.arac_raporu(arac_no)
        print(f"  {arac_no}: batarya %{rapor['batarya_seviyesi']:g} | {rapor['sarj_sayisi']} şarj | "
              f"şarj ücreti {rapor['toplam_ucret']:.2f} TL")
    print(f"\n  Toplam sefer: {Sefer.toplam_sefer} | "
          f"toplam şarj ücreti: {servis.toplam_ucret():.2f} TL")


def yarinin_plani(sarj_servisi):
    # Adım 8: yarının seferleri sefer servisi ile planlanıyo, şarj ihtiyacı şarj servisinden bakılıyo
    baslik("8) Yarının sefer planı")
    sefer_servisi = SeferServisi()
    adaylar = [
        SehirlerArasiSefer("EA-001", "Ali Yılmaz", "Çorum", "Samsun", 170, 60, datetime(2026, 12, 11, 8, 0)),
        SehirIciSefer("EA-001", "Ayşe Kaya", "Otogar", "Hitit Üniversitesi", 15, 60,
                      datetime(2026, 12, 11, 9, 0)),
        TeslimatSeferi("EA-002", "Mehmet Demir", "Depo", "İskilip", 80, 75, datetime(2026, 12, 11, 8, 30),
                       yuk_kg=250, teslimat_noktalari=["Fırın"]),
        SehirIciSefer("EA-003", "Zeynep Arslan", "Otogar", "Çarşı", 12, 50, datetime(2026, 12, 11, 10, 0),
                      durak_sayisi=3),
    ]
    for sefer in adaylar:
        try:
            sefer_servisi.planla(sefer)
        except SeferHatasi as hata:
            print(f"  - planlanmadı: {hata}")
            continue
        seviye = sarj_servisi.batarya_seviyesi_getir(sefer.arac_no)
        eksik = sefer_servisi.eksik_seviye(sefer.sefer_no, seviye)
        print(f"  + {sefer} | batarya %{seviye:g}, şarj ihtiyacı %{eksik:g}")
    print()
    for satir in str(SeferRaporu(sefer_servisi.depo)).split("\n"):
        print(f"  {satir}")


def entegrasyon_senaryosu():
    # Numaralar her çalıştırmada baştan başlasın
    SarjOturumu.sayaclari_sifirla()
    Sefer.sayaclari_sifirla()

    servis = filoyu_kur()
    seferler = seferleri_planla()
    sefer_oncesi_sarj(servis, seferler)
    seferleri_yap(servis, seferler)
    acil_durum(servis)
    raporlar(servis)
    yarinin_plani(servis)
    return servis


if __name__ == "__main__":
    entegrasyon_senaryosu()
