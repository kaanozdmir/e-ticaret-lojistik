import os
from app.modules.module_1.repository import DepoRepository
from app.modules.module_1.exceptions import (
    AyniKayitHatasi,
    GecersizVeriHatasi,
    UrunBulunamadiHatasi,
)
from app.modules.module_1.implementations import (
    AgirYukUrunu,
    KirilabilirUrun,
    SogukZincirUrun,
    StandartUrun,
    TehlikeliMaddeUrunu,
)
from app.modules.module_1.raporlama import DepoRaporlayici
from app.modules.module_1.service import DepoServisi


# Farklı ürün türleri üzerinde çok biçimlilik (polymorphism) örneğini gösterir
def cok_bicimlilik_goster(urun_listesi):
    print("\n--- ÇOK BİÇİMLİLİK (MALİYET & TAŞIMA TALİMATLARI) ---")
    toplam_maliyet = 0.0
    for urun in urun_listesi:
        maliyet = urun.depolama_maliyeti_hesapla()
        toplam_maliyet += maliyet
        print(f"[{urun.__class__.__name__}] {urun.tasima_talimati_getir()}")
        print(f"   -> Depolama Maliyeti: {maliyet} TL")
    print(f"Toplam Depolama Maliyeti: {round(toplam_maliyet, 2)} TL")


# Hatalı girişlerde özel hata sınıflarının programı çökertmeden yakalandığını gösterir
def hata_yonetimi_test_et(servis):
    print("\n--- ÖZEL HATA YÖNETİMİ KONTROLÜ ---")
    try:
        servis.stok_azalt("OLMAYAN-ID", 5)
    except UrunBulunamadiHatasi as hata:
        print(f"Yakalanan Hata (Bulunamadı): {hata}")

    try:
        servis.stok_azalt("U001", 9999)
    except GecersizVeriHatasi as hata:
        print(f"Yakalanan Hata (Yetersiz Stok): {hata}")

    try:
        hatali_urun = StandartUrun("U001", "SKU-DUP", "Kopya Ürün", 5, "A-01")
        servis.urun_ekle(hatali_urun)
    except AyniKayitHatasi as hata:
        print(f"Yakalanan Hata (Aynı Kayıt): {hata}")


# Modül 1 için uçtan uca depo lojistik senaryosunu çalıştırır
def modul_1_demo_calistir():
    print("=== MODÜL 1: DEPO VE STOK YÖNETİMİ DEMO ===")
    servis = DepoServisi.kapasite_ile_olustur("Çorum Merkez Depo", 500)

    urunler = [
        StandartUrun("U001", "STD-101", "Karton Koli Seti", 120, "A-01", 1.2, 2.5),
        KirilabilirUrun("U002", "KRL-202", "Porselen Kahve Takımı", 15, "B-04", 1.5, 3),
        SogukZincirUrun("U003", "SGC-303", "Dondurulmuş Gıda Paketi", 8, "C-01", 2.0, -18.0),
        TehlikeliMaddeUrunu("U004", "THL-404", "Endüstriyel Çözücü", 25, "D-09", 5.0, "kimyasal"),
        AgirYukUrunu("U005", "AGR-505", "Jeneratör Motoru", 4, "Z-01", 45.0, True),
    ]

    for urun in urunler:
        servis.urun_ekle(urun)

    cok_bicimlilik_goster(urunler)

    print("\n--- STOK HAREKETLERİ VE RAF TAŞIMA ---")
    servis.stok_artir("U001", 30)
    servis.stok_azalt("U003", 5)
    servis.raf_tasi("U002", "B-09")

    hata_yonetimi_test_et(servis)

    raporlayici = DepoRaporlayici(servis)
    print("\n" + raporlayici.metin_raporu_olustur())

    print("\n--- EN AĞIR 3 ÜRÜN ---")
    for kayit in raporlayici.en_agir_urunler(limit=3):
        print(f"- {kayit['ad']} ({kayit['sku']}): {kayit['toplam_agirlik']} kg")

    print("\n--- SON İŞLEM GEÇMİŞİ ---")
    for islem in servis.islem_gecmisini_getir()[-4:]:
        print(f"[{islem['zaman']}] {islem['islem']}: {islem['aciklama']}")

