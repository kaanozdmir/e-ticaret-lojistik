# Depo modülündeki tüm özel hataların temel sınıfı
class DepoHatasi(Exception):
    # Hata mesajı ve isteğe bağlı hata koduyla başlatır
    def __init__(self, mesaj, hata_kodu="DEPO_HATA"):
        super().__init__(mesaj)
        self.mesaj = mesaj
        self.hata_kodu = hata_kodu

    # Hatayı okunaklı formatta döndürür
    def __str__(self):
        return f"[{self.hata_kodu}] {self.mesaj}"


# Stok düşerken depoda yeterli ürün olmadığında fırlatılır
class StokYetersizHatasi(DepoHatasi):
    # Mevcut ve istenen miktar bilgisini saklar
    def __init__(self, urun_adi, mevcut, istenen):
        mesaj = f"{urun_adi} için yeterli stok yok. Mevcut: {mevcut}, İstenen: {istenen}"
        super().__init__(mesaj, "STOK_YETERSIZ")
        self.mevcut = mevcut
        self.istenen = istenen


# Negatif miktar, boş alan veya hatalı format girildiğinde fırlatılır
class GecersizVeriHatasi(DepoHatasi):
    # Hatalı alan adını ve açıklamayı saklar
    def __init__(self, alan, mesaj):
        super().__init__(f"{alan}: {mesaj}", "GECERSIZ_VERI")
        self.alan = alan


# Aranan ürün ID veya SKU depoda bulunamadığında fırlatılır
class UrunBulunamadiHatasi(DepoHatasi):
    # Bulunamayan anahtar değerle hata oluşturur
    def __init__(self, aranan):
        super().__init__(f"Ürün bulunamadı: {aranan}", "URUN_YOK")
        self.aranan = aranan


# Aynı ID veya SKU ile tekrar kayıt yapılmaya çalışıldığında fırlatılır
class AyniKayitHatasi(DepoHatasi):
    # Çakışan kayıt bilgisiyle hata oluşturur
    def __init__(self, alan, deger):
        super().__init__(f"Bu {alan} zaten kayıtlı: {deger}", "AYNI_KAYIT")
        self.alan = alan
        self.deger = deger


# Rafın maksimum ağırlık veya adet kapasitesi aşıldığında fırlatir
class RafKapasiteHatasi(DepoHatasi):
    # Raf kodu ve kapasite bilgisini saklar
    def __init__(self, raf_kodu, mesaj):
        super().__init__(f"Raf {raf_kodu} kapasite hatası: {mesaj}", "RAF_DOLU")
        self.raf_kodu = raf_kodu