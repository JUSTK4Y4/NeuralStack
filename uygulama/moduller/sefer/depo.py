import json

from uygulama.moduller.sefer.temel import Sefer
from uygulama.moduller.sefer.hatalar import GecersizSeferDegeriHatasi, SeferBulunamadiHatasi
from uygulama.moduller.sefer.uygulamalar import (
    SehirIciSefer,
    SehirlerArasiSefer,
    TeslimatSeferi,
    AcilDurumSeferi,
)


class SeferDeposu:
    # seferlerin tutulduğu yer, sefer no ile bulunuyo
    # json dan okurken tür adından hangi sınıf olduğu bulunuyo
    TURLER = {
        "Şehir içi": SehirIciSefer,
        "Şehirler arası": SehirlerArasiSefer,
        "Teslimat": TeslimatSeferi,
        "Acil durum": AcilDurumSeferi,
    }

    def __init__(self):
        self._seferler = {}

    # ekleme bulma silme kısmı

    def ekle(self, sefer):
        if not isinstance(sefer, Sefer):
            raise GecersizSeferDegeriHatasi("Depoya sadece sefer eklenebilir")
        if sefer.sefer_no in self._seferler:
            raise GecersizSeferDegeriHatasi(f"{sefer.sefer_no} zaten depoda var")
        self._seferler[sefer.sefer_no] = sefer

    def bul(self, sefer_no):
        if sefer_no not in self._seferler:
            raise SeferBulunamadiHatasi(f"{sefer_no} numaralı sefer bulunamadı")
        return self._seferler[sefer_no]

    def sil(self, sefer_no):
        sefer = self.bul(sefer_no)
        del self._seferler[sefer_no]
        return sefer

    # listeleme kısmı, sıralama __lt__ ile başlangıç saatine göre

    def hepsi(self):
        return sorted(self._seferler.values())

    def araca_gore(self, arac_no):
        arac_no = arac_no.strip().upper()
        return [sefer for sefer in self.hepsi() if sefer.arac_no == arac_no]

    def duruma_gore(self, durum):
        return [sefer for sefer in self.hepsi() if sefer.durum == durum]

    # dunder kısmı

    def __len__(self):
        return len(self._seferler)

    def __contains__(self, oge):
        # hem sefer no hem sefer nesnesi ile bakılabiliyo
        if isinstance(oge, Sefer):
            oge = oge.sefer_no
        return oge in self._seferler

    def __iter__(self):
        return iter(self.hepsi())

    # json dosyası kısmı

    def kaydet(self, dosya_yolu):
        veriler = [sefer.sozluge_donustur() for sefer in self.hepsi()]
        with open(dosya_yolu, "w", encoding="utf-8") as dosya:
            json.dump(veriler, dosya, ensure_ascii=False, indent=2)

    @classmethod
    def yukle(cls, dosya_yolu):
        depo = cls()
        with open(dosya_yolu, encoding="utf-8") as dosya:
            veriler = json.load(dosya)
        for bilgiler in veriler:
            depo.ekle(SeferDeposu.sozlukten_sefer(bilgiler))
        return depo

    @staticmethod
    def sozlukten_sefer(bilgiler):
        # her tür kendi sozlukten metodunu kullanıyo
        tur = bilgiler.get("tur")
        if tur not in SeferDeposu.TURLER:
            raise GecersizSeferDegeriHatasi(f"Bilinmeyen sefer türü: {tur}")
        return SeferDeposu.TURLER[tur].sozlukten(bilgiler)