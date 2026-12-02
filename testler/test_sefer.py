import unittest
from datetime import datetime

from uygulama.moduller.sefer.temel import Sefer
from uygulama.moduller.sefer.hatalar import (
    SeferHatasi,
    GecersizSeferDegeriHatasi,
    GecersizSeferDurumuHatasi,
    YetersizBataryaHatasi,
)

BASLANGIC = datetime(2026, 12, 1, 9, 0)


class DenemeSeferi(Sefer):
    # sefer soyut direkt kullanılamıyo test için deneme seferi kısmı
    def km_basina_tuketim_kwh(self):
        return 0.2

    def ortalama_hiz_kmh(self):
        return 60

    def ucret_hesapla(self):
        return self.mesafe_km * 10

    def sefer_turu(self):
        return "Deneme"


def deneme_seferi(arac_no="ea-001", surucu_adi="Ali Yılmaz", cikis_yeri="Çorum",
                  varis_yeri="Ankara", mesafe_km=240, batarya_kapasitesi_kwh=80,
                  planlanan_baslangic=BASLANGIC):
    # hazır sefer kısmı testlerde sadece değişen yazılıyo
    return DenemeSeferi(arac_no, surucu_adi, cikis_yeri, varis_yeri,
                        mesafe_km, batarya_kapasitesi_kwh, planlanan_baslangic)


class SeferTemelTestleri(unittest.TestCase):
    def setUp(self):
        # her testten önce sayaç sıfırlanıyo
        Sefer.sayaclari_sifirla()
        self.sefer = deneme_seferi()

    # sefer oluşturma testleri

    def test_soyut_sinif_olusturulamaz(self):
        with self.assertRaises(TypeError):
            Sefer("EA-001", "Ali", "Çorum", "Ankara", 240, 80, BASLANGIC)

    def test_arac_no_buyuk_harfe_cevrilir(self):
        self.assertEqual(self.sefer.arac_no, "EA-001")

    def test_sefer_no_ve_sayac(self):
        ikinci = deneme_seferi(arac_no="EA-002")
        self.assertEqual(self.sefer.sefer_no, "SF-0001")
        self.assertEqual(ikinci.sefer_no, "SF-0002")
        self.assertEqual(Sefer.toplam_sefer, 2)

    def test_yeni_sefer_planlandi_durumunda_baslar(self):
        self.assertEqual(self.sefer.durum, Sefer.DURUM_PLANLANDI)

    # yanlış değer testleri

    def test_bos_metinler_reddedilir(self):
        for deger in ["", "   ", None, 5]:
            with self.assertRaises(GecersizSeferDegeriHatasi):
                deneme_seferi(arac_no=deger)
            with self.assertRaises(GecersizSeferDegeriHatasi):
                deneme_seferi(surucu_adi=deger)
            with self.assertRaises(GecersizSeferDegeriHatasi):
                deneme_seferi(cikis_yeri=deger)
            with self.assertRaises(GecersizSeferDegeriHatasi):
                deneme_seferi(varis_yeri=deger)

    def test_cikis_ve_varis_ayni_olamaz(self):
        with self.assertRaises(GecersizSeferDegeriHatasi):
            deneme_seferi(varis_yeri="  çorum ")
        with self.assertRaises(GecersizSeferDegeriHatasi):
            self.sefer.cikis_yeri = "Ankara"

    def test_gecersiz_mesafe_reddedilir(self):
        for deger in [0, -10, 2000, "240", True, None]:
            with self.assertRaises(GecersizSeferDegeriHatasi):
                deneme_seferi(mesafe_km=deger)

    def test_gecersiz_kapasite_reddedilir(self):
        for deger in [0, -1, 250, "80", False]:
            with self.assertRaises(GecersizSeferDegeriHatasi):
                deneme_seferi(batarya_kapasitesi_kwh=deger)

    def test_planlanan_baslangic_tarih_olmali(self):
        with self.assertRaises(GecersizSeferDegeriHatasi):
            deneme_seferi(planlanan_baslangic="2026-12-01 09:00")

    def test_setter_gecerli_degeri_gunceller(self):
        self.sefer.mesafe_km = 300
        self.assertEqual(self.sefer.mesafe_km, 300.0)

    # hesap testleri

    def test_gereken_enerji_ve_seviye(self):
        # 240 km x 0.2 = 48 kwh, 80 kwh de %60 +10 yedek %70
        self.assertEqual(self.sefer.gereken_enerji_kwh, 48.0)
        self.assertEqual(self.sefer.gereken_seviye(), 70)

    def test_gereken_seviye_yukari_yuvarlanir(self):
        # 241 km de %60.25 çıkıyo yukarı yuvarlanıp 61 oluyo +10 = 71
        self.assertEqual(deneme_seferi(mesafe_km=241).gereken_seviye(), 71)

    def test_batarya_yeterli_mi(self):
        self.assertTrue(self.sefer.batarya_yeterli_mi(70))
        self.assertTrue(self.sefer.batarya_yeterli_mi(100))
        self.assertFalse(self.sefer.batarya_yeterli_mi(69))

    def test_gecersiz_mevcut_seviye_reddedilir(self):
        for deger in [-5, 120, "50", None, True]:
            with self.assertRaises(GecersizSeferDegeriHatasi):
                self.sefer.batarya_yeterli_mi(deger)

    def test_tahmini_sure_ve_bitis(self):
        self.assertEqual(self.sefer.tahmini_sure_dk(), 240)
        self.assertEqual(self.sefer.tahmini_bitis, datetime(2026, 12, 1, 13, 0))

    def test_statik_kwh_yuzdeye_cevir(self):
        self.assertEqual(Sefer.kwh_yuzdeye_cevir(20, 80), 25)

    # hata sınıfları testleri

    def test_ozel_hatalar_sefer_hatasindan_turer(self):
        for hata in [GecersizSeferDegeriHatasi, GecersizSeferDurumuHatasi,
                     YetersizBataryaHatasi]:
            self.assertTrue(issubclass(hata, SeferHatasi))

    def test_yetersiz_batarya_hatasi_bilgi_tasir(self):
        hata = YetersizBataryaHatasi("SF-0001", 30, 70)
        self.assertEqual(hata.gereken_seviye, 70)
        self.assertIn("%30", str(hata))

    # str kısmı

    def test_str_bilgileri_icerir(self):
        metin = str(self.sefer)
        self.assertIn("SF-0001", metin)
        self.assertIn("Çorum -> Ankara", metin)
        self.assertIn("240 km", metin)


