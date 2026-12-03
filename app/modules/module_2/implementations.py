from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from app.modules.module_2.base import OrderBase
from app.modules.module_2.exceptions import (
    OrderValidationError,
    InvalidOrderStateError,
    InsufficientStockError,
)
from app.modules.module_2.models import OrderItem, OrderStatus, OrderAddress

# Standart teslimat süresine sahip bireysel sipariş sınıfı
class StandardOrder(OrderBase):
    _standard_shipping_fee = 49.90
    _free_shipping_limit = 1500.0

    # Standart siparişi teslimat günü ve isteğe bağlı hediye paketiyle başlatır
    def __init__(
        self,
        order_id: str,
        customer_name: str,
        items: List[OrderItem],
        order_date: str,
        delivery_days: int = 3,
        gift_wrap: bool = False,
        status: str = OrderStatus.CREATED,
        address: Optional[OrderAddress] = None,
    ):
        super().__init__(order_id, customer_name, items, order_date, status, address)
        self.delivery_days = delivery_days
        self.gift_wrap = gift_wrap

    # Tahmini teslimat gün sayısını döndürür
    @property
    def delivery_days(self) -> int:
        return self._delivery_days

    # Teslimat gün sayısının 1 ile 14 arasında olmasını doğrular
    @delivery_days.setter
    def delivery_days(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or not (1 <= value <= 14):
            raise OrderValidationError("Teslimat süresi 1 ile 14 gün arasında olmalıdır", "delivery_days")
        self._delivery_days = value

    # Hediye paketi seçilip seçilmediğini döndürür
    @property
    def gift_wrap(self) -> bool:
        return self._gift_wrap

    # Hediye paketi alanının mantıksal değer olmasını doğrular
    @gift_wrap.setter
    def gift_wrap(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise OrderValidationError("Hediye paketi True veya False olmalıdır", "gift_wrap")
        self._gift_wrap = value

    # Standart kargo ücretini hesaplar, eşik aşılırsa ücretsiz yapar
    def calculate_shipping_fee(self) -> float:
        if self.total_amount >= self._free_shipping_limit:
            return 0.0
        weight_extra = max(0.0, self.total_weight_kg() - 5.0) * 8.0
        return round(self._standard_shipping_fee + weight_extra, 2)

    # KDV, kargo ve varsa hediye paketi dahil nihai tutarı hesaplar
    def calculate_final_amount(self) -> float:
        taxed = self.total_amount * (1 + self._default_tax_rate)
        shipping = self.calculate_shipping_fee()
        gift_fee = 25.0 if self._gift_wrap else 0.0
        return round(taxed + shipping + gift_fee, 2)

    # Tahmini teslimat tarihini hesaplayarak standart teslimat özeti döndürür
    def get_delivery_summary(self) -> str:
        base_dt = datetime.strptime(self.order_date, "%Y-%m-%d")
        eta = (base_dt + timedelta(days=self._delivery_days)).strftime("%Y-%m-%d")
        shipping_text = "Ücretsiz Kargo" if self.calculate_shipping_fee() == 0 else f"Kargo: {self.calculate_shipping_fee():.2f} TL"
        wrap_text = ", Hediye Paketli" if self._gift_wrap else ""
        return f"Standart Teslimat ({self._delivery_days} gün, Tahmini: {eta}, {shipping_text}{wrap_text})"

    # Sipariş türünün sabit metin adını döndürür
    def order_type_name(self) -> str:
        return "standard"

    # Standart siparişe özgü alanları sözlüğe ekler
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["delivery_days"] = self._delivery_days
        data["gift_wrap"] = self._gift_wrap
        return data

    # Ücretsiz kargo sınırını sınıf düzeyinde günceller
    @classmethod
    def set_free_shipping_limit(cls, amount: float) -> None:
        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount < 0:
            raise OrderValidationError("Ücretsiz kargo limiti negatif olamaz", "free_shipping_limit")
        cls._free_shipping_limit = float(amount)

# Hızlı teslimat ücreti ve öncelik seviyesi içeren ekspres sipariş sınıfı
class ExpressOrder(OrderBase):
    _priority_multipliers = {"normal": 1.0, "high": 1.25, "urgent": 1.5}

    # Ekspres siparişi hızlı teslimat ücreti ve öncelik seviyesiyle başlatır
    def __init__(
        self,
        order_id: str,
        customer_name: str,
        items: List[OrderItem],
        order_date: str,
        express_fee: float = 120.0,
        priority_level: str = "high",
        status: str = OrderStatus.CREATED,
        address: Optional[OrderAddress] = None,
    ):
        super().__init__(order_id, customer_name, items, order_date, status, address)
        self.express_fee = express_fee
        self.priority_level = priority_level

    # Hızlı teslimat temel ücretini döndürür
    @property
    def express_fee(self) -> float:
        return self._express_fee

    # Hızlı teslimat ücretinin sıfırdan büyük olmasını doğrular
    @express_fee.setter
    def express_fee(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise OrderValidationError("Hızlı teslimat ücreti pozitif olmalıdır", "express_fee")
        self._express_fee = round(float(value), 2)

    # Öncelik seviyesini döndürür
    @property
    def priority_level(self) -> str:
        return self._priority_level

    # Öncelik seviyesinin tanımlı değerlerden biri olmasını doğrular
    @priority_level.setter
    def priority_level(self, value: str) -> None:
        if not isinstance(value, str) or value.strip().lower() not in self._priority_multipliers:
            raise OrderValidationError("Öncelik seviyesi normal, high veya urgent olmalıdır", "priority_level")
        self._priority_level = value.strip().lower()

    # Öncelik çarpanı uygulanmış gerçek ekspres ücretini hesaplar
    def effective_express_fee(self) -> float:
        multiplier = self._priority_multipliers[self._priority_level]
        return round(self._express_fee * multiplier, 2)

    # KDV ve öncelikli ekspres teslimat ücreti dahil nihai tutarı hesaplar
    def calculate_final_amount(self) -> float:
        taxed = self.total_amount * (1 + self._default_tax_rate)
        return round(taxed + self.effective_express_fee(), 2)

    # Ekspres teslimat süresi ve öncelik bilgisini döndürür
    def get_delivery_summary(self) -> str:
        hours = {"normal": 24, "high": 12, "urgent": 6}[self._priority_level]
        return f"Ekspres Teslimat (Öncelik: {self._priority_level.upper()}, {hours} saat içinde, Ek Ücret: {self.effective_express_fee():.2f} TL)"

    # Sipariş türünün sabit metin adını döndürür
    def order_type_name(self) -> str:
        return "express"

    # Ekspres siparişe özgü alanları sözlüğe ekler
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["express_fee"] = self._express_fee
        data["priority_level"] = self._priority_level
        return data

    # Geçerli ekspres öncelik seviyelerini döndürür
    @staticmethod
    def supported_priorities() -> List[str]:
        return list(ExpressOrder._priority_multipliers.keys())

# Kurumsal indirim ve vergi numarası barındıran şirket siparişi sınıfı
class CorporateOrder(OrderBase):
    _bulk_bonus_threshold = 20
    _bulk_bonus_rate = 0.03

    # Kurumsal siparişi indirim oranı, şirket adı ve vergi numarasıyla başlatır
    def __init__(
        self,
        order_id: str,
        customer_name: str,
        items: List[OrderItem],
        order_date: str,
        corporate_discount: float = 0.10,
        company_name: str = "Kurumsal Müşteri",
        tax_number: str = "1234567890",
        status: str = OrderStatus.CREATED,
        address: Optional[OrderAddress] = None,
    ):
        super().__init__(order_id, customer_name, items, order_date, status, address)
        self.corporate_discount = corporate_discount
        self.company_name = company_name
        self.tax_number = tax_number

    # Kurumsal indirim oranını döndürür
    @property
    def corporate_discount(self) -> float:
        return self._corporate_discount

    # Kurumsal indirim oranının 0 ile 0.45 arasında olmasını doğrular
    @corporate_discount.setter
    def corporate_discount(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not (0.0 <= value <= 0.45):
            raise OrderValidationError("Kurumsal indirim oranı 0.0 ile 0.45 arasında olmalıdır", "corporate_discount")
        self._corporate_discount = round(float(value), 4)

    # Şirket ünvanını döndürür
    @property
    def company_name(self) -> str:
        return self._company_name

    # Şirket ünvanının en az 2 karakter olmasını doğrular
    @company_name.setter
    def company_name(self, value: str) -> None:
        if not isinstance(value, str) or len(value.strip()) < 2:
            raise OrderValidationError("Şirket adı en az 2 karakter olmalıdır", "company_name")
        self._company_name = value.strip()

    # Şirket vergi numarasını döndürür
    @property
    def tax_number(self) -> str:
        return self._tax_number

    # Vergi numarasının 10 haneli rakam olmasını doğrular
    @tax_number.setter
    def tax_number(self, value: str) -> None:
        cleaned = str(value).strip()
        if not self.is_valid_tax_number(cleaned):
            raise OrderValidationError("Vergi numarası 10 haneli rakam olmalıdır", "tax_number")
        self._tax_number = cleaned

    # Toplu adet bonusu dahil uygulanacak toplam indirim oranını hesaplar
    def effective_discount_rate(self) -> float:
        rate = self._corporate_discount
        if self.total_item_count() >= self._bulk_bonus_threshold:
            rate = min(0.50, rate + self._bulk_bonus_rate)
        return round(rate, 4)

    # Toplam indirim tutarını TL cinsinden hesaplar
    def calculate_discount_amount(self) -> float:
        return round(self.total_amount * self.effective_discount_rate(), 2)

    # İndirim düşüldükten sonra KDV eklenmiş kurumsal nihai tutarı hesaplar
    def calculate_final_amount(self) -> float:
        discounted_subtotal = self.total_amount - self.calculate_discount_amount()
        return round(discounted_subtotal * (1 + self._default_tax_rate), 2)

    # Kurumsal fatura ve indirim özet bilgisini döndürür
    def get_delivery_summary(self) -> str:
        pct = self.effective_discount_rate() * 100
        return f"Kurumsal Sevkiyat ({self._company_name}, VKN: {self._tax_number}, İndirim: %{pct:.1f}, E-Fatura)"

    # Sipariş türünün sabit metin adını döndürür
    def order_type_name(self) -> str:
        return "corporate"

    # Kurumsal siparişe özgü alanları sözlüğe ekler
    def to_dict(self) -> dict:
        data = super().to_dict()
        data["corporate_discount"] = self._corporate_discount
        data["company_name"] = self._company_name
        data["tax_number"] = self._tax_number
        return data

    # Vergi numarasının 10 haneli sayısal kod olup olmadığını doğrular
    @staticmethod
    def is_valid_tax_number(tax_number: str) -> bool:
        return isinstance(tax_number, str) and len(tax_number) == 10 and tax_number.isdigit()