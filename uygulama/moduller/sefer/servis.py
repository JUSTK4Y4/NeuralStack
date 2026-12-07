from uygulama.moduller.sefer.temel import Sefer
from uygulama.moduller.sefer.depo import SeferDeposu
from uygulama.moduller.sefer.hatalar import GecersizSeferDegeriHatasi, SeferCakismasiHatasi


class SeferServisi:
    # seferlerin planlanıp yönetildiği yer, depo bunun içinde duruyo (has-a)
    MAKS_GUNLUK_SURUS_DK = 540  # sürücü günde en fazla 9 saat

    def __init__(self, depo=None):
        # depo verilmezse yenisi açılıyo
        if depo is None:
            depo = SeferDeposu()
        self._depo = depo

    @property
    def depo(self):
        return self._depo

    # planlama kısmı

    def planla(self, sefer):
        if sefer.gereken_seviye() > 100:
            raise GecersizSeferDegeriHatasi(
                f"{sefer.sefer_no} için %{sefer.gereken_seviye()} gerekiyo, tam dolu batarya bile yetmez")
        self._arac_cakisma_kontrol(sefer)
        self._surucu_sure_kontrol(sefer)
        self._depo.ekle(sefer)
        return sefer

    def _arac_cakisma_kontrol(self, yeni):
        # aynı araç aynı saatlerde iki sefere çıkamıyo
        for sefer in self._depo.araca_gore(yeni.arac_no):
            if sefer.durum != Sefer.DURUM_IPTAL and SeferServisi.zamanlar_cakisiyor_mu(sefer, yeni):
                raise SeferCakismasiHatasi(
                    f"{yeni.arac_no} aracı o saatlerde {sefer.sefer_no} seferinde")

    def _surucu_sure_kontrol(self, yeni):
        gun = yeni.planlanan_baslangic.date()
        toplam = self.surucu_gunluk_surus_dk(yeni.surucu_adi, gun) + yeni.tahmini_sure_dk()
        if toplam > SeferServisi.MAKS_GUNLUK_SURUS_DK:
            raise SeferCakismasiHatasi(
                f"{yeni.surucu_adi} o gün {toplam} dk sürmüş olur, sınır {SeferServisi.MAKS_GUNLUK_SURUS_DK} dk")

    def surucu_gunluk_surus_dk(self, surucu_adi, gun):
        # o gün sürücünün iptal olmayan seferlerinin toplam süresi
        toplam = 0
        for sefer in self._depo.hepsi():
            if (sefer.durum != Sefer.DURUM_IPTAL
                    and sefer.surucu_adi.casefold() == surucu_adi.strip().casefold()
                    and sefer.planlanan_baslangic.date() == gun):
                toplam += sefer.tahmini_sure_dk()
        return toplam

    def arac_gunluk_plan(self, arac_no, gun):
        return [sefer for sefer in self._depo.araca_gore(arac_no)
                if sefer.planlanan_baslangic.date() == gun]

    @staticmethod
    def zamanlar_cakisiyor_mu(birinci, ikinci):
        # biri bitmeden öbürü başlıyosa çakışıyo
        return (birinci.planlanan_baslangic < ikinci.tahmini_bitis
                and ikinci.planlanan_baslangic < birinci.tahmini_bitis)

    # durum kısmı, sefer numarasıyla yapılıyo

    def baslat(self, sefer_no, mevcut_seviye):
        sefer = self._depo.bul(sefer_no)
        sefer.baslat(mevcut_seviye)
        return sefer

    def tamamla(self, sefer_no):
        sefer = self._depo.bul(sefer_no)
        sefer.tamamla()
        return sefer

    def iptal_et(self, sefer_no):
        sefer = self._depo.bul(sefer_no)
        sefer.iptal_et()
        return sefer

    def eksik_seviye(self, sefer_no, mevcut_seviye):
        # sefere çıkmak için bataryaya daha yüzde kaç lazım
        sefer = self._depo.bul(sefer_no)
        return max(0, sefer.gereken_seviye() - Sefer.seviye_dogrula(mevcut_seviye))