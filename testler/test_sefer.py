import os
import tempfile
import unittest
from datetime import datetime

from uygulama.moduller.sefer.temel import Sefer
from uygulama.moduller.sefer.hatalar import (
    SeferHatasi,
    GecersizSeferDegeriHatasi,
    GecersizSeferDurumuHatasi,
    YetersizBataryaHatasi,
    SeferBulunamadiHatasi,
    SeferCakismasiHatasi,
)
from uygulama.moduller.sefer.uygulamalar import (
    SehirIciSefer,
    SehirlerArasiSefer,
    TeslimatSeferi,
    AcilDurumSeferi,
)
from uygulama.moduller.sefer.depo import SeferDeposu
from uygulama.moduller.sefer.servis import SeferServisi
from uygulama.moduller.sefer.rapor import SeferRaporu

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

    # sözlük testleri

    def test_sozluge_donustur(self):
        bilgiler = self.sefer.sozluge_donustur()
        self.assertEqual(bilgiler["tur"], "Deneme")
        self.assertEqual(bilgiler["sefer_no"], "SF-0001")
        self.assertEqual(bilgiler["planlanan_baslangic"], "2026-12-01T09:00:00")
        self.assertEqual(bilgiler["durum"], Sefer.DURUM_PLANLANDI)

    def test_sozlukten_ayni_seferi_kurar(self):
        self.sefer.baslat(100)
        kopya = DenemeSeferi.sozlukten(self.sefer.sozluge_donustur())
        self.assertIsInstance(kopya, DenemeSeferi)
        self.assertEqual(kopya.sefer_no, "SF-0001")
        self.assertEqual(kopya.durum, Sefer.DURUM_YOLDA)
        self.assertEqual(kopya.cikis_yeri, "Çorum")
        self.assertEqual(kopya.planlanan_baslangic, BASLANGIC)

    def test_sozlukten_sayac_devam_eder(self):
        bilgiler = self.sefer.sozluge_donustur()
        bilgiler["sefer_no"] = "SF-0010"
        DenemeSeferi.sozlukten(bilgiler)
        self.assertEqual(deneme_seferi().sefer_no, "SF-0011")

    def test_sozlukten_bilinmeyen_durum(self):
        bilgiler = self.sefer.sozluge_donustur()
        bilgiler["durum"] = "uçuyo"
        with self.assertRaises(GecersizSeferDegeriHatasi):
            DenemeSeferi.sozlukten(bilgiler)

    # dunder testleri

    def test_repr_sinif_adini_gosterir(self):
        metin = repr(self.sefer)
        self.assertTrue(metin.startswith("DenemeSeferi("))
        self.assertIn("'SF-0001'", metin)

    def test_esitlik_sefer_numarasina_gore(self):
        kopya = DenemeSeferi.sozlukten(self.sefer.sozluge_donustur())
        self.assertEqual(self.sefer, kopya)
        self.assertNotEqual(self.sefer, deneme_seferi())
        self.assertNotEqual(self.sefer, "SF-0001")

    def test_set_icinde_kullanilabilir(self):
        kopya = DenemeSeferi.sozlukten(self.sefer.sozluge_donustur())
        self.assertEqual(len({self.sefer, kopya}), 1)

    def test_baslangic_saatine_gore_siralanir(self):
        gec = deneme_seferi(planlanan_baslangic=datetime(2026, 12, 1, 15, 0))
        erken = deneme_seferi(planlanan_baslangic=datetime(2026, 12, 1, 7, 0))
        self.assertEqual(sorted([self.sefer, gec, erken]), [erken, self.sefer, gec])
        with self.assertRaises(TypeError):
            self.sefer < 5

