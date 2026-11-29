import unittest

from uygulama.moduller.sarj.temel import SarjOturumu
from uygulama.moduller.sarj.hatalar import (
    SarjHatasi,
    GecersizBataryaSeviyesiHatasi,
    GecersizSarjDegeriHatasi,
    GecersizOturumDurumuHatasi,
)


class DenemeOturumu(SarjOturumu):
    def guc_kw(self):
        return 10

    def ucret_hesapla(self):
        return self.enerji_kwh * 5

    def oturum_turu(self):
        return "Deneme"


class SarjOturumuTestleri(unittest.TestCase):
    def setUp(self):
        SarjOturumu.sayaclari_sifirla()
        self.oturum = DenemeOturumu("ea-001", "is-01", 60, 20, 80)

    def test_soyut_sinif_olusturulamaz(self):
        with self.assertRaises(TypeError):
            SarjOturumu("EA-001", "IS-01", 60, 20, 80)

    def test_kimlikler_temizlenir(self):
        self.assertEqual(self.oturum.arac_no, "EA-001")
        self.assertEqual(self.oturum.istasyon_no, "IS-01")

    def test_oturum_no_ve_sayac(self):
        ikinci = DenemeOturumu("EA-002", "IS-01", 60, 10, 50)
        self.assertEqual(self.oturum.oturum_no, "SO-0001")
        self.assertEqual(ikinci.oturum_no, "SO-0002")
        self.assertEqual(SarjOturumu.toplam_oturum, 2)

    def test_bos_arac_no_reddedilir(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            DenemeOturumu("  ", "IS-01", 60, 20, 80)

    def test_gecersiz_kapasite_reddedilir(self):
        for deger in [0, -5, 500, "60", True]:
            with self.assertRaises(GecersizSarjDegeriHatasi):
                DenemeOturumu("EA-001", "IS-01", deger, 20, 80)

    def test_gecersiz_batarya_seviyesi_reddedilir(self):
        for deger in [-1, 101, "50", None]:
            with self.assertRaises(GecersizBataryaSeviyesiHatasi):
                DenemeOturumu("EA-001", "IS-01", 60, deger, 90)

    def test_hedef_baslangictan_buyuk_olmali(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            DenemeOturumu("EA-001", "IS-01", 60, 80, 80)
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.oturum.baslangic_seviyesi = 90

    def test_ozel_hatalar_sarj_hatasindan_turer(self):
        self.assertTrue(issubclass(GecersizBataryaSeviyesiHatasi, SarjHatasi))
        self.assertTrue(issubclass(GecersizOturumDurumuHatasi, SarjHatasi))

    def test_enerji_ve_tahmini_sure(self):
        self.assertAlmostEqual(self.oturum.enerji_kwh, 36.0)
        self.assertEqual(self.oturum.tahmini_sure_dk(), 216)

    def test_statik_yuzdeyi_kwh_yap(self):
        self.assertEqual(SarjOturumu.yuzdeyi_kwh_yap(50, 80), 40)

    def test_durum_akisi(self):
        self.assertEqual(self.oturum.durum, "planlandi")
        self.oturum.baslat()
        self.assertTrue(self.oturum.aktif_mi())
        self.oturum.bitir()
        self.assertEqual(self.oturum.durum, "bitti")
        self.assertIsNotNone(self.oturum.bitis_zamani)

    def test_gecersiz_durum_degisiklikleri(self):
        with self.assertRaises(GecersizOturumDurumuHatasi):
            self.oturum.bitir()
        self.oturum.baslat()
        with self.assertRaises(GecersizOturumDurumuHatasi):
            self.oturum.baslat()
        self.oturum.bitir()
        with self.assertRaises(GecersizOturumDurumuHatasi):
            self.oturum.iptal_et()

    def test_sozlukten_alt_sinif_uretir(self):
        veri = {"arac_no": "EA-009", "istasyon_no": "IS-02",
                "batarya_kapasitesi_kwh": 75, "baslangic_seviyesi": 15,
                "hedef_seviye": 90}
        olusan = DenemeOturumu.sozlukten(veri)
        self.assertIsInstance(olusan, DenemeOturumu)
        self.assertEqual(olusan.hedef_seviye, 90)

    def test_sozlukten_eksik_alan(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            DenemeOturumu.sozlukten({"arac_no": "EA-009"})

    def test_sozluge_donustur_ve_str(self):
        veri = self.oturum.sozluge_donustur()
        self.assertEqual(veri["tur"], "Deneme")
        self.assertEqual(veri["enerji_kwh"], 36.0)
        self.assertIn("SO-0001", str(self.oturum))
        self.assertTrue(repr(self.oturum).startswith("DenemeOturumu("))


if __name__ == "__main__":
    unittest.main()
