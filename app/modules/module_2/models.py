from datetime import datetime
from app.modules.module_2.exceptions import OrderValidationError

# Sipariş durum sabitlerini ve geçerli geçiş kurallarını yöneten yardımcı sınıf
class OrderStatus:
    CREATED = "created"
    APPROVED = "approved"
    PACKED = "packed"
    CANCELLED = "cancelled"
    VALID_STATUSES = (CREATED, APPROVED, PACKED, CANCELLED)
    TRANSITIONS = {
        CREATED: (APPROVED, CANCELLED),
        APPROVED: (PACKED, CANCELLED),
        PACKED: (),
        CANCELLED: (),
    }

    # Verilen durumun sistemde tanımlı olup olmadığını doğrular
    @classmethod
    def is_valid(cls, status: str) -> bool:
        return isinstance(status, str) and status in cls.VALID_STATUSES

    # Bir durumdan hedef duruma geçişin izinli olup olmadığını kontrol eder
    @classmethod
    def can_transition(cls, current_status: str, target_status: str) -> bool:
        if not cls.is_valid(current_status) or not cls.is_valid(target_status):
            return False
        return target_status in cls.TRANSITIONS[current_status]

    # Verilen durumun kullanıcı dostu Türkçe etiketini döndürür
    @staticmethod
    def label(status: str) -> str:
        labels = {
            "created": "Oluşturuldu",
            "approved": "Onaylandı",
            "packed": "Paketlendi",
            "cancelled": "İptal Edildi",
        }
        return labels.get(status, "Bilinmiyor")