class SeferTuruTestleri(unittest.TestCase):
    def setUp(self):
        Sefer.sayaclari_sifirla()
        self.sehir_ici = SehirIciSefer("EA-001", "Ali", "Kızılay", "Çankaya", 30, 80,
                                       BASLANGIC, durak_sayisi=4)
        self.otoyol = SehirlerArasiSefer("EA-002", "Ayşe", "Çorum", "Ankara", 240, 80,
                                         BASLANGIC)
        self.teslimat = TeslimatSeferi("EA-003", "Mehmet", "Depo", "Sungurlu", 90, 80,
                                       BASLANGIC, yuk_kg=400,
                                       teslimat_noktalari=["Market", "Eczane", "Fırın"])
        self.acil = AcilDurumSeferi("EA-004", "Zeynep", "Çorum", "Ankara", 240, 80,
                                    BASLANGIC)

    # şehir içi testleri

    def test_sehir_ici_sure_duraklari_ekler(self):
        # 30 km / 30 km saat = 60 dk, 4 durak x 3 dk = 12 dk
        self.assertEqual(self.sehir_ici.tahmini_sure_dk(), 72)

    def test_sehir_ici_ucret(self):
        # 50 açılış + 30 x 6 + 4 x 10
        self.assertEqual(self.sehir_ici.ucret_hesapla(), 270)

    def test_gecersiz_durak_sayisi(self):
        for deger in [-1, 51, 2.5, "3", True]:
            with self.assertRaises(GecersizSeferDegeriHatasi):
                self.sehir_ici.durak_sayisi = deger

    # şehirler arası testleri

    def test_otoyol_sure_mola_ekler(self):
        # 240 km / 100 = 144 dk, 1 mola 15 dk
        self.assertEqual(self.otoyol.tahmini_sure_dk(), 159)

    def test_otoyol_degilse_yavas_ve_ucuz(self):
        self.otoyol.otoyol_mu = False
        self.assertEqual(self.otoyol.tahmini_sure_dk(), 221)
        self.assertEqual(self.otoyol.ucret_hesapla(), 960)

    def test_otoyol_ucret_ve_seviye(self):
        self.assertEqual(self.otoyol.ucret_hesapla(), 1200)
        # 240 x 0.22 = 52.8 kwh, %66 + 10 yedek
        self.assertEqual(self.otoyol.gereken_seviye(), 76)

    def test_otoyol_bilgisi_bool_olmali(self):
        with self.assertRaises(GecersizSeferDegeriHatasi):
            self.otoyol.otoyol_mu = "evet"

    # teslimat testleri

    def test_teslimat_yuk_tuketimi_arttirir(self):
        self.assertAlmostEqual(self.teslimat.km_basina_tuketim_kwh(), 0.22)
        self.assertEqual(self.teslimat.gereken_enerji_kwh, 19.8)

    def test_teslimat_ucret_ve_sure(self):
        self.assertEqual(self.teslimat.ucret_hesapla(), 525)
        self.assertEqual(self.teslimat.tahmini_sure_dk(), 150)

    def test_teslimat_listesi_disaridan_degismez(self):
        noktalar = self.teslimat.teslimat_noktalari
        self.assertEqual(noktalar, ("Market", "Eczane", "Fırın"))
        with self.assertRaises(AttributeError):
            noktalar.append("Kasap")

    def test_teslimat_listesi_paylasilmaz(self):
        bos1 = TeslimatSeferi("EA-005", "Ali", "Depo", "Osmancık", 60, 80, BASLANGIC)
        bos2 = TeslimatSeferi("EA-006", "Ali", "Depo", "İskilip", 60, 80, BASLANGIC)
        bos1.teslimat_ekle("Bakkal")
        self.assertEqual(bos2.teslimat_noktalari, ())

    def test_gecersiz_yuk_ve_nokta(self):
        for deger in [-5, 1500, "100", None]:
            with self.assertRaises(GecersizSeferDegeriHatasi):
                self.teslimat.yuk_kg = deger
        with self.assertRaises(GecersizSeferDegeriHatasi):
            self.teslimat.teslimat_ekle("  ")

    def test_teslimat_str_teslimat_sayisini_gosterir(self):
        self.assertTrue(str(self.teslimat).endswith("| 3 teslimat"))

    # acil durum testleri

    def test_acil_durum_ek_yedek_ister(self):
        # 240 x 0.25 = 60 kwh, %75 + 10 yedek + 10 ek yedek
        self.assertEqual(self.acil.gereken_seviye(), 95)
        self.assertFalse(self.acil.batarya_yeterli_mi(90))

    # çok biçimlilik testleri

    def test_ayni_metot_her_turde_farkli_ucret(self):
        seferler = [self.sehir_ici, self.otoyol, self.teslimat, self.acil]
        ucretler = [sefer.ucret_hesapla() for sefer in seferler]
        self.assertEqual(ucretler, [270, 1200, 525, 0])

    def test_hepsi_sefer_sayilir(self):
        for sefer in [self.sehir_ici, self.otoyol, self.teslimat, self.acil]:
            self.assertIsInstance(sefer, Sefer)
        self.assertEqual(Sefer.toplam_sefer, 4)

    def test_sozluk_turlerde_ek_bilgiyi_tasir(self):
        for sefer in [self.sehir_ici, self.otoyol, self.teslimat, self.acil]:
            kopya = type(sefer).sozlukten(sefer.sozluge_donustur())
            self.assertEqual(kopya.sozluge_donustur(), sefer.sozluge_donustur())
            self.assertIs(type(kopya), type(sefer))

