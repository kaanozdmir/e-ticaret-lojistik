import json
from datetime import datetime
from app.modules.module_1.exceptions import GecersizVeriHatasi
from app.modules.module_1.service import DepoServisi


# Depo verilerinden metin, özet ve JSON formatında raporlar üreten sınıf
class DepoRaporlayici:
    # Raporlayıcıyı ilgili DepoServisi nesnesiyle başlatır
    def __init__(self, servis):
        if not isinstance(servis, DepoServisi):
            raise GecersizVeriHatasi("servis", "Geçerli bir DepoServisi nesnesi verilmelidir.")
        self._servis = servis

    # Rapor oluşturma zamanını okunabilir metin olarak döndürür
    @staticmethod
    def zaman_damgasi_uret():
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Tek bir ürünü rapor satırı için standart sözlük formatına dönüştürür
    @staticmethod
    def urun_ozet_sozlugu(urun):
        return {
            "urun_id": urun.urun_id,
            "sku": urun.sku,
            "ad": urun.ad,
            "tur": urun.__class__.__name__,
            "miktar": urun.miktar,
            "raf_konumu": urun.raf_konumu,
            "durum": urun.durum,
            "birim_agirlik": urun.birim_agirlik,
            "toplam_agirlik": round(urun.birim_agirlik * urun.miktar, 2),
        }

    # Depodaki ürünleri sınıf türlerine göre gruplayıp istatistik çıkarır
    def tur_bazli_dagilim(self):
        dagilim = {}
        for urun in self._servis._repository.tumunu_getir():
            tur_adi = urun.__class__.__name__
            if tur_adi not in dagilim:
                dagilim[tur_adi] = {"cesit_sayisi": 0, "toplam_adet": 0, "toplam_agirlik": 0.0}
            dagilim[tur_adi]["cesit_sayisi"] += 1
            dagilim[tur_adi]["toplam_adet"] += urun.miktar
            dagilim[tur_adi]["toplam_agirlik"] = round(
                dagilim[tur_adi]["toplam_agirlik"] + (urun.birim_agirlik * urun.miktar), 2
            )
        return dagilim

    # Kritik seviyedeki ve tükenmiş ürünler için acil tedarik listesi oluşturur
    def tedarik_uyari_raporu(self):
        kritikler = self._servis.kritik_urunleri_listele()
        uyarilar = []
        for urun in kritikler:
            oncelik = "ACIL" if urun.miktar == 0 else "YUKSEK"
            uyarilar.append({
                "sku": urun.sku,
                "ad": urun.ad,
                "mevcut_miktar": urun.miktar,
                "raf_konumu": urun.raf_konumu,
                "oncelik": oncelik,
            })
        return uyarilar

    # En yüksek toplam ağırlığa sahip ilk N ürünü sıralı olarak döndürür
    def en_agir_urunler(self, limit=5):
        if limit <= 0:
            raise GecersizVeriHatasi("limit", "Limit sıfırdan büyük olmalıdır.")
        urunler = self._servis._repository.tumunu_getir()
        sirali = sorted(urunler, key=lambda u: u.birim_agirlik * u.miktar, reverse=True)
        return [self.urun_ozet_sozlugu(u) for u in sirali[:limit]]

    # Tüm depo durumunu konsola yazdırılabilir okunaklı metin raporuna çevirir
    def metin_raporu_olustur(self):
        doluluk = self._servis.doluluk_raporu_uret()
        dagilim = self.tur_bazli_dagilim()
        uyarilar = self.tedarik_uyari_raporu()
        satirlar = [
            f"=== {doluluk['depo_adi'].upper()} DURUM RAPORU ===",
            f"Tarih: {self.zaman_damgasi_uret()}",
            f"Toplam Çeşit: {doluluk['toplam_cesit']} | Toplam Adet: {doluluk['toplam_adet']}",
            f"Doluluk: %{doluluk['doluluk_orani']} (Boş Kapasite: {doluluk['bos_kapasite']})",
            f"Toplam Ağırlık: {doluluk['toplam_agirlik_kg']} kg",
            "--- Tür Bazlı Dağılım ---",
        ]
        for tur, bilgi in dagilim.items():
            satirlar.append(
                f"  - {tur}: {bilgi['cesit_sayisi']} çeşit, {bilgi['toplam_adet']} adet, {bilgi['toplam_agirlik']} kg"
            )
        satirlar.append("--- Kritik Stok Uyarıları ---")
        if not uyarilar:
            satirlar.append("  Kritik seviyede ürün bulunmuyor.")
        else:
            for u in uyarilar:
                satirlar.append(
                    f"  [{u['oncelik']}] {u['sku']} - {u['ad']} (Kalan: {u['mevcut_miktar']}, Raf: {u['raf_konumu']})"
                )
        return "\n".join(satirlar)

    # Kapsamlı depo raporunu JSON metni olarak dışa aktarır
    def json_raporu_olustur(self):
        veri = {
            "olusturma_zamani": self.zaman_damgasi_uret(),
            "genel_ozet": self._servis.doluluk_raporu_uret(),
            "tur_dagilimi": self.tur_bazli_dagilim(),
            "tedarik_uyarilari": self.tedarik_uyari_raporu(),
            "urunler": [self.urun_ozet_sozlugu(u) for u in self._servis._repository.tumunu_getir()],
        }
        return json.dumps(veri, ensure_ascii=False, indent=2)

    # Üretilen JSON raporunu belirtilen dosya yoluna kaydeder
    def raporu_dosyaya_yaz(self, dosya_yolu):
        if not dosya_yolu or not str(dosya_yolu).strip():
            raise GecersizVeriHatasi("dosya_yolu", "Dosya yolu boş olamaz.")
        icerik = self.json_raporu_olustur()
        with open(dosya_yolu, "w", encoding="utf-8") as dosya:
            dosya.write(icerik)
        return dosya_yolu
    
    # Depodaki tüm ürünleri CSV formatında metin olarak üretir
    def csv_raporu_olustur(self):
        satirlar = ["urun_id,sku,ad,tur,miktar,raf_konumu"]
        urunler = list(self._servis._repository._urunler.values())
        for urun in urunler:
            tur = type(urun).__name__
            ad_temiz = str(urun.ad).replace(",", " ")
            satirlar.append(f"{urun.urun_id},{urun.sku},{ad_temiz},{tur},{urun.miktar},{urun.raf_konumu}")
        return "\n".join(satirlar)

    # Üretilen CSV raporunu belirtilen dosya yoluna kaydeder
    def csv_dosyasina_kaydet(self, dosya_yolu):
        icerik = self.csv_raporu_olustur()
        with open(dosya_yolu, "w", encoding="utf-8") as dosya:
            dosya.write(icerik)
        return len(self._servis._repository._urunler)

    # Depo özetini ve ürün listesini Markdown tablosu olarak üretir
    def markdown_raporu_olustur(self):
        doluluk = self._servis.doluluk_raporu_uret()
        satirlar = [
            f"# {doluluk['depo_adi']} Raporu",
            f"- Toplam Çeşit: {doluluk['toplam_cesit']}",
            f"- Toplam Adet: {doluluk['toplam_adet']} / {doluluk['maksimum_kapasite']}",
            f"- Doluluk Oranı: %{doluluk['doluluk_orani']}",
            "",
            "| SKU | Ürün Adı | Tür | Miktar | Raf |",
            "| --- | --- | --- | --- | --- |",
        ]
        for urun in self._servis._repository._urunler.values():
            satirlar.append(f"| {urun.sku} | {urun.ad} | {type(urun).__name__} | {urun.miktar} | {urun.raf_konumu} |")
        return "\n".join(satirlar)

    # Rafları içerdikleri ürün adedine göre büyükten küçüğe analiz eder
    def raf_yogunluk_analizi(self):
        raf_ozeti = self._servis._repository.raf_bazli_ozet()
        toplam = sum(raf_ozeti.values())
        analiz = []
        for raf, adet in sorted(raf_ozeti.items(), key=lambda x: x[1], reverse=True):
            oran = round((adet / toplam) * 100, 2) if toplam > 0 else 0.0
            analiz.append({"raf": raf, "adet": adet, "oran": oran})
        return analiz

    # Kritik seviyedeki ürünlerin özet listesini döndürür
    def kritik_stok_raporu(self):
        kritikler = self._servis.kritik_urunleri_listele()
        return [
            {"sku": u.sku, "ad": u.ad, "miktar": u.miktar, "raf": u.raf_konumu}
            for u in kritikler
        ]

    # Doluluk ve kritik stok oranına göre 0-100 arası depo sağlık skoru hesaplar
    def genel_saglik_skoru(self):
        doluluk = self._servis.doluluk_raporu_uret()
        skor = 100.0
        if doluluk["doluluk_orani"] > 90:
            skor -= 20.0
        elif doluluk["doluluk_orani"] > 75:
            skor -= 10.0
        toplam_cesit = doluluk["toplam_cesit"]
        if toplam_cesit > 0:
            kritik_orani = doluluk["kritik_urun_sayisi"] / toplam_cesit
            skor -= round(kritik_orani * 40.0, 2)
        return max(0.0, round(skor, 2))