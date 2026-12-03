import math
from abc import ABC , abstractmethod
from datetime import datetime , timedelta
from uygulama.moduller.sefer.hatalar import (GecersizSeferDegeriHatasi, GecersizSeferDurumuHatasi, YetersizBataryaHatasi,
)

class Sefer(ABC):
    MAKS_MESAFE_KM = 1500
    MAKS_KAPASITE_KWH = 200
    YEDEK_SEVIYE = 10
    toplam_sefer = 0
    _sonraki_numara= 1

    DURUM_PLANLANDI = "planlandi"
    DURUM_YOLDA = "yolda"
    DURUM_TAMAMLANDI = "tamamlandi"
    DURUM_IPTAL = "iptal"
    DURUMLAR = (DURUM_PLANLANDI, DURUM_YOLDA, DURUM_TAMAMLANDI, DURUM_IPTAL)

    def __init__(self,arac_no, surucu_adi, cikis_yeri, varis_yeri, mesafe_km, batarya_kapasitesi_kwh, planlanan_baslangic):
        #değerler kontrol burda kontrol ediliyo
        self.arac_no = arac_no
        self.surucu_adi = surucu_adi
        self.cikis_yeri = cikis_yeri
        self.varis_yeri = varis_yeri
        self.mesafe_km = mesafe_km
        self.batarya_kapasitesi_kwh = batarya_kapasitesi_kwh
        self.planlanan_baslangic = planlanan_baslangic

        self._sefer_no = Sefer._numara_uret()
        self._durum = Sefer.DURUM_PLANLANDI
        Sefer.toplam_sefer +=1

    #her sefer kendine göre bu 4 metodu uygulayacak
    @abstractmethod
    def km_basina_tuketim_kwh(self):
        pass

    @abstractmethod
    def ortalama_hiz_kmh(self):
        pass

    @abstractmethod
    def ucret_hesapla(self):
        pass

    @abstractmethod
    def sefer_turu(self):
        pass

    # getter ve setterlar

    @property
    def sefer_no(self):
        return self._sefer_no

    @property
    def durum(self):
        return self._durum

    @property
    def arac_no(self):
        return self._arac_no

    @arac_no.setter
    def arac_no(self, deger):
        self._arac_no = Sefer._metin_dogrula(deger, "Araç numarası").upper()

    @property
    def surucu_adi(self):
        return self._surucu_adi

    @surucu_adi.setter
    def surucu_adi(self, deger):
        self._surucu_adi = Sefer._metin_dogrula(deger, "Sürücü adı")

    @property
    def cikis_yeri(self):
        return self._cikis_yeri

    @cikis_yeri.setter
    def cikis_yeri(self, deger):
        yer = Sefer._metin_dogrula(deger, "Çıkış yeri")
        if hasattr(self, "_varis_yeri") and Sefer._ayni_yer_mi(yer, self._varis_yeri):
            raise GecersizSeferDegeriHatasi("Çıkış ve varış yeri aynı olamaz")
        self._cikis_yeri = yer

    @property
    def varis_yeri(self):
        return self._varis_yeri

    @varis_yeri.setter
    def varis_yeri(self, deger):
        yer = Sefer._metin_dogrula(deger, "Varış yeri")
        if Sefer._ayni_yer_mi(yer, self._cikis_yeri):
            raise GecersizSeferDegeriHatasi("Çıkış ve varış yeri aynı olamaz")
        self._varis_yeri = yer

    @property
    def mesafe_km(self):
        return self._mesafe_km

    @mesafe_km.setter
    def mesafe_km(self, deger):
        self._mesafe_km = Sefer._sayi_dogrula(deger, "Mesafe", Sefer.MAKS_MESAFE_KM)

    @property
    def batarya_kapasitesi_kwh(self):
        return self._batarya_kapasitesi_kwh

    @batarya_kapasitesi_kwh.setter
    def batarya_kapasitesi_kwh(self, deger):
        self._batarya_kapasitesi_kwh = Sefer._sayi_dogrula(
            deger, "Batarya kapasitesi", Sefer.MAKS_KAPASITE_KWH
        )

    @property
    def planlanan_baslangic(self):
        return self._planlanan_baslangic

    @planlanan_baslangic.setter
    def planlanan_baslangic(self, deger):
        if not isinstance(deger, datetime):
            raise GecersizSeferDegeriHatasi("Planlanan başlangıç bir tarih-saat olmalı")
        self._planlanan_baslangic = deger
    
     # sarj ve süre hesapları kısmı 

    @property
    def gereken_enerji_kwh(self):
        return round(self._mesafe_km * self.km_basina_tuketim_kwh(), 2)

    def gereken_seviye(self):
        yuzde = Sefer.kwh_yuzdeye_cevir(self.gereken_enerji_kwh, self._batarya_kapasitesi_kwh)
        # round olmazsa 60.0000001 gibi bi sayı 61 e yuvarlanıyo
        return math.ceil(round(yuzde, 2)) + Sefer.YEDEK_SEVIYE

    def batarya_yeterli_mi(self, mevcut_seviye):
        seviye = Sefer.seviye_dogrula(mevcut_seviye)
        return seviye >= self.gereken_seviye()

    def tahmini_sure_dk(self):
        return round(self._mesafe_km / self.ortalama_hiz_kmh() * 60)

    @property
    def tahmini_bitis(self):
        return self._planlanan_baslangic + timedelta(minutes=self.tahmini_sure_dk())

    # class metotları, sayaç bütün seferler için ortak

    @classmethod
    def _numara_uret(cls):
        # sayaç Sefer'de duruyo ki alt sınıflar da aynı sırayı kullansın
        numara = Sefer._sonraki_numara
        Sefer._sonraki_numara += 1
        return f"SF-{numara:04d}"

    @classmethod
    def sayaclari_sifirla(cls):
        Sefer.toplam_sefer = 0
        Sefer._sonraki_numara = 1

    # static metotlar kısmı

    @staticmethod
    def kwh_yuzdeye_cevir(kwh, kapasite_kwh):
        return kwh * 100 / kapasite_kwh

    @staticmethod
    def seviye_dogrula(deger):
        if type(deger) not in (int, float):
            raise GecersizSeferDegeriHatasi("Batarya seviyesi sayı olmalı")
        if not (0 <= deger <= 100):
            raise GecersizSeferDegeriHatasi(f"Batarya seviyesi 0-100 arası olmalı: {deger}")
        return deger

    @staticmethod
    def _metin_dogrula(deger, alan_adi):
        if type(deger) is not str or not deger.strip():
            raise GecersizSeferDegeriHatasi(f"{alan_adi} boş olamaz")
        return deger.strip()

    @staticmethod
    def _sayi_dogrula(deger, alan_adi, ust_sinir):
        if type(deger) not in (int, float):
            raise GecersizSeferDegeriHatasi(f"{alan_adi} sayı olmalı")
        if not (0 < deger <= ust_sinir):
            raise GecersizSeferDegeriHatasi(f"{alan_adi} 0-{ust_sinir} arası olmalı")
        return float(deger)

    @staticmethod
    def _ayni_yer_mi(birinci, ikinci):
        return birinci.casefold() == ikinci.casefold()

    def __str__(self):
        return (f"[{self._sefer_no}] {self.sefer_turu()} | {self._arac_no} | "
                f"{self._cikis_yeri} -> {self._varis_yeri} | "
                f"{self._mesafe_km:g} km | {self._durum}")

    
    # durum değiştirme kısmı

    def baslat(self, mevcut_seviye):
        self._durum_kontrol(Sefer.DURUM_PLANLANDI, "başlatma")
        if not self.batarya_yeterli_mi(mevcut_seviye):
            raise YetersizBataryaHatasi(self._sefer_no, mevcut_seviye, self.gereken_seviye())
        self._durum = Sefer.DURUM_YOLDA

    def tamamla(self):
        self._durum_kontrol(Sefer.DURUM_YOLDA, "tamamlama")
        self._durum = Sefer.DURUM_TAMAMLANDI

    def iptal_et(self):
        self._durum_kontrol(Sefer.DURUM_PLANLANDI, "iptal")
        self._durum = Sefer.DURUM_IPTAL

    def aktif_mi(self):
        return self._durum in (Sefer.DURUM_PLANLANDI, Sefer.DURUM_YOLDA)

    def _durum_kontrol(self, beklenen, islem):
        # durum beklenen değilse işlem yapılamıyo
        if self._durum != beklenen:
            raise GecersizSeferDurumuHatasi(self._sefer_no, self._durum, islem)

    # sözlük kısmı json a kaydederken lazım olcak

    def sozluge_donustur(self):
        return {
            "tur": self.sefer_turu(),
            "sefer_no": self._sefer_no,
            "arac_no": self._arac_no,
            "surucu_adi": self._surucu_adi,
            "cikis_yeri": self._cikis_yeri,
            "varis_yeri": self._varis_yeri,
            "mesafe_km": self._mesafe_km,
            "batarya_kapasitesi_kwh": self._batarya_kapasitesi_kwh,
            "planlanan_baslangic": self._planlanan_baslangic.isoformat(),
            "durum": self._durum,
        }

    @classmethod
    def sozlukten(cls, bilgiler):
        # cls hangi sınıftan çağrılırsa o sınıftan sefer kuruyo
        sefer = cls(bilgiler["arac_no"], bilgiler["surucu_adi"],
                    bilgiler["cikis_yeri"], bilgiler["varis_yeri"],
                    bilgiler["mesafe_km"], bilgiler["batarya_kapasitesi_kwh"],
                    datetime.fromisoformat(bilgiler["planlanan_baslangic"]))
        durum = bilgiler.get("durum", Sefer.DURUM_PLANLANDI)
        if durum not in Sefer.DURUMLAR:
            raise GecersizSeferDegeriHatasi(f"Bilinmeyen durum: {durum}")
        sefer._durum = durum
        if "sefer_no" in bilgiler:
            sefer._sefer_no = bilgiler["sefer_no"]
            # sayaç yüklenen numaradan sonra devam etsin aynı numara çıkmasın
            numara = int(bilgiler["sefer_no"][3:])
            if numara >= Sefer._sonraki_numara:
                Sefer._sonraki_numara = numara + 1
        return sefer

    # dunder metotlar kısmı

    def __repr__(self):
        return (f"{type(self).__name__}(sefer_no={self._sefer_no!r}, "
                f"arac_no={self._arac_no!r}, durum={self._durum!r})")

    def __eq__(self, other):
        if not isinstance(other, Sefer):
            return NotImplemented
        return self._sefer_no == other._sefer_no

    def __hash__(self):
        return hash(self._sefer_no)

    def __lt__(self, other):
        # sıralarken erken başlayan sefer önce gelsin
        if not isinstance(other, Sefer):
            return NotImplemented
        return self._planlanan_baslangic < other._planlanan_baslangic
        