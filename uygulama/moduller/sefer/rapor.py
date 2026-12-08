from uygulama.moduller.sefer.temel import Sefer
from uygulama.moduller.sefer.depo import SeferDeposu
from uygulama.moduller.sefer.hatalar import GecersizSeferDegeriHatasi


class SeferRaporu:
    # depodaki seferlerden rapor çıkarılıyo, depo bunun içinde duruyo (has-a)

    def __init__(self, depo):
        if not isinstance(depo, SeferDeposu):
            raise GecersizSeferDegeriHatasi("Rapor için sefer deposu lazım")
        self._depo = depo

    @property
    def depo(self):
        return self._depo

    def _gecerli_seferler(self):
        # iptal olanlar rapora girmiyo
        return [sefer for sefer in self._depo if sefer.durum != Sefer.DURUM_IPTAL]

    # toplamlar kısmı

    def toplam_ucret(self):
        return sum(sefer.ucret_hesapla() for sefer in self._gecerli_seferler())

    def toplam_mesafe_km(self):
        return sum(sefer.mesafe_km for sefer in self._gecerli_seferler())

    def ture_gore_ucret(self):
        # her türün toplam ücreti sözlükte tutuluyo
        sonuc = {}
        for sefer in self._gecerli_seferler():
            tur = sefer.sefer_turu()
            sonuc[tur] = sonuc.get(tur, 0) + sefer.ucret_hesapla()
        return sonuc

    def duruma_gore_sayilar(self):
        return {durum: len(self._depo.duruma_gore(durum)) for durum in Sefer.DURUMLAR}

    # araç ve sürücü kısmı

    def arac_ozeti(self, arac_no):
        seferler = [sefer for sefer in self._depo.araca_gore(arac_no)
                    if sefer.durum != Sefer.DURUM_IPTAL]
        return {
            "arac_no": arac_no.strip().upper(),
            "sefer_sayisi": len(seferler),
            "toplam_km": sum(sefer.mesafe_km for sefer in seferler),
            "toplam_enerji_kwh": round(sum(sefer.gereken_enerji_kwh for sefer in seferler), 1),
            "toplam_ucret": sum(sefer.ucret_hesapla() for sefer in seferler),
        }

    def surucu_siralamasi(self):
        # sürücüler toplam km ye göre büyükten küçüğe diziliyo
        kmler = {}
        for sefer in self._gecerli_seferler():
            kmler[sefer.surucu_adi] = kmler.get(sefer.surucu_adi, 0) + sefer.mesafe_km
        return sorted(kmler.items(), key=lambda ikili: ikili[1], reverse=True)

    def en_uzun_seferler(self, adet=3):
        if type(adet) is not int or adet <= 0:
            raise GecersizSeferDegeriHatasi("Adet pozitif tam sayı olmalı")
        uzundan_kisaya = sorted(self._gecerli_seferler(), key=lambda sefer: sefer.mesafe_km, reverse=True)
        return uzundan_kisaya[:adet]

    # geciken seferler kısmı, generator ile tek tek veriliyo

    def geciken_seferler(self, simdi):
        for sefer in self._depo:
            if sefer.durum == Sefer.DURUM_PLANLANDI and sefer.planlanan_baslangic < simdi:
                yield sefer
            elif sefer.durum == Sefer.DURUM_YOLDA and sefer.tahmini_bitis < simdi:
                yield sefer

    def __str__(self):
        satirlar = [
            f"Toplam sefer: {len(self._depo)}",
            f"Toplam mesafe: {self.toplam_mesafe_km():g} km",
            f"Toplam ücret: {self.toplam_ucret():g} TL",
        ]
        for tur, ucret in self.ture_gore_ucret().items():
            satirlar.append(f"  {tur}: {ucret:g} TL")
        return "\n".join(satirlar)