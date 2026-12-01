# Kargo modülündeki tüm özel istisnaların temel sınıfı
class ShipmentError(Exception):
    pass


# Kargo alanlarının doğrulama kurallarına uymaması durumunda fırlatılır
class ShipmentValidationError(ShipmentError):
    pass


# Geçersiz ağırlık değeri girildiğinde fırlatılır
class InvalidWeightError(ShipmentValidationError):
    # Ağırlık hatası için açıklayıcı mesaj oluşturur
    def __init__(self, weight: object, message: str = "") -> None:
        self.weight = weight
        super().__init__(message or f"Geçersiz kargo ağırlığı: {weight}")


# Geçersiz teslimat tarihi formatı veya değeri girildiğinde fırlatılır
class InvalidDateError(ShipmentValidationError):
    # Tarih hatası için açıklayıcı mesaj oluşturur
    def __init__(self, value: object, message: str = "") -> None:
        self.value = value
        super().__init__(message or f"Geçersiz tarih değeri: {value}")


# Takip numarası beklenen formata uymadığında fırlatılır
class InvalidTrackingNumberError(ShipmentValidationError):
    # Takip numarası hatası için açıklayıcı mesaj oluşturur
    def __init__(self, tracking_no: object, message: str = "") -> None:
        self.tracking_no = tracking_no
        super().__init__(message or f"Geçersiz takip numarası: {tracking_no}")


# İzin verilmeyen bir kargo durum geçişi denendiğinde fırlatılır
class InvalidStatusTransitionError(ShipmentError):
    # Mevcut ve hedef durum bilgilerini saklayarak hata oluşturur
    def __init__(self, current_status: str, target_status: str) -> None:
        self.current_status = current_status
        self.target_status = target_status
        super().__init__(f"Geçersiz durum geçişi: '{current_status}' -> '{target_status}'")


# İstenen kargo kaydı depoda bulunamadığında fırlatılır
class ShipmentNotFoundError(ShipmentError):
    # Bulunamayan kayıt kimliğini saklayarak hata oluşturur
    def __init__(self, identifier: str) -> None:
        self.identifier = identifier
        super().__init__(f"Kargo kaydı bulunamadı: {identifier}")


# Aynı kimlik veya takip numarasıyla mükerrer kayıt eklendiğinde fırlatılır
class DuplicateShipmentError(ShipmentError):
    # Çakışan kimlik veya takip numarasını saklayarak hata oluşturur
    def __init__(self, identifier: str) -> None:
        self.identifier = identifier
        super().__init__(f"Mükerrer kargo kaydı: {identifier}")


# Paketlenmemiş bir sipariş için kargo oluşturulmaya çalışıldığında fırlatılır
class OrderNotPackedError(ShipmentError):
    # Sipariş kimliği ve mevcut durumunu saklayarak hata oluşturur
    def __init__(self, order_id: str, order_status: str) -> None:
        self.order_id = order_id
        self.order_status = order_status
        super().__init__(f"Sipariş paketlenmemiş ({order_id}): mevcut durum '{order_status}'")


# Kargo türüne özgü teslimat kısıtları aşıldığında fırlatılır
class DeliveryConstraintError(ShipmentError):
    # Kargo türü ve ihlal edilen kural bilgisini saklayarak hata oluşturur
    def __init__(self, shipment_type: str, detail: str) -> None:
        self.shipment_type = shipment_type
        self.detail = detail
        super().__init__(f"{shipment_type} teslimat kısıtı ihlali: {detail}")