# Yeni eklenen toplu işlem, rezervasyon, transfer, JSON ve raporlama özelliklerini gösterir
def gelismis_ozellikler_demosu():
    print("\n" + "=" * 55)
    print("GELİŞMİŞ DEPO ÖZELLİKLERİ DEMOSU")
    print("=" * 55)

    ana_depo = DepoServisi.kapasite_ile_olustur("Ana Lojistik Deposu", 500)
    sube_depo = DepoServisi.kapasite_ile_olustur("Karadeniz Şube Deposu", 300)

    # 1. Toplu ürün ekleme ve stok güncelleme
    yeni_urunler = [
        StandartUrun("D101", "KOLI-01", "Büyük Koli", 80, "A-01", 1.2, 3.0),
        StandartUrun("D102", "BANT-01", "Koli Bandı", 50, "A-02", 0.3, 1.0),
        StandartUrun("D103", "ETIKET-01", "Barkod Etiketi", 30, "B-01", 0.2, 0.8),
    ]
    ekleme_ozeti = ana_depo.toplu_urun_ekle(yeni_urunler)
    print(f"\n[1] Toplu Ekleme: {ekleme_ozeti['eklenen_sayisi']} ürün eklendi -> {ekleme_ozeti['eklenenler']}")

    guncelleme = ana_depo.toplu_stok_guncelle([("KOLI-01", 20), ("BANT-01", -10)])
    print(f"[2] Toplu Stok Güncelleme: {guncelleme['basarili_sayisi']} işlem başarılı.")

    # 2. Stok rezervasyonu ve tamamlama
    ana_depo.stok_rezerve_et("SIP-2026-01", "KOLI-01", 25)
    print(f"[3] Aktif Rezervasyonlar: {ana_depo.aktif_rezervasyonlari_getir()}")
    tamamlanan = ana_depo.rezervasyon_tamamla("SIP-2026-01")
    print(f"    Sipariş Sevk Edildi: {tamamlanan}")

    # 3. Depolar arası transfer
    sube_depo.urun_ekle(StandartUrun("S101", "KOLI-01", "Büyük Koli", 10, "C-01", 1.2, 3.0))
    transfer = ana_depo.baska_depoya_transfer(sube_depo, "KOLI-01", 15)
    print(f"[4] Depolar Arası Transfer: {transfer['sku']} ({transfer['miktar']} adet) -> Şube Depo")

    # 4. JSON kayıt ve geri yükleme
    gecici_json = "demo_depo_yedek.json"
    kayit_sayisi = ana_depo._repository.json_kaydet(gecici_json)
    yedek_repo = DepoRepository()
    yuklenen_sayisi = yedek_repo.json_yukle(gecici_json)
    print(f"[5] JSON Yedekleme: {kayit_sayisi} ürün kaydedildi, {yuklenen_sayisi} ürün geri yüklendi.")
    if os.path.exists(gecici_json):
        os.remove(gecici_json)

    # 5. Gelişmiş raporlama (Raf yoğunluğu, Sağlık Skoru, CSV ve Markdown)
    raporlayici = DepoRaporlayici(ana_depo)
    print(f"[6] Depo Sağlık Skoru: {raporlayici.genel_saglik_skoru()} / 100")
    print(f"[7] Raf Yoğunluk Analizi: {raporlayici.raf_yogunluk_analizi()}")

    print("\n--- MARKDOWN RAPOR ÇIKTISI ---")
    print(raporlayici.markdown_raporu_olustur())

    print("\n--- CSV RAPOR ÇIKTISI ---")
    print(raporlayici.csv_raporu_olustur())

if __name__ == "__main__":
    gelismis_ozellikler_demosu()
    modul_1_demo_calistir()
    