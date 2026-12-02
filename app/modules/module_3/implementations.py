from datetime import date
from typing import Any, Dict, Tuple, Union

from app.modules.module_3.base import ShipmentBase
from app.modules.module_3.exceptions import DeliveryConstraintError, ShipmentValidationError


# Kurye ile adrese teslim edilen kargoları temsil eden alt sınıf
class CourierShipment(ShipmentBase):
    BASE_FEE: float = 45.0
    PER_KG_RATE: float = 6.5
    SIGNATURE_FEE: float = 10.0
    MAX_COURIER_WEIGHT_KG: float = 60.0

    # Kurye teslimatına özgü alanlarla birlikte kargoyu başlatır
    def __init__(
        self,
        shipment_id: str,
        order_id: str,
        tracking_no: str,
        carrier: str,
        weight_kg: float,
        expected_delivery_date: Union[date, str],
        courier_name: str,
        requires_signature: bool = True,
        status: str = "preparing",
    ) -> None:
        self._courier_name: str = ""
        self._requires_signature: bool = True
        super().__init__(
            shipment_id=shipment_id,
            order_id=order_id,
            tracking_no=tracking_no,
            carrier=carrier,
            weight_kg=weight_kg,
            expected_delivery_date=expected_delivery_date,
            status=status,
        )
        self.courier_name = courier_name
        self.requires_signature = requires_signature
        self.validate_delivery_constraints()

    # Görevli kuryenin adını döndürür
    @property
    def courier_name(self) -> str:
        return self._courier_name

    # Kurye adını boş olmayacak şekilde doğrular ve düzenler
    @courier_name.setter
    def courier_name(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ShipmentValidationError("Kurye adı boş olmayan bir metin olmalıdır.")
        self._courier_name = " ".join(value.strip().split())

    # Teslimatta imza gerekip gerekmediğini döndürür
    @property
    def requires_signature(self) -> bool:
        return self._requires_signature

    # İmza zorunluluğu bilgisinin mantıksal değer olduğunu doğrular
    @requires_signature.setter
    def requires_signature(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise ShipmentValidationError("requires_signature yalnızca True veya False olabilir.")
        self._requires_signature = value

    # Taban ücret, ağırlık ve imza bedeline göre kurye kargo ücretini hesaplar
    def calculate_shipping_cost(self) -> float:
        signature_extra = self.SIGNATURE_FEE if self._requires_signature else 0.0
        return round(self.BASE_FEE + (self.weight_kg * self.PER_KG_RATE) + signature_extra, 2)

    # Kurye teslimatı için açıklayıcı teslimat talimatını döndürür
    def get_delivery_instructions(self) -> str:
        signature_text = "Teslimatta imza alınmalıdır." if self._requires_signature else "Temassız teslimat yapılabilir."
        return f"Kurye {self._courier_name} tarafından adrese teslim edilecektir. {signature_text}"

    # Kurye kargosunun maksimum ağırlık sınırını aşıp aşmadığını doğrular
    def validate_delivery_constraints(self) -> bool:
        if self.weight_kg > self.MAX_COURIER_WEIGHT_KG:
            raise DeliveryConstraintError(
                self.get_shipment_type(),
                f"Kurye kargosu {self.MAX_COURIER_WEIGHT_KG} kg sınırını aşamaz (verilen: {self.weight_kg} kg).",
            )
        return True

    # Kurye kargosuna özgü alanları da ekleyerek sözlüğe dönüştürür
    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["courier_name"] = self._courier_name
        data["requires_signature"] = self._requires_signature
        return data

    # Sözlük verisinden CourierShipment nesnesi oluşturur
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CourierShipment":
        instance = cls(
            shipment_id=data["shipment_id"],
            order_id=data["order_id"],
            tracking_no=data["tracking_no"],
            carrier=data["carrier"],
            weight_kg=data["weight_kg"],
            expected_delivery_date=data["expected_delivery_date"],
            courier_name=data["courier_name"],
            requires_signature=data.get("requires_signature", True),
            status=data.get("status", "preparing"),
        )
        if data.get("created_at"):
            instance._created_at = cls.parse_delivery_date(data["created_at"])
        if data.get("delivered_at"):
            instance._delivered_at = cls.parse_delivery_date(data["delivered_at"])
        return instance


# Akıllı kargo dolabına bırakılan kargoları temsil eden alt sınıf
class LockerShipment(ShipmentBase):
    VALID_COMPARTMENTS: Tuple[str, ...] = ("small", "medium", "large")
    COMPARTMENT_FEES: Dict[str, float] = {"small": 25.0, "medium": 35.0, "large": 50.0}
    COMPARTMENT_MAX_WEIGHTS: Dict[str, float] = {"small": 5.0, "medium": 15.0, "large": 25.0}
    PER_KG_RATE: float = 3.0

    # Kargo dolabı bilgilerini doğrulayarak nesneyi başlatır
    def __init__(
        self,
        shipment_id: str,
        order_id: str,
        tracking_no: str,
        carrier: str,
        weight_kg: float,
        expected_delivery_date: Union[date, str],
        locker_id: str,
        pickup_pin: str,
        compartment_size: str = "medium",
        status: str = "preparing",
    ) -> None:
        self._locker_id: str = ""
        self._pickup_pin: str = ""
        self._compartment_size: str = "medium"
        super().__init__(
            shipment_id=shipment_id,
            order_id=order_id,
            tracking_no=tracking_no,
            carrier=carrier,
            weight_kg=weight_kg,
            expected_delivery_date=expected_delivery_date,
            status=status,
        )
        self.locker_id = locker_id
        self.pickup_pin = pickup_pin
        self.compartment_size = compartment_size
        self.validate_delivery_constraints()

    # Kargo dolabı numarasını döndürür
    @property
    def locker_id(self) -> str:
        return self._locker_id

    # Kargo dolabı numarasını boş olmayacak şekilde doğrular ve büyük harfe çevirir
    @locker_id.setter
    def locker_id(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ShipmentValidationError("locker_id boş olmayan bir metin olmalıdır.")
        self._locker_id = value.strip().upper()

    # Dolaptan teslim alma PIN kodunu döndürür
    @property
    def pickup_pin(self) -> str:
        return self._pickup_pin

    # Teslim alma PIN kodunun 4 ila 6 haneli rakam olduğunu doğrular
    @pickup_pin.setter
    def pickup_pin(self, value: str) -> None:
        if not self.is_valid_pin(value):
            raise ShipmentValidationError("pickup_pin 4 ile 6 hane arasında rakamlardan oluşmalıdır.")
        self._pickup_pin = value.strip()

    # Seçilen dolap bölmesi boyutunu döndürür
    @property
    def compartment_size(self) -> str:
        return self._compartment_size

    # Dolap bölmesi boyutunun geçerli seçeneklerden biri olduğunu doğrular
    @compartment_size.setter
    def compartment_size(self, value: str) -> None:
        if not isinstance(value, str) or value.strip().lower() not in self.VALID_COMPARTMENTS:
            raise ShipmentValidationError(f"Geçersiz bölme boyutu: '{value}'. Geçerli değerler: {self.VALID_COMPARTMENTS}")
        self._compartment_size = value.strip().lower()

    # Bölme boyutu taban ücreti ve ağırlığa göre dolap kargo ücretini hesaplar
    def calculate_shipping_cost(self) -> float:
        base_fee = self.COMPARTMENT_FEES[self._compartment_size]
        return round(base_fee + (self.weight_kg * self.PER_KG_RATE), 2)

    # Kargo dolabından teslim alma talimatını döndürür
    def get_delivery_instructions(self) -> str:
        return f"Paket {self._locker_id} numaralı kargo dolabının '{self._compartment_size}' bölmesine bırakılacaktır (PIN: {self._pickup_pin})."

    # Kargo ağırlığının seçilen dolap bölmesi limitine uygunluğunu doğrular
    def validate_delivery_constraints(self) -> bool:
        max_weight = self.COMPARTMENT_MAX_WEIGHTS[self._compartment_size]
        if self.weight_kg > max_weight:
            raise DeliveryConstraintError(
                self.get_shipment_type(),
                f"'{self._compartment_size}' dolap bölmesi en fazla {max_weight} kg destekler (verilen: {self.weight_kg} kg).",
            )
        return True

    # Kargo dolabı alanlarını ekleyerek sözlüğe dönüştürür
    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["locker_id"] = self._locker_id
        data["pickup_pin"] = self._pickup_pin
        data["compartment_size"] = self._compartment_size
        return data

    # Sözlük verisinden LockerShipment nesnesi oluşturur
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LockerShipment":
        instance = cls(
            shipment_id=data["shipment_id"],
            order_id=data["order_id"],
            tracking_no=data["tracking_no"],
            carrier=data["carrier"],
            weight_kg=data["weight_kg"],
            expected_delivery_date=data["expected_delivery_date"],
            locker_id=data["locker_id"],
            pickup_pin=data["pickup_pin"],
            compartment_size=data.get("compartment_size", "medium"),
            status=data.get("status", "preparing"),
        )
        if data.get("created_at"):
            instance._created_at = cls.parse_delivery_date(data["created_at"])
        if data.get("delivered_at"):
            instance._delivered_at = cls.parse_delivery_date(data["delivered_at"])
        return instance

    # PIN kodunun 4-6 haneli saf rakam olup olmadığını kontrol eder
    @staticmethod
    def is_valid_pin(pin: str) -> bool:
        if not isinstance(pin, str):
            return False
        cleaned = pin.strip()
        return cleaned.isdigit() and 4 <= len(cleaned) <= 6


# İnsansız hava aracı (drone) ile teslim edilen kargoları temsil eden alt sınıf
class DroneShipment(ShipmentBase):
    BASE_FEE: float = 60.0
    PER_KM_RATE: float = 4.5
    PER_KG_RATE: float = 12.0
    MAX_DRONE_WEIGHT_KG: float = 5.0
    MAX_FLIGHT_DISTANCE_KM: float = 25.0
    AVERAGE_SPEED_KMH: float = 45.0

    # Drone uçuş mesafesi ve iniş alanı bilgileriyle nesneyi başlatır
    def __init__(
        self,
        shipment_id: str,
        order_id: str,
        tracking_no: str,
        carrier: str,
        weight_kg: float,
        expected_delivery_date: Union[date, str],
        flight_distance_km: float,
        landing_zone: str,
        status: str = "preparing",
    ) -> None:
        self._flight_distance_km: float = 0.0
        self._landing_zone: str = ""
        super().__init__(
            shipment_id=shipment_id,
            order_id=order_id,
            tracking_no=tracking_no,
            carrier=carrier,
            weight_kg=weight_kg,
            expected_delivery_date=expected_delivery_date,
            status=status,
        )
        self.flight_distance_km = flight_distance_km
        self.landing_zone = landing_zone
        self.validate_delivery_constraints()

    # Drone uçuş mesafesini kilometre cinsinden döndürür
    @property
    def flight_distance_km(self) -> float:
        return self._flight_distance_km

    # Uçuş mesafesinin pozitif sayısal değer olduğunu doğrular
    @flight_distance_km.setter
    def flight_distance_km(self, value: float) -> None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ShipmentValidationError("flight_distance_km sayısal bir değer olmalıdır.")
        numeric_distance = float(value)
        if numeric_distance <= 0:
            raise ShipmentValidationError("Uçuş mesafesi 0'dan büyük olmalıdır.")
        self._flight_distance_km = round(numeric_distance, 2)

    # Drone iniş alanını döndürür
    @property
    def landing_zone(self) -> str:
        return self._landing_zone

    # Drone iniş alanının boş olmadığını doğrular ve atar
    @landing_zone.setter
    def landing_zone(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ShipmentValidationError("landing_zone boş olmayan bir metin olmalıdır.")
        self._landing_zone = value.strip()

    # Ortalama drone hızına göre tahmini uçuş süresini dakika olarak hesaplar
    def estimate_flight_minutes(self) -> float:
        return round((self._flight_distance_km / self.AVERAGE_SPEED_KMH) * 60.0, 1)

    # Taban ücret, uçuş mesafesi ve ağırlığa göre drone kargo ücretini hesaplar
    def calculate_shipping_cost(self) -> float:
        return round(self.BASE_FEE + (self._flight_distance_km * self.PER_KM_RATE) + (self.weight_kg * self.PER_KG_RATE), 2)

    # Drone teslimatı için iniş alanı ve tahmini uçuş süresi talimatını döndürür
    def get_delivery_instructions(self) -> str:
        eta_min = self.estimate_flight_minutes()
        return f"Drone {self._flight_distance_km} km uçuşla '{self._landing_zone}' alanına teslimat yapacaktır (tahmini: {eta_min} dk)."

    # Drone ağırlık ve menzil sınırlarının aşılmadığını doğrular
    def validate_delivery_constraints(self) -> bool:
        if self.weight_kg > self.MAX_DRONE_WEIGHT_KG:
            raise DeliveryConstraintError(
                self.get_shipment_type(),
                f"Drone kargosu en fazla {self.MAX_DRONE_WEIGHT_KG} kg olabilir (verilen: {self.weight_kg} kg).",
            )
        if self._flight_distance_km > self.MAX_FLIGHT_DISTANCE_KM:
            raise DeliveryConstraintError(
                self.get_shipment_type(),
                f"Drone uçuş mesafesi en fazla {self.MAX_FLIGHT_DISTANCE_KM} km olabilir (verilen: {self._flight_distance_km} km).",
            )
        return True

    # Drone kargosuna özgü alanları ekleyerek sözlüğe dönüştürür
    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["flight_distance_km"] = self._flight_distance_km
        data["landing_zone"] = self._landing_zone
        return data

    # Sözlük verisinden DroneShipment nesnesi oluşturur
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DroneShipment":
        instance = cls(
            shipment_id=data["shipment_id"],
            order_id=data["order_id"],
            tracking_no=data["tracking_no"],
            carrier=data["carrier"],
            weight_kg=data["weight_kg"],
            expected_delivery_date=data["expected_delivery_date"],
            flight_distance_km=data["flight_distance_km"],
            landing_zone=data["landing_zone"],
            status=data.get("status", "preparing"),
        )
        if data.get("created_at"):
            instance._created_at = cls.parse_delivery_date(data["created_at"])
        if data.get("delivered_at"):
            instance._delivered_at = cls.parse_delivery_date(data["delivered_at"])
        return instance

    # Ağırlık ve mesafeye göre tahmini batarya tüketim yüzdesini hesaplar
    @staticmethod
    def estimate_battery_usage(weight_kg: float, distance_km: float) -> float:
        usage = (distance_km * 2.4) + (weight_kg * 5.0)
        return round(min(usage, 100.0), 1)