class SeferDurumTestleri(unittest.TestCase):
    def setUp(self):
        Sefer.sayaclari_sifirla()
        self.sefer = deneme_seferi()

    # durum akışı testleri

    def test_yeterli_batarya_ile_baslar(self):
        self.sefer.baslat(80)
        self.assertEqual(self.sefer.durum, Sefer.DURUM_YOLDA)

    def test_yetersiz_batarya_ile_baslamaz(self):
        with self.assertRaises(YetersizBataryaHatasi) as hata:
            self.sefer.baslat(30)
        self.assertEqual(hata.exception.gereken_seviye, 70)
        self.assertEqual(self.sefer.durum, Sefer.DURUM_PLANLANDI)

    def test_iki_kere_baslatilamaz(self):
        self.sefer.baslat(90)
        with self.assertRaises(GecersizSeferDurumuHatasi):
            self.sefer.baslat(90)

    def test_baslamadan_tamamlanamaz(self):
        with self.assertRaises(GecersizSeferDurumuHatasi):
            self.sefer.tamamla()

    def test_baslayan_sefer_tamamlanir(self):
        self.sefer.baslat(100)
        self.sefer.tamamla()
        self.assertEqual(self.sefer.durum, Sefer.DURUM_TAMAMLANDI)
        self.assertFalse(self.sefer.aktif_mi())

    def test_planlanan_sefer_iptal_edilir(self):
        self.assertTrue(self.sefer.aktif_mi())
        self.sefer.iptal_et()
        self.assertEqual(self.sefer.durum, Sefer.DURUM_IPTAL)
        self.assertFalse(self.sefer.aktif_mi())

    def test_yoldaki_sefer_iptal_edilemez(self):
        self.sefer.baslat(100)
        with self.assertRaises(GecersizSeferDurumuHatasi):
            self.sefer.iptal_et()

    def test_durum_hatasi_bilgi_tasir(self):
        self.sefer.iptal_et()
        with self.assertRaises(GecersizSeferDurumuHatasi) as hata:
            self.sefer.baslat(100)
        self.assertEqual(hata.exception.mevcut_durum, Sefer.DURUM_IPTAL)
        self.assertEqual(hata.exception.islem, "başlatma")

if __name__ == "__main__":
    unittest.main()