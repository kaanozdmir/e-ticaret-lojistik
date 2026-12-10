# E-Ticaret Lojistik Yönetim Sistemi (E-Commerce Logistics Management System)

## 1. Proje ve Ekip Bilgileri

- **Ekip Adı / Numarası:** [EKİP NO - EKİP ADI]
- **Proje Konusu:** Bir e-ticaret şirketinin depolarını, siparişlerini ve kargolarını nesne yönelimli programlama (NYP) prensipleriyle yöneten modüler lojistik yönetim sistemi.

| Üye Ad Soyad | GitHub Kullanıcı Adı | Sorumlu Olduğu Modül | Klasör Yolu |
| :--- | :--- | :--- | :--- |
| [Modül 1 Üyesi Ad Soyad] | [@kaanozdmir veya diğer kullanıcı adı] | Modül 1 – Depo Yönetim Modülü (`warehouse`) | `app/modules/module_1` |
| [Modül 2 Üyesi Ad Soyad] | [@diğer kullanıcı adı] | Modül 2 – Sipariş Yönetim Modülü (`order`) | `app/modules/module_2` |
| Furkan Mert Şahin | YugitoNiii | Modül 3 – Kargo Yönetim Modülü (`shipment`) | `app/modules/module_3` |

---

## 2. Bağımlılıklar

- **Python Sürümü:** Python 3.9 veya üzeri
- **Harici Kütüphaneler:** Ek kütüphane kullanılmamaktadır. Yalnızca Python standart kütüphanesi (`abc`, `datetime`, `json`, `pathlib`, `tempfile`, `types`, `unittest`, `uuid`, `typing`) yeterlidir; `pip install` gerekmez.

---

## 3. Kurulum ve Çalıştırma Adımları

```bash
git clone https://github.com/kaanozdmir/e-ticaret-lojistik.git
cd e-ticaret-lojistik
```

### 3.1. Ana Entegrasyon Senaryosu (`main.py`)
Depoya ürün ekleme (`module_1`), sipariş onaylama/stok düşme/paketleme (`module_2 → module_1`) ve yalnızca paketlenmiş sipariş için kargo oluşturma (`module_3 → module_2`) akışını çalıştırır:
```bash
python3 main.py
```

### 3.2. Modül Demoları
```bash
python3 -m app.modules.module_1.demo
python3 -m app.modules.module_2.demo
python3 app/modules/module_3/demo.py
```

### 3.3. Birim Testleri
Tüm testleri birlikte çalıştırmak için:
```bash
python3 -m unittest discover -s tests -v
```

Modül bazında çalıştırmak için:
```bash
python3 -m unittest -v tests.test_module_1
python3 -m unittest -v tests.test_module_2
python3 -m unittest -v tests.test_module_3
```

---

## 4. Üyelerin Yazdığı Bölümler (Dosya ve Sınıf Bazında)

- **[Modül 1 Üyesi Ad Soyad] – `module_1` (Depo Yönetim Modülü):**
  - `app/modules/module_1/base.py`: `StokUrunuBase` soyut temel sınıfı
  - `app/modules/module_1/implementations.py`: `StandartUrun`, `KirilabilirUrun`, `SogukZincirUrun`, `TehlikeliMaddeUrunu`, `AgirYukUrunu`
  - `app/modules/module_1/repository.py`: Depo kayıt yönetimi sınıfı
  - `app/modules/module_1/service.py`: `DepoServisi`
  - `app/modules/module_1/raporlama.py`: `DepoRaporlayici`
  - `app/modules/module_1/exceptions.py`: `AyniKayitHatasi`, `GecersizVeriHatasi`, `UrunBulunamadiHatasi`
  - `app/modules/module_1/demo.py`, `tests/test_module_1.py`; `main.py` içinde 1. adım (depoya ürün ekleme)

- **[Modül 2 Üyesi Ad Soyad] – `module_2` (Sipariş Yönetim Modülü):**
  - `app/modules/module_2/base.py`: `OrderBase` soyut temel sınıfı
  - `app/modules/module_2/models.py`: `OrderStatus`, `OrderItem`, `OrderAddress`
  - `app/modules/module_2/implementations.py`: `StandardOrder`, `ExpressOrder`, `CorporateOrder`, `OrderService`
  - `app/modules/module_2/repository.py`: `OrderRepository`
  - `app/modules/module_2/exceptions.py`: `OrderError` ve alt istisna sınıfları
  - `app/modules/module_2/demo.py`, `tests/test_module_2.py`; `main.py` içinde 2. adım (sipariş oluşturma, stok kontrolü/düşümü ile onaylama ve paketleme)

- **Furkan Mert Şahin – `module_3` (Kargo Yönetim Modülü):**
  - `app/modules/module_3/exceptions.py`: `ShipmentError`, `ShipmentValidationError`, `InvalidWeightError`, `InvalidDateError`, `InvalidTrackingNumberError`, `InvalidStatusTransitionError`, `ShipmentNotFoundError`, `DuplicateShipmentError`, `OrderNotPackedError`, `DeliveryConstraintError`
  - `app/modules/module_3/base.py`: `ShipmentBase` soyut temel sınıfı
  - `app/modules/module_3/implementations.py`: `CourierShipment`, `LockerShipment`, `DroneShipment`
  - `app/modules/module_3/repository.py`: `TrackingEvent`, `ShipmentRepository`
  - `app/modules/module_3/service.py`: `ShipmentService`
  - `app/modules/module_3/demo.py`, `app/modules/module_3/__init__.py`, `tests/test_module_3.py`
  - `main.py` içinde `WarehouseOrderAdapter` entegrasyon köprüsü ve 3. adım (yalnızca `packed` siparişler için kargo oluşturma, takip ve raporlama)