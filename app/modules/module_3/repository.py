import json
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Type, Union

from app.modules.module_3.base import ShipmentBase
from app.modules.module_3.exceptions import (
    DuplicateShipmentError,
    ShipmentNotFoundError,
    ShipmentValidationError,
)
from app.modules.module_3.implementations import (
    CourierShipment,
    DroneShipment,
    LockerShipment,
)


# Bir kargonun belirli bir andaki durum ve konum hareketini temsil eden sınıf
class TrackingEvent:
    # Takip olayı alanlarını doğrulayarak nesneyi başlatır
    def __init__(
        self,
        shipment_id: str,
        status: str,
        location: str,
        note: str = "",
        timestamp: Optional[Union[datetime, str]] = None,
    ) -> None:
        self._shipment_id: str = ""
        self._status: str = "preparing"
        self._location: str = ""
        self._note: str = ""
        self._timestamp: datetime = datetime.now().replace(microsecond=0)

        self.shipment_id = shipment_id
        self.status = status
        self.location = location
        self.note = note
        if timestamp is not None:
            self.timestamp = timestamp

    # Olayın ait olduğu kargo kimliğini döndürür
    @property
    def shipment_id(self) -> str:
        return self._shipment_id

    # Kargo kimliğinin boş olmayan bir metin olduğunu doğrular
    @shipment_id.setter
    def shipment_id(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ShipmentValidationError("TrackingEvent shipment_id boş olamaz.")
        self._shipment_id = value.strip()

    # Olay anındaki kargo durumunu döndürür
    @property
    def status(self) -> str:
        return self._status

    # Olay durumunun geçerli kargo durumlarından biri olduğunu doğrular
    @status.setter
    def status(self, value: str) -> None:
        if not ShipmentBase.is_valid_status(value):
            raise ShipmentValidationError(f"Geçersiz takip olayı durumu: '{value}'")
        self._status = value

    # Kargonun olay anındaki konum bilgisini döndürür
    @property
    def location(self) -> str:
        return self._location

    # Konum bilgisinin boş olmayan bir metin olduğunu doğrular
    @location.setter
    def location(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ShipmentValidationError("TrackingEvent konum bilgisi boş olamaz.")
        self._location = " ".join(value.strip().split())

    # Olayla ilgili ek açıklamayı döndürür
    @property
    def note(self) -> str:
        return self._note

    # Ek açıklamanın metin türünde olduğunu doğrular ve düzenler
    @note.setter
    def note(self, value: str) -> None:
        if not isinstance(value, str):
            raise ShipmentValidationError("TrackingEvent not alanı metin olmalıdır.")
        self._note = value.strip()

    # Olayın gerçekleştiği tarih ve saat bilgisini döndürür
    @property
    def timestamp(self) -> datetime:
        return self._timestamp

    # Zaman damgasını datetime nesnesine dönüştürerek doğrular
    @timestamp.setter
    def timestamp(self, value: Union[datetime, str]) -> None:
        if isinstance(value, datetime):
            self._timestamp = value.replace(microsecond=0)
            return
        if isinstance(value, str):
            try:
                self._timestamp = datetime.fromisoformat(value.strip()).replace(microsecond=0)
                return
            except ValueError as exc:
                raise ShipmentValidationError(f"Geçersiz zaman damgası: '{value}'") from exc
        raise ShipmentValidationError("timestamp datetime nesnesi veya ISO metni olmalıdır.")

    # Takip olayını JSON uyumlu sözlüğe dönüştürür
    def to_dict(self) -> Dict[str, Any]:
        return {
            "shipment_id": self._shipment_id,
            "status": self._status,
            "location": self._location,
            "note": self._note,
            "timestamp": self._timestamp.isoformat(),
        }

    # Sözlük verisinden TrackingEvent nesnesi oluşturur
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TrackingEvent":
        return cls(
            shipment_id=data["shipment_id"],
            status=data["status"],
            location=data["location"],
            note=data.get("note", ""),
            timestamp=data.get("timestamp"),
        )

    # Takip olayının okunabilir metin temsilini döndürür
    def __repr__(self) -> str:
        return f"TrackingEvent(shipment_id='{self._shipment_id}', status='{self._status}', location='{self._location}')"


# Kargo kayıtlarını ve takip geçmişini bellekte veya JSON dosyasında yöneten depo sınıfı
class ShipmentRepository:
    SHIPMENT_TYPE_REGISTRY: Dict[str, Type[ShipmentBase]] = {
        "CourierShipment": CourierShipment,
        "LockerShipment": LockerShipment,
        "DroneShipment": DroneShipment,
    }

    # Depoyu başlatır ve belirtilmişse mevcut JSON dosyasındaki kayıtları yükler
    def __init__(self, storage_path: Optional[Union[str, Path]] = None) -> None:
        self._shipments: Dict[str, ShipmentBase] = {}
        self._tracking_history: Dict[str, List[TrackingEvent]] = {}
        self._storage_path: Optional[Path] = Path(storage_path) if storage_path is not None else None
        if self._storage_path is not None and self._storage_path.exists():
            self.load_from_json(self._storage_path)

    # Yapılandırılmış JSON depolama dosya yolunu döndürür
    @property
    def storage_path(self) -> Optional[Path]:
        return self._storage_path

    # Yeni bir kargo kaydını tekillik kontrolleriyle depoya ekler
    def add(self, shipment: ShipmentBase) -> ShipmentBase:
        if not isinstance(shipment, ShipmentBase):
            raise ShipmentValidationError("Depoya yalnızca ShipmentBase türevi nesneler eklenebilir.")
        if shipment.shipment_id in self._shipments:
            raise DuplicateShipmentError(shipment.shipment_id)
        if self.find_by_tracking_no(shipment.tracking_no) is not None:
            raise DuplicateShipmentError(shipment.tracking_no)
        self._shipments[shipment.shipment_id] = shipment
        self._tracking_history.setdefault(shipment.shipment_id, [])
        self._persist_if_configured()
        return shipment

    # Mevcut bir kargo kaydını depoda günceller
    def update(self, shipment: ShipmentBase) -> ShipmentBase:
        if not isinstance(shipment, ShipmentBase):
            raise ShipmentValidationError("Güncellenecek nesne ShipmentBase türevi olmalıdır.")
        if shipment.shipment_id not in self._shipments:
            raise ShipmentNotFoundError(shipment.shipment_id)
        existing_with_tracking = self.find_by_tracking_no(shipment.tracking_no)
        if existing_with_tracking is not None and existing_with_tracking.shipment_id != shipment.shipment_id:
            raise DuplicateShipmentError(shipment.tracking_no)
        self._shipments[shipment.shipment_id] = shipment
        self._persist_if_configured()
        return shipment

    # Verilen kimliğe sahip kargoyu ve takip geçmişini depodan siler
    def delete(self, shipment_id: str) -> ShipmentBase:
        if shipment_id not in self._shipments:
            raise ShipmentNotFoundError(shipment_id)
        removed = self._shipments.pop(shipment_id)
        self._tracking_history.pop(shipment_id, None)
        self._persist_if_configured()
        return removed

    # Kargo kimliğine göre kaydı döndürür, bulunamazsa istisna fırlatır
    def get_by_id(self, shipment_id: str) -> ShipmentBase:
        if shipment_id not in self._shipments:
            raise ShipmentNotFoundError(shipment_id)
        return self._shipments[shipment_id]

    # Kargo kimliğine göre kaydı arar, bulunamazsa None döndürür
    def find_by_id(self, shipment_id: str) -> Optional[ShipmentBase]:
        return self._shipments.get(shipment_id)

    # Takip numarasına göre kargo kaydını arar
    def find_by_tracking_no(self, tracking_no: str) -> Optional[ShipmentBase]:
        if not isinstance(tracking_no, str) or not tracking_no.strip():
            return None
        normalized = tracking_no.strip().upper()
        for shipment in self._shipments.values():
            if shipment.tracking_no == normalized:
                return shipment
        return None

    # Belirli bir sipariş kimliğine bağlı tüm kargoları listeler
    def find_by_order_id(self, order_id: str) -> List[ShipmentBase]:
        if not isinstance(order_id, str) or not order_id.strip():
            raise ShipmentValidationError("order_id boş olmayan bir metin olmalıdır.")
        cleaned = order_id.strip()
        return [shipment for shipment in self._shipments.values() if shipment.order_id == cleaned]

    # Depodaki tüm kargo kayıtlarını liste olarak döndürür
    def list_all(self) -> List[ShipmentBase]:
        return list(self._shipments.values())

    # Kargoları durum bilgisine göre filtreler
    def filter_by_status(self, status: str) -> List[ShipmentBase]:
        if not ShipmentBase.is_valid_status(status):
            raise ShipmentValidationError(f"Geçersiz filtre durumu: '{status}'")
        return [shipment for shipment in self._shipments.values() if shipment.status == status]

    # Kargoları taşıyıcı firma adına göre büyük-küçük harf duyarsız filtreler
    def filter_by_carrier(self, carrier: str) -> List[ShipmentBase]:
        if not isinstance(carrier, str) or not carrier.strip():
            raise ShipmentValidationError("Taşıyıcı filtresi boş olamaz.")
        target = " ".join(carrier.strip().split()).lower()
        return [shipment for shipment in self._shipments.values() if shipment.carrier.lower() == target]

    # Kargoları belirli bir alt sınıf türüne göre filtreler
    def filter_by_type(self, shipment_cls: Type[ShipmentBase]) -> List[ShipmentBase]:
        if not isinstance(shipment_cls, type) or not issubclass(shipment_cls, ShipmentBase):
            raise ShipmentValidationError("shipment_cls bir ShipmentBase alt sınıfı olmalıdır.")
        return [shipment for shipment in self._shipments.values() if isinstance(shipment, shipment_cls)]

    # Referans tarihe göre gecikmiş olan kargoları listeler
    def filter_delayed(self, reference_date: Optional[Union[date, str]] = None) -> List[ShipmentBase]:
        return [shipment for shipment in self._shipments.values() if shipment.is_delayed(reference_date)]

    # Mevcut bir kargoya yeni takip olayı ekler
    def add_tracking_event(self, event: TrackingEvent) -> TrackingEvent:
        if not isinstance(event, TrackingEvent):
            raise ShipmentValidationError("event bir TrackingEvent nesnesi olmalıdır.")
        if event.shipment_id not in self._shipments:
            raise ShipmentNotFoundError(event.shipment_id)
        self._tracking_history.setdefault(event.shipment_id, []).append(event)
        self._persist_if_configured()
        return event

    # Belirli bir kargonun tüm takip olaylarını kronolojik kopya olarak döndürür
    def get_tracking_history(self, shipment_id: str) -> List[TrackingEvent]:
        if shipment_id not in self._shipments:
            raise ShipmentNotFoundError(shipment_id)
        return list(self._tracking_history.get(shipment_id, []))

    # Depodaki toplam kargo sayısını döndürür
    def count(self) -> int:
        return len(self._shipments)

    # Depodaki tüm kargo ve takip geçmişi kayıtlarını temizler
    def clear(self) -> None:
        self._shipments.clear()
        self._tracking_history.clear()
        self._persist_if_configured()

    # Tüm kargo ve takip kayıtlarını JSON dosyasına yazar
    def save_to_json(self, file_path: Optional[Union[str, Path]] = None) -> Path:
        target = Path(file_path) if file_path is not None else self._storage_path
        if target is None:
            raise ShipmentValidationError("JSON kaydı için bir dosya yolu belirtilmelidir.")
        payload = {
            "shipments": [shipment.to_dict() for shipment in self._shipments.values()],
            "tracking_history": {
                shipment_id: [event.to_dict() for event in events]
                for shipment_id, events in self._tracking_history.items()
            },
        }
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        return target

    # JSON dosyasındaki kargo ve takip kayıtlarını belleğe yükler
    def load_from_json(self, file_path: Optional[Union[str, Path]] = None) -> int:
        target = Path(file_path) if file_path is not None else self._storage_path
        if target is None or not target.exists():
            raise ShipmentValidationError(f"Okunacak JSON dosyası bulunamadı: {target}")
        try:
            with target.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except json.JSONDecodeError as exc:
            raise ShipmentValidationError(f"Bozuk JSON dosyası: {target}") from exc
        loaded_shipments: Dict[str, ShipmentBase] = {}
        for item in payload.get("shipments", []):
            shipment = self.deserialize_shipment(item)
            loaded_shipments[shipment.shipment_id] = shipment
        loaded_history: Dict[str, List[TrackingEvent]] = {sid: [] for sid in loaded_shipments}
        for sid, raw_events in payload.get("tracking_history", {}).items():
            if sid in loaded_shipments:
                loaded_history[sid] = [TrackingEvent.from_dict(ev) for ev in raw_events]
        self._shipments = loaded_shipments
        self._tracking_history = loaded_history
        return len(self._shipments)

    # Depolama yolu tanımlıysa değişiklikleri otomatik olarak JSON dosyasına kaydeder
    def _persist_if_configured(self) -> None:
        if self._storage_path is not None:
            self.save_to_json(self._storage_path)

    # Yeni bir kargo alt sınıfını JSON geri yükleme tablosuna kaydeder
    @classmethod
    def register_shipment_type(cls, shipment_cls: Type[ShipmentBase]) -> None:
        if not isinstance(shipment_cls, type) or not issubclass(shipment_cls, ShipmentBase):
            raise ShipmentValidationError("Kaydedilecek sınıf ShipmentBase alt sınıfı olmalıdır.")
        cls.SHIPMENT_TYPE_REGISTRY[shipment_cls.__name__] = shipment_cls

    # Sözlük verisindeki türe göre uygun ShipmentBase alt sınıfı nesnesini üretir
    @classmethod
    def deserialize_shipment(cls, data: Dict[str, Any]) -> ShipmentBase:
        shipment_type = data.get("shipment_type")
        target_cls = cls.SHIPMENT_TYPE_REGISTRY.get(shipment_type)
        if target_cls is None:
            raise ShipmentValidationError(f"Desteklenmeyen kargo türü: '{shipment_type}'")
        return target_cls.from_dict(data)