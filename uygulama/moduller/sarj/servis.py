# uygulama/moduller/sarj/servis.py
# Bölüm 5: Şarj servisi (iş mantığı): araç kaydı, şarj başlat/bitir, ücret ve raporlar

from uygulama.moduller.sarj.temel import SarjOturumu
from uygulama.moduller.sarj.uygulamalar import (
    HizliSarjOturumu,
    NormalSarjOturumu,
    EvSarjOturumu,
)
from uygulama.moduller.sarj.depo import SarjOturumuDeposu, IstasyonDeposu
from uygulama.moduller.sarj.hatalar import (
    AracBulunamadiHatasi,
    GecersizOturumDurumuHatasi,
    GecersizSarjDegeriHatasi,
    IstasyonDoluHatasi,
    KayitZatenVarHatasi,
)


class SarjServisi:

    # Tür kodu → oturum sınıfı; yeni bir şarj türü sadece buraya eklenir
    OTURUM_TURLERI = {
        "DC": HizliSarjOturumu,
        "AC": NormalSarjOturumu,
        "EV": EvSarjOturumu,
    }
    MAKS_TUKETIM = 100

    def __init__(self, oturum_deposu=None, istasyon_deposu=None):
        # Depo verilmezse boş bir depo oluşturulur
        self._oturum_deposu = oturum_deposu if oturum_deposu is not None else SarjOturumuDeposu()
        self._istasyon_deposu = istasyon_deposu if istasyon_deposu is not None else IstasyonDeposu()
        # Araçların batarya bilgisi burada tutulur (ekipte araç modülü yok)
        self._araclar = {}

    @property
    def oturum_deposu(self):
        return self._oturum_deposu

    @property
    def istasyon_deposu(self):
        return self._istasyon_deposu

    # ---------- Araç kaydı ----------

    def arac_kaydet(self, arac_no, batarya_kapasitesi_kwh, batarya_seviyesi,
                    tuketim_kwh_100km):
        arac_no = SarjServisi._arac_no_temizle(arac_no)
        if arac_no in self._araclar:
            raise KayitZatenVarHatasi(f"{arac_no} zaten kayıtlı")
        if not SarjServisi._aralikta_mi(batarya_kapasitesi_kwh, SarjOturumu.MAKS_KAPASITE_KWH):
            raise GecersizSarjDegeriHatasi("Batarya kapasitesi 0-200 kWh arası olmalı")
        if not SarjServisi._aralikta_mi(tuketim_kwh_100km, SarjServisi.MAKS_TUKETIM):
            raise GecersizSarjDegeriHatasi("Tüketim 0-100 kWh/100 km arası olmalı")
        self._araclar[arac_no] = {
            "kapasite": float(batarya_kapasitesi_kwh),
            # Seviye kontrolü temel sınıftaki statik metotla yapılır
            "seviye": SarjOturumu.seviye_dogrula(batarya_seviyesi),
            "tuketim": float(tuketim_kwh_100km),
        }
        return arac_no

    def _arac_getir(self, arac_no):
        arac_no = SarjServisi._arac_no_temizle(arac_no)
        if arac_no not in self._araclar:
            raise AracBulunamadiHatasi(f"{arac_no} kayıtlı değil")
        return self._araclar[arac_no]

    def kayitli_araclar(self):
        return list(self._araclar.keys())

    def batarya_seviyesi_getir(self, arac_no):
        return self._arac_getir(arac_no)["seviye"]

    # ---------- İstasyonlar ----------

    def istasyon_ekle(self, istasyon):
        return self._istasyon_deposu.ekle(istasyon)

    def uygun_istasyon_bul(self, tur):
        # En boş uygun istasyon seçilir; hiç yoksa hata
        uygunlar = self._istasyon_deposu.uygun_istasyonlar(tur)
        if not uygunlar:
            raise IstasyonDoluHatasi(f"{tur} türünde boş istasyon yok")
        return uygunlar[0]

    # ---------- Şarj işlemleri ----------

    def sarj_baslat(self, arac_no, tur, hedef_seviye, istasyon_no=None, **ek_bilgi):
        arac = self._arac_getir(arac_no)
        arac_no = SarjServisi._arac_no_temizle(arac_no)

        # Bir araç aynı anda iki yerde şarj olamaz
        aktif = self._oturum_deposu.aracin_aktif_oturumu(arac_no)
        if aktif is not None:
            raise GecersizOturumDurumuHatasi(aktif.oturum_no, aktif.durum, "yeni şarj başlatma")

        tur = tur.strip().upper() if isinstance(tur, str) else tur
        if tur not in SarjServisi.OTURUM_TURLERI:
            raise GecersizSarjDegeriHatasi(f"Bilinmeyen şarj türü: {tur}")

        if istasyon_no is None:
            istasyon = self.uygun_istasyon_bul(tur)
        else:
            istasyon = self._istasyon_deposu.getir(istasyon_no)
            if not istasyon.turu_destekliyor_mu(tur):
                raise GecersizSarjDegeriHatasi(f"{istasyon.istasyon_no} {tur} şarjı desteklemiyor")

        # Doğru sınıf sözlükten seçilir (çok biçimlilik); ek_bilgi örn. ev şarjının saati
        oturum_sinifi = SarjServisi.OTURUM_TURLERI[tur]
        oturum = oturum_sinifi(arac_no, istasyon.istasyon_no, arac["kapasite"],
                               arac["seviye"], hedef_seviye, **ek_bilgi)

        # Oturum geçerliyse soket ayrılır, şarj başlar ve kaydedilir
        istasyon.soket_ayir()
        oturum.baslat()
        self._oturum_deposu.ekle(oturum)
        return oturum

    def sarj_bitir(self, oturum_no):
        oturum = self._oturum_deposu.getir(oturum_no)
        oturum.bitir()
        # Araç hedef seviyeye ulaşır, soket boşalır
        self._arac_getir(oturum.arac_no)["seviye"] = oturum.hedef_seviye
        self._istasyon_deposu.getir(oturum.istasyon_no).soket_birak()
        return oturum.ucret_hesapla()

    def sarj_iptal(self, oturum_no):
        oturum = self._oturum_deposu.getir(oturum_no)
        aktifti = oturum.aktif_mi()
        oturum.iptal_et()
        # Sadece başlamış oturum soket kullanıyordu
        if aktifti:
            self._istasyon_deposu.getir(oturum.istasyon_no).soket_birak()
        return oturum

    # ---------- Ücret ve raporlar ----------

    def toplam_ucret(self, arac_no=None):
        # Her oturum ücretini kendi türüne göre hesaplar (çok biçimlilik)
        bitenler = self._oturum_deposu.biten_oturumlar(arac_no)
        return round(sum(oturum.ucret_hesapla() for oturum in bitenler), 2)

    def arac_raporu(self, arac_no):
        arac = self._arac_getir(arac_no)
        arac_no = SarjServisi._arac_no_temizle(arac_no)
        bitenler = self._oturum_deposu.biten_oturumlar(arac_no)
        tur_dagilimi = {}
        for oturum in bitenler:
            tur_dagilimi[oturum.oturum_turu()] = tur_dagilimi.get(oturum.oturum_turu(), 0) + 1
        return {
            "arac_no": arac_no,
            "batarya_seviyesi": arac["seviye"],
            "batarya_kapasitesi_kwh": arac["kapasite"],
            "sarj_sayisi": len(bitenler),
            "toplam_enerji_kwh": self._oturum_deposu.toplam_enerji_kwh(arac_no),
            "toplam_ucret": self.toplam_ucret(arac_no),
            "tur_dagilimi": tur_dagilimi,
        }

    def istasyon_raporu(self):
        return [
            {
                "istasyon_no": istasyon.istasyon_no,
                "konum": istasyon.konum,
                "dolu_soket": istasyon.dolu_soket,
                "soket_sayisi": istasyon.soket_sayisi,
                "doluluk_orani": istasyon.doluluk_orani(),
            }
            for istasyon in self._istasyon_deposu
        ]

    # ---------- Yardımcı ----------

    @staticmethod
    def _aralikta_mi(deger, ust_sinir):
        # 0'dan büyük, üst sınırı aşmayan bir sayı mı (bool sayılmaz)
        if not isinstance(deger, (int, float)) or isinstance(deger, bool):
            return False
        return 0 < deger <= ust_sinir

    @staticmethod
    def _arac_no_temizle(arac_no):
        if not isinstance(arac_no, str) or not arac_no.strip():
            raise GecersizSarjDegeriHatasi("Araç numarası boş olamaz")
        return arac_no.strip().upper()

    def __repr__(self):
        return (f"SarjServisi({len(self._araclar)} araç, "
                f"{len(self._istasyon_deposu)} istasyon, {len(self._oturum_deposu)} oturum)")