class SeferDeposuTestleri(unittest.TestCase):
    def setUp(self):
        Sefer.sayaclari_sifirla()
        self.depo = SeferDeposu()
        self.sehir_ici = SehirIciSefer("EA-001", "Ali", "Kızılay", "Çankaya", 30, 80,
                                       datetime(2026, 12, 1, 14, 0), durak_sayisi=4)
        self.otoyol = SehirlerArasiSefer("EA-002", "Ayşe", "Çorum", "Ankara", 240, 80,
                                         datetime(2026, 12, 1, 8, 0))
        self.teslimat = TeslimatSeferi("EA-001", "Mehmet", "Depo", "Sungurlu", 90, 80,
                                       datetime(2026, 12, 1, 10, 0), yuk_kg=400,
                                       teslimat_noktalari=["Market", "Eczane"])
        for sefer in [self.sehir_ici, self.otoyol, self.teslimat]:
            self.depo.ekle(sefer)

    # ekleme bulma silme testleri

    def test_len_ve_in(self):
        self.assertEqual(len(self.depo), 3)
        self.assertIn("SF-0001", self.depo)
        self.assertIn(self.otoyol, self.depo)
        self.assertNotIn("SF-0099", self.depo)

    def test_ayni_sefer_iki_kere_eklenemez(self):
        with self.assertRaises(GecersizSeferDegeriHatasi):
            self.depo.ekle(self.otoyol)

    def test_sefer_olmayan_eklenemez(self):
        with self.assertRaises(GecersizSeferDegeriHatasi):
            self.depo.ekle("SF-0005")

    def test_bul_ve_bulunamadi(self):
        self.assertIs(self.depo.bul("SF-0002"), self.otoyol)
        with self.assertRaises(SeferBulunamadiHatasi):
            self.depo.bul("SF-0099")

    def test_sil(self):
        silinen = self.depo.sil("SF-0001")
        self.assertIs(silinen, self.sehir_ici)
        self.assertEqual(len(self.depo), 2)
        with self.assertRaises(SeferBulunamadiHatasi):
            self.depo.sil("SF-0001")

    # listeleme testleri

    def test_hepsi_saate_gore_sirali(self):
        self.assertEqual(self.depo.hepsi(), [self.otoyol, self.teslimat, self.sehir_ici])
        self.assertEqual(list(self.depo), [self.otoyol, self.teslimat, self.sehir_ici])

    def test_araca_ve_duruma_gore(self):
        self.assertEqual(self.depo.araca_gore(" ea-001 "), [self.teslimat, self.sehir_ici])
        self.otoyol.baslat(100)
        self.assertEqual(self.depo.duruma_gore(Sefer.DURUM_YOLDA), [self.otoyol])
        self.assertEqual(len(self.depo.duruma_gore(Sefer.DURUM_PLANLANDI)), 2)

    # json testleri

    def test_kaydet_ve_yukle(self):
        self.otoyol.baslat(100)
        with tempfile.TemporaryDirectory() as klasor:
            yol = os.path.join(klasor, "seferler.json")
            self.depo.kaydet(yol)
            yeni = SeferDeposu.yukle(yol)
        self.assertEqual(len(yeni), 3)
        teslimat = yeni.bul("SF-0003")
        self.assertIsInstance(teslimat, TeslimatSeferi)
        self.assertEqual(teslimat.teslimat_noktalari, ("Market", "Eczane"))
        self.assertEqual(yeni.bul("SF-0002").durum, Sefer.DURUM_YOLDA)
        self.assertEqual(yeni.bul("SF-0001").durak_sayisi, 4)

    def test_bilinmeyen_tur_yuklenemez(self):
        bilgiler = self.otoyol.sozluge_donustur()
        bilgiler["tur"] = "Uçak"
        with self.assertRaises(GecersizSeferDegeriHatasi):
            SeferDeposu.sozlukten_sefer(bilgiler)


