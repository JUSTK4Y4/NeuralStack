import unittest

from uygulama.moduller.sarj.temel import SarjOturumu
from uygulama.moduller.sarj.uygulamalar import (
    HizliSarjOturumu,
    NormalSarjOturumu,
    EvSarjOturumu,
    SarjIstasyonu,
)
from uygulama.moduller.sarj.hatalar import (
    SarjHatasi,
    GecersizBataryaSeviyesiHatasi,
    GecersizSarjDegeriHatasi,
    GecersizOturumDurumuHatasi,
    IstasyonDoluHatasi,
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


class AltSinifTestleri(unittest.TestCase):
    def setUp(self):
        SarjOturumu.sayaclari_sifirla()
        self.hizli = HizliSarjOturumu("EA-001", "IS-01", 60, 20, 80)
        self.normal = NormalSarjOturumu("EA-001", "IS-02", 60, 20, 80)
        self.ev_gece = EvSarjOturumu("EA-001", "EV-01", 60, 20, 80, baslama_saati=23)
        self.ev_gunduz = EvSarjOturumu("EA-001", "EV-01", 60, 20, 80, baslama_saati=14)

    def test_alt_siniflar_temel_siniftan_turer(self):
        for oturum in [self.hizli, self.normal, self.ev_gece]:
            self.assertIsInstance(oturum, SarjOturumu)

    def test_hizli_sarj_ucreti(self):
        self.assertEqual(self.hizli.ucret_hesapla(), 465.0)

    def test_normal_sarj_ucreti(self):
        self.assertEqual(self.normal.ucret_hesapla(), 288.0)

    def test_ev_sarji_gece_indirimi(self):
        self.assertEqual(self.ev_gece.ucret_hesapla(), 68.4)
        self.assertEqual(self.ev_gunduz.ucret_hesapla(), 115.2)
        self.assertLess(self.ev_gece.ucret_hesapla(), self.ev_gunduz.ucret_hesapla())

    def test_gece_saatleri(self):
        for saat in [22, 23, 0, 5]:
            self.assertTrue(EvSarjOturumu("EA-001", "EV-01", 60, 20, 80, saat).gece_mi())
        for saat in [6, 12, 21]:
            self.assertFalse(EvSarjOturumu("EA-001", "EV-01", 60, 20, 80, saat).gece_mi())

    def test_gecersiz_baslama_saati_reddedilir(self):
        for saat in [-1, 24, "22", 7.5, True]:
            with self.assertRaises(GecersizSarjDegeriHatasi):
                EvSarjOturumu("EA-001", "EV-01", 60, 20, 80, saat)

    def test_oturum_turu_adlari(self):
        self.assertEqual(self.hizli.oturum_turu(), "DC Hızlı")
        self.assertEqual(self.normal.oturum_turu(), "AC Normal")
        self.assertEqual(self.ev_gece.oturum_turu(), "Ev (gece)")
        self.assertEqual(self.ev_gunduz.oturum_turu(), "Ev (gündüz)")

    def test_tahmini_sureler(self):
        self.assertEqual(self.hizli.tahmini_sure_dk(), 18)
        self.assertEqual(self.normal.tahmini_sure_dk(), 98)
        self.assertEqual(self.ev_gece.tahmini_sure_dk(), 292)

    def test_hizli_sarj_80_ustu_yavaslar(self):
        tam_dolum = HizliSarjOturumu("EA-001", "IS-01", 60, 20, 100)
        self.assertEqual(tam_dolum.tahmini_sure_dk(), 30)
        ust = HizliSarjOturumu("EA-001", "IS-01", 60, 85, 95)
        self.assertEqual(ust.tahmini_sure_dk(), 6)

    def test_cok_bicimlilik_farkli_ucretler(self):
        oturumlar = [self.hizli, self.normal, self.ev_gece]
        ucretler = [oturum.ucret_hesapla() for oturum in oturumlar]
        self.assertEqual(len(set(ucretler)), 3)
        self.assertEqual(ucretler, sorted(ucretler, reverse=True))

    def test_sozlukten_dogru_alt_sinifi_uretir(self):
        veri = {"arac_no": "EA-002", "istasyon_no": "IS-03",
                "batarya_kapasitesi_kwh": 75, "baslangic_seviyesi": 10,
                "hedef_seviye": 90}
        self.assertIsInstance(HizliSarjOturumu.sozlukten(veri), HizliSarjOturumu)
        self.assertIsInstance(NormalSarjOturumu.sozlukten(veri), NormalSarjOturumu)
        ev = EvSarjOturumu.sozlukten(veri)
        self.assertIsInstance(ev, EvSarjOturumu)
        self.assertEqual(ev.baslama_saati, 22)

    def test_ev_sozlugu_saat_icerir(self):
        veri = self.ev_gunduz.sozluge_donustur()
        self.assertEqual(veri["baslama_saati"], 14)
        self.assertEqual(veri["tur"], "Ev (gündüz)")
        self.assertNotIn("baslama_saati", self.hizli.sozluge_donustur())

    def test_str_tur_adini_gosterir(self):
        self.assertIn("DC Hızlı", str(self.hizli))
        self.assertTrue(repr(self.normal).startswith("NormalSarjOturumu("))


class IstasyonTestleri(unittest.TestCase):
    def setUp(self):
        SarjIstasyonu.sayaci_sifirla()
        self.istasyon = SarjIstasyonu(" is-01 ", "Çorum Merkez", 2, ["dc", "AC"])

    def test_alanlar_temizlenir(self):
        self.assertEqual(self.istasyon.istasyon_no, "IS-01")
        self.assertEqual(self.istasyon.konum, "Çorum Merkez")
        self.assertEqual(self.istasyon.desteklenen_turler, ("DC", "AC"))

    def test_sayac_artar(self):
        SarjIstasyonu("IS-02", "Sungurlu", 1, "EV")
        self.assertEqual(SarjIstasyonu.toplam_istasyon, 2)

    def test_tek_tur_metin_olarak_verilebilir(self):
        ev = SarjIstasyonu("EV-01", "Ev", 1, "ev")
        self.assertEqual(ev.desteklenen_turler, ("EV",))

    def test_tekrarlanan_tur_bir_kez_eklenir(self):
        ist = SarjIstasyonu("IS-03", "Osmancık", 3, ["DC", "dc", "AC"])
        self.assertEqual(ist.desteklenen_turler, ("DC", "AC"))

    def test_gecersiz_soket_sayisi_reddedilir(self):
        for deger in [0, -1, 21, 2.5, "3", True]:
            with self.assertRaises(GecersizSarjDegeriHatasi):
                SarjIstasyonu("IS-09", "Test", deger, ["AC"])

    def test_gecersiz_tur_reddedilir(self):
        for turler in [[], ["XY"], ["DC", 5], None, 42]:
            with self.assertRaises(GecersizSarjDegeriHatasi):
                SarjIstasyonu("IS-09", "Test", 2, turler)

    def test_bos_alanlar_reddedilir(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            SarjIstasyonu("   ", "Test", 2, ["AC"])
        with self.assertRaises(GecersizSarjDegeriHatasi):
            SarjIstasyonu("IS-09", "", 2, ["AC"])

    def test_soket_ayir_ve_birak(self):
        self.istasyon.soket_ayir()
        self.assertEqual(self.istasyon.dolu_soket, 1)
        self.assertEqual(self.istasyon.bos_soket_sayisi(), 1)
        self.assertEqual(self.istasyon.doluluk_orani(), 50.0)
        self.istasyon.soket_birak()
        self.assertEqual(self.istasyon.dolu_soket, 0)

    def test_dolu_istasyon_hata_verir(self):
        self.istasyon.soket_ayir()
        self.istasyon.soket_ayir()
        self.assertTrue(self.istasyon.dolu_mu())
        with self.assertRaises(IstasyonDoluHatasi):
            self.istasyon.soket_ayir()

    def test_bos_istasyonda_soket_birakilamaz(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.istasyon.soket_birak()

    def test_kullanimdaki_soketten_az_yapilamaz(self):
        self.istasyon.soket_ayir()
        self.istasyon.soket_ayir()
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.istasyon.soket_sayisi = 1
        self.istasyon.soket_sayisi = 4
        self.assertEqual(self.istasyon.bos_soket_sayisi(), 2)

    def test_tur_destegi(self):
        self.assertTrue(self.istasyon.turu_destekliyor_mu("dc"))
        self.assertFalse(self.istasyon.turu_destekliyor_mu("EV"))
        self.assertFalse(self.istasyon.turu_destekliyor_mu(None))

    def test_oturum_turu_destegi(self):
        hizli = HizliSarjOturumu("EA-001", "IS-01", 60, 20, 80)
        ev = EvSarjOturumu("EA-001", "EV-01", 60, 20, 80)
        self.assertTrue(self.istasyon.oturumu_destekliyor_mu(hizli))
        self.assertFalse(self.istasyon.oturumu_destekliyor_mu(ev))

    def test_statik_tur_gecerli_mi(self):
        self.assertTrue(SarjIstasyonu.tur_gecerli_mi(" ac "))
        self.assertFalse(SarjIstasyonu.tur_gecerli_mi("XY"))

    def test_sozluk_donusumleri(self):
        veri = self.istasyon.sozluge_donustur()
        self.assertEqual(veri["desteklenen_turler"], ["DC", "AC"])
        kopya = SarjIstasyonu.sozlukten(veri)
        self.assertEqual(kopya, self.istasyon)
        with self.assertRaises(GecersizSarjDegeriHatasi):
            SarjIstasyonu.sozlukten({"istasyon_no": "IS-05"})

    def test_str_ve_repr(self):
        self.istasyon.soket_ayir()
        self.assertEqual(str(self.istasyon), "IS-01 (Çorum Merkez) DC/AC | 1/2 dolu")
        self.assertTrue(repr(self.istasyon).startswith("SarjIstasyonu("))


if __name__ == "__main__":
    unittest.main()
