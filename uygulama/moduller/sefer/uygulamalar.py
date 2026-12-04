from uygulama.moduller.sefer.temel import Sefer
from uygulama.moduller.sefer.hatalar import GecersizSeferDegeriHatasi


class SehirIciSefer(Sefer):
    # şehir içi sefer kısmı, duraklarda bekleme oluyo
    ACILIS_UCRETI = 50
    KM_UCRETI = 6
    DURAK_UCRETI = 10
    DURAK_BEKLEME_DK = 3
    MAKS_DURAK = 50

    def __init__(self, arac_no, surucu_adi, cikis_yeri, varis_yeri, mesafe_km,
                 batarya_kapasitesi_kwh, planlanan_baslangic, durak_sayisi=0):
        super().__init__(arac_no, surucu_adi, cikis_yeri, varis_yeri, mesafe_km,
                         batarya_kapasitesi_kwh, planlanan_baslangic)
        self.durak_sayisi = durak_sayisi

    @property
    def durak_sayisi(self):
        return self._durak_sayisi

    @durak_sayisi.setter
    def durak_sayisi(self, deger):
        if type(deger) is not int or not (0 <= deger <= SehirIciSefer.MAKS_DURAK):
            raise GecersizSeferDegeriHatasi(f"Durak sayısı 0-{SehirIciSefer.MAKS_DURAK} arası tam sayı olmalı")
        self._durak_sayisi = deger

    def km_basina_tuketim_kwh(self):
        return 0.16

    def ortalama_hiz_kmh(self):
        return 30

    def ucret_hesapla(self):
        return (SehirIciSefer.ACILIS_UCRETI + self.mesafe_km * SehirIciSefer.KM_UCRETI
                + self._durak_sayisi * SehirIciSefer.DURAK_UCRETI)

    def sefer_turu(self):
        return "Şehir içi"

    def tahmini_sure_dk(self):
        # yol süresine durak beklemeleri ekleniyo
        return super().tahmini_sure_dk() + self._durak_sayisi * SehirIciSefer.DURAK_BEKLEME_DK

    def sozluge_donustur(self):
        bilgiler = super().sozluge_donustur()
        bilgiler["durak_sayisi"] = self._durak_sayisi
        return bilgiler

    @classmethod
    def sozlukten(cls, bilgiler):
        sefer = super().sozlukten(bilgiler)
        sefer.durak_sayisi = bilgiler.get("durak_sayisi", 0)
        return sefer

    

class SehirlerArasiSefer(Sefer):
    # şehirler arası kısmı, uzun yolda mola veriliyo
    KM_UCRETI = 4
    OTOYOL_KM_UCRETI = 1
    MOLA_ARALIGI_DK = 120
    MOLA_SURESI_DK = 15

    def __init__(self, arac_no, surucu_adi, cikis_yeri, varis_yeri, mesafe_km,
                 batarya_kapasitesi_kwh, planlanan_baslangic, otoyol_mu=True):
        super().__init__(arac_no, surucu_adi, cikis_yeri, varis_yeri, mesafe_km,
                         batarya_kapasitesi_kwh, planlanan_baslangic)
        self.otoyol_mu = otoyol_mu

    @property
    def otoyol_mu(self):
        return self._otoyol_mu

    @otoyol_mu.setter
    def otoyol_mu(self, deger):
        if type(deger) is not bool:
            raise GecersizSeferDegeriHatasi("Otoyol bilgisi True ya da False olmalı")
        self._otoyol_mu = deger

    def km_basina_tuketim_kwh(self):
        # otoyolda hız yüksek o yüzden daha çok harcıyo
        if self._otoyol_mu:
            return 0.22
        return 0.18

    def ortalama_hiz_kmh(self):
        if self._otoyol_mu:
            return 100
        return 70

    def ucret_hesapla(self):
        ucret = self.mesafe_km * SehirlerArasiSefer.KM_UCRETI
        if self._otoyol_mu:
            ucret += self.mesafe_km * SehirlerArasiSefer.OTOYOL_KM_UCRETI
        return ucret

    def sefer_turu(self):
        return "Şehirler arası"

    def tahmini_sure_dk(self):
        # her 2 saatte 15 dk mola
        yol_suresi = super().tahmini_sure_dk()
        mola_sayisi = yol_suresi // SehirlerArasiSefer.MOLA_ARALIGI_DK
        return yol_suresi + mola_sayisi * SehirlerArasiSefer.MOLA_SURESI_DK

    def sozluge_donustur(self):
        bilgiler = super().sozluge_donustur()
        bilgiler["otoyol_mu"] = self._otoyol_mu
        return bilgiler

    @classmethod
    def sozlukten(cls, bilgiler):
        sefer = super().sozlukten(bilgiler)
        sefer.otoyol_mu = bilgiler.get("otoyol_mu", True)
        return sefer

    

