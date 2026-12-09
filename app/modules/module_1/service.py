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
    
    # Rezervasyon sözlüğünü ilk kullanımda güvenli şekilde başlatır
    def _rezervasyon_alani(self):
        if not hasattr(self, "_rezervasyonlar"):
            self._rezervasyonlar = {}
        return self._rezervasyonlar

    # Verilen SKU koduna karşılık gelen ürün ID'sini bulur
    def _sku_ile_id_bul(self, sku):
        return self._repository.sku_ile_bul(sku).urun_id

    # Birden fazla ürünü tek seferde depoya ekler ve sonuç özeti döner
    def toplu_urun_ekle(self, urun_listesi):
        if not urun_listesi:
            raise GecersizVeriHatasi("urun_listesi", "Eklenecek ürün listesi boş olamaz.")
        eklenenler = []
        hatalar = []
        for urun in urun_listesi:
            try:
                self.urun_ekle(urun)
                eklenenler.append(urun.sku)
            except Exception as hata:
                hatalar.append({"sku": getattr(urun, "sku", "BILINMIYOR"), "hata": str(hata)})
        return {"eklenen_sayisi": len(eklenenler), "eklenenler": eklenenler, "hatalar": hatalar}

    # sku, miktar_degisimi listesindeki stok artış/azalışlarını toplu uygular
    def toplu_stok_guncelle(self, degisimler):
        if not degisimler:
            raise GecersizVeriHatasi("degisimler", "Güncelleme listesi boş olamaz.")
        basarili = []
        hatalar = []
        for sku, fark in degisimler:
            try:
                urun_id = self._sku_ile_id_bul(sku)
                if fark > 0:
                    self.stok_artir(urun_id, fark)
                elif fark < 0:
                    self.stok_azalt(urun_id, abs(fark))
                else:
                    raise GecersizVeriHatasi("fark", "Stok değişimi 0 olamaz.")
                basarili.append({"sku": sku, "fark": fark})
            except Exception as hata:
                hatalar.append({"sku": sku, "hata": str(hata)})
        return {"basarili_sayisi": len(basarili), "basarili": basarili, "hatalar": hatalar}

    # Belirli bir sipariş için stok rezerve eder
    def stok_rezerve_et(self, siparis_no, sku, miktar):
        if not siparis_no or not str(siparis_no).strip():
            raise GecersizVeriHatasi("siparis_no", "Sipariş numarası boş olamaz.")
        if miktar <= 0:
            raise GecersizVeriHatasi("miktar", "Rezervasyon miktarı pozitif olmalıdır.")
        rezervasyonlar = self._rezervasyon_alani()
        if siparis_no in rezervasyonlar:
            raise GecersizVeriHatasi("siparis_no", f"Bu sipariş zaten rezerve edilmiş: {siparis_no}")
        urun_id = self._sku_ile_id_bul(sku)
        self.stok_azalt(urun_id, miktar)
        rezervasyonlar[siparis_no] = {"sku": sku.strip().upper(), "miktar": miktar, "durum": "aktif"}
        return rezervasyonlar[siparis_no]

    # Aktif bir rezervasyonu iptal edip stoğu depoya geri ekler
    def rezervasyon_iptal_et(self, siparis_no):
        rezervasyonlar = self._rezervasyon_alani()
        if siparis_no not in rezervasyonlar:
            raise GecersizVeriHatasi("siparis_no", f"Rezervasyon bulunamadı: {siparis_no}")
        kayit = rezervasyonlar.pop(siparis_no)
        urun_id = self._sku_ile_id_bul(kayit["sku"])
        self.stok_artir(urun_id, kayit["miktar"])
        return kayit

    # Rezerve edilen siparişin sevk edildiğini onaylar
    def rezervasyon_tamamla(self, siparis_no):
        rezervasyonlar = self._rezervasyon_alani()
        if siparis_no not in rezervasyonlar:
            raise GecersizVeriHatasi("siparis_no", f"Rezervasyon bulunamadı: {siparis_no}")
        kayit = rezervasyonlar.pop(siparis_no)
        kayit["durum"] = "tamamlandi"
        return kayit

    # Aktif rezervasyonların kopyasını döndürür
    def aktif_rezervasyonlari_getir(self):
        return dict(self._rezervasyon_alani())

    # Bu depodan başka bir DepoServisi örneğine stok transferi yapar
    def baska_depoya_transfer(self, hedef_servis, sku, miktar):
        if not isinstance(hedef_servis, DepoServisi):
            raise GecersizVeriHatasi("hedef_servis", "Hedef geçerli bir DepoServisi olmalıdır.")
        if miktar <= 0:
            raise GecersizVeriHatasi("miktar", "Transfer miktarı pozitif olmalıdır.")
        kaynak_id = self._sku_ile_id_bul(sku)
        hedef_id = hedef_servis._sku_ile_id_bul(sku)
        self.stok_azalt(kaynak_id, miktar)
        try:
            hedef_servis.stok_artir(hedef_id, miktar)
        except Exception:
            self.stok_artir(kaynak_id, miktar)
            raise
        return {"sku": sku.strip().upper(), "miktar": miktar}    