class SeferServisiTestleri(unittest.TestCase):
    def setUp(self):
        Sefer.sayaclari_sifirla()
        self.servis = SeferServisi()
        # otoyol 240 km: 09:00 - 11:39 (159 dk)
        self.ilk = self.servis.planla(
            SehirlerArasiSefer("EA-001", "Ali", "Çorum", "Ankara", 240, 80, BASLANGIC))

    def otoyol(self, arac_no, surucu, saat, dakika=0):
        return SehirlerArasiSefer(arac_no, surucu, "Çorum", "Ankara", 240, 80,
                                  datetime(2026, 12, 1, saat, dakika))

    # planlama testleri

    def test_planlanan_sefer_depoya_girer(self):
        self.assertIn(self.ilk, self.servis.depo)
        self.assertEqual(len(self.servis.depo), 1)

    def test_disaridan_verilen_depo_kullanilir(self):
        depo = SeferDeposu()
        servis = SeferServisi(depo)
        self.assertIs(servis.depo, depo)
        self.assertIsNot(SeferServisi().depo, SeferServisi().depo)

    def test_yuzde_yuzu_gecen_sefer_planlanamaz(self):
        uzun = SehirlerArasiSefer("EA-002", "Ayşe", "Çorum", "İzmir", 900, 80, BASLANGIC)
        with self.assertRaises(GecersizSeferDegeriHatasi):
            self.servis.planla(uzun)
        self.assertNotIn(uzun, self.servis.depo)

    # çakışma testleri

    def test_ayni_arac_ayni_saatte_iki_sefere_cikamaz(self):
        with self.assertRaises(SeferCakismasiHatasi):
            self.servis.planla(self.otoyol("ea-001", "Veli", 10))

    def test_sefer_bitince_ayni_arac_yeniden_cikar(self):
        self.servis.planla(self.otoyol("EA-001", "Veli", 11, 39))
        self.assertEqual(len(self.servis.depo), 2)

    def test_baska_arac_ayni_saatte_cikabilir(self):
        self.servis.planla(self.otoyol("EA-002", "Veli", 9))
        self.assertEqual(len(self.servis.depo), 2)

    def test_iptal_edilen_sefer_cakisma_yapmaz(self):
        self.servis.iptal_et("SF-0001")
        self.servis.planla(self.otoyol("EA-001", "Veli", 9))
        self.assertEqual(len(self.servis.depo), 2)

    def test_zamanlar_cakisiyor_mu(self):
        self.assertTrue(SeferServisi.zamanlar_cakisiyor_mu(self.ilk, self.otoyol("EA-9", "X", 11)))
        self.assertFalse(SeferServisi.zamanlar_cakisiyor_mu(self.ilk, self.otoyol("EA-9", "X", 12)))

    # sürücü süresi testleri

    def test_surucu_gunluk_surus_suresi(self):
        self.servis.planla(self.otoyol("EA-002", "ali", 12))
        self.assertEqual(self.servis.surucu_gunluk_surus_dk("  ALI ", BASLANGIC.date()), 318)

    def test_surucu_9_saati_gecemez(self):
        self.servis.planla(self.otoyol("EA-002", "Ali", 12))
        self.servis.planla(self.otoyol("EA-003", "Ali", 15))
        # 3 x 159 = 477 dk, bir tane daha 636 dk olur
        with self.assertRaises(SeferCakismasiHatasi):
            self.servis.planla(self.otoyol("EA-004", "Ali", 18))

    def test_arac_gunluk_plan(self):
        ikinci = self.servis.planla(self.otoyol("EA-001", "Veli", 13))
        self.servis.planla(self.otoyol("EA-002", "Veli", 9))
        self.assertEqual(self.servis.arac_gunluk_plan("EA-001", BASLANGIC.date()),
                         [self.ilk, ikinci])

    # durum testleri

    def test_servis_ile_baslat_ve_tamamla(self):
        self.servis.baslat("SF-0001", 90)
        self.assertEqual(self.ilk.durum, Sefer.DURUM_YOLDA)
        self.servis.tamamla("SF-0001")
        self.assertEqual(self.ilk.durum, Sefer.DURUM_TAMAMLANDI)

    def test_servis_yetersiz_bataryada_baslatmaz(self):
        with self.assertRaises(YetersizBataryaHatasi):
            self.servis.baslat("SF-0001", 50)
        self.assertEqual(self.servis.eksik_seviye("SF-0001", 50), 26)
        self.assertEqual(self.servis.eksik_seviye("SF-0001", 90), 0)

    def test_olmayan_sefer_bulunamaz(self):
        with self.assertRaises(SeferBulunamadiHatasi):
            self.servis.tamamla("SF-0099")