# Sipariş içindeki tek bir ürün kalemini temsil eden sınıf
class OrderItem:
    # Ürün kalemi özelliklerini doğrulayarak başlatır
    def __init__(self, sku: str, product_name: str, quantity: int, unit_price: float, weight_kg: float = 0.5):
        self.sku = sku
        self.product_name = product_name
        self.quantity = quantity
        self.unit_price = unit_price
        self.weight_kg = weight_kg

    # Ürün stok kodunu döndürür
    @property
    def sku(self) -> str:
        return self._sku

    # Ürün stok kodunun boş olmamasını doğrular
    @sku.setter
    def sku(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise OrderValidationError("SKU boş olmayan bir metin olmalıdır", "sku")
        self._sku = value.strip().upper()

    # Ürün adını döndürür
    @property
    def product_name(self) -> str:
        return self._product_name

    # Ürün adının en az 2 karakter olmasını doğrular
    @product_name.setter
    def product_name(self, value: str) -> None:
        if not isinstance(value, str) or len(value.strip()) < 2:
            raise OrderValidationError("Ürün adı en az 2 karakter olmalıdır", "product_name")
        self._product_name = value.strip()

    # Ürün adedini döndürür
    @property
    def quantity(self) -> int:
        return self._quantity

    # Ürün adedinin pozitif tam sayı olmasını doğrular
    @quantity.setter
    def quantity(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise OrderValidationError("Adet pozitif tam sayı olmalıdır", "quantity")
        self._quantity = value

    # Birim fiyatı döndürür
    @property
    def unit_price(self) -> float:
        return self._unit_price

    # Birim fiyatın pozitif sayı olmasını doğrular
    @unit_price.setter
    def unit_price(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise OrderValidationError("Birim fiyat pozitif sayı olmalıdır", "unit_price")
        self._unit_price = round(float(value), 2)

    # Birim ağırlığı kilogram cinsinden döndürür
    @property
    def weight_kg(self) -> float:
        return self._weight_kg

    # Birim ağırlığın sıfırdan büyük olmasını doğrular
    @weight_kg.setter
    def weight_kg(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise OrderValidationError("Ağırlık pozitif sayı olmalıdır", "weight_kg")
        self._weight_kg = round(float(value), 3)

    # Kalemin toplam tutarını hesaplar
    def line_total(self) -> float:
        return round(self._quantity * self._unit_price, 2)

    # Kalemin toplam ağırlığını hesaplar
    def line_weight(self) -> float:
        return round(self._quantity * self._weight_kg, 3)

    # Kalemi sözlük yapısına dönüştürür
    def to_dict(self) -> dict:
        return {
            "sku": self._sku,
            "product_name": self._product_name,
            "quantity": self._quantity,
            "unit_price": self._unit_price,
            "weight_kg": self._weight_kg,
        }

    # Sözlük verisinden OrderItem nesnesi oluşturur
    @classmethod
    def from_dict(cls, data: dict) -> "OrderItem":
        if not isinstance(data, dict):
            raise OrderValidationError("Kalem verisi sözlük olmalıdır", "item")
        required = ("sku", "product_name", "quantity", "unit_price")
        for key in required:
            if key not in data:
                raise OrderValidationError(f"Eksik kalem alanı: {key}", key)
        return cls(
            sku=data["sku"],
            product_name=data["product_name"],
            quantity=data["quantity"],
            unit_price=data["unit_price"],
            weight_kg=data.get("weight_kg", 0.5),
        )

    # Kalemin okunabilir metin temsilini döndürür
    def __repr__(self) -> str:
        return f"OrderItem(sku='{self._sku}', name='{self._product_name}', qty={self._quantity}, total={self.line_total():.2f})"

# Sipariş teslimat adresi bilgilerini doğrulayan değer nesnesi
class OrderAddress:
    # Teslimat adresi alanlarını doğrulayarak başlatır
    def __init__(self, city: str, district: str, street: str, postal_code: str):
        self.city = city
        self.district = district
        self.street = street
        self.postal_code = postal_code

    # Şehir bilgisini döndürür
    @property
    def city(self) -> str:
        return self._city

    # Şehir bilgisinin geçerli metin olmasını doğrular
    @city.setter
    def city(self, value: str) -> None:
        if not isinstance(value, str) or len(value.strip()) < 2:
            raise OrderValidationError("Şehir adı en az 2 karakter olmalıdır", "city")
        self._city = value.strip()

    # İlçe bilgisini döndürür
    @property
    def district(self) -> str:
        return self._district

    # İlçe bilgisinin boş olmamasını doğrular
    @district.setter
    def district(self, value: str) -> None:
        if not isinstance(value, str) or len(value.strip()) < 2:
            raise OrderValidationError("İlçe adı en az 2 karakter olmalıdır", "district")
        self._district = value.strip()

    # Sokak ve bina bilgisini döndürür
    @property
    def street(self) -> str:
        return self._street

    # Sokak bilgisinin en az 5 karakter olmasını doğrular
    @street.setter
    def street(self, value: str) -> None:
        if not isinstance(value, str) or len(value.strip()) < 5:
            raise OrderValidationError("Açık adres en az 5 karakter olmalıdır", "street")
        self._street = value.strip()

    # Posta kodunu döndürür
    @property
    def postal_code(self) -> str:
        return self._postal_code

    # Posta kodunun 5 haneli rakam olmasını doğrular
    @postal_code.setter
    def postal_code(self, value: str) -> None:
        cleaned = str(value).strip()
        if len(cleaned) != 5 or not cleaned.isdigit():
            raise OrderValidationError("Posta kodu 5 haneli rakam olmalıdır", "postal_code")
        self._postal_code = cleaned

    # Adresi tek satırlık formatta döndürür
    def format_full(self) -> str:
        return f"{self._street}, {self._district}/{self._city} ({self._postal_code})"

    # Adres verisini sözlüğe çevirir
    def to_dict(self) -> dict:
        return {
            "city": self._city,
            "district": self._district,
            "street": self._street,
            "postal_code": self._postal_code,
        }

    # Sözlükten OrderAddress nesnesi üretir
    @classmethod
    def from_dict(cls, data: dict) -> "OrderAddress":
        if not isinstance(data, dict):
            raise OrderValidationError("Adres verisi sözlük olmalıdır", "address")
        return cls(
            city=data.get("city", ""),
            district=data.get("district", ""),
            street=data.get("street", ""),
            postal_code=data.get("postal_code", ""),
        )

    # ISO tarih metnini doğrulayıp YYYY-MM-DD formatında döndürür
    @staticmethod
    def validate_iso_date(date_text: str) -> str:
        if not isinstance(date_text, str):
            raise OrderValidationError("Tarih metin formatında olmalıdır", "order_date")
        try:
            parsed = datetime.strptime(date_text.strip(), "%Y-%m-%d")
        except ValueError as exc:
            raise OrderValidationError("Tarih YYYY-AA-GG formatında olmalıdır", "order_date") from exc
        return parsed.strftime("%Y-%m-%d")