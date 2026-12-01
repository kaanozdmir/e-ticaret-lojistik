from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import Any, Dict, Optional, Tuple, Union

from app.modules.module_3.exceptions import (
    InvalidDateError,
    InvalidStatusTransitionError,
    InvalidTrackingNumberError,
    InvalidWeightError,
    ShipmentValidationError,
)


# Tüm kargo türleri için ortak özellikleri ve sözleşmeyi tanımlayan soyut sınıf
class ShipmentBase(ABC):
    VALID_STATUSES: Tuple[str, ...] = ("preparing", "in_transit", "delivered", "failed")
    ALLOWED_TRANSITIONS: Dict[str, Tuple[str, ...]] = {
        "preparing": ("in_transit", "failed"),
        "in_transit": ("delivered", "failed"),
        "delivered": (),
        "failed": (),
    }
    MAX_GENERAL_WEIGHT_KG: float = 1000.0

    # Temel kargo alanlarını doğrulayarak nesneyi başlatır
    def __init__(
        self,
        shipment_id: str,
        order_id: str,
        tracking_no: str,
        carrier: str,
        weight_kg: float,
        expected_delivery_date: Union[date, str],
        status: str = "preparing",
    ) -> None:
        self._shipment_id: str = ""
        self._order_id: str = ""
        self._tracking_no: str = ""
        self._carrier: str = ""
        self._weight_kg: float = 0.0
        self._expected_delivery_date: date = date.today()
        self._status: str = "preparing"
        self._created_at: date = date.today()
        self._delivered_at: Optional[date] = None

        self.shipment_id = shipment_id
        self.order_id = order_id
        self.tracking_no = tracking_no
        self.carrier = carrier
        self.weight_kg = weight_kg
        self.expected_delivery_date = expected_delivery_date
        self.status = status

    # Kargo kimliğini döndürür
    @property
    def shipment_id(self) -> str:
        return self._shipment_id

    # Kargo kimliğini boş olmayacak şekilde doğrular ve atar
    @shipment_id.setter
    def shipment_id(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ShipmentValidationError("shipment_id boş olmayan bir metin olmalıdır.")
        self._shipment_id = value.strip()

    # Bağlı sipariş kimliğini döndürür
    @property
    def order_id(self) -> str:
        return self._order_id

    # Bağlı sipariş kimliğini boş olmayacak şekilde doğrular ve atar
    @order_id.setter
    def order_id(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ShipmentValidationError("order_id boş olmayan bir metin olmalıdır.")
        self._order_id = value.strip()

    # Kargo takip numarasını döndürür
    @property
    def tracking_no(self) -> str:
        return self._tracking_no

    # Kargo takip numarasını format kuralına göre doğrular ve atar
    @tracking_no.setter
    def tracking_no(self, value: str) -> None:
        self._tracking_no = self.validate_tracking_no(value)

    # Taşıyıcı firma adını döndürür
    @property
    def carrier(self) -> str:
        return self._carrier

    # Taşıyıcı firma adını düzenleyip doğrular ve atar
    @carrier.setter
    def carrier(self, value: str) -> None:
        self._carrier = self.normalize_carrier_name(value)

    # Kargo ağırlığını kilogram cinsinden döndürür
    @property
    def weight_kg(self) -> float:
        return self._weight_kg

    # Kargo ağırlığının pozitif ve sınırlar içinde olduğunu doğrular
    @weight_kg.setter
    def weight_kg(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise InvalidWeightError(value, "Ağırlık sayısal bir değer olmalıdır.")
        numeric_weight = float(value)
        if numeric_weight <= 0 or numeric_weight > self.MAX_GENERAL_WEIGHT_KG:
            raise InvalidWeightError(numeric_weight, f"Ağırlık 0 ile {self.MAX_GENERAL_WEIGHT_KG} kg arasında olmalıdır.")
        self._weight_kg = round(numeric_weight, 2)

    # Beklenen teslimat tarihini döndürür
    @property
    def expected_delivery_date(self) -> date:
        return self._expected_delivery_date

    # Beklenen teslimat tarihini ayrıştırarak doğrular ve atar
    @expected_delivery_date.setter
    def expected_delivery_date(self, value: Union[date, str]) -> None:
        self._expected_delivery_date = self.parse_delivery_date(value)

    # Mevcut kargo durumunu döndürür
    @property
    def status(self) -> str:
        return self._status

    # Kargo durumunun geçerli durumlar listesinde olduğunu doğrular
    @status.setter
    def status(self, value: str) -> None:
        if not self.is_valid_status(value):
            raise ShipmentValidationError(f"Geçersiz kargo durumu: '{value}'. Geçerli durumlar: {self.VALID_STATUSES}")
        self._status = value
        if value == "delivered" and self._delivered_at is None:
            self._delivered_at = date.today()

    # Kargo kaydının oluşturulma tarihini döndürür
    @property
    def created_at(self) -> date:
        return self._created_at

    # Kargonun fiili teslim tarihini döndürür
    @property
    def delivered_at(self) -> Optional[date]:
        return self._delivered_at

    # Durum geçiş kurallarını denetleyerek kargo durumunu günceller
    def update_status(self, new_status: str, action_date: Optional[Union[date, str]] = None) -> None:
        if not self.is_valid_status(new_status):
            raise ShipmentValidationError(f"Geçersiz kargo durumu: '{new_status}'")
        allowed = self.get_allowed_transitions(self._status)
        if new_status not in allowed:
            raise InvalidStatusTransitionError(self._status, new_status)
        self._status = new_status
        if new_status == "delivered":
            self._delivered_at = self.parse_delivery_date(action_date) if action_date is not None else date.today()

    # Kargonun referans tarihe göre gecikmiş olup olmadığını kontrol eder
    def is_delayed(self, reference_date: Optional[Union[date, str]] = None) -> bool:
        ref_date = self.parse_delivery_date(reference_date) if reference_date is not None else date.today()
        if self._status == "delivered":
            return self._delivered_at is not None and self._delivered_at > self._expected_delivery_date
        return ref_date > self._expected_delivery_date

    # Kargonun beklenen teslimat tarihinden kaç gün geciktiğini hesaplar
    def days_overdue(self, reference_date: Optional[Union[date, str]] = None) -> int:
        ref_date = self.parse_delivery_date(reference_date) if reference_date is not None else date.today()
        comparison_date = self._delivered_at if (self._status == "delivered" and self._delivered_at is not None) else ref_date
        diff = (comparison_date - self._expected_delivery_date).days
        return diff if diff > 0 else 0

    # Kargo alt sınıfının adını döndürür
    def get_shipment_type(self) -> str:
        return self.__class__.__name__

    # Kargonun temel alanlarını sözlük yapısına dönüştürür
    def to_dict(self) -> Dict[str, Any]:
        return {
            "shipment_type": self.get_shipment_type(),
            "shipment_id": self._shipment_id,
            "order_id": self._order_id,
            "tracking_no": self._tracking_no,
            "carrier": self._carrier,
            "weight_kg": self._weight_kg,
            "expected_delivery_date": self._expected_delivery_date.isoformat(),
            "status": self._status,
            "created_at": self._created_at.isoformat(),
            "delivered_at": self._delivered_at.isoformat() if self._delivered_at else None,
        }

    # Nesnenin okunabilir metin temsilini döndürür
    def __repr__(self) -> str:
        return f"{self.get_shipment_type()}(id='{self._shipment_id}', tracking='{self._tracking_no}', status='{self._status}')"

    # Sistemde desteklenen tüm geçerli kargo durumlarını döndürür
    @classmethod
    def get_valid_statuses(cls) -> Tuple[str, ...]:
        return cls.VALID_STATUSES

    # Verilen durumdan geçiş yapılabilecek hedef durumları döndürür
    @classmethod
    def get_allowed_transitions(cls, current_status: str) -> Tuple[str, ...]:
        if not cls.is_valid_status(current_status):
            raise ShipmentValidationError(f"Bilinmeyen durum: '{current_status}'")
        return cls.ALLOWED_TRANSITIONS[current_status]

    # Verilen durumun geçerli olup olmadığını kontrol eder
    @classmethod
    def is_valid_status(cls, status: str) -> bool:
        return isinstance(status, str) and status in cls.VALID_STATUSES

    # Takip numarasının biçim kurallarını doğrular ve standartlaştırır
    @staticmethod
    def validate_tracking_no(tracking_no: str) -> str:
        if not isinstance(tracking_no, str):
            raise InvalidTrackingNumberError(tracking_no, "Takip numarası metin olmalıdır.")
        cleaned = tracking_no.strip().upper()
        if len(cleaned) < 6 or " " in cleaned:
            raise InvalidTrackingNumberError(tracking_no, "Takip numarası boşluksuz ve en az 6 karakter olmalıdır.")
        if not all(ch.isalnum() or ch == "-" for ch in cleaned):
            raise InvalidTrackingNumberError(tracking_no, "Takip numarası yalnızca harf, rakam ve '-' içerebilir.")
        return cleaned

    # Taşıyıcı adını boşluklardan arındırır ve boş olmadığını doğrular
    @staticmethod
    def normalize_carrier_name(carrier: str) -> str:
        if not isinstance(carrier, str) or not carrier.strip():
            raise ShipmentValidationError("Taşıyıcı adı boş olmayan bir metin olmalıdır.")
        return " ".join(carrier.strip().split())

    # Tarih nesnesini veya ISO tarih metnini date türüne dönüştürür
    @staticmethod
    def parse_delivery_date(value: Union[date, datetime, str]) -> date:
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            try:
                return date.fromisoformat(value.strip())
            except ValueError as exc:
                raise InvalidDateError(value, "Tarih 'YYYY-AA-GG' formatında olmalıdır.") from exc
        raise InvalidDateError(value, "Tarih date nesnesi veya 'YYYY-AA-GG' metni olmalıdır.")

    # Kargo türüne göre gönderim ücretini hesaplayan soyut metot
    @abstractmethod
    def calculate_shipping_cost(self) -> float:
        pass

    # Kargo türüne özgü teslimat talimatını döndüren soyut metot
    @abstractmethod
    def get_delivery_instructions(self) -> str:
        pass

    # Kargo türüne özgü fiziksel veya operasyonel kısıtları doğrulayan soyut metot
    @abstractmethod
    def validate_delivery_constraints(self) -> bool:
        pass