class SeferRaporuTestleri(unittest.TestCase):
    def setUp(self):
        Sefer.sayaclari_sifirla()
        self.depo = SeferDeposu()
        self.ici = SehirIciSefer("EA-001", "Ali", "Otogar", "Üniversite", 30, 40, BASLANGIC, 4)
        self.arasi = SehirlerArasiSefer("EA-001", "Veli", "Çorum", "Ankara", 240, 80,
                                        datetime(2026, 12, 1, 13, 0))
        self.teslimat = TeslimatSeferi("EA-002", "Ali", "Çorum", "Amasya", 90, 60,
                                       datetime(2026, 12, 1, 10, 0), 400, ["Merzifon", "Suluova", "Merkez"])
        self.acil = AcilDurumSeferi("EA-003", "Ayşe", "Çorum", "Sungurlu", 70, 60,
                                    datetime(2026, 12, 1, 11, 0))
        self.iptal = SehirlerArasiSefer("EA-002", "Veli", "Çorum", "Samsun", 170, 80,
                                        datetime(2026, 12, 1, 15, 0))
        self.iptal.iptal_et()
        for sefer in (self.ici, self.arasi, self.teslimat, self.acil, self.iptal):
            self.depo.ekle(sefer)
        self.rapor = SeferRaporu(self.depo)

    def test_depo_olmadan_rapor_olmaz(self):
        self.assertIs(self.rapor.depo, self.depo)
        with self.assertRaises(GecersizSeferDegeriHatasi):
            SeferRaporu("depo")

    # toplamlar testleri

    def test_toplam_ucret_iptali_saymaz(self):
        # 270 + 1200 + 525 + 0
        self.assertEqual(self.rapor.toplam_ucret(), 1995)

    def test_toplam_mesafe(self):
        self.assertEqual(self.rapor.toplam_mesafe_km(), 430)

    def test_ture_gore_ucret(self):
        self.assertEqual(self.rapor.ture_gore_ucret(), {
            "Şehir içi": 270,
            "Teslimat": 525,
            "Acil durum": 0,
            "Şehirler arası": 1200,
        })

    def test_duruma_gore_sayilar(self):
        self.ici.baslat(90)
        self.ici.tamamla()
        self.assertEqual(self.rapor.duruma_gore_sayilar(),
                         {"planlandi": 3, "yolda": 0, "tamamlandi": 1, "iptal": 1})

    # araç ve sürücü testleri

    def test_arac_ozeti(self):
        ozet = self.rapor.arac_ozeti(" ea-001 ")
        self.assertEqual(ozet["arac_no"], "EA-001")
        self.assertEqual(ozet["sefer_sayisi"], 2)
        self.assertEqual(ozet["toplam_km"], 270)
        self.assertAlmostEqual(ozet["toplam_enerji_kwh"], 57.6)
        self.assertEqual(ozet["toplam_ucret"], 1470)

    def test_iptal_seferli_arac_ozeti(self):
        # EA-002 nin samsun seferi iptal, sadece teslimat sayılıyo
        ozet = self.rapor.arac_ozeti("EA-002")
        self.assertEqual(ozet["sefer_sayisi"], 1)
        self.assertEqual(ozet["toplam_ucret"], 525)

    def test_surucu_siralamasi(self):
        self.assertEqual(self.rapor.surucu_siralamasi(),
                         [("Veli", 240), ("Ali", 120), ("Ayşe", 70)])

    def test_en_uzun_seferler(self):
        self.assertEqual(self.rapor.en_uzun_seferler(2), [self.arasi, self.teslimat])
        self.assertEqual(len(self.rapor.en_uzun_seferler()), 3)

    def test_en_uzun_seferler_hatali_adet(self):
        for hatali in (0, -2, 1.5, "3", True):
            with self.assertRaises(GecersizSeferDegeriHatasi):
                self.rapor.en_uzun_seferler(hatali)

    # geciken seferler testleri

    def test_baslamayan_seferler_gecikir(self):
        simdi = datetime(2026, 12, 1, 12, 0)
        self.assertEqual(list(self.rapor.geciken_seferler(simdi)),
                         [self.ici, self.teslimat, self.acil])

    def test_geciken_seferler_tek_tek_gelir(self):
        gecikenler = self.rapor.geciken_seferler(datetime(2026, 12, 1, 9, 30))
        self.assertIs(next(gecikenler), self.ici)
        with self.assertRaises(StopIteration):
            next(gecikenler)

    def test_yoldaki_sefer_bitis_gecince_gecikir(self):
        # ankara seferi 13:00 da başlıyo 15:39 da bitiyo
        self.arasi.baslat(90)
        self.assertNotIn(self.arasi, list(self.rapor.geciken_seferler(datetime(2026, 12, 1, 15, 0))))
        self.assertIn(self.arasi, list(self.rapor.geciken_seferler(datetime(2026, 12, 1, 16, 0))))

    def test_rapor_yazisi(self):
        yazi = str(self.rapor)
        self.assertIn("Toplam sefer: 5", yazi)
        self.assertIn("Toplam ücret: 1995 TL", yazi)
        self.assertIn("Teslimat: 525 TL", yazi)


if __name__ == "__main__":
    unittest.main()