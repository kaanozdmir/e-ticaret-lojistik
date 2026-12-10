import os
from app.modules.module_1.base import StokUrunuBase
from app.modules.module_1.exceptions import (
    AyniKayitHatasi,
    GecersizVeriHatasi,
    StokYetersizHatasi,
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
from app.modules.module_1.repository import DepoRepository
from app.modules.module_1.service import DepoServisi

# Test sonuçlarını takip etmek için sayaç sözlüğü
TEST_SONUCLARI = {"basarili": 0, "basarisiz": 0}


# Verilen koşulu kontrol eder ve sonucu ekrana yazar
def kontrol_et(test_adi, kosul):
    if kosul:
        TEST_SONUCLARI["basarili"] += 1
        print(f"[BASARILI] {test_adi}")
    else:
        TEST_SONUCLARI["basarisiz"] += 1
        print(f"[BASARISIZ] {test_adi}")


# Beklenen hatanın fırlatılıp fırlatılmadığını kontrol eder
def hata_kontrol_et(test_adi, fonksiyon, beklenen_hata):
    try:
        fonksiyon()
        kontrol_et(test_adi, False)
    except beklenen_hata:
        kontrol_et(test_adi, True)
    except Exception:
        kontrol_et(test_adi, False)


# Ürün sınıflarının oluşturulmasını ve doğrulamalarını test eder
def test_urun_siniflari():
    print("\n--- 1. ÜRÜN SINIFLARI VE DOĞRULAMA TESTLERİ ---")
    u1 = StandartUrun("T01", "std-01", "Koli", 20, "a-01", 1.5, 2.0)
    kontrol_et("SKU büyük harfe çevrildi", u1.sku == "STD-01")
    kontrol_et("Raf konumu büyük harfe çevrildi", u1.raf_konumu == "A-01")
    kontrol_et("Toplam ağırlık doğru hesaplandı", u1.toplam_agirlik_hesapla() == 30.0)
    kontrol_et("Standart ürün maliyeti doğru", u1.depolama_maliyeti_hesapla() == 40.0)

    u2 = KirilabilirUrun("T02", "KRL-02", "Vazo", 10, "B-01", 1.0, 2)
    kontrol_et("Kırılabilir ürün maliyeti doğru", u2.depolama_maliyeti_hesapla() == 70.0)

    u3 = SogukZincirUrun("T03", "SGC-03", "Et", 5, "C-01", 2.0, -10.0)
    kontrol_et("Soğuk zincir maliyeti doğru", u3.depolama_maliyeti_hesapla() == 47.5)

    u4 = TehlikeliMaddeUrunu("T04", "THL-04", "Asit", 10, "D-01", 3.0, "kimyasal")
    kontrol_et("Tehlikeli madde maliyeti doğru", u4.depolama_maliyeti_hesapla() == 95.0)

    u5 = AgirYukUrunu("T05", "AGR-05", "Motor", 2, "Z-01", 20.0, True)
    kontrol_et("Ağır yük maliyeti doğru", u5.depolama_maliyeti_hesapla() == 36.0)

    u1.stok_azalt(15)
    kontrol_et("Kritik stok durumu güncellendi", u1.durum == "kritik_stok")
    u1.stok_azalt(5)
    kontrol_et("Tükendi durumu güncellendi", u1.durum == "tukendi")

    hata_kontrol_et("Kısa SKU hatası", lambda: StandartUrun("T99", "AB", "Test", 5, "A-01"), GecersizVeriHatasi)
    hata_kontrol_et("Negatif miktar hatası", lambda: StandartUrun("T99", "TST-1", "Test", -1, "A-01"), GecersizVeriHatasi)
    hata_kontrol_et("Yetersiz stok düşme hatası", lambda: u1.stok_azalt(1), StokYetersizHatasi)
    hata_kontrol_et("Hatalı hassasiyet seviyesi", lambda: KirilabilirUrun("T99", "KRL-9", "Cam", 5, "B-1", 1.0, 5), GecersizVeriHatasi)
    hata_kontrol_et("Ağır yük alt sınır hatası", lambda: AgirYukUrunu("T99", "AGR-9", "Hafif", 2, "Z-1", 10.0), GecersizVeriHatasi)
    kontrol_et("SKU doğrulama staticmethod çalışıyor", StokUrunuBase.sku_gecerli_mi("ABC"))
    kontrol_et("Kısa SKU staticmethod False döndü", not StokUrunuBase.sku_gecerli_mi("AB"))

# Repository ekleme, bulma, filtreleme ve silme işlemlerini test eder
def test_repository():
    print("\n--- 2. REPOSITORY TESTLERİ ---")
    repo = DepoRepository()
    u1 = StandartUrun("R01", "REP-01", "Defter", 50, "A-01")
    u2 = KirilabilirUrun("R02", "REP-02", "Bardak", 12, "B-02")
    kontrol_et("Duruma göre filtreleme doğru", len(repo.duruma_gore_filtrele("stokta")) == 2)

    repo.ekle(u1)
    repo.ekle(u2)
    kontrol_et("Toplam çeşit sayısı doğru", repo.toplam_cesit_sayisi() == 2)
    kontrol_et("Toplam stok adedi doğru", repo.toplam_stok_adedi() == 62)
    kontrol_et("ID ile bulma çalışıyor", repo.id_ile_bul("R01").sku == "REP-01")
    kontrol_et("SKU ile bulma çalışıyor", repo.sku_ile_bul("rep-02").urun_id == "R02")
    kontrol_et("Konuma göre filtreleme doğru", len(repo.konuma_gore_filtrele("A-01")) == 1)
    kontrol_et("Türe göre filtreleme doğru", len(repo.turune_gore_filtrele(KirilabilirUrun)) == 1)

    hata_kontrol_et("Aynı ID ekleme hatası", lambda: repo.ekle(u1), AyniKayitHatasi)
    hata_kontrol_et("Olmayan ID bulma hatası", lambda: repo.id_ile_bul("YOK"), UrunBulunamadiHatasi)

    repo.sil("R01")
    kontrol_et("Silme sonrası çeşit sayısı 1", repo.toplam_cesit_sayisi() == 1)
    repo.temizle()
    kontrol_et("Temizle sonrası depo boş", repo.toplam_cesit_sayisi() == 0)


# Servis iş kurallarını, kapasite kontrolünü ve işlem geçmişini test eder
def test_servis():
    print("\n--- 3. SERVİS TESTLERİ ---")
    servis = DepoServisi.kapasite_ile_olustur("Test Deposu", 100)
    u1 = StandartUrun("S01", "SRV-01", "Kutu", 40, "A-01", 2.0)
    servis.urun_ekle(u1)

    servis.stok_artir("S01", 20)
    kontrol_et("Stok artırma doğru", servis.sku_ile_ara("SRV-01").miktar == 60)

    servis.stok_azalt("S01", 55)
    kontrol_et("Stok azaltma doğru", servis.sku_ile_ara("SRV-01").miktar == 5)
    kontrol_et("Kritik ürün listesi dolu", len(servis.kritik_urunleri_listele()) == 1)

    servis.raf_tasi("S01", "C-05")
    kontrol_et("Raf taşıma doğru", servis.sku_ile_ara("SRV-01").raf_konumu == "C-05")

    hata_kontrol_et("Kapasite aşımı hatası", lambda: servis.stok_artir("S01", 200), GecersizVeriHatasi)
    hata_kontrol_et("Stoktan fazla azaltma hatası", lambda: servis.stok_azalt("S01", 99), GecersizVeriHatasi)
    hata_kontrol_et("Olmayan SKU arama hatası", lambda: servis.sku_ile_ara("YOK-99"), UrunBulunamadiHatasi)

    gecmis = servis.islem_gecmisini_getir()
    kontrol_et("İşlem geçmişi kaydedildi", len(gecmis) == 4)


# Raporlayıcı metotlarının çıktılarını test eder
def test_raporlama():
    print("\n--- 4. RAPORLAMA TESTLERİ ---")
    servis = DepoServisi.kapasite_ile_olustur("Rapor Deposu", 200)
    servis.urun_ekle(StandartUrun("P01", "RAP-01", "Kağıt", 50, "A-01", 1.0))
    servis.urun_ekle(AgirYukUrunu("P02", "RAP-02", "Palet", 2, "Z-01", 30.0))

    rapor = DepoRaporlayici(servis)
    dagilim = rapor.tur_bazli_dagilim()
    kontrol_et("Tür bazlı dağılım 2 tür içeriyor", len(dagilim) == 2)

    en_agir = rapor.en_agir_urunler(limit=1)
    kontrol_et("En ağır ürün doğru sıralandı", en_agir[0]["sku"] == "RAP-02")

    metin = rapor.metin_raporu_olustur()
    kontrol_et("Metin raporu depo adını içeriyor", "RAPOR DEPOSU" in metin)

    json_cikti = rapor.json_raporu_olustur()
    kontrol_et("JSON raporu üretildi", "RAP-01" in json_cikti)
    
# Repository JSON kayıt/yükleme ve gelişmiş filtreleme testlerini çalıştırır
def test_repository_gelismis():
    print("\n--- 5. REPOSITORY JSON VE GELİŞMİŞ FİLTRELEME TESTLERİ ---")
    repo = DepoRepository()
    repo.ekle(StandartUrun("G01", "GLS-01", "Karton Koli", 30, "A-01", 1.0, 2.0))
    repo.ekle(SogukZincirUrun("G02", "GLS-02", "Donuk Balık", 8, "C-01", 2.5, -18.0))
    repo.ekle(AgirYukUrunu("G03", "GLS-03", "Jeneratör", 2, "Z-01", 40.0, True))

    kontrol_et("Ada göre arama çalışıyor", len(repo.ada_gore_ara("koli")) == 1)
    kontrol_et("Miktar aralığı filtresi doğru", len(repo.miktar_araligina_gore_filtrele(5, 30)) == 2)
    kontrol_et("Ağırlık aralığı filtresi doğru", len(repo.agirlik_araligina_gore_filtrele(50.0)) == 1)
    kontrol_et("Çoklu filtreleme doğru", len(repo.coklu_filtrele(urun_sinifi=SogukZincirUrun, raf_konumu="C-01", arama_metni="balık")) == 1)
    kontrol_et("Ağırlığa göre azalan sıralama doğru", repo.sirala("agirlik", ters=True)[0].sku == "GLS-03")

    gecici_dosya = "test_depo_kayit.json"
    kaydedilen = repo.json_kaydet(gecici_dosya)
    kontrol_et("JSON dosyasına 3 ürün kaydedildi", kaydedilen == 3)

    yeni_repo = DepoRepository()
    yuklenen = yeni_repo.json_yukle(gecici_dosya)
    kontrol_et("JSON dosyasından 3 ürün yüklendi", yuklenen == 3)
    kontrol_et("Yüklenen alt sınıf korundu", isinstance(yeni_repo.id_ile_bul("G02"), SogukZincirUrun))
    kontrol_et("Yüklenen özel alan korundu", yeni_repo.id_ile_bul("G02").hedef_sicaklik == -18.0)

    if os.path.exists(gecici_dosya):
        os.remove(gecici_dosya)
# Servis toplu işlem rezervasyon transfer testlerini çalıştırır
def test_servis_gelismis():
    print("\n--- 6. SERVİS TOPLU İŞLEM VE REZERVASYON TESTLERİ ---")
    servis = DepoServisi.kapasite_ile_olustur("Ana Depo", 500)
    hedef = DepoServisi.kapasite_ile_olustur("Şube Depo", 500)

    urunler = [
        StandartUrun("T01", "TOP-01", "Bant", 40, "A-01", 0.5, 1.5),
        StandartUrun("T02", "TOP-02", "Kutu", 25, "A-02", 1.0, 2.0),
    ]
    ozet = servis.toplu_urun_ekle(urunler)
    kontrol_et("Toplu ürün ekleme 2 ürün ekledi", ozet["eklenen_sayisi"] == 2)

    guncelleme = servis.toplu_stok_guncelle([("TOP-01", 10), ("TOP-02", -5)])
    kontrol_et("Toplu stok güncelleme başarılı", guncelleme["basarili_sayisi"] == 2)

    servis.stok_rezerve_et("SIP-100", "TOP-01", 15)
    kontrol_et("Aktif rezervasyon kaydedildi", "SIP-100" in servis.aktif_rezervasyonlari_getir())

    servis.rezervasyon_iptal_et("SIP-100")
    kontrol_et("Rezervasyon iptali sonrası liste boş", len(servis.aktif_rezervasyonlari_getir()) == 0)

    servis.stok_rezerve_et("SIP-101", "TOP-01", 10)
    tamamlanan = servis.rezervasyon_tamamla("SIP-101")
    kontrol_et("Rezervasyon tamamlandı durumu doğru", tamamlanan["durum"] == "tamamlandi")

    hedef.urun_ekle(StandartUrun("H01", "TOP-01", "Bant", 5, "B-01", 0.5, 1.5))
    transfer = servis.baska_depoya_transfer(hedef, "TOP-01", 10)
    kontrol_et("Depolar arası transfer başarılı", transfer["miktar"] == 10) 

# Raporlayıcı CSV, Markdown, raf yoğunluğu ve sağlık skoru testlerini çalıştırır
def test_raporlama_gelismis():
    print("\n--- 7. GELİŞMİŞ RAPORLAMA TESTLERİ ---")
    servis = DepoServisi.kapasite_ile_olustur("Analiz Deposu", 200)
    servis.urun_ekle(StandartUrun("R01", "RPR-01", "Koli", 60, "A-01", 1.0, 2.0))
    servis.urun_ekle(StandartUrun("R02", "RPR-02", "Etiket", 20, "B-01", 0.2, 1.0))

    rapor = DepoRaporlayici(servis)
    csv_metin = rapor.csv_raporu_olustur()
    kontrol_et("CSV raporu başlık ve SKU içeriyor", "urun_id,sku" in csv_metin and "RPR-01" in csv_metin)

    gecici_csv = "test_depo_rapor.csv"
    kayit_sayisi = rapor.csv_dosyasina_kaydet(gecici_csv)
    kontrol_et("CSV dosyasına 2 ürün kaydedildi", kayit_sayisi == 2 and os.path.exists(gecici_csv))
    if os.path.exists(gecici_csv):
        os.remove(gecici_csv)

    md_metin = rapor.markdown_raporu_olustur()
    kontrol_et("Markdown raporu tablo içeriyor", "| SKU | Ürün Adı |" in md_metin and "RPR-02" in md_metin)

    yogunluk = rapor.raf_yogunluk_analizi()
    kontrol_et("Raf yoğunluğu doğru sıralandı", yogunluk[0]["raf"] == "A-01" and yogunluk[0]["oran"] == 75.0)

    kritik_liste = rapor.kritik_stok_raporu()
    kontrol_et("Kritik stok raporu liste döndü", isinstance(kritik_liste, list))

    skor = rapor.genel_saglik_skoru()
    kontrol_et("Genel sağlık skoru 0-100 aralığında", 0.0 <= skor <= 100.0)   

# Tüm test gruplarını sırayla çalıştırır özeti yazdırır
def tum_testleri_calistir():
    print("=== MODÜL 1 SENARYO TESTLERİ BAŞLIYOR ===")
    test_urun_siniflari()
    test_repository()
    test_servis()
    test_raporlama()
    test_repository_gelismis()
    test_servis_gelismis()
    test_raporlama_gelismis()
    toplam = TEST_SONUCLARI["basarili"] + TEST_SONUCLARI["basarisiz"]
    print(f"\n=== TEST ÖZETİ: {TEST_SONUCLARI['basarili']}/{toplam} BAŞARILI ===")


if __name__ == "__main__":
    tum_testleri_calistir()