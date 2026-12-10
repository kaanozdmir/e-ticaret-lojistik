from abc import ABC, abstractmethod
from app.modules.module_1.exceptions import GecersizVeriHatasi, StokYetersizHatasi


# Depodaki tüm ürün türleri için ortak temel soyut sınıf
class StokUrunuBase(ABC):
    GECERLI_DURUMLAR = ("stokta", "kritik_stok", "tukendi")
    KRITIK_STOK_SINIRI = 10

    # Ürün nesnesini temel alanlar ve ağırlık bilgisi
    def __init__(self, urun_id, sku, ad, miktar, raf_konumu, birim_agirlik=1.0, durum=None):
        self.urun_id = urun_id
        self.sku = sku
        self.ad = ad
        self._durum = "stokta"
        self.birim_agirlik = birim_agirlik
        self.miktar = miktar
        self.raf_konumu = raf_konumu
        if durum is not None:
            self.durum = durum

    # Ürün ID'sini döndürür
    @property
    def urun_id(self):
        return self._urun_id

    # Ürün ID'sinin boş olmamasını kontrol eder
    @urun_id.setter
    def urun_id(self, deger):
        if not deger or not str(deger).strip():
            raise GecersizVeriHatasi("urun_id", "Ürün ID boş geçilemez.")
        self._urun_id = str(deger).strip()

    # SKU kodunu döndürür
    @property
    def sku(self):
        return self._sku

    # SKU kodunu doğrular ve büyük harfe çevirir
    @sku.setter
    def sku(self, deger):
        if not self.sku_gecerli_mi(deger):
            raise GecersizVeriHatasi("sku", "SKU en az 3 karakter olmalı.")
        self._sku = deger.strip().upper()

    # Ürün adını döndürür
    @property
    def ad(self):
        return self._ad

    # Ürün adının boş olmamasını kontrol eder
    @ad.setter
    def ad(self, deger):
        if not deger or not deger.strip():
            raise GecersizVeriHatasi("ad", "Ürün adı boş olamaz.")
        self._ad = deger.strip()

    # Birim ağırlığı (kg) döndürür
    @property
    def birim_agirlik(self):
        return self._birim_agirlik

    # Birim ağırlığın sıfırdan büyük olmasını kontrol eder
    @birim_agirlik.setter
    def birim_agirlik(self, deger):
        if deger <= 0:
            raise GecersizVeriHatasi("birim_agirlik", "Ağırlık 0'dan büyük olmalı.")
        self._birim_agirlik = round(float(deger), 2)

    # Stok miktarını döndürür
    @property
    def miktar(self):
        return self._miktar

    # Eksi stok girişini engeller ve durumu günceller
    @miktar.setter
    def miktar(self, deger):
        if deger < 0:
            raise GecersizVeriHatasi("miktar", "Stok 0'dan küçük olamaz.")
        self._miktar = deger
        self._durumu_guncelle()

    # Raf konumunu döndürür
    @property
    def raf_konumu(self):
        return self._raf_konumu

    # Raf konumunun boş olmamasını kontrol eder ve büyük harfe çevirir
    @raf_konumu.setter
    def raf_konumu(self, deger):
        if not deger or not deger.strip():
            raise GecersizVeriHatasi("raf_konumu", "Raf konumu girilmeli.")
        self._raf_konumu = deger.strip().upper()

    # Stok durumunu döndürür
    @property
    def durum(self):
        return self._durum

    # Durumun izin verilen değerlerden biri olmasını kontrol eder
    @durum.setter
    def durum(self, deger):
        if deger not in self.GECERLI_DURUMLAR:
            raise GecersizVeriHatasi("durum", f"Geçersiz durum: {deger}")
        self._durum = deger

    # Miktara göre ürün durumunu otomatik ayarlar
    def _durumu_guncelle(self):
        if self._miktar == 0:
            self._durum = "tukendi"
        elif self._miktar <= self.KRITIK_STOK_SINIRI:
            self._durum = "kritik_stok"
        else:
            self._durum = "stokta"

    # Mevcut stoğa belirtilen adet kadar ekler
    def stok_artir(self, adet):
        if adet <= 0:
            raise GecersizVeriHatasi("adet", "Eklenecek miktar 0'dan büyük olmalı.")
        self.miktar = self._miktar + adet

    # Mevcut stoktan belirtilen adet kadar düşer
    def stok_azalt(self, adet):
        if adet <= 0:
            raise GecersizVeriHatasi("adet", "Düşülecek miktar 0'dan büyük olmalı.")
        if adet > self._miktar:
            raise StokYetersizHatasi(self._ad, self._miktar, adet)
        self.miktar = self._miktar - adet

    # Ürünü yeni rafa taşır
    def raf_degistir(self, yeni_raf):
        self.raf_konumu = yeni_raf

    # Ürünün toplam ağırlığını hesaplar
    def toplam_agirlik_hesapla(self):
        return round(self._miktar * self._birim_agirlik, 2)

    # Tüm ürünler için kritik stok sınırını günceller
    @classmethod
    def kritik_sinir_degistir(cls, yeni_sinir):
        if yeni_sinir < 0:
            raise GecersizVeriHatasi("yeni_sinir", "Kritik stok sınırı negatif olamaz.")
        cls.KRITIK_STOK_SINIRI = yeni_sinir

    # SKU kodunun en az 3 karakter olup olmadığını kontrol eder
    @staticmethod
    def sku_gecerli_mi(sku):
        return isinstance(sku, str) and len(sku.strip()) >= 3

    # Alt sınıflarda ürün türüne göre depolama maliyetini hesaplar
    @abstractmethod
    def depolama_maliyeti_hesapla(self):
        pass

    # Alt sınıflarda ürünün taşıma ve saklama bilgisini döndürür
    @abstractmethod
    def tasima_talimati_getir(self):
        pass

    # Ürün bilgilerini sözlük olarak döndürür
    def sozluge_cevir(self):
        return {
            "urun_id": self._urun_id,
            "sku": self._sku,
            "ad": self._ad,
            "miktar": self._miktar,
            "birim_agirlik": self._birim_agirlik,
            "toplam_agirlik": self.toplam_agirlik_hesapla(),
            "raf_konumu": self._raf_konumu,
            "durum": self._durum,
            "tur": self.__class__.__name__,
        }