# uygulama/moduller/sarj/temel.py
# Bütün şarj oturumu türlerinin ortak soyut sınıfı

from abc import ABC, abstractmethod
from datetime import datetime

from uygulama.moduller.sarj.hatalar import (
    GecersizBataryaSeviyesiHatasi,
    GecersizSarjDegeriHatasi,
    GecersizOturumDurumuHatasi,
)


class SarjOturumu(ABC):
    # Sınıf değişkenleri: bütün nesneler için ortak
    MIN_SEVIYE = 0
    MAKS_SEVIYE = 100
    MAKS_KAPASITE_KWH = 200
    toplam_oturum = 0
    _sonraki_numara = 1

    # Oturumun geçebileceği durumlar
    DURUM_PLANLANDI = "planlandi"
    DURUM_AKTIF = "aktif"
    DURUM_BITTI = "bitti"
    DURUM_IPTAL = "iptal"

    def __init__(self, arac_no, istasyon_no, batarya_kapasitesi_kwh,
                 baslangic_seviyesi, hedef_seviye):
        # Atamalar ayarlayıcı metotlardan geçer, böylece doğrulama yapılır
        self.arac_no = arac_no
        self.istasyon_no = istasyon_no
        self.batarya_kapasitesi_kwh = batarya_kapasitesi_kwh
        self.baslangic_seviyesi = baslangic_seviyesi
        self.hedef_seviye = hedef_seviye

        self._oturum_no = SarjOturumu._numara_uret()
        self._durum = SarjOturumu.DURUM_PLANLANDI
        self._baslama_zamani = None
        self._bitis_zamani = None
        SarjOturumu.toplam_oturum += 1

    # ---------- Soyut metotlar: her alt sınıf kendine göre yazar ----------

    @abstractmethod
    def guc_kw(self):
        pass

    @abstractmethod
    def ucret_hesapla(self):
        pass

    @abstractmethod
    def oturum_turu(self):
        pass

    # ---------- Kapsüllenmiş özellikler (okuyucu + ayarlayıcı) ----------

    @property
    def oturum_no(self):
        return self._oturum_no

    @property
    def durum(self):
        return self._durum

    @property
    def baslama_zamani(self):
        return self._baslama_zamani

    @property
    def bitis_zamani(self):
        return self._bitis_zamani

    @property
    def arac_no(self):
        return self._arac_no

    @arac_no.setter
    def arac_no(self, deger):
        self._arac_no = self._kimlik_temizle(deger, "Araç kimliği")

    @property
    def istasyon_no(self):
        return self._istasyon_no

    @istasyon_no.setter
    def istasyon_no(self, deger):
        self._istasyon_no = self._kimlik_temizle(deger, "İstasyon kimliği")

    @property
    def batarya_kapasitesi_kwh(self):
        return self._batarya_kapasitesi_kwh

    @batarya_kapasitesi_kwh.setter
    def batarya_kapasitesi_kwh(self, deger):
        if not isinstance(deger, (int, float)) or isinstance(deger, bool):
            raise GecersizSarjDegeriHatasi("Batarya kapasitesi sayı olmalı")
        if deger <= 0 or deger > SarjOturumu.MAKS_KAPASITE_KWH:
            raise GecersizSarjDegeriHatasi(
                f"Batarya kapasitesi 0-{SarjOturumu.MAKS_KAPASITE_KWH} kWh arası olmalı"
            )
        self._batarya_kapasitesi_kwh = float(deger)

    @property
    def baslangic_seviyesi(self):
        return self._baslangic_seviyesi

    @baslangic_seviyesi.setter
    def baslangic_seviyesi(self, deger):
        seviye = SarjOturumu.seviye_dogrula(deger)
        # Nesne oluşturulduktan sonra değiştirilirse hedefle çakışmamalı
        if hasattr(self, "_hedef_seviye") and seviye >= self._hedef_seviye:
            raise GecersizSarjDegeriHatasi("Başlangıç seviyesi hedeften küçük olmalı")
        self._baslangic_seviyesi = seviye

    @property
    def hedef_seviye(self):
        return self._hedef_seviye

    @hedef_seviye.setter
    def hedef_seviye(self, deger):
        seviye = SarjOturumu.seviye_dogrula(deger)
        if seviye <= self._baslangic_seviyesi:
            raise GecersizSarjDegeriHatasi(
                f"Hedef seviye ({seviye}) başlangıç seviyesinden "
                f"({self._baslangic_seviyesi}) büyük olmalı"
            )
        self._hedef_seviye = seviye

    @property
    def enerji_kwh(self):
        return SarjOturumu.yuzdeyi_kwh_yap(
            self._hedef_seviye - self._baslangic_seviyesi, self._batarya_kapasitesi_kwh
        )

    # ---------- Nesne metotları ----------

    def tahmini_sure_dk(self):
        # guc_kw() her alt sınıfta farklı olduğu için sonuç da türe göre değişir
        return round(self.enerji_kwh / self.guc_kw() * 60)

    def baslat(self):
        if self._durum != SarjOturumu.DURUM_PLANLANDI:
            raise GecersizOturumDurumuHatasi(self._oturum_no, self._durum, "başlatma")
        self._durum = SarjOturumu.DURUM_AKTIF
        self._baslama_zamani = datetime.now()

    def bitir(self):
        if self._durum != SarjOturumu.DURUM_AKTIF:
            raise GecersizOturumDurumuHatasi(self._oturum_no, self._durum, "bitirme")
        self._durum = SarjOturumu.DURUM_BITTI
        self._bitis_zamani = datetime.now()

    def iptal_et(self):
        if self._durum == SarjOturumu.DURUM_BITTI:
            raise GecersizOturumDurumuHatasi(self._oturum_no, self._durum, "iptal")
        self._durum = SarjOturumu.DURUM_IPTAL

    def aktif_mi(self):
        return self._durum == SarjOturumu.DURUM_AKTIF

    def sozluge_donustur(self):
        return {
            "oturum_no": self._oturum_no,
            "tur": self.oturum_turu(),
            "arac_no": self._arac_no,
            "istasyon_no": self._istasyon_no,
            "batarya_kapasitesi_kwh": self._batarya_kapasitesi_kwh,
            "baslangic_seviyesi": self._baslangic_seviyesi,
            "hedef_seviye": self._hedef_seviye,
            "enerji_kwh": round(self.enerji_kwh, 2),
            "durum": self._durum,
        }

    # ---------- Sınıf metotları: sınıfın kendisiyle çalışır ----------

    @classmethod
    def sozlukten(cls, veri):
        # cls hangi alt sınıftan çağrıldıysa o türde nesne üretir
        gerekli = ["arac_no", "istasyon_no", "batarya_kapasitesi_kwh",
                   "baslangic_seviyesi", "hedef_seviye"]
        eksik = [anahtar for anahtar in gerekli if anahtar not in veri]
        if eksik:
            raise GecersizSarjDegeriHatasi(f"Eksik alanlar: {', '.join(eksik)}")
        return cls(*(veri[anahtar] for anahtar in gerekli))

    @classmethod
    def _numara_uret(cls):
        numara = SarjOturumu._sonraki_numara
        SarjOturumu._sonraki_numara += 1
        return f"SO-{numara:04d}"

    @classmethod
    def sayaclari_sifirla(cls):
        # Testlerde sayaçları sıfırlamak için
        SarjOturumu.toplam_oturum = 0
        SarjOturumu._sonraki_numara = 1

    # ---------- Statik metotlar: nesneye de sınıfa da ihtiyaç duymaz ----------

    @staticmethod
    def seviye_dogrula(deger):
        if not isinstance(deger, (int, float)) or isinstance(deger, bool):
            raise GecersizBataryaSeviyesiHatasi(deger)
        if deger < SarjOturumu.MIN_SEVIYE or deger > SarjOturumu.MAKS_SEVIYE:
            raise GecersizBataryaSeviyesiHatasi(deger)
        return deger

    @staticmethod
    def yuzdeyi_kwh_yap(yuzde, kapasite_kwh):
        return kapasite_kwh * yuzde / 100

    @staticmethod
    def _kimlik_temizle(deger, alan_adi):
        if not isinstance(deger, str) or not deger.strip():
            raise GecersizSarjDegeriHatasi(f"{alan_adi} boş olamaz")
        return deger.strip().upper()

    # ---------- Python özel metotları (çift alt çizgili) ----------

    def __str__(self):
        return (f"[{self._oturum_no}] {self.oturum_turu()} | {self._arac_no} @ "
                f"{self._istasyon_no} | %{self._baslangic_seviyesi} -> "
                f"%{self._hedef_seviye} | {self._durum}")

    def __repr__(self):
        return (f"{type(self).__name__}(arac_no={self._arac_no!r}, "
                f"istasyon_no={self._istasyon_no!r}, "
                f"batarya_kapasitesi_kwh={self._batarya_kapasitesi_kwh}, "
                f"baslangic_seviyesi={self._baslangic_seviyesi}, "
                f"hedef_seviye={self._hedef_seviye})")

    def __eq__(self, diger):
        if not isinstance(diger, SarjOturumu):
            return NotImplemented
        return self._oturum_no == diger._oturum_no

    def __hash__(self):
        return hash(self._oturum_no)
