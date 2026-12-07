from app.modules.module_1.base import StokUrunuBase
from app.modules.module_1.exceptions import (
    AyniKayitHatasi,
    GecersizVeriHatasi,
    UrunBulunamadiHatasi,
)
import json
import os
from app.modules.module_1.implementations import (
    AgirYukUrunu,
    KirilabilirUrun,
    SogukZincirUrun,
    StandartUrun,
    TehlikeliMaddeUrunu,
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
            raise AyniKayitHatasi("urun_id", urun.urun_id)
        if urun.sku in self._sku_indeksi:
            raise AyniKayitHatasi("sku", urun.sku)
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
            raise AyniKayitHatasi("sku", urun.sku)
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
        
# Ürün nesnesini alt sınıf alanlarıyla birlikte sözlüğe çevirir
    def _urunu_sozluge_cevir(self, urun):
        veri = urun.sozluge_cevir()
        if isinstance(urun, StandartUrun):
            veri["birim_maliyet"] = urun.birim_maliyet
        elif isinstance(urun, KirilabilirUrun):
            veri["hassasiyet_seviyesi"] = urun.hassasiyet_seviyesi
        elif isinstance(urun, SogukZincirUrun):
            veri["hedef_sicaklik"] = urun.hedef_sicaklik
        elif isinstance(urun, TehlikeliMaddeUrunu):
            veri["tehlike_sinifi"] = urun.tehlike_sinifi
        elif isinstance(urun, AgirYukUrunu):
            veri["forklift_gerekli"] = urun.forklift_gerekli
        return veri

    # Sözlük verisinden ilgili alt sınıfa ait ürün nesnesi üretir
    def _sozlukten_urun_olustur(self, veri):
        tur = veri.get("tur")
        ortak = (
            veri["urun_id"],
            veri["sku"],
            veri["ad"],
            veri["miktar"],
            veri["raf_konumu"],
            veri["birim_agirlik"],
        )
        if tur == "StandartUrun":
            return StandartUrun(*ortak, veri.get("birim_maliyet", 2.5))
        if tur == "KirilabilirUrun":
            return KirilabilirUrun(*ortak, veri.get("hassasiyet_seviyesi", 1))
        if tur == "SogukZincirUrun":
            return SogukZincirUrun(*ortak, veri.get("hedef_sicaklik", 4.0))
        if tur == "TehlikeliMaddeUrunu":
            return TehlikeliMaddeUrunu(*ortak, veri.get("tehlike_sinifi", "kimyasal"))
        if tur == "AgirYukUrunu":
            return AgirYukUrunu(*ortak, veri.get("forklift_gerekli", True))
        raise GecersizVeriHatasi("tur", f"Bilinmeyen ürün türü: {tur}")

    # Depodaki tüm ürünleri JSON dosyasına kaydeder
    def json_kaydet(self, dosya_yolu):
        if not dosya_yolu or not str(dosya_yolu).strip():
            raise GecersizVeriHatasi("dosya_yolu", "Dosya yolu boş olamaz.")
        kayitlar = [self._urunu_sozluge_cevir(u) for u in self._urunler.values()]
        with open(dosya_yolu, "w", encoding="utf-8") as dosya:
            json.dump(kayitlar, dosya, ensure_ascii=False, indent=2)
        return len(kayitlar)

    # JSON dosyasındaki ürünleri okuyup depoya yükler
    def json_yukle(self, dosya_yolu):
        if not dosya_yolu or not os.path.exists(dosya_yolu):
            raise GecersizVeriHatasi("dosya_yolu", f"Dosya bulunamadı: {dosya_yolu}")
        with open(dosya_yolu, "r", encoding="utf-8") as dosya:
            kayitlar = json.load(dosya)
        self.temizle()
        for veri in kayitlar:
            urun = self._sozlukten_urun_olustur(veri)
            self.ekle(urun)
        return len(kayitlar)

    # Ürün adında büyük/küçük harf duyarsız arama yapar
    def ada_gore_ara(self, arama_metni):
        if not arama_metni or not str(arama_metni).strip():
            raise GecersizVeriHatasi("arama_metni", "Arama metni boş olamaz.")
        aranan = str(arama_metni).strip().lower()
        return [u for u in self._urunler.values() if aranan in u.ad.lower()]

    # Belirtilen stok miktarı aralığındaki ürünleri filtreler
    def miktar_araligina_gore_filtrele(self, min_miktar=0, max_miktar=None):
        if min_miktar < 0:
            raise GecersizVeriHatasi("min_miktar", "Minimum miktar negatif olamaz.")
        if max_miktar is not None and max_miktar < min_miktar:
            raise GecersizVeriHatasi("max_miktar", "Maksimum miktar minimumdan küçük olamaz.")
        sonuc = []
        for urun in self._urunler.values():
            if urun.miktar < min_miktar:
                continue
            if max_miktar is not None and urun.miktar > max_miktar:
                continue
            sonuc.append(urun)
        return sonuc

    # Belirtilen toplam ağırlık (kg) aralığındaki ürünleri filtreler
    def agirlik_araligina_gore_filtrele(self, min_agirlik=0.0, max_agirlik=None):
        if min_agirlik < 0:
            raise GecersizVeriHatasi("min_agirlik", "Minimum ağırlık negatif olamaz.")
        if max_agirlik is not None and max_agirlik < min_agirlik:
            raise GecersizVeriHatasi("max_agirlik", "Maksimum ağırlık minimumdan küçük olamaz.")
        sonuc = []
        for urun in self._urunler.values():
            agirlik = urun.toplam_agirlik_hesapla()
            if agirlik < min_agirlik:
                continue
            if max_agirlik is not None and agirlik > max_agirlik:
                continue
            sonuc.append(urun)
        return sonuc

    # Birden fazla kritere göre ürünleri aynı anda filtreler
    def coklu_filtrele(self, durum=None, raf_konumu=None, urun_sinifi=None, arama_metni=None):
        sonuc = list(self._urunler.values())
        if durum is not None:
            sonuc = [u for u in sonuc if u.durum == durum]
        if raf_konumu is not None:
            hedef_raf = str(raf_konumu).strip().upper()
            sonuc = [u for u in sonuc if u.raf_konumu == hedef_raf]
        if urun_sinifi is not None:
            sonuc = [u for u in sonuc if isinstance(u, urun_sinifi)]
        if arama_metni is not None:
            aranan = str(arama_metni).strip().lower()
            sonuc = [u for u in sonuc if aranan in u.ad.lower()]
        return sonuc

    # Ürünleri ad, miktar, ağırlık veya maliyete göre sıralar
    def sirala(self, olcut="ad", ters=False):
        olcutler = {
            "ad": lambda u: u.ad.lower(),
            "miktar": lambda u: u.miktar,
            "agirlik": lambda u: u.toplam_agirlik_hesapla(),
            "maliyet": lambda u: u.depolama_maliyeti_hesapla(),
        }
        if olcut not in olcutler:
            raise GecersizVeriHatasi("olcut", f"Geçersiz sıralama ölçütü: {olcut}")
        return sorted(self._urunler.values(), key=olcutler[olcut], reverse=ters)