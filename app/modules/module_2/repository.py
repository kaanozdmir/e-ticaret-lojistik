import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from app.modules.module_2.base import OrderBase
from app.modules.module_2.exceptions import (
    OrderValidationError,
    OrderNotFoundError,
    OrderStorageError,
)
from app.modules.module_2.models import OrderStatus

# Sipariş kayıtlarını bellekte ve isteğe bağlı JSON dosyasında yöneten depo sınıfı
class OrderRepository:
    # Depoyu boş sözlük ve isteğe bağlı dosya yoluyla başlatır
    def __init__(self, storage_path: Optional[str] = None):
        self._orders: Dict[str, OrderBase] = {}
        self._storage_path = Path(storage_path) if storage_path else None

    # Depodaki toplam sipariş sayısını döndürür
    @property
    def count(self) -> int:
        return len(self._orders)

    # Depoya yeni sipariş kaydı ekler ve mükerrer kimlikleri engeller
    def add(self, order: OrderBase) -> OrderBase:
        if not isinstance(order, OrderBase):
            raise OrderValidationError("Depoya yalnızca OrderBase nesnesi eklenebilir", "order")
        if order.order_id in self._orders:
            raise OrderValidationError(f"Bu sipariş kimliği zaten kayıtlı: {order.order_id}", "order_id")
        self._orders[order.order_id] = order
        return order

    # Mevcut bir siparişi kimliğine göre günceller
    def update(self, order: OrderBase) -> OrderBase:
        if not isinstance(order, OrderBase):
            raise OrderValidationError("Güncellenecek nesne OrderBase olmalıdır", "order")
        if order.order_id not in self._orders:
            raise OrderNotFoundError(order.order_id)
        self._orders[order.order_id] = order
        return order

    # Verilen kimliğe sahip siparişi depodan siler
    def delete(self, order_id: str) -> OrderBase:
        key = order_id.strip().upper()
        if key not in self._orders:
            raise OrderNotFoundError(key)
        return self._orders.pop(key)

    # Siparişi kimliğine göre bulur, yoksa None döndürür
    def find_by_id(self, order_id: str) -> Optional[OrderBase]:
        if not isinstance(order_id, str):
            return None
        return self._orders.get(order_id.strip().upper())

    # Siparişi kimliğine göre getirir, bulunamazsa istisna fırlatır
    def get_by_id_or_raise(self, order_id: str) -> OrderBase:
        order = self.find_by_id(order_id)
        if order is None:
            raise OrderNotFoundError(order_id)
        return order

    # Depodaki tüm siparişleri liste olarak döndürür
    def list_all(self) -> List[OrderBase]:
        return list(self._orders.values())

    # Müşteri adına göre büyük-küçük harf duyarsız filtreleme yapar
    def filter_by_customer(self, customer_name: str, exact: bool = False) -> List[OrderBase]:
        if not isinstance(customer_name, str) or not customer_name.strip():
            raise OrderValidationError("Aranacak müşteri adı boş olamaz", "customer_name")
        query = customer_name.strip().lower()
        if exact:
            return [o for o in self._orders.values() if o.customer_name.lower() == query]
        return [o for o in self._orders.values() if query in o.customer_name.lower()]

    # Sipariş durumuna göre filtreleme yapar
    def filter_by_status(self, status: str) -> List[OrderBase]:
        if not OrderStatus.is_valid(status):
            raise OrderValidationError(f"Geçersiz filtre durumu: {status}", "status")
        return [o for o in self._orders.values() if o.status == status]

    # Belirli bir sipariş tarihine göre kayıtları filtreler
    def filter_by_date(self, order_date: str) -> List[OrderBase]:
        cleaned = order_date.strip()
        return [o for o in self._orders.values() if o.order_date == cleaned]

    # Başlangıç ve bitiş tarihleri arasındaki siparişleri döndürür
    def filter_by_date_range(self, start_date: str, end_date: str) -> List[OrderBase]:
        if start_date > end_date:
            raise OrderValidationError("Başlangıç tarihi bitiş tarihinden büyük olamaz", "date_range")
        return [o for o in self._orders.values() if start_date <= o.order_date <= end_date]

    # Nihai tutar aralığına göre siparişleri filtreler
    def filter_by_amount_range(self, min_amount: float = 0.0, max_amount: Optional[float] = None) -> List[OrderBase]:
        if min_amount < 0:
            raise OrderValidationError("Minimum tutar negatif olamaz", "min_amount")
        if max_amount is not None and max_amount < min_amount:
            raise OrderValidationError("Maksimum tutar minimum tutardan küçük olamaz", "max_amount")
        results = []
        for order in self._orders.values():
            amount = order.calculate_final_amount()
            if amount >= min_amount and (max_amount is None or amount <= max_amount):
                results.append(order)
        return results

    # Sipariş türü adına göre kayıtları filtreler
    def filter_by_type(self, order_type: str) -> List[OrderBase]:
        target = order_type.strip().lower()
        return [o for o in self._orders.values() if o.order_type_name().lower() == target]

    # Belirli bir SKU kodunu içeren siparişleri bulur
    def filter_by_sku(self, sku: str) -> List[OrderBase]:
        target = sku.strip().upper()
        return [o for o in self._orders.values() if any(item.sku == target for item in o.items)]

    # Depodaki tüm kayıtları temizler
    def clear(self) -> None:
        self._orders.clear()

    # Durumlara göre sipariş sayılarını sözlük olarak döndürür
    def count_by_status(self) -> Dict[str, int]:
        counts = {status: 0 for status in OrderStatus.VALID_STATUSES}
        for order in self._orders.values():
            counts[order.status] = counts.get(order.status, 0) + 1
        return counts

    # Depodaki siparişleri JSON dosyasına kaydeder
    def save_to_json(self, file_path: Optional[str] = None) -> str:
        target = Path(file_path) if file_path else self._storage_path
        if target is None:
            raise OrderStorageError("JSON kaydı için dosya yolu belirtilmedi")
        payload = [order.to_dict() for order in self._orders.values()]
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
        except OSError as exc:
            raise OrderStorageError(f"Dosyaya yazılamadı: {exc}", str(target)) from exc
        return str(target)

    # JSON dosyasındaki siparişleri verilen fabrika fonksiyonuyla depoya yükler
    def load_from_json(self, factory_fn, file_path: Optional[str] = None) -> Tuple[int, List[str]]:
        target = Path(file_path) if file_path else self._storage_path
        if target is None or not target.exists():
            raise OrderStorageError("Yüklenecek JSON dosyası bulunamadı", str(target or ""))
        try:
            with target.open("r", encoding="utf-8") as handle:
                raw_items = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            raise OrderStorageError(f"JSON okunamadı: {exc}", str(target)) from exc
        if not isinstance(raw_items, list):
            raise OrderStorageError("JSON kök yapısı liste olmalıdır", str(target))
        loaded_count = 0
        skipped_ids: List[str] = []
        for entry in raw_items:
            order = factory_fn(entry)
            if order.order_id in self._orders:
                skipped_ids.append(order.order_id)
                continue
            self._orders[order.order_id] = order
            loaded_count += 1
        return loaded_count, skipped_ids

    # Verilen kayıt listesiyle yeni bir OrderRepository örneği oluşturur
    @classmethod
    def from_orders(cls, orders: List[OrderBase]) -> "OrderRepository":
        repo = cls()
        for order in orders:
            repo.add(order)
        return repo

    # Verilen dosya uzantısının JSON olup olmadığını kontrol eder
    @staticmethod
    def is_json_path(file_path: str) -> bool:
        return isinstance(file_path, str) and file_path.strip().lower().endswith(".json")