from app.modules.module_1.base import StokUrunuBase
from app.modules.module_1.exceptions import (
    AyniKayitHatasi,
    GecersizVeriHatasi,
    UrunBulunamadiHatasi,
)


# Depodaki ürün kayıtlarını bellekte yöneten repository sınıfı
class DepoRepository:
    # Depo kayıt sözlüğünü ve SKU indeksini başlatır
    def __init__(self):
        self._urunler = {}
        self._sku_indeksi = {}

    # Depoya yeni bir ürün kaydı ekler
    def ekle(self, urun):
        if not isinstance(urun, StokUrunuBase):
            raise GecersizVeriHatasi("urun", "Sadece StokUrunuBase türevi nesneler eklenebilir.")
        if urun.urun_id in self._urunler:
            raise AyniKayitHatasi(f"ID '{urun.urun_id}' zaten depoda kayıtlı.")
        if urun.sku in self._sku_indeksi:
            raise AyniKayitHatasi(f"SKU '{urun.sku}' zaten başka bir ürüne atanmış.")
        self._urunler[urun.urun_id] = urun
        self._sku_indeksi[urun.sku] = urun.urun_id
        return urun

    # Verilen ID'ye sahip ürünü depodan siler
    def sil(self, urun_id):
        if urun_id not in self._urunler:
            raise UrunBulunamadiHatasi(f"Silinecek ürün bulunamadı: {urun_id}")
        silinen = self._urunler.pop(urun_id)
        self._sku_indeksi.pop(silinen.sku, None)
        return silinen

    # Verilen ID ile ürünü bulur, yoksa hata fırlatır
    def id_ile_bul(self, urun_id):
        if urun_id not in self._urunler:
            raise UrunBulunamadiHatasi(f"Ürün bulunamadı: {urun_id}")
        return self._urunler[urun_id]

    # Verilen SKU kodu ile ürünü bulur, yoksa None döndürür
    def sku_ile_bul(self, sku):
        temiz_sku = str(sku).strip().upper()
        urun_id = self._sku_indeksi.get(temiz_sku)
        if urun_id is None:
            return None
        return self._urunler.get(urun_id)

    # Mevcut bir ürün kaydını günceller
    def guncelle(self, urun):
        if not isinstance(urun, StokUrunuBase):
            raise GecersizVeriHatasi("urun", "Geçersiz ürün nesnesi.")
        if urun.urun_id not in self._urunler:
            raise UrunBulunamadiHatasi(f"Güncellenecek ürün bulunamadı: {urun.urun_id}")
        eski_urun = self._urunler[urun.urun_id]
        if eski_urun.sku != urun.sku:
            if urun.sku in self._sku_indeksi:
                raise AyniKayitHatasi(f"SKU '{urun.sku}' zaten kullanımda.")
            self._sku_indeksi.pop(eski_urun.sku, None)
            self._sku_indeksi[urun.sku] = urun.urun_id
        self._urunler[urun.urun_id] = urun
        return urun

    # Depodaki tüm ürünlerin listesini döndürür
    def tumunu_getir(self):
        return list(self._urunler.values())

    # Belirli bir stok durumundaki ürünleri filtreler
    def duruma_gore_filtrele(self, durum):
        if durum not in StokUrunuBase.GECERLI_DURUMLAR:
            raise GecersizVeriHatasi("durum", f"Geçersiz durum: {durum}")
        return [u for u in self._urunler.values() if u.durum == durum]

    # Belirli bir raf konumundaki ürünleri filtreler
    def konuma_gore_filtrele(self, raf_konumu):
        if not raf_konumu or not str(raf_konumu).strip():
            raise GecersizVeriHatasi("raf_konumu", "Raf konumu boş olamaz.")
        aranan = str(raf_konumu).strip().upper()
        return [u for u in self._urunler.values() if u.raf_konumu == aranan]

    # Belirli bir alt sınıf türündeki ürünleri filtreler
    def turune_gore_filtrele(self, urun_sinifi):
        return [u for u in self._urunler.values() if isinstance(u, urun_sinifi)]

    # Kritik stok veya tükenmiş durumdaki ürünleri listeler
    def kritik_stoklari_getir(self):
        return [u for u in self._urunler.values() if u.durum in ("kritik_stok", "tukendi")]

    # Depodaki toplam ürün çeşidi sayısını döndürür
    def toplam_cesit_sayisi(self):
        return len(self._urunler)

    # Depodaki tüm ürünlerin toplam stok adedini hesaplar
    def toplam_stok_adedi(self):
        return sum(u.miktar for u in self._urunler.values())

    # Her rafta bulunan ürün adedini sözlük olarak döndürür
    def raf_bazli_ozet(self):
        ozet = {}
        for urun in self._urunler.values():
            ozet[urun.raf_konumu] = ozet.get(urun.raf_konumu, 0) + urun.miktar
        return ozet

    # Depodaki tüm kayıtları temizler
    def temizle(self):
        self._urunler.clear()
        self._sku_indeksi.clear()