class TeslimatSeferi(Sefer):
    # teslimat kısmı, yük arttıkça tüketim artıyo
    MAKS_YUK_KG = 1000
    KM_UCRETI = 5
    TESLIMAT_UCRETI = 25
    TESLIMAT_BEKLEME_DK = 10

    def __init__(self, arac_no, surucu_adi, cikis_yeri, varis_yeri, mesafe_km,
                 batarya_kapasitesi_kwh, planlanan_baslangic, yuk_kg=0,
                 teslimat_noktalari=None):
        super().__init__(arac_no, surucu_adi, cikis_yeri, varis_yeri, mesafe_km,
                         batarya_kapasitesi_kwh, planlanan_baslangic)
        self.yuk_kg = yuk_kg
        # varsayılan liste yerine None, yoksa bütün seferler aynı listeyi kullanıyo
        self._teslimat_noktalari = []
        if teslimat_noktalari is not None:
            for nokta in teslimat_noktalari:
                self.teslimat_ekle(nokta)

    @property
    def yuk_kg(self):
        return self._yuk_kg

    @yuk_kg.setter
    def yuk_kg(self, deger):
        if type(deger) not in (int, float) or not (0 <= deger <= TeslimatSeferi.MAKS_YUK_KG):
            raise GecersizSeferDegeriHatasi(f"Yük 0-{TeslimatSeferi.MAKS_YUK_KG} kg arası olmalı")
        self._yuk_kg = deger

    @property
    def teslimat_noktalari(self):
        # dışarıya kopyası veriliyo liste dışardan değişmesin
        return tuple(self._teslimat_noktalari)

    def teslimat_ekle(self, nokta):
        self._teslimat_noktalari.append(Sefer._metin_dogrula(nokta, "Teslimat noktası"))

    def km_basina_tuketim_kwh(self):
        # her 100 kg yük 0.005 kwh ekliyo
        return 0.2 + self._yuk_kg * 0.00005

    def ortalama_hiz_kmh(self):
        return 45

    def ucret_hesapla(self):
        return (self.mesafe_km * TeslimatSeferi.KM_UCRETI
                + len(self._teslimat_noktalari) * TeslimatSeferi.TESLIMAT_UCRETI)

    def sefer_turu(self):
        return "Teslimat"

    def tahmini_sure_dk(self):
        return (super().tahmini_sure_dk()
                + len(self._teslimat_noktalari) * TeslimatSeferi.TESLIMAT_BEKLEME_DK)

    def __str__(self):
        return super().__str__() + f" | {len(self._teslimat_noktalari)} teslimat"

    def sozluge_donustur(self):
        bilgiler = super().sozluge_donustur()
        bilgiler["yuk_kg"] = self._yuk_kg
        bilgiler["teslimat_noktalari"] = list(self._teslimat_noktalari)
        return bilgiler

    @classmethod
    def sozlukten(cls, bilgiler):
        sefer = super().sozlukten(bilgiler)
        sefer.yuk_kg = bilgiler.get("yuk_kg", 0)
        for nokta in bilgiler.get("teslimat_noktalari", []):
            sefer.teslimat_ekle(nokta)
        return sefer


class AcilDurumSeferi(Sefer):
    # acil durum kısmı, ücret yok ama bataryada daha fazla yedek kalıyo
    EK_YEDEK_SEVIYE = 10

    def km_basina_tuketim_kwh(self):
        return 0.25

    def ortalama_hiz_kmh(self):
        return 80

    def ucret_hesapla(self):
        return 0

    def sefer_turu(self):
        return "Acil durum"

    def gereken_seviye(self):
        # normal yedeğin üstüne %10 daha
        return super().gereken_seviye() + AcilDurumSeferi.EK_YEDEK_SEVIYE