# uygulama/moduller/sarj/depo.py
# Bölüm 4: Repository (depo) sınıfları
# Veritabanı yok; nesneler bellekte bir sözlükte tutulur.

from abc import ABC, abstractmethod

from uygulama.moduller.sarj.temel import SarjOturumu
from uygulama.moduller.sarj.uygulamalar import SarjIstasyonu
from uygulama.moduller.sarj.hatalar import (
    GecersizSarjDegeriHatasi,
    IstasyonBulunamadiHatasi,
    KayitZatenVarHatasi,
    OturumBulunamadiHatasi,
)


class TemelDepo(ABC):
    def __init__(self):
        # Anahtar: kayıt numarası, değer: nesnenin kendisi
        self._kayitlar = {}

    # ---------- Alt sınıfların dolduracağı soyut metotlar ----------

    @abstractmethod
    def _anahtar(self, nesne):
        pass

    @abstractmethod
    def _kabul_edilir_mi(self, nesne):
        pass

    @abstractmethod
    def _bulunamadi_hatasi(self, anahtar):
        pass

    # ---------- Ortak işlemler ----------

    def ekle(self, nesne):
        if not self._kabul_edilir_mi(nesne):
            raise GecersizSarjDegeriHatasi(
                f"{type(self).__name__} bu türü kabul etmez: {type(nesne).__name__}"
            )
        anahtar = self._anahtar(nesne)
        if anahtar in self._kayitlar:
            raise KayitZatenVarHatasi(f"{anahtar} zaten kayıtlı")
        self._kayitlar[anahtar] = nesne
        return nesne

    def getir(self, anahtar):
        anahtar = TemelDepo._anahtari_temizle(anahtar)
        if anahtar not in self._kayitlar:
            raise self._bulunamadi_hatasi(anahtar)
        return self._kayitlar[anahtar]

    def var_mi(self, anahtar):
        return TemelDepo._anahtari_temizle(anahtar) in self._kayitlar

    def sil(self, anahtar):
        # getir() kayıt yoksa zaten hata fırlatır
        nesne = self.getir(anahtar)
        del self._kayitlar[self._anahtar(nesne)]
        return nesne

    def tumunu_listele(self):
        return list(self._kayitlar.values())

    def filtrele(self, kosul):
        # kosul: nesne alıp True/False döndüren bir fonksiyon
        return [nesne for nesne in self._kayitlar.values() if kosul(nesne)]

    def temizle(self):
        self._kayitlar.clear()

    @staticmethod
    def _anahtari_temizle(anahtar):
        # "  is-01 " ile "IS-01" aynı kaydı bulsun
        if isinstance(anahtar, str):
            return anahtar.strip().upper()
        return anahtar

    # ---------- Python özel metotları ----------

    def __len__(self):
        return len(self._kayitlar)

    def __contains__(self, anahtar):
        return self.var_mi(anahtar)

    def __iter__(self):
        return iter(list(self._kayitlar.values()))

    def __repr__(self):
        return f"{type(self).__name__}({len(self)} kayıt)"


class SarjOturumuDeposu(TemelDepo):
    def _anahtar(self, nesne):
        return nesne.oturum_no

    def _kabul_edilir_mi(self, nesne):
        return isinstance(nesne, SarjOturumu)

    def _bulunamadi_hatasi(self, anahtar):
        return OturumBulunamadiHatasi(f"{anahtar} numaralı oturum bulunamadı")

    def araca_gore(self, arac_no):
        arac_no = TemelDepo._anahtari_temizle(arac_no)
        return self.filtrele(lambda oturum: oturum.arac_no == arac_no)

    def istasyona_gore(self, istasyon_no):
        istasyon_no = TemelDepo._anahtari_temizle(istasyon_no)
        return self.filtrele(lambda oturum: oturum.istasyon_no == istasyon_no)

    def duruma_gore(self, durum):
        return self.filtrele(lambda oturum: oturum.durum == durum)

    def ture_gore(self, tur_sinifi):
        # Örn. ture_gore(HizliSarjOturumu) → sadece hızlı şarjlar
        return self.filtrele(lambda oturum: isinstance(oturum, tur_sinifi))

    def aktif_oturumlar(self):
        return self.duruma_gore(SarjOturumu.DURUM_AKTIF)

    def aracin_aktif_oturumu(self, arac_no):
        # Bir aracın aynı anda tek aktif oturumu olabilir; yoksa None
        arac_no = TemelDepo._anahtari_temizle(arac_no)
        for oturum in self.aktif_oturumlar():
            if oturum.arac_no == arac_no:
                return oturum
        return None

    def biten_oturumlar(self, arac_no=None):
        bitenler = self.duruma_gore(SarjOturumu.DURUM_BITTI)
        if arac_no is None:
            return bitenler
        arac_no = TemelDepo._anahtari_temizle(arac_no)
        return [oturum for oturum in bitenler if oturum.arac_no == arac_no]

    def toplam_enerji_kwh(self, arac_no=None):
        # Sadece biten oturumlar sayılır
        return round(sum(o.enerji_kwh for o in self.biten_oturumlar(arac_no)), 2)


class IstasyonDeposu(TemelDepo):
    def _anahtar(self, nesne):
        return nesne.istasyon_no

    def _kabul_edilir_mi(self, nesne):
        return isinstance(nesne, SarjIstasyonu)

    def _bulunamadi_hatasi(self, anahtar):
        return IstasyonBulunamadiHatasi(f"{anahtar} numaralı istasyon bulunamadı")

    def bos_olanlar(self):
        return self.filtrele(lambda istasyon: not istasyon.dolu_mu())

    def ture_gore(self, tur):
        return self.filtrele(lambda istasyon: istasyon.turu_destekliyor_mu(tur))

    def konuma_gore(self, aranan):
        # Büyük/küçük harf fark etmeksizin konum içinde arar
        aranan = aranan.strip().casefold()
        return self.filtrele(lambda istasyon: aranan in istasyon.konum.casefold())

    def uygun_istasyonlar(self, tur):
        # Türü destekleyen ve boş soketi olanlar, en boştan en doluya
        uygunlar = [ist for ist in self.ture_gore(tur) if not ist.dolu_mu()]
        return sorted(uygunlar, key=lambda ist: ist.bos_soket_sayisi(), reverse=True)

    def toplam_bos_soket(self):
        return sum(istasyon.bos_soket_sayisi() for istasyon in self._kayitlar.values())
