from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional
from app.modules.module_2.exceptions import OrderValidationError, InvalidOrderStateError
from app.modules.module_2.models import OrderItem, OrderStatus, OrderAddress

# Tüm sipariş türlerinin türetileceği soyut temel sınıf
class OrderBase(ABC):
    _created_order_count = 0
    _default_tax_rate = 0.20

    # Temel sipariş alanlarını doğrulayarak başlatır ve ara toplamı hesaplar
    def __init__(
        self,
        order_id: str,
        customer_name: str,
        items: List[OrderItem],
        order_date: str,
        status: str = OrderStatus.CREATED,
        address: Optional[OrderAddress] = None,
    ):
        self.order_id = order_id
        self.customer_name = customer_name
        self.items = items
        self.order_date = order_date
        self._status = OrderStatus.CREATED
        self.status = status
        self.address = address
        self._total_amount = 0.0
        self.recalculate_subtotal()
        OrderBase._created_order_count += 1

    # Sipariş kimliğini döndürür
    @property
    def order_id(self) -> str:
        return self._order_id

    # Sipariş kimliğinin geçerli formatta olmasını doğrular
    @order_id.setter
    def order_id(self, value: str) -> None:
        if not self.is_valid_order_id(value):
            raise OrderValidationError("Sipariş ID en az 4 karakterli geçerli bir kod olmalıdır", "order_id")
        self._order_id = value.strip().upper()

    # Müşteri adını döndürür
    @property
    def customer_name(self) -> str:
        return self._customer_name

    # Müşteri adının en az 2 karakter olmasını doğrular
    @customer_name.setter
    def customer_name(self, value: str) -> None:
        if not isinstance(value, str) or len(value.strip()) < 2:
            raise OrderValidationError("Müşteri adı en az 2 karakter olmalıdır", "customer_name")
        self._customer_name = value.strip()

    # Sipariş ürün kalemlerinin kopyasını döndürür
    @property
    def items(self) -> List[OrderItem]:
        return list(self._items)

    # Siparişte en az bir geçerli OrderItem bulunmasını doğrular
    @items.setter
    def items(self, value: List[OrderItem]) -> None:
        if not isinstance(value, list) or len(value) == 0:
            raise OrderValidationError("Siparişte en az bir ürün kalemi olmalıdır", "items")
        normalized = []
        for entry in value:
            if isinstance(entry, OrderItem):
                normalized.append(entry)
            elif isinstance(entry, dict):
                normalized.append(OrderItem.from_dict(entry))
            else:
                raise OrderValidationError("Her kalem OrderItem veya sözlük olmalıdır", "items")
        self._items = normalized
        if hasattr(self, "_total_amount"):
            self.recalculate_subtotal()

    # Siparişin vergi hariç toplam tutarını döndürür
    @property
    def total_amount(self) -> float:
        return self._total_amount

    # Sipariş tutarının negatif olmamasını doğrular
    @total_amount.setter
    def total_amount(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise OrderValidationError("Toplam tutar negatif olamaz", "total_amount")
        self._total_amount = round(float(value), 2)

    # Sipariş tarihini döndürür
    @property
    def order_date(self) -> str:
        return self._order_date

    # Sipariş tarihinin YYYY-AA-GG formatında olmasını doğrular
    @order_date.setter
    def order_date(self, value: str) -> None:
        self._order_date = OrderAddress.validate_iso_date(value)

    # Siparişin mevcut durumunu döndürür
    @property
    def status(self) -> str:
        return self._status

    # Sipariş durumunun geçerli durum değerlerinden biri olmasını doğrular
    @status.setter
    def status(self, value: str) -> None:
        if not OrderStatus.is_valid(value):
            raise OrderValidationError(f"Geçersiz sipariş durumu: {value}", "status")
        self._status = value

    # Teslimat adresi bilgisini döndürür
    @property
    def address(self) -> Optional[OrderAddress]:
        return self._address

    # Teslimat adresinin None, OrderAddress veya sözlük olmasını doğrular
    @address.setter
    def address(self, value: Optional[OrderAddress]) -> None:
        if value is None or isinstance(value, OrderAddress):
            self._address = value
        elif isinstance(value, dict):
            self._address = OrderAddress.from_dict(value)
        else:
            raise OrderValidationError("Adres OrderAddress nesnesi veya sözlük olmalıdır", "address")

    # Tüm kalemlerin ara toplamını yeniden hesaplar
    def recalculate_subtotal(self) -> float:
        subtotal = sum(item.line_total() for item in self._items)
        self.total_amount = subtotal
        return self._total_amount

    # Siparişe yeni kalem ekler veya aynı SKU varsa adedini artırır
    def add_item(self, item: OrderItem) -> None:
        if self._status != OrderStatus.CREATED:
            raise InvalidOrderStateError(self._order_id, self._status, "modify_items")
        if not isinstance(item, OrderItem):
            raise OrderValidationError("Eklenecek öğe OrderItem olmalıdır", "item")
        for existing in self._items:
            if existing.sku == item.sku and existing.unit_price == item.unit_price:
                existing.quantity = existing.quantity + item.quantity
                self.recalculate_subtotal()
                return
        self._items.append(item)
        self.recalculate_subtotal()

    # Verilen SKU kodlu ürünü siparişten çıkarır
    def remove_item(self, sku: str) -> None:
        if self._status != OrderStatus.CREATED:
            raise InvalidOrderStateError(self._order_id, self._status, "modify_items")
        target = sku.strip().upper()
        remaining = [item for item in self._items if item.sku != target]
        if len(remaining) == len(self._items):
            raise OrderValidationError(f"Siparişte bu SKU bulunamadı: {target}", "sku")
        if len(remaining) == 0:
            raise OrderValidationError("Siparişteki son ürün çıkarılamaz", "items")
        self._items = remaining
        self.recalculate_subtotal()

    # Siparişi durum makinesi kurallarına uygun olarak yeni duruma geçirir
    def transition_to(self, target_status: str) -> None:
        if not OrderStatus.can_transition(self._status, target_status):
            raise InvalidOrderStateError(self._order_id, self._status, target_status)
        self._status = target_status

    # Siparişin toplam ürün adedini döndürür
    def total_item_count(self) -> int:
        return sum(item.quantity for item in self._items)

    # Siparişin toplam ağırlığını kilogram cinsinden döndürür
    def total_weight_kg(self) -> float:
        return round(sum(item.line_weight() for item in self._items), 3)

    # Siparişin kargoya verilmeye hazır olup olmadığını döndürür
    def is_ready_for_shipment(self) -> bool:
        return self._status == OrderStatus.PACKED

    # Temel sipariş alanlarını sözlük olarak dışa aktarır
    def to_dict(self) -> dict:
        return {
            "order_type": self.order_type_name(),
            "order_id": self._order_id,
            "customer_name": self._customer_name,
            "items": [item.to_dict() for item in self._items],
            "total_amount": self._total_amount,
            "final_amount": self.calculate_final_amount(),
            "order_date": self._order_date,
            "status": self._status,
            "address": self._address.to_dict() if self._address else None,
        }

    # Sipariş türüne göre nihai ödenecek tutarı hesaplayan soyut metot
    @abstractmethod
    def calculate_final_amount(self) -> float:
        pass

    # Sipariş türüne özgü teslimat ve koşul özetini döndüren soyut metot
    @abstractmethod
    def get_delivery_summary(self) -> str:
        pass

    # Alt sınıfın tip adını döndüren soyut metot
    @abstractmethod
    def order_type_name(self) -> str:
        pass

    # Sistemde oluşturulan toplam sipariş nesnesi sayısını döndürür
    @classmethod
    def get_created_count(cls) -> int:
        return cls._created_order_count

    # Oluşturulan sipariş sayacını test veya sıfırlama için günceller
    @classmethod
    def reset_created_count(cls) -> None:
        cls._created_order_count = 0

    # Varsayılan KDV oranını doğrulayarak günceller
    @classmethod
    def set_default_tax_rate(cls, rate: float) -> None:
        if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not (0 <= rate <= 0.50):
            raise OrderValidationError("KDV oranı 0 ile 0.50 arasında olmalıdır", "tax_rate")
        cls._default_tax_rate = float(rate)

    # Sipariş kimliğinin biçimsel geçerliliğini kontrol eder
    @staticmethod
    def is_valid_order_id(order_id: str) -> bool:
        if not isinstance(order_id, str):
            return False
        cleaned = order_id.strip()
        return len(cleaned) >= 4 and all(ch.isalnum() or ch in ("-", "_") for ch in cleaned)

    # Para tutarını standart TL biçiminde metne çevirir
    @staticmethod
    def format_currency(amount: float) -> str:
        return f"{amount:,.2f} TL"

    # Otomatik benzersiz biçimli sipariş kimliği üretir
    @staticmethod
    def generate_order_id(prefix: str, sequence: int, date_str: Optional[str] = None) -> str:
        date_part = (date_str or datetime.now().strftime("%Y-%m-%d")).replace("-", "")
        clean_prefix = prefix.strip().upper()[:4] or "ORD"
        return f"{clean_prefix}-{date_part}-{sequence:04d}"

    # Siparişin kısa özet temsilini döndürür
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id='{self._order_id}', customer='{self._customer_name}', status='{self._status}')"