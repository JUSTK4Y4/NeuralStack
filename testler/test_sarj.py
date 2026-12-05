# testler/test_sarj.py
# Şarj modülü testleri (Bölüm 1: temel.py, hatalar.py — Bölüm 2-3: uygulamalar.py — Bölüm 4: depo.py — Bölüm 5-6: servis.py — Bölüm 7: demo.py)

import io
import unittest
from contextlib import redirect_stdout

from uygulama.moduller.sarj.temel import SarjOturumu
from uygulama.moduller.sarj.uygulamalar import (
    HizliSarjOturumu,
    NormalSarjOturumu,
    EvSarjOturumu,
    SarjIstasyonu,
)
from uygulama.moduller.sarj.depo import (
    TemelDepo,
    SarjOturumuDeposu,
    IstasyonDeposu,
)
from uygulama.moduller.sarj.servis import SarjServisi
from uygulama.moduller.sarj import demo
from uygulama.moduller.sarj.hatalar import (
    SarjHatasi,
    GecersizBataryaSeviyesiHatasi,
    GecersizSarjDegeriHatasi,
    GecersizOturumDurumuHatasi,
    IstasyonDoluHatasi,
    OturumBulunamadiHatasi,
    IstasyonBulunamadiHatasi,
    KayitZatenVarHatasi,
    AracBulunamadiHatasi,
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
        # 60 kWh bataryada %60'lık şarj = 36 kWh, 10 kW ile 216 dakika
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
        # Üçü de aynı araç ve aynı enerji: 60 kWh bataryada %20 -> %80 = 36 kWh
        self.hizli = HizliSarjOturumu("EA-001", "IS-01", 60, 20, 80)
        self.normal = NormalSarjOturumu("EA-001", "IS-02", 60, 20, 80)
        self.ev_gece = EvSarjOturumu("EA-001", "EV-01", 60, 20, 80, baslama_saati=23)
        self.ev_gunduz = EvSarjOturumu("EA-001", "EV-01", 60, 20, 80, baslama_saati=14)

    def test_alt_siniflar_temel_siniftan_turer(self):
        for oturum in [self.hizli, self.normal, self.ev_gece]:
            self.assertIsInstance(oturum, SarjOturumu)

    def test_hizli_sarj_ucreti(self):
        # 36 kWh * 12.5 TL + 15 TL hizmet bedeli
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
        # 36 kWh: 120 kW ile 18 dk, 22 kW ile 98 dk, 7.4 kW ile 292 dk
        self.assertEqual(self.hizli.tahmini_sure_dk(), 18)
        self.assertEqual(self.normal.tahmini_sure_dk(), 98)
        self.assertEqual(self.ev_gece.tahmini_sure_dk(), 292)

    def test_hizli_sarj_80_ustu_yavaslar(self):
        # %20 -> %100: ilk 36 kWh 120 kW ile 18 dk, son 12 kWh 60 kW ile 12 dk
        tam_dolum = HizliSarjOturumu("EA-001", "IS-01", 60, 20, 100)
        self.assertEqual(tam_dolum.tahmini_sure_dk(), 30)
        # Tamamen eşik üstünde: %85 -> %95 = 6 kWh, 60 kW ile 6 dk
        ust = HizliSarjOturumu("EA-001", "IS-01", 60, 85, 95)
        self.assertEqual(ust.tahmini_sure_dk(), 6)

    def test_cok_bicimlilik_farkli_ucretler(self):
        # Aynı metot çağrısı, her türde farklı sonuç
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


class OturumDeposuTestleri(unittest.TestCase):
    def setUp(self):
        SarjOturumu.sayaclari_sifirla()
        self.depo = SarjOturumuDeposu()
        self.hizli = self.depo.ekle(HizliSarjOturumu("EA-001", "IS-01", 60, 20, 80))
        self.normal = self.depo.ekle(NormalSarjOturumu("EA-001", "IS-02", 60, 30, 70))
        self.ev = self.depo.ekle(EvSarjOturumu("EA-002", "EV-01", 50, 10, 90))

    def test_temel_depo_soyuttur(self):
        with self.assertRaises(TypeError):
            TemelDepo()

    def test_ekle_ve_getir(self):
        self.assertEqual(len(self.depo), 3)
        self.assertIs(self.depo.getir("SO-0001"), self.hizli)
        self.assertIs(self.depo.getir(" so-0002 "), self.normal)

    def test_ayni_oturum_iki_kez_eklenemez(self):
        with self.assertRaises(KayitZatenVarHatasi):
            self.depo.ekle(self.hizli)

    def test_yanlis_tur_eklenemez(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.depo.ekle("SO-9999")
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.depo.ekle(SarjIstasyonu("IS-01", "Merkez", 2, "DC"))

    def test_olmayan_oturum_hata_verir(self):
        with self.assertRaises(OturumBulunamadiHatasi):
            self.depo.getir("SO-9999")
        with self.assertRaises(OturumBulunamadiHatasi):
            self.depo.sil("SO-9999")

    def test_var_mi_ve_in(self):
        self.assertTrue(self.depo.var_mi("SO-0003"))
        self.assertIn("so-0001", self.depo)
        self.assertNotIn("SO-0042", self.depo)

    def test_sil(self):
        silinen = self.depo.sil("SO-0002")
        self.assertIs(silinen, self.normal)
        self.assertEqual(len(self.depo), 2)
        self.assertNotIn("SO-0002", self.depo)

    def test_araca_ve_istasyona_gore(self):
        self.assertEqual(len(self.depo.araca_gore("ea-001")), 2)
        self.assertEqual(self.depo.istasyona_gore("EV-01"), [self.ev])
        self.assertEqual(self.depo.araca_gore("EA-404"), [])

    def test_duruma_gore_ve_aktifler(self):
        self.hizli.baslat()
        self.normal.baslat()
        self.normal.bitir()
        self.assertEqual(self.depo.aktif_oturumlar(), [self.hizli])
        self.assertEqual(self.depo.duruma_gore("planlandi"), [self.ev])
        self.assertIs(self.depo.aracin_aktif_oturumu("EA-001"), self.hizli)
        self.assertIsNone(self.depo.aracin_aktif_oturumu("EA-002"))

    def test_ture_gore(self):
        self.assertEqual(self.depo.ture_gore(HizliSarjOturumu), [self.hizli])
        self.assertEqual(len(self.depo.ture_gore(SarjOturumu)), 3)

    def test_biten_oturumlar_ve_toplam_enerji(self):
        for oturum in [self.hizli, self.normal]:
            oturum.baslat()
            oturum.bitir()
        # 60 kWh: %60 = 36 kWh ve %40 = 24 kWh
        self.assertEqual(len(self.depo.biten_oturumlar()), 2)
        self.assertEqual(self.depo.toplam_enerji_kwh("EA-001"), 60.0)
        self.assertEqual(self.depo.toplam_enerji_kwh("EA-002"), 0)

    def test_dongu_ve_temizle(self):
        self.assertEqual([o.oturum_no for o in self.depo],
                         ["SO-0001", "SO-0002", "SO-0003"])
        self.depo.temizle()
        self.assertEqual(len(self.depo), 0)
        self.assertEqual(repr(self.depo), "SarjOturumuDeposu(0 kayıt)")


class IstasyonDeposuTestleri(unittest.TestCase):
    def setUp(self):
        self.depo = IstasyonDeposu()
        self.merkez = self.depo.ekle(SarjIstasyonu("IS-01", "Çorum Merkez", 2, ["DC", "AC"]))
        self.sungurlu = self.depo.ekle(SarjIstasyonu("IS-02", "Sungurlu", 4, "AC"))
        self.ev = self.depo.ekle(SarjIstasyonu("EV-01", "Ev Garajı", 1, "EV"))

    def test_olmayan_istasyon_hata_verir(self):
        with self.assertRaises(IstasyonBulunamadiHatasi):
            self.depo.getir("IS-99")

    def test_ayni_istasyon_iki_kez_eklenemez(self):
        with self.assertRaises(KayitZatenVarHatasi):
            self.depo.ekle(SarjIstasyonu("is-01", "Başka Yer", 1, "AC"))

    def test_oturum_istasyon_deposuna_eklenemez(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.depo.ekle(NormalSarjOturumu("EA-001", "IS-01", 60, 20, 80))

    def test_bos_olanlar(self):
        self.ev.soket_ayir()
        self.assertEqual(self.depo.bos_olanlar(), [self.merkez, self.sungurlu])

    def test_ture_ve_konuma_gore(self):
        self.assertEqual(self.depo.ture_gore("ac"), [self.merkez, self.sungurlu])
        self.assertEqual(self.depo.ture_gore("DC"), [self.merkez])
        self.assertEqual(self.depo.konuma_gore("çorum"), [self.merkez])
        self.assertEqual(self.depo.konuma_gore("xyz"), [])

    def test_uygun_istasyonlar_en_bostan_siralanir(self):
        self.assertEqual(self.depo.uygun_istasyonlar("AC"), [self.sungurlu, self.merkez])
        self.merkez.soket_ayir()
        self.merkez.soket_ayir()
        self.assertEqual(self.depo.uygun_istasyonlar("DC"), [])

    def test_toplam_bos_soket(self):
        self.assertEqual(self.depo.toplam_bos_soket(), 7)
        self.sungurlu.soket_ayir()
        self.assertEqual(self.depo.toplam_bos_soket(), 6)


class ServisTestleri(unittest.TestCase):

    def setUp(self):
        SarjOturumu.sayaclari_sifirla()
        self.servis = SarjServisi()
        self.merkez = self.servis.istasyon_ekle(SarjIstasyonu("IS-01", "Çorum Merkez", 2, ["DC", "AC"]))
        self.sungurlu = self.servis.istasyon_ekle(SarjIstasyonu("IS-02", "Sungurlu", 3, "AC"))
        self.ev = self.servis.istasyon_ekle(SarjIstasyonu("EV-01", "Ev Garajı", 1, "EV"))
        # 60 kWh batarya, %20 dolu, 100 km'de 18 kWh harcıyor
        self.servis.arac_kaydet("ea-001", 60, 20, 18)

    def test_arac_kaydi(self):
        self.assertEqual(self.servis.kayitli_araclar(), ["EA-001"])
        self.assertEqual(self.servis.batarya_seviyesi_getir(" ea-001 "), 20)

    def test_ayni_arac_iki_kez_kaydedilemez(self):
        with self.assertRaises(KayitZatenVarHatasi):
            self.servis.arac_kaydet("EA-001", 60, 50, 18)

    def test_gecersiz_arac_bilgileri_reddedilir(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.servis.arac_kaydet("EA-002", 0, 50, 18)
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.servis.arac_kaydet("EA-002", 60, 50, 150)
        with self.assertRaises(GecersizBataryaSeviyesiHatasi):
            self.servis.arac_kaydet("EA-002", 60, 120, 18)
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.servis.arac_kaydet("  ", 60, 50, 18)

    def test_kayitsiz_arac_hata_verir(self):
        with self.assertRaises(AracBulunamadiHatasi):
            self.servis.batarya_seviyesi_getir("EA-404")
        with self.assertRaises(AracBulunamadiHatasi):
            self.servis.sarj_baslat("EA-404", "DC", 80)

    def test_sarj_baslat_dogru_sinifi_secer(self):
        oturum = self.servis.sarj_baslat("EA-001", "dc", 80)
        self.assertIsInstance(oturum, HizliSarjOturumu)
        self.assertTrue(oturum.aktif_mi())
        self.assertEqual(oturum.baslangic_seviyesi, 20)
        self.assertEqual(oturum.istasyon_no, "IS-01")
        self.assertEqual(self.merkez.dolu_soket, 1)
        self.assertIn(oturum.oturum_no, self.servis.oturum_deposu)

    def test_en_bos_istasyon_secilir(self):
        # AC destekleyen iki istasyondan Sungurlu daha boş (3 soket)
        oturum = self.servis.sarj_baslat("EA-001", "AC", 60)
        self.assertEqual(oturum.istasyon_no, "IS-02")

    def test_istasyon_elle_secilebilir(self):
        oturum = self.servis.sarj_baslat("EA-001", "AC", 60, istasyon_no="is-01")
        self.assertEqual(oturum.istasyon_no, "IS-01")

    def test_ev_sarjina_saat_verilebilir(self):
        oturum = self.servis.sarj_baslat("EA-001", "EV", 90, baslama_saati=14)
        self.assertIsInstance(oturum, EvSarjOturumu)
        self.assertFalse(oturum.gece_mi())

    def test_bilinmeyen_tur_ve_uyumsuz_istasyon(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.servis.sarj_baslat("EA-001", "XY", 80)
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.servis.sarj_baslat("EA-001", "DC", 80, istasyon_no="IS-02")

    def test_hedef_mevcut_seviyeden_buyuk_olmali(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.servis.sarj_baslat("EA-001", "AC", 10)
        # Hatalı istekte soket ayrılmamalı
        self.assertEqual(self.sungurlu.dolu_soket, 0)

    def test_arac_ayni_anda_iki_kez_sarj_olamaz(self):
        self.servis.sarj_baslat("EA-001", "DC", 80)
        with self.assertRaises(GecersizOturumDurumuHatasi):
            self.servis.sarj_baslat("EA-001", "AC", 90)

    def test_bos_istasyon_yoksa_hata(self):
        self.servis.arac_kaydet("EA-002", 50, 10, 16)
        self.servis.sarj_baslat("EA-001", "EV", 80)
        with self.assertRaises(IstasyonDoluHatasi):
            self.servis.sarj_baslat("EA-002", "EV", 80)

    def test_sarj_bitir_seviyeyi_ve_soketi_gunceller(self):
        oturum = self.servis.sarj_baslat("EA-001", "DC", 80)
        ucret = self.servis.sarj_bitir(oturum.oturum_no)
        # 36 kWh * 12.5 + 15
        self.assertEqual(ucret, 465.0)
        self.assertEqual(self.servis.batarya_seviyesi_getir("EA-001"), 80)
        self.assertEqual(self.merkez.dolu_soket, 0)
        self.assertEqual(oturum.durum, "bitti")

    def test_sarj_iptal_soketi_birakir(self):
        oturum = self.servis.sarj_baslat("EA-001", "AC", 70)
        self.servis.sarj_iptal(oturum.oturum_no)
        self.assertEqual(oturum.durum, "iptal")
        self.assertEqual(self.sungurlu.dolu_soket, 0)
        # İptalden sonra seviye değişmez
        self.assertEqual(self.servis.batarya_seviyesi_getir("EA-001"), 20)

    def test_biten_oturum_iptal_edilemez(self):
        oturum = self.servis.sarj_baslat("EA-001", "AC", 70)
        self.servis.sarj_bitir(oturum.oturum_no)
        with self.assertRaises(GecersizOturumDurumuHatasi):
            self.servis.sarj_iptal(oturum.oturum_no)

    def test_toplam_ucret_farkli_turleri_toplar(self):
        # %20 -> %50 AC: 18 kWh * 8 = 144 TL
        ilk = self.servis.sarj_baslat("EA-001", "AC", 50)
        self.servis.sarj_bitir(ilk.oturum_no)
        # %50 -> %80 gece ev şarjı: 18 kWh * 1.9 = 34.2 TL
        ikinci = self.servis.sarj_baslat("EA-001", "EV", 80, baslama_saati=23)
        self.servis.sarj_bitir(ikinci.oturum_no)
        self.assertEqual(self.servis.toplam_ucret("EA-001"), 178.2)

    def test_arac_raporu(self):
        oturum = self.servis.sarj_baslat("EA-001", "DC", 80)
        self.servis.sarj_bitir(oturum.oturum_no)
        rapor = self.servis.arac_raporu("ea-001")
        self.assertEqual(rapor["batarya_seviyesi"], 80)
        self.assertEqual(rapor["sarj_sayisi"], 1)
        self.assertEqual(rapor["toplam_enerji_kwh"], 36.0)
        self.assertEqual(rapor["toplam_ucret"], 465.0)
        self.assertEqual(rapor["tur_dagilimi"], {"DC Hızlı": 1})

    def test_istasyon_raporu(self):
        self.servis.sarj_baslat("EA-001", "EV", 80)
        rapor = {satir["istasyon_no"]: satir for satir in self.servis.istasyon_raporu()}
        self.assertEqual(rapor["EV-01"]["doluluk_orani"], 100.0)
        self.assertEqual(rapor["IS-02"]["dolu_soket"], 0)

    def test_repr(self):
        self.assertEqual(repr(self.servis), "SarjServisi(1 araç, 3 istasyon, 0 oturum)")


class SahteSefer:
    # Sefer modülünün şarj tarafına gösterdiği kısım; testler Ömer'in koduna bağlı kalmasın diye
    def __init__(self, arac_no, gereken_seviye, gereken_enerji_kwh, durum="planlandi"):
        self.sefer_no = "SF-0001"
        self.arac_no = arac_no
        self._gereken_seviye = gereken_seviye
        self.gereken_enerji_kwh = gereken_enerji_kwh
        self.durum = durum

    def gereken_seviye(self):
        return self._gereken_seviye


class SeferBaglantisiTestleri(unittest.TestCase):

    def setUp(self):
        SarjOturumu.sayaclari_sifirla()
        self.servis = SarjServisi()
        self.servis.istasyon_ekle(SarjIstasyonu("IS-01", "Çorum Merkez", 2, ["DC", "AC"]))
        # 60 kWh batarya, %25 dolu (15 kWh), 100 km'de 20 kWh harcıyor
        self.servis.arac_kaydet("EA-001", 60, 25, 20)

    def test_mevcut_enerji_ve_menzil(self):
        self.assertEqual(self.servis.mevcut_enerji_kwh("EA-001"), 15.0)
        # 15 kWh / 20 kWh * 100 = 75 km
        self.assertEqual(self.servis.menzil_km("EA-001"), 75.0)

    def test_gereken_kwh(self):
        # 180 km için 36 kWh gerekir, 15 kWh var → 21 kWh eksik
        self.assertEqual(self.servis.gereken_kwh("EA-001", 180), 21.0)
        self.assertEqual(self.servis.gereken_kwh("EA-001", 50), 0)

    def test_gecersiz_mesafe(self):
        for mesafe in [0, -10, 2000, "100"]:
            with self.assertRaises(GecersizSarjDegeriHatasi):
                self.servis.gereken_kwh("EA-001", mesafe)

    def test_yeterli_menzil_var_mi(self):
        self.assertTrue(self.servis.yeterli_menzil_var_mi("EA-001", 75))
        self.assertFalse(self.servis.yeterli_menzil_var_mi("EA-001", 76))

    def test_sefer_icin_sarj_et(self):
        oturum = self.servis.sefer_icin_sarj_et("EA-001", 70)
        self.assertIsInstance(oturum, HizliSarjOturumu)
        self.assertEqual(oturum.durum, "bitti")
        self.assertEqual(self.servis.batarya_seviyesi_getir("EA-001"), 70)

    def test_seviye_yetiyorsa_sarj_yapilmaz(self):
        self.assertIsNone(self.servis.sefer_icin_sarj_et("EA-001", 20))
        self.assertEqual(len(self.servis.oturum_deposu), 0)

    def test_sefer_oncesi_hazirla(self):
        sefer = SahteSefer("ea-001", 71, 36)
        oturum = self.servis.sefer_oncesi_hazirla(sefer, tur="AC")
        self.assertIsInstance(oturum, NormalSarjOturumu)
        self.assertEqual(self.servis.batarya_seviyesi_getir("EA-001"), 71)

    def test_imkansiz_sefer_reddedilir(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.servis.sefer_oncesi_hazirla(SahteSefer("EA-001", 130, 90))

    def test_enerji_tuket(self):
        # 6 kWh = 60 kWh bataryanın %10'u
        self.assertEqual(self.servis.enerji_tuket("EA-001", 6), 15.0)
        # Seviye 0'ın altına inmez
        self.assertEqual(self.servis.enerji_tuket("EA-001", 100), 0)

    def test_gecersiz_enerji_reddedilir(self):
        for kwh in [-1, "5", True]:
            with self.assertRaises(GecersizSarjDegeriHatasi):
                self.servis.enerji_tuket("EA-001", kwh)

    def test_sefer_sonrasi_guncelle(self):
        self.servis.sefer_icin_sarj_et("EA-001", 80)
        sefer = SahteSefer("EA-001", 70, 36, durum="tamamlandi")
        # %80 - 36 kWh (%60) = %20
        self.assertEqual(self.servis.sefer_sonrasi_guncelle(sefer), 20.0)

    def test_bitmemis_sefer_dusulmez(self):
        with self.assertRaises(GecersizSarjDegeriHatasi):
            self.servis.sefer_sonrasi_guncelle(SahteSefer("EA-001", 50, 10, durum="yolda"))
        self.assertEqual(self.servis.batarya_seviyesi_getir("EA-001"), 25)

    def test_tam_senaryo(self):
        # Şarj → sefer → tüketim → rapor zinciri
        sefer = SahteSefer("EA-001", 75, 30)
        self.servis.sefer_oncesi_hazirla(sefer)
        sefer.durum = "tamamlandi"
        self.servis.sefer_sonrasi_guncelle(sefer)
        rapor = self.servis.arac_raporu("EA-001")
        self.assertEqual(rapor["batarya_seviyesi"], 25.0)
        self.assertEqual(rapor["sarj_sayisi"], 1)


class DemoTestleri(unittest.TestCase):

    def setUp(self):
        # Demo ekrana yazdırır; testte çıktı bir değişkende toplanır
        self.cikti = io.StringIO()
        with redirect_stdout(self.cikti):
            self.servis = demo.calistir()
        self.metin = self.cikti.getvalue()

    def test_demo_hatasiz_calisir_ve_butun_bolumleri_yazar(self):
        for bolum in ["1) İstasyonlar", "2) Araçlar", "3) Şarj işlemleri",
                      "4) Sefer bağlantısı", "5) Hata yönetimi",
                      "6) Araç raporları", "7) Çok biçimlilik"]:
            self.assertIn(bolum, self.metin)

    def test_demo_sonundaki_durum(self):
        self.assertEqual(len(self.servis.kayitli_araclar()), 3)
        self.assertEqual(len(self.servis.oturum_deposu.biten_oturumlar()), 4)
        self.assertEqual(self.servis.batarya_seviyesi_getir("EA-001"), 10)
        self.assertEqual(self.servis.toplam_ucret(), 985.5)

    def test_demo_hatalari_yakalar(self):
        # Beş hatalı deneme de yakalanmalı, hiçbiri "çalıştı" dememeli
        self.assertNotIn("hata beklenirken çalıştı", self.metin)
        self.assertIn("AracBulunamadiHatasi", self.metin)
        self.assertIn("GecersizOturumDurumuHatasi", self.metin)

    def test_demo_tekrar_calistirilabilir(self):
        # Sayaçlar sıfırlandığı için ikinci çalıştırma aynı numaralarla başlar
        with redirect_stdout(io.StringIO()):
            ikinci = demo.calistir()
        self.assertIn("SO-0001", ikinci.oturum_deposu)
        self.assertEqual(ikinci.toplam_ucret(), self.servis.toplam_ucret())


if __name__ == "__main__":
    unittest.main()
