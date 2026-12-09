# sefer modülünün tek başına çalışan gösterimi
# çalıştırma: python -m uygulama.moduller.sefer.demo

import os
import tempfile
from datetime import datetime

from uygulama.moduller.sefer.temel import Sefer
from uygulama.moduller.sefer.uygulamalar import (
    SehirIciSefer,
    SehirlerArasiSefer,
    TeslimatSeferi,
    AcilDurumSeferi,
)
from uygulama.moduller.sefer.depo import SeferDeposu
from uygulama.moduller.sefer.servis import SeferServisi
from uygulama.moduller.sefer.rapor import SeferRaporu
from uygulama.moduller.sefer.hatalar import SeferHatasi


def baslik(metin):
    print()
    print("=" * 60)
    print(f"  {metin}")
    print("=" * 60)


def saat(sa, dk=0):
    # demodaki bütün seferler 10 aralıkta
    return datetime(2026, 12, 10, sa, dk)


def seferleri_planla(servis):
    baslik("1) Seferler planlanıyo")
    seferler = [
        SehirlerArasiSefer("EA-001", "Ali", "Çorum", "Ankara", 240, 80, saat(8)),
        SehirIciSefer("EA-002", "Ayşe", "Otogar", "Hitit Üniversitesi", 25, 40, saat(9), 5),
        TeslimatSeferi("EA-003", "Mehmet", "Depo", "Sungurlu", 70, 60, saat(10), 300, ["Market", "Eczane"]),
        AcilDurumSeferi("EA-004", "Zeynep", "Çorum", "Osmancık", 60, 50, saat(11)),
        SehirlerArasiSefer("EA-001", "Ali", "Ankara", "Çorum", 240, 80, saat(13)),
    ]
    for sefer in seferler:
        servis.planla(sefer)
        print(f"  + {sefer} | gereken batarya %{sefer.gereken_seviye()}")


def kurallari_dene(servis):
    baslik("2) Kurala uymayan seferler")
    hatalilar = [
        SehirIciSefer("EA-001", "Veli", "Otogar", "Çarşı", 10, 40, saat(9)),
        SehirlerArasiSefer("EA-005", "Ali", "Çorum", "Kayseri", 300, 80, saat(17), otoyol_mu=False),
        SehirlerArasiSefer("EA-006", "Can", "Çorum", "İzmir", 900, 80, saat(8)),
    ]
    for sefer in hatalilar:
        try:
            servis.planla(sefer)
        except SeferHatasi as hata:
            # hepsi SeferHatasi nın alt sınıfı o yüzden tek except yetiyo
            print(f"  - {type(hata).__name__}: {hata}")


def seferleri_yurut(servis):
    baslik("3) Seferler yürütülüyo")
    servis.baslat("SF-0001", 90)
    print(f"  {servis.tamamla('SF-0001')}")
    try:
        servis.baslat("SF-0003", 30)
    except SeferHatasi as hata:
        print(f"  {hata}")
        print(f"  SF-0003 için %{servis.eksik_seviye('SF-0003', 30)} daha şarj lazım")
    print(f"  {servis.iptal_et('SF-0004')}")


def rapor_goster(servis):
    baslik("4) Rapor")
    rapor = SeferRaporu(servis.depo)
    for satir in str(rapor).split("\n"):
        print(f"  {satir}")
    print("  Sürücüler:", ", ".join(f"{ad} {km:g} km" for ad, km in rapor.surucu_siralamasi()))
    print("  En uzun 2 sefer:", ", ".join(sefer.sefer_no for sefer in rapor.en_uzun_seferler(2)))
    for sefer in rapor.geciken_seferler(saat(12)):
        print(f"  12:00 da gecikmiş: {sefer}")


def kaydet_ve_yukle(servis):
    baslik("5) JSON dosyasına kayıt")
    # dosya geçici klasöre yazılıyo, demo bitince siliniyo
    with tempfile.TemporaryDirectory() as klasor:
        yol = os.path.join(klasor, "seferler.json")
        servis.depo.kaydet(yol)
        yuklenen = SeferDeposu.yukle(yol)
    print(f"  {len(servis.depo)} sefer kaydedildi, {len(yuklenen)} sefer geri yüklendi")
    print(f"  ilk sefer: {yuklenen.hepsi()[0]}")


def demo():
    Sefer.sayaclari_sifirla()
    servis = SeferServisi()
    seferleri_planla(servis)
    kurallari_dene(servis)
    seferleri_yurut(servis)
    rapor_goster(servis)
    kaydet_ve_yukle(servis)


if __name__ == "__main__":
    demo()