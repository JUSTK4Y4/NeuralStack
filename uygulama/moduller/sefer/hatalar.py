class SeferHatasi(Exception):
    # sefer kısmının ortak hata yeri
    pass

class GecersizSeferDegeriHatasi(SeferHatasi):
    # sefer kısmındaki uyuşmayan değerlerin hata kısmı
    pass

class GecersizSeferDurumuHatasi(SeferHatasi):
    def __init__(self,sefer_no,mevcut_durum,islem):
        self.sefer_no = sefer_no
        self.mevcut_durum = mevcut_durum
        self.islem = islem
        super().__init__(f"{sefer_no} seferi '{mevcut_durum}' durumunda; '{islem}' yapılamaz")


class YetersizBataryaHatasi(SeferHatasi):
    def __init__(self,sefer_no,mevcut_seviye,gereken_seviye):
        self.sefer_no = sefer_no
        self.mevcut_seviye = mevcut_seviye
        self.gereken_seviye = gereken_seviye
        super().__init__(f"{sefer_no} için batarya yetersiz: %{mevcut_seviye} var , " f"en az %{gereken_seviye} gerekli")

class SeferBulunamadiHatasi(SeferHatasi):
    pass
class SeferCakismasiHatasi(SeferHatasi):
    # aynı araçla aynı anda birden fazla sefer olmaz
    pass  

