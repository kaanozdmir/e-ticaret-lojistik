from app.modules.module_1.base import StokUrunuBase
from app.modules.module_1.exceptions import GecersizVeriHatasi


# Normal koşullarda saklanan standart depo ürünü
class StandartUrun(StokUrunuBase):
    # Standart ürünü birim depolama maliyetiyle başlatır
    def __init__(self, urun_id, sku, ad, miktar, raf_konumu, birim_agirlik=1.0, birim_maliyet=2.5):
        super().__init__(urun_id, sku, ad, miktar, raf_konumu, birim_agirlik)
        if birim_maliyet <= 0:
            raise GecersizVeriHatasi("birim_maliyet", "Birim maliyet 0'dan büyük olmalı.")
        self.birim_maliyet = birim_maliyet

    # Miktar ve birim maliyete göre depolama maliyetini hesaplar
    def depolama_maliyeti_hesapla(self):
        return round(self.miktar * self.birim_maliyet, 2)

    # Standart taşıma talimatını döndürür
    def tasima_talimati_getir(self):
        return f"{self.ad}: Standart paletle taşınabilir, kuru rafta saklayın."


# Hassas ve darbe almaması gereken kırılabilir ürün
class KirilabilirUrun(StokUrunuBase):
    # Kırılabilir ürünü hassasiyet seviyesiyle başlatır
    def __init__(self, urun_id, sku, ad, miktar, raf_konumu, birim_agirlik=0.8, hassasiyet_seviyesi=1):
        super().__init__(urun_id, sku, ad, miktar, raf_konumu, birim_agirlik)
        if hassasiyet_seviyesi not in (1, 2, 3):
            raise GecersizVeriHatasi("hassasiyet_seviyesi", "Hassasiyet 1, 2 veya 3 olmalı.")
        self.hassasiyet_seviyesi = hassasiyet_seviyesi

    # Hassasiyet seviyesine göre ek koruma maliyetini hesaplar
    def depolama_maliyeti_hesapla(self):
        return round(self.miktar * (4.0 + self.hassasiyet_seviyesi * 1.5), 2)

    # Kırılabilir ürün taşıma uyarısını döndürür
    def tasima_talimati_getir(self):
        return f"{self.ad}: DİKKAT KIRILIR (Seviye {self.hassasiyet_seviyesi}). Üst üste istiflemeyin."


# Belirli sıcaklık aralığında tutulması gereken soğuk zincir ürünü
class SogukZincirUrun(StokUrunuBase):
    # Soğuk zincir ürününü hedef sıcaklıkla başlatır
    def __init__(self, urun_id, sku, ad, miktar, raf_konumu, birim_agirlik=1.0, hedef_sicaklik=4.0):
        super().__init__(urun_id, sku, ad, miktar, raf_konumu, birim_agirlik)
        if hedef_sicaklik > 15:
            raise GecersizVeriHatasi("hedef_sicaklik", "Soğuk zincir ürünü 15 dereceden sıcak olamaz.")
        self.hedef_sicaklik = hedef_sicaklik

    # Soğutma giderini ekleyerek depolama maliyetini hesaplar
    def depolama_maliyeti_hesapla(self):
        sogutma_ek = 3.5 if self.hedef_sicaklik <= 0 else 1.5
        return round(self.miktar * (6.0 + sogutma_ek), 2)

    # Soğuk zincir saklama talimatını döndürür
    def tasima_talimati_getir(self):
        return f"{self.ad}: {self.hedef_sicaklik}°C sıcaklıkta tutun, soğuk zinciri kırmayın."


# Yanıcı veya kimyasal risk taşıyan tehlikeli madde ürünü
class TehlikeliMaddeUrunu(StokUrunuBase):
    GECERLI_SINIFLAR = ("yanici", "kimyasal", "basinc")

    # Tehlikeli maddeyi risk sınıfıyla başlatır
    def __init__(self, urun_id, sku, ad, miktar, raf_konumu, birim_agirlik=2.0, tehlike_sinifi="kimyasal"):
        super().__init__(urun_id, sku, ad, miktar, raf_konumu, birim_agirlik)
        if tehlike_sinifi not in self.GECERLI_SINIFLAR:
            raise GecersizVeriHatasi("tehlike_sinifi", f"Geçersiz tehlike sınıfı: {tehlike_sinifi}")
        self.tehlike_sinifi = tehlike_sinifi

    # Özel güvenlikli depolama maliyetini hesaplar
    def depolama_maliyeti_hesapla(self):
        return round(self.miktar * 9.5, 2)

    # Tehlikeli madde taşıma uyarısını döndürür
    def tasima_talimati_getir(self):
        return f"{self.ad}: TEHLİKELİ MADDE ({self.tehlike_sinifi}). Havalandırmalı alanda izole tutun."


# Forklift veya vinç gerektiren ağır yük ürünü
class AgirYukUrunu(StokUrunuBase):
    # Ağır yük ürününü forklift gereksinimiyle başlatır
    def __init__(self, urun_id, sku, ad, miktar, raf_konumu, birim_agirlik=25.0, forklift_gerekli=True):
        if birim_agirlik < 15.0:
            raise GecersizVeriHatasi("birim_agirlik", "Ağır yük ürünü en az 15 kg olmalı.")
        super().__init__(urun_id, sku, ad, miktar, raf_konumu, birim_agirlik)
        self.forklift_gerekli = bool(forklift_gerekli)

    # Toplam ağırlığa göre zemin ve ekipman maliyetini hesaplar
    def depolama_maliyeti_hesapla(self):
        ekipman_ucreti = 20.0 if self.forklift_gerekli else 5.0
        return round(self.toplam_agirlik_hesapla() * 0.4 + ekipman_ucreti, 2)

    # Ağır yük taşıma talimatını döndürür
    def tasima_talimati_getir(self):
        arac = "Forklift zorunlu" if self.forklift_gerekli else "Transpalet yeterli"
        return f"{self.ad}: Ağır yük ({self.birim_agirlik} kg/adet). {arac}, sadece zemin rafa koyun."