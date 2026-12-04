import uuid
from datetime import date
from typing import Any, Dict, List, Optional, Tuple, Union

from app.modules.module_3.base import ShipmentBase
from app.modules.module_3.exceptions import (
    InvalidStatusTransitionError,
    OrderNotPackedError,
    ShipmentNotFoundError,
    ShipmentValidationError,
)
from app.modules.module_3.implementations import (
    CourierShipment,
    DroneShipment,
    LockerShipment,
)
from app.modules.module_3.repository import ShipmentRepository, TrackingEvent


# Kargo oluşturma, takip, durum yönetimi ve raporlama iş kurallarını yürüten servis sınıfı
class ShipmentService:
    SUPPORTED_TYPES: Tuple[str, ...] = ("courier", "locker", "drone")

    # Servisi bir ShipmentRepository örneği ile başlatır
    def __init__(self, repository: Optional[ShipmentRepository] = None) -> None:
        self._repository: ShipmentRepository = repository if repository is not None else ShipmentRepository()
        self._id_counter: int = 0

    # Servisin kullandığı repository nesnesini döndürür
    @property
    def repository(self) -> ShipmentRepository:
        return self._repository

    # Depoda çakışmayacak benzersiz bir kargo kimliği üretir
    def generate_shipment_id(self, prefix: str = "SHP") -> str:
        clean_prefix = prefix.strip().upper() if isinstance(prefix, str) and prefix.strip() else "SHP"
        while True:
            self._id_counter += 1
            candidate = f"{clean_prefix}-{self._id_counter:04d}"
            if self._repository.find_by_id(candidate) is None:
                return candidate

    # Taşıyıcı adına göre benzersiz formatta kargo takip numarası üretir
    def generate_tracking_no(self, carrier: str, prefix: str = "TRK") -> str:
        clean_carrier = ShipmentBase.normalize_carrier_name(carrier)
        letters = "".join(ch for ch in clean_carrier.upper() if ch.isalnum())[:3]
        carrier_code = letters if letters else "GEN"
        clean_prefix = prefix.strip().upper() if isinstance(prefix, str) and prefix.strip() else "TRK"
        for _ in range(10):
            token = uuid.uuid4().hex[:6].upper()
            candidate = f"{clean_prefix}-{carrier_code}-{token}"
            if self._repository.find_by_tracking_no(candidate) is None:
                return candidate
        raise ShipmentValidationError("Benzersiz takip numarası üretilemedi.")

    # Yeni bir kurye kargosu oluşturur ve başlangıç takip kaydıyla depoya ekler
    def create_courier_shipment(
        self,
        order_id: str,
        carrier: str,
        weight_kg: float,
        expected_delivery_date: Union[date, str],
        courier_name: str,
        requires_signature: bool = True,
        shipment_id: Optional[str] = None,
        tracking_no: Optional[str] = None,
        initial_location: str = "Ana Depo",
    ) -> CourierShipment:
        shipment = CourierShipment(
            shipment_id=shipment_id or self.generate_shipment_id(),
            order_id=order_id,
            tracking_no=tracking_no or self.generate_tracking_no(carrier),
            carrier=carrier,
            weight_kg=weight_kg,
            expected_delivery_date=expected_delivery_date,
            courier_name=courier_name,
            requires_signature=requires_signature,
        )
        self._register_new_shipment(shipment, initial_location)
        return shipment

    # Yeni bir kargo dolabı gönderisi oluşturur ve başlangıç takip kaydıyla depoya ekler
    def create_locker_shipment(
        self,
        order_id: str,
        carrier: str,
        weight_kg: float,
        expected_delivery_date: Union[date, str],
        locker_id: str,
        pickup_pin: str,
        compartment_size: str = "medium",
        shipment_id: Optional[str] = None,
        tracking_no: Optional[str] = None,
        initial_location: str = "Ana Depo",
    ) -> LockerShipment:
        shipment = LockerShipment(
            shipment_id=shipment_id or self.generate_shipment_id(),
            order_id=order_id,
            tracking_no=tracking_no or self.generate_tracking_no(carrier),
            carrier=carrier,
            weight_kg=weight_kg,
            expected_delivery_date=expected_delivery_date,
            locker_id=locker_id,
            pickup_pin=pickup_pin,
            compartment_size=compartment_size,
        )
        self._register_new_shipment(shipment, initial_location)
        return shipment

    # Yeni bir drone gönderisi oluşturur ve başlangıç takip kaydıyla depoya ekler
    def create_drone_shipment(
        self,
        order_id: str,
        carrier: str,
        weight_kg: float,
        expected_delivery_date: Union[date, str],
        flight_distance_km: float,
        landing_zone: str,
        shipment_id: Optional[str] = None,
        tracking_no: Optional[str] = None,
        initial_location: str = "Drone İstasyonu",
    ) -> DroneShipment:
        shipment = DroneShipment(
            shipment_id=shipment_id or self.generate_shipment_id(),
            order_id=order_id,
            tracking_no=tracking_no or self.generate_tracking_no(carrier),
            carrier=carrier,
            weight_kg=weight_kg,
            expected_delivery_date=expected_delivery_date,
            flight_distance_km=flight_distance_km,
            landing_zone=landing_zone,
        )
        self._register_new_shipment(shipment, initial_location)
        return shipment

    # Gönderi türüne göre uygun kargo oluşturma metodunu çağırır
    def create_shipment(
        self,
        shipment_type: str,
        order_id: str,
        carrier: str,
        weight_kg: float,
        expected_delivery_date: Union[date, str],
        **kwargs: Any,
    ) -> ShipmentBase:
        if not isinstance(shipment_type, str) or shipment_type.strip().lower() not in self.SUPPORTED_TYPES:
            raise ShipmentValidationError(f"Desteklenmeyen kargo türü: '{shipment_type}'. Desteklenenler: {self.SUPPORTED_TYPES}")
        normalized_type = shipment_type.strip().lower()
        if normalized_type == "courier":
            return self.create_courier_shipment(order_id, carrier, weight_kg, expected_delivery_date, **kwargs)
        if normalized_type == "locker":
            return self.create_locker_shipment(order_id, carrier, weight_kg, expected_delivery_date, **kwargs)
        return self.create_drone_shipment(order_id, carrier, weight_kg, expected_delivery_date, **kwargs)

    # Yalnızca paketlenmiş (packed) durumdaki bir sipariş için kargo kaydı oluşturur
    def create_shipment_for_order(
        self,
        order: Any,
        shipment_type: str,
        carrier: str,
        weight_kg: float,
        expected_delivery_date: Union[date, str],
        **kwargs: Any,
    ) -> ShipmentBase:
        order_id, order_status = self.extract_order_info(order)
        if order_status != "packed":
            raise OrderNotPackedError(order_id, order_status)
        return self.create_shipment(
            shipment_type=shipment_type,
            order_id=order_id,
            carrier=carrier,
            weight_kg=weight_kg,
            expected_delivery_date=expected_delivery_date,
            **kwargs,
        )

    # Kargo durumunu geçiş kurallarına göre günceller ve takip olayı kaydeder
    def update_shipment_status(
        self,
        shipment_id: str,
        new_status: str,
        location: str,
        note: str = "",
        action_date: Optional[Union[date, str]] = None,
    ) -> ShipmentBase:
        shipment = self._repository.get_by_id(shipment_id)
        shipment.update_status(new_status, action_date=action_date)
        self._repository.update(shipment)
        event = TrackingEvent(shipment_id=shipment.shipment_id, status=new_status, location=location, note=note)
        self._repository.add_tracking_event(event)
        return shipment

    # Hazırlanan kargoyu yola çıkarılmış (in_transit) durumuna geçirir
    def dispatch_shipment(self, shipment_id: str, location: str, note: str = "Kargo transfer merkezinden çıktı.") -> ShipmentBase:
        return self.update_shipment_status(shipment_id, "in_transit", location=location, note=note)

    # Yoldaki kargoyu teslim edildi (delivered) durumuna geçirir
    def mark_delivered(
        self,
        shipment_id: str,
        location: str,
        note: str = "Alıcıya teslim edildi.",
        delivered_date: Optional[Union[date, str]] = None,
    ) -> ShipmentBase:
        return self.update_shipment_status(shipment_id, "delivered", location=location, note=note, action_date=delivered_date)

    # Kargoyu başarısız teslimat (failed) durumuna geçirir
    def mark_failed(self, shipment_id: str, location: str, reason: str) -> ShipmentBase:
        if not isinstance(reason, str) or not reason.strip():
            raise ShipmentValidationError("Başarısız teslimat için bir neden belirtilmelidir.")
        return self.update_shipment_status(shipment_id, "failed", location=location, note=reason.strip())

    # Hazırlık aşamasındaki bir kargonun taşıyıcı firmasını değiştirir
    def reassign_carrier(self, shipment_id: str, new_carrier: str, location: str) -> ShipmentBase:
        shipment = self._repository.get_by_id(shipment_id)
        if shipment.status != "preparing":
            raise InvalidStatusTransitionError(shipment.status, "reassign_carrier")
        old_carrier = shipment.carrier
        shipment.carrier = new_carrier
        self._repository.update(shipment)
        event = TrackingEvent(
            shipment_id=shipment.shipment_id,
            status=shipment.status,
            location=location,
            note=f"Taşıyıcı değiştirildi: {old_carrier} -> {shipment.carrier}",
        )
        self._repository.add_tracking_event(event)
        return shipment

    # Yalnızca hazırlık aşamasındaki bir kargoyu iptal ederek depodan siler
    def cancel_preparing_shipment(self, shipment_id: str) -> ShipmentBase:
        shipment = self._repository.get_by_id(shipment_id)
        if shipment.status != "preparing":
            raise InvalidStatusTransitionError(shipment.status, "cancelled")
        return self._repository.delete(shipment_id)

    # Kargo kimliğine göre tek bir kargo kaydını getirir
    def get_shipment(self, shipment_id: str) -> ShipmentBase:
        return self._repository.get_by_id(shipment_id)

    # Takip numarasına göre kargo bilgilerini ve tüm takip geçmişini döndürür
    def track_shipment(self, tracking_no: str) -> Dict[str, Any]:
        shipment = self._repository.find_by_tracking_no(tracking_no)
        if shipment is None:
            raise ShipmentNotFoundError(tracking_no)
        history = self._repository.get_tracking_history(shipment.shipment_id)
        return {
            "shipment": shipment,
            "tracking_no": shipment.tracking_no,
            "status": shipment.status,
            "carrier": shipment.carrier,
            "history": history,
        }

    # Belirli bir siparişe ait kargoları listeler
    def list_shipments_by_order(self, order_id: str) -> List[ShipmentBase]:
        return self._repository.find_by_order_id(order_id)

    # Belirli bir durumdaki kargoları listeler
    def list_shipments_by_status(self, status: str) -> List[ShipmentBase]:
        return self._repository.filter_by_status(status)

    # Belirli bir taşıyıcıya ait kargoları listeler
    def list_shipments_by_carrier(self, carrier: str) -> List[ShipmentBase]:
        return self._repository.filter_by_carrier(carrier)

    # Yeni oluşturulan kargoyu depoya kaydeder ve başlangıç takip olayını ekler
    def _register_new_shipment(self, shipment: ShipmentBase, initial_location: str) -> None:
        self._repository.add(shipment)
        initial_event = TrackingEvent(
            shipment_id=shipment.shipment_id,
            status=shipment.status,
            location=initial_location,
            note="Kargo kaydı oluşturuldu.",
        )
        self._repository.add_tracking_event(initial_event)

    # Sipariş nesnesinden veya sözlüğünden order_id ve status bilgilerini çıkarır
    @staticmethod
    def extract_order_info(order: Any) -> Tuple[str, str]:
        if isinstance(order, dict):
            order_id = order.get("order_id")
            status = order.get("status")
        else:
            order_id = getattr(order, "order_id", None)
            status = getattr(order, "status", None)
        if not isinstance(order_id, str) or not order_id.strip():
            raise ShipmentValidationError("Sipariş geçerli bir 'order_id' alanına sahip olmalıdır.")
        if not isinstance(status, str) or not status.strip():
            raise ShipmentValidationError("Sipariş geçerli bir 'status' alanına sahip olmalıdır.")
        return order_id.strip(), status.strip().lower()