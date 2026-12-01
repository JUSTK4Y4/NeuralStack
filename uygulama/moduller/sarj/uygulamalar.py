from uygulama.moduller.sarj.temel import SarjOturumu
from uygulama.moduller.sarj.hatalar import (
    GecersizSarjDegeriHatasi,
    IstasyonDoluHatasi,
)


class HizliSarjOturumu(SarjOturumu):
    TUR_KODU = "DC"
    GUC_KW = 120
    BIRIM_UCRET = 12.5
    HIZMET_BEDELI = 15
    YAVASLAMA_ESIGI = 80
    YAVAS_GUC_ORANI = 0.5

    def guc_kw(self):
        return HizliSarjOturumu.GUC_KW

    def ucret_hesapla(self):
        return round(self.enerji_kwh * HizliSarjOturumu.BIRIM_UCRET
                     + HizliSarjOturumu.HIZMET_BEDELI, 2)

    def oturum_turu(self):
        return "DC Hızlı"

    def tahmini_sure_dk(self):
        esik = HizliSarjOturumu.YAVASLAMA_ESIGI
        hizli_yuzde = max(0, min(self.hedef_seviye, esik) - self.baslangic_seviyesi)
        yavas_yuzde = max(0, self.hedef_seviye - max(self.baslangic_seviyesi, esik))

        hizli_kwh = self.yuzdeyi_kwh_yap(hizli_yuzde, self.batarya_kapasitesi_kwh)
        yavas_kwh = self.yuzdeyi_kwh_yap(yavas_yuzde, self.batarya_kapasitesi_kwh)
        yavas_guc = self.guc_kw() * HizliSarjOturumu.YAVAS_GUC_ORANI

        dakika = hizli_kwh / self.guc_kw() * 60 + yavas_kwh / yavas_guc * 60
        return round(dakika)


class NormalSarjOturumu(SarjOturumu):
    TUR_KODU = "AC"
    GUC_KW = 22
    BIRIM_UCRET = 8.0

    def guc_kw(self):
        return NormalSarjOturumu.GUC_KW

    def ucret_hesapla(self):
        return round(self.enerji_kwh * NormalSarjOturumu.BIRIM_UCRET, 2)

    def oturum_turu(self):
        return "AC Normal"


class EvSarjOturumu(SarjOturumu):
    TUR_KODU = "EV"
    GUC_KW = 7.4
    GUNDUZ_UCRET = 3.2
    GECE_UCRET = 1.9
    GECE_BASLANGIC = 22
    GECE_BITIS = 6

    def __init__(self, arac_no, istasyon_no, batarya_kapasitesi_kwh,
                 baslangic_seviyesi, hedef_seviye, baslama_saati=22):
        super().__init__(arac_no, istasyon_no, batarya_kapasitesi_kwh,
                         baslangic_seviyesi, hedef_seviye)
        self.baslama_saati = baslama_saati

    @property
    def baslama_saati(self):
        return self._baslama_saati

    @baslama_saati.setter
    def baslama_saati(self, deger):
        if not isinstance(deger, int) or isinstance(deger, bool):
            raise GecersizSarjDegeriHatasi("Başlama saati tam sayı olmalı")
        if deger < 0 or deger > 23:
            raise GecersizSarjDegeriHatasi("Başlama saati 0-23 arası olmalı")
        self._baslama_saati = deger

    def gece_mi(self):
        saat = self._baslama_saati
        return saat >= EvSarjOturumu.GECE_BASLANGIC or saat < EvSarjOturumu.GECE_BITIS

    def guc_kw(self):
        return EvSarjOturumu.GUC_KW

    def ucret_hesapla(self):
        if self.gece_mi():
            birim = EvSarjOturumu.GECE_UCRET
        else:
            birim = EvSarjOturumu.GUNDUZ_UCRET
        return round(self.enerji_kwh * birim, 2)

    def oturum_turu(self):
        return "Ev (gece)" if self.gece_mi() else "Ev (gündüz)"

    def sozluge_donustur(self):
        veri = super().sozluge_donustur()
        veri["baslama_saati"] = self._baslama_saati
        return veri


class SarjIstasyonu:
    TURLER = ("DC", "AC", "EV")
    MAKS_SOKET = 20
    toplam_istasyon = 0

    def __init__(self, istasyon_no, konum, soket_sayisi, desteklenen_turler):
        self._dolu_soket = 0
        self.istasyon_no = istasyon_no
        self.konum = konum
        self.soket_sayisi = soket_sayisi
        self.desteklenen_turler = desteklenen_turler
        SarjIstasyonu.toplam_istasyon += 1


    @property
    def istasyon_no(self):
        return self._istasyon_no

    @istasyon_no.setter
    def istasyon_no(self, deger):
        self._istasyon_no = SarjIstasyonu._metni_temizle(deger, "İstasyon numarası").upper()

    @property
    def konum(self):
        return self._konum

    @konum.setter
    def konum(self, deger):
        self._konum = SarjIstasyonu._metni_temizle(deger, "Konum")

    @property
    def soket_sayisi(self):
        return self._soket_sayisi

    @soket_sayisi.setter
    def soket_sayisi(self, deger):
        if not isinstance(deger, int) or isinstance(deger, bool):
            raise GecersizSarjDegeriHatasi("Soket sayısı tam sayı olmalı")
        if deger < 1 or deger > SarjIstasyonu.MAKS_SOKET:
            raise GecersizSarjDegeriHatasi(
                f"Soket sayısı 1-{SarjIstasyonu.MAKS_SOKET} arası olmalı"
            )
        if deger < self._dolu_soket:
            raise GecersizSarjDegeriHatasi(
                f"{self._dolu_soket} soket kullanımda; sayı {deger} yapılamaz"
            )
        self._soket_sayisi = deger

    @property
    def desteklenen_turler(self):
        return self._desteklenen_turler

    @desteklenen_turler.setter
    def desteklenen_turler(self, deger):
        if isinstance(deger, str):
            deger = [deger]
        if not isinstance(deger, (list, tuple)) or not deger:
            raise GecersizSarjDegeriHatasi("En az bir şarj türü desteklenmeli")
        turler = []
        for tur in deger:
            if not SarjIstasyonu.tur_gecerli_mi(tur):
                raise GecersizSarjDegeriHatasi(
                    f"Geçersiz tür: {tur} (izin verilenler: {', '.join(SarjIstasyonu.TURLER)})"
                )
            tur = tur.strip().upper()
            if tur not in turler:
                turler.append(tur)
        self._desteklenen_turler = tuple(turler)

    @property
    def dolu_soket(self):
        return self._dolu_soket


    def bos_soket_sayisi(self):
        return self._soket_sayisi - self._dolu_soket

    def dolu_mu(self):
        return self.bos_soket_sayisi() == 0

    def doluluk_orani(self):
        return round(self._dolu_soket / self._soket_sayisi * 100, 1)

    def turu_destekliyor_mu(self, tur):
        if not isinstance(tur, str):
            return False
        return tur.strip().upper() in self._desteklenen_turler

    def oturumu_destekliyor_mu(self, oturum):
        return self.turu_destekliyor_mu(getattr(oturum, "TUR_KODU", None))

    def soket_ayir(self):
        if self.dolu_mu():
            raise IstasyonDoluHatasi(f"{self._istasyon_no} istasyonunda boş soket yok")
        self._dolu_soket += 1

    def soket_birak(self):
        if self._dolu_soket == 0:
            raise GecersizSarjDegeriHatasi(
                f"{self._istasyon_no} istasyonunda bırakılacak dolu soket yok"
            )
        self._dolu_soket -= 1

    def sozluge_donustur(self):
        return {
            "istasyon_no": self._istasyon_no,
            "konum": self._konum,
            "soket_sayisi": self._soket_sayisi,
            "dolu_soket": self._dolu_soket,
            "desteklenen_turler": list(self._desteklenen_turler),
        }


    @classmethod
    def sozlukten(cls, veri):
        gerekli = ["istasyon_no", "konum", "soket_sayisi", "desteklenen_turler"]
        eksik = [anahtar for anahtar in gerekli if anahtar not in veri]
        if eksik:
            raise GecersizSarjDegeriHatasi(f"Eksik alanlar: {', '.join(eksik)}")
        return cls(*(veri[anahtar] for anahtar in gerekli))

    @classmethod
    def sayaci_sifirla(cls):
        SarjIstasyonu.toplam_istasyon = 0

    @staticmethod
    def tur_gecerli_mi(tur):
        return isinstance(tur, str) and tur.strip().upper() in SarjIstasyonu.TURLER

    @staticmethod
    def _metni_temizle(deger, alan_adi):
        if not isinstance(deger, str) or not deger.strip():
            raise GecersizSarjDegeriHatasi(f"{alan_adi} boş olamaz")
        return deger.strip()


    def __str__(self):
        turler = "/".join(self._desteklenen_turler)
        return (f"{self._istasyon_no} ({self._konum}) {turler} | "
                f"{self._dolu_soket}/{self._soket_sayisi} dolu")

    def __repr__(self):
        return (f"SarjIstasyonu(istasyon_no={self._istasyon_no!r}, "
                f"konum={self._konum!r}, soket_sayisi={self._soket_sayisi}, "
                f"desteklenen_turler={list(self._desteklenen_turler)!r})")

    def __eq__(self, diger):
        if not isinstance(diger, SarjIstasyonu):
            return NotImplemented
        return self._istasyon_no == diger._istasyon_no

    def __hash__(self):
        return hash(self._istasyon_no)
