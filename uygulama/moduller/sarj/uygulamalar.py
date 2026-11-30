from uygulama.moduller.sarj.temel import SarjOturumu
from uygulama.moduller.sarj.hatalar import GecersizSarjDegeriHatasi


class HizliSarjOturumu(SarjOturumu):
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
    GUC_KW = 22
    BIRIM_UCRET = 8.0

    def guc_kw(self):
        return NormalSarjOturumu.GUC_KW

    def ucret_hesapla(self):
        return round(self.enerji_kwh * NormalSarjOturumu.BIRIM_UCRET, 2)

    def oturum_turu(self):
        return "AC Normal"


class EvSarjOturumu(SarjOturumu):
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
