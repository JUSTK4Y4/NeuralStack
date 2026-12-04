# uygulama/moduller/sarj/servis.py
# Bölüm 5: Şarj servisi (iş mantığı): araç kaydı, şarj başlat/bitir, ücret ve raporlar
# Bölüm 6: Sefer modülüyle bağlantı (menzil, sefer öncesi şarj, sefer sonrası tüketim)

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
    MAKS_MESAFE_KM = 1500
    # Sefer modülündeki 'tamamlandi' durumu
    SEFER_TAMAMLANDI = "tamamlandi"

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

    # ---------- Bölüm 6: Sefer modülü için ----------

    def mevcut_enerji_kwh(self, arac_no):
        arac = self._arac_getir(arac_no)
        return round(SarjOturumu.yuzdeyi_kwh_yap(arac["seviye"], arac["kapasite"]), 2)

    def menzil_km(self, arac_no):
        # Bataryadaki enerjiyle gidilebilecek yol: enerji / tüketim * 100
        arac = self._arac_getir(arac_no)
        return round(self.mevcut_enerji_kwh(arac_no) / arac["tuketim"] * 100, 1)

    def gereken_kwh(self, arac_no, mesafe_km):
        # Mesafe için gereken enerji; mevcut enerji yetiyorsa 0
        arac = self._arac_getir(arac_no)
        if not SarjServisi._aralikta_mi(mesafe_km, SarjServisi.MAKS_MESAFE_KM):
            raise GecersizSarjDegeriHatasi(f"Mesafe 0-{SarjServisi.MAKS_MESAFE_KM} km arası olmalı")
        ihtiyac = mesafe_km * arac["tuketim"] / 100
        return round(max(0, ihtiyac - self.mevcut_enerji_kwh(arac_no)), 2)

    def yeterli_menzil_var_mi(self, arac_no, mesafe_km):
        return self.gereken_kwh(arac_no, mesafe_km) == 0

    def sefer_icin_sarj_et(self, arac_no, gereken_seviye, tur="DC"):
        # Sefer modülünün hesapladığı yüzdeye kadar şarj eder; zaten yetiyorsa None döner
        seviye = SarjOturumu.seviye_dogrula(gereken_seviye)
        if self.batarya_seviyesi_getir(arac_no) >= seviye:
            return None
        oturum = self.sarj_baslat(arac_no, tur, seviye)
        self.sarj_bitir(oturum.oturum_no)
        return oturum

    def sefer_oncesi_hazirla(self, sefer, tur="DC"):
        # Sefer nesnesinden araç ve gereken seviye okunur (sefer modülünü import etmeden)
        gereken = sefer.gereken_seviye()
        if gereken > SarjOturumu.MAKS_SEVIYE:
            raise GecersizSarjDegeriHatasi(
                f"{sefer.arac_no} için %{gereken} gerekiyor; tam dolu batarya bile yetmez"
            )
        return self.sefer_icin_sarj_et(sefer.arac_no, gereken, tur)

    def enerji_tuket(self, arac_no, kwh):
        # Sefer bitince harcanan enerji bataryadan düşülür; seviye 0'ın altına inmez
        if not isinstance(kwh, (int, float)) or isinstance(kwh, bool) or kwh < 0:
            raise GecersizSarjDegeriHatasi("Tüketilen enerji negatif olmayan bir sayı olmalı")
        arac = self._arac_getir(arac_no)
        dusulen_yuzde = kwh * 100 / arac["kapasite"]
        arac["seviye"] = round(max(SarjOturumu.MIN_SEVIYE, arac["seviye"] - dusulen_yuzde), 1)
        return arac["seviye"]

    def sefer_sonrasi_guncelle(self, sefer):
        # Sadece tamamlanmış seferin enerjisi düşülür
        if sefer.durum != SarjServisi.SEFER_TAMAMLANDI:
            raise GecersizSarjDegeriHatasi(f"{sefer.sefer_no} henüz tamamlanmadı")
        return self.enerji_tuket(sefer.arac_no, sefer.gereken_enerji_kwh)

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
