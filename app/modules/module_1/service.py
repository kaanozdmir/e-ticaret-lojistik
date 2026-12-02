from datetime import datetime
from app.modules.module_1.base import StokUrunuBase
from app.modules.module_1.exceptions import GecersizVeriHatasi, UrunBulunamadiHatasi
from app.modules.module_1.repository import DepoRepository


# Depo iş kurallarını, stok hareketlerini raporlamayı yöneten servis sınıfı
class DepoServisi:
    VARSAYILAN_KAPASITE = 1000

    # Servisi repository depo adı ve maksimum kapasite ile başlatır
    def __init__(self, repository, depo_adi="Ana Depo", maksimum_kapasite=VARSAYILAN_KAPASITE):
        if not isinstance(repository, DepoRepository):
            raise GecersizVeriHatasi("repository", "Geçerli bir DepoRepository nesnesi verilmelidir.")
        if maksimum_kapasite <= 0:
            raise GecersizVeriHatasi("maksimum_kapasite", "Kapasite sıfırdan büyük olmalıdır.")
        self._repository = repository
        self._depo_adi = depo_adi.strip()
        self._maksimum_kapasite = int(maksimum_kapasite)
        self._islem_gecmisi = []

    # Varsayılan ayarlarla yeni bir depo servisi oluşturur
    @classmethod
    def varsayilan_depo_olustur(cls, depo_adi="Merkez Depo"):
        return cls(DepoRepository(), depo_adi=depo_adi, maksimum_kapasite=cls.VARSAYILAN_KAPASITE)

    # Özel kapasite belirleyerek yeni bir depo servisi oluşturur
    @classmethod
    def kapasite_ile_olustur(cls, depo_adi, maksimum_kapasite):
        return cls(DepoRepository(), depo_adi=depo_adi, maksimum_kapasite=maksimum_kapasite)

    # Raf kodunun boş olmadığını ve geçerli uzunlukta olduğunu doğrular
    @staticmethod
    def raf_kodu_gecerli_mi(raf_konumu):
        if not isinstance(raf_konumu, str):
            return False
        temiz = raf_konumu.strip()
        return len(temiz) >= 2

    # Mevcut stok adedine göre depo doluluk yüzdesini hesaplar
    @staticmethod
    def doluluk_yuzdesi_hesapla(mevcut_adet, maksimum_kapasite):
        if maksimum_kapasite <= 0:
            raise GecersizVeriHatasi("maksimum_kapasite", "Kapasite sıfırdan büyük olmalıdır.")
        return round((mevcut_adet / maksimum_kapasite) * 100, 2)

    # Yapılan stok hareketini zaman damgasıyla işlem geçmişine kaydeder
    def _islem_kaydet(self, islem_turu, aciklama):
        kayit = {
            "zaman": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "islem": islem_turu,
            "aciklama": aciklama,
        }
        self._islem_gecmisi.append(kayit)

    # Kapasite kontrolü yaparak depoya yeni ürün ekler
    def urun_ekle(self, urun):
        if not isinstance(urun, StokUrunuBase):
            raise GecersizVeriHatasi("urun", "Sadece StokUrunuBase türevi ürünler eklenebilir.")
        yeni_toplam = self._repository.toplam_stok_adedi() + urun.miktar
        if yeni_toplam > self._maksimum_kapasite:
            raise GecersizVeriHatasi("miktar", "Depo kapasitesi aşılıyor.")
        eklenen = self._repository.ekle(urun)
        self._islem_kaydet("EKLEME", f"{urun.sku} ({urun.miktar} adet) eklendi.")
        return eklenen

    # Verilen ID'ye sahip ürünü depodan siler
    def urun_sil(self, urun_id):
        silinen = self._repository.sil(urun_id)
        self._islem_kaydet("SILME", f"{silinen.sku} depodan silindi.")
        return silinen

    # Belirtilen ürünün stok miktarını artırır
    def stok_artir(self, urun_id, artis_miktari):
        if artis_miktari <= 0:
            raise GecersizVeriHatasi("artis_miktari", "Artış miktarı sıfırdan büyük olmalıdır.")
        urun = self._repository.id_ile_bul(urun_id)
        if self._repository.toplam_stok_adedi() + artis_miktari > self._maksimum_kapasite:
            raise GecersizVeriHatasi("artis_miktari", "Depo kapasitesi aşılıyor.")
        urun.miktar = urun.miktar + artis_miktari
        self._repository.guncelle(urun)
        self._islem_kaydet("STOK_ARTIS", f"{urun.sku} +{artis_miktari} -> {urun.miktar}")
        return urun

    # Belirtilen ürünün stok miktarını azaltır
    def stok_azalt(self, urun_id, azalis_miktari):
        if azalis_miktari <= 0:
            raise GecersizVeriHatasi("azalis_miktari", "Azalış miktarı sıfırdan büyük olmalıdır.")
        urun = self._repository.id_ile_bul(urun_id)
        if urun.miktar < azalis_miktari:
            raise GecersizVeriHatasi("azalis_miktari", f"Yetersiz stok! Mevcut: {urun.miktar}")
        urun.miktar = urun.miktar - azalis_miktari
        self._repository.guncelle(urun)
        self._islem_kaydet("STOK_AZALIS", f"{urun.sku} -{azalis_miktari} -> {urun.miktar}")
        return urun

    # Ürünü mevcut rafından yeni bir raf konumuna taşır
    def raf_tasi(self, urun_id, yeni_raf):
        if not self.raf_kodu_gecerli_mi(yeni_raf):
            raise GecersizVeriHatasi("yeni_raf", "Geçersiz raf kodu.")
        urun = self._repository.id_ile_bul(urun_id)
        eski_raf = urun.raf_konumu
        urun.raf_konumu = yeni_raf.strip().upper()
        self._repository.guncelle(urun)
        self._islem_kaydet("RAF_TASIMA", f"{urun.sku}: {eski_raf} -> {urun.raf_konumu}")
        return urun

    # Kritik stok veya tükenmiş durumdaki ürünleri listeler
    def kritik_urunleri_listele(self):
        return self._repository.kritik_stoklari_getir()

    # SKU kodu ile ürün arar, bulunamazsa hata fırlatır
    def sku_ile_ara(self, sku):
        urun = self._repository.sku_ile_bul(sku)
        if urun is None:
            raise UrunBulunamadiHatasi(f"SKU '{sku}' ile eşleşen ürün bulunamadı.")
        return urun

    # Belirli bir raftaki tüm ürünleri listeler
    def raf_urunlerini_listele(self, raf_konumu):
        return self._repository.konuma_gore_filtrele(raf_konumu)

    # Belirli bir stok durumundaki ürünleri listeler
    def duruma_gore_listele(self, durum):
        return self._repository.duruma_gore_filtrele(durum)

    # Depodaki tüm ürünlerin toplam ağırlığını (kg) hesaplar
    def toplam_agirlik_hesapla(self):
        urunler = self._repository.tumunu_getir()
        return round(sum(u.birim_agirlik * u.miktar for u in urunler), 2)

    # Depo doluluk oranı, ağırlık ve raf dağılımını içeren rapor üretir
    def doluluk_raporu_uret(self):
        toplam_adet = self._repository.toplam_stok_adedi()
        doluluk = self.doluluk_yuzdesi_hesapla(toplam_adet, self._maksimum_kapasite)
        return {
            "depo_adi": self._depo_adi,
            "toplam_cesit": self._repository.toplam_cesit_sayisi(),
            "toplam_adet": toplam_adet,
            "maksimum_kapasite": self._maksimum_kapasite,
            "bos_kapasite": self._maksimum_kapasite - toplam_adet,
            "doluluk_orani": doluluk,
            "toplam_agirlik_kg": self.toplam_agirlik_hesapla(),
            "kritik_urun_sayisi": len(self.kritik_urunleri_listele()),
            "raf_dagilimi": self._repository.raf_bazli_ozet(),
        }

    # Kaydedilen tüm depo işlem geçmişini döndürür
    def islem_gecmisini_getir(self):
        return list(self._islem_gecmisi)