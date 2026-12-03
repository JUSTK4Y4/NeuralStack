# uygulama/moduller/sarj/hatalar.py
# Şarj modülüne ait özel hata sınıfları


class SarjHatasi(Exception):
    pass


class GecersizBataryaSeviyesiHatasi(SarjHatasi):
    def __init__(self, deger):
        self.deger = deger
        super().__init__(f"Geçersiz batarya seviyesi: {deger} (0-100 arası olmalı)")


class GecersizSarjDegeriHatasi(SarjHatasi):
    pass


class GecersizOturumDurumuHatasi(SarjHatasi):
    def __init__(self, oturum_no, mevcut_durum, islem):
        self.oturum_no = oturum_no
        self.mevcut_durum = mevcut_durum
        self.islem = islem
        super().__init__(
            f"{oturum_no} oturumu '{mevcut_durum}' durumunda; '{islem}' yapılamaz"
        )


class IstasyonDoluHatasi(SarjHatasi):
    pass


class OturumBulunamadiHatasi(SarjHatasi):
    pass


class IstasyonBulunamadiHatasi(SarjHatasi):
    pass


class KayitZatenVarHatasi(SarjHatasi):
    pass


# Serviste kayıtlı olmayan bir araçla işlem yapılırsa
class AracBulunamadiHatasi(SarjHatasi):
    pass
