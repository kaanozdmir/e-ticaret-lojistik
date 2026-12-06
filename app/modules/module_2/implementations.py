from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from app.modules.module_2.base import OrderBase
from app.modules.module_2.exceptions import (
    OrderValidationError,
    InvalidOrderStateError,
    InsufficientStockError,
)
from app.modules.module_2.models import OrderItem, OrderStatus, OrderAddress
from app.modules.module_2.repository import OrderRepository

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

# Sipariş yaşam döngüsü, entegrasyon, çok biçimli hesaplama ve raporlama servis sınıfı
class OrderService:
    # Servisi bir OrderRepository ve isteğe bağlı Modül 1 depo servisiyle başlatır
    def __init__(self, repository: OrderRepository, warehouse_service: Optional[Any] = None):
        if not isinstance(repository, OrderRepository):
            raise OrderValidationError("repository bir OrderRepository örneği olmalıdır", "repository")
        self._repository = repository
        self._warehouse_service = warehouse_service
        self._sequence = 1

    # Bağlı depo servisini sonradan tanımlamak veya güncellemek için kullanılır
    def attach_warehouse_service(self, warehouse_service: Any) -> None:
        self._warehouse_service = warehouse_service

    # Yeni bir sipariş kimliği üreterek sıradaki numarayı artırır
    def _next_order_id(self, order_type: str, order_date: str) -> str:
        prefix_map = {"standard": "STD", "express": "EXP", "corporate": "CRP"}
        prefix = prefix_map.get(order_type, "ORD")
        while True:
            candidate = OrderBase.generate_order_id(prefix, self._sequence, order_date)
            self._sequence += 1
            if self._repository.find_by_id(candidate) is None:
                return candidate

    # Verilen sipariş türü ve parametrelere göre uygun alt sınıfı oluşturup kaydeder
    def create_order(
        self,
        order_type: str,
        customer_name: str,
        items: List[OrderItem],
        order_date: str,
        order_id: Optional[str] = None,
        address: Optional[OrderAddress] = None,
        **extra_kwargs,
    ) -> OrderBase:
        normalized_type = order_type.strip().lower() if isinstance(order_type, str) else ""
        resolved_id = order_id or self._next_order_id(normalized_type, order_date)
        if normalized_type == "standard":
            order: OrderBase = StandardOrder(
                order_id=resolved_id,
                customer_name=customer_name,
                items=items,
                order_date=order_date,
                delivery_days=extra_kwargs.get("delivery_days", 3),
                gift_wrap=extra_kwargs.get("gift_wrap", False),
                address=address,
            )
        elif normalized_type == "express":
            order = ExpressOrder(
                order_id=resolved_id,
                customer_name=customer_name,
                items=items,
                order_date=order_date,
                express_fee=extra_kwargs.get("express_fee", 120.0),
                priority_level=extra_kwargs.get("priority_level", "high"),
                address=address,
            )
        elif normalized_type == "corporate":
            order = CorporateOrder(
                order_id=resolved_id,
                customer_name=customer_name,
                items=items,
                order_date=order_date,
                corporate_discount=extra_kwargs.get("corporate_discount", 0.10),
                company_name=extra_kwargs.get("company_name", customer_name),
                tax_number=extra_kwargs.get("tax_number", "1234567890"),
                address=address,
            )
        else:
            raise OrderValidationError(f"Desteklenmeyen sipariş türü: {order_type}", "order_type")
        return self._repository.add(order)

    # Sözlük verisinden uygun sipariş alt sınıfını yeniden inşa eder
    @classmethod
    def deserialize_order(cls, data: dict) -> OrderBase:
        if not isinstance(data, dict) or "order_type" not in data:
            raise OrderValidationError("Sipariş verisinde order_type alanı bulunmalıdır", "order_type")
        order_type = str(data["order_type"]).strip().lower()
        items = [OrderItem.from_dict(item) for item in data.get("items", [])]
        address = OrderAddress.from_dict(data["address"]) if data.get("address") else None
        common = {
            "order_id": data["order_id"],
            "customer_name": data["customer_name"],
            "items": items,
            "order_date": data["order_date"],
            "status": data.get("status", OrderStatus.CREATED),
            "address": address,
        }
        if order_type == "standard":
            return StandardOrder(
                **common,
                delivery_days=data.get("delivery_days", 3),
                gift_wrap=data.get("gift_wrap", False),
            )
        if order_type == "express":
            return ExpressOrder(
                **common,
                express_fee=data.get("express_fee", 120.0),
                priority_level=data.get("priority_level", "high"),
            )
        if order_type == "corporate":
            return CorporateOrder(
                **common,
                corporate_discount=data.get("corporate_discount", 0.10),
                company_name=data.get("company_name", data["customer_name"]),
                tax_number=data.get("tax_number", "1234567890"),
            )
        raise OrderValidationError(f"Bilinmeyen kayıt türü: {order_type}", "order_type")

    # Depo servisi bağlıysa sipariş kalemlerinin stok yeterliliğini doğrular
    def _verify_and_reserve_stock(self, order: OrderBase) -> None:
        if self._warehouse_service is None:
            return
        for item in order.items:
            stock_item = self._find_warehouse_item(item.sku)
            if stock_item is None:
                raise InsufficientStockError(item.sku, item.quantity, 0)
            available = getattr(stock_item, "quantity", 0)
            if available < item.quantity:
                raise InsufficientStockError(item.sku, item.quantity, available)
        for item in order.items:
            self._reduce_warehouse_stock(item.sku, item.quantity)

    # Bağlı depo servisinden SKU ile ürün arayan uyumlu yardımcı metot
    def _find_warehouse_item(self, sku: str) -> Optional[Any]:
        for method_name in ("find_by_sku", "search_by_sku", "get_by_sku"):
            method = getattr(self._warehouse_service, method_name, None)
            if callable(method):
                return method(sku)
        return None

    # Bağlı depo servisinde stok miktarını azaltan uyumlu yardımcı metot
    def _reduce_warehouse_stock(self, sku: str, quantity: int) -> None:
        for method_name in ("decrease_stock", "reduce_stock", "remove_stock"):
            method = getattr(self._warehouse_service, method_name, None)
            if callable(method):
                method(sku, quantity)
                return
        item = self._find_warehouse_item(sku)
        if item is not None and hasattr(item, "quantity"):
            item.quantity = item.quantity - quantity

    # İptal edilen onaylı siparişin ürünlerini depo servisine geri iade eder
    def _restore_warehouse_stock(self, order: OrderBase) -> None:
        if self._warehouse_service is None:
            return
        for item in order.items:
            restored = False
            for method_name in ("increase_stock", "add_stock", "restore_stock"):
                method = getattr(self._warehouse_service, method_name, None)
                if callable(method):
                    method(item.sku, item.quantity)
                    restored = True
                    break
            if not restored:
                stock_item = self._find_warehouse_item(item.sku)
                if stock_item is not None and hasattr(stock_item, "quantity"):
                    stock_item.quantity = stock_item.quantity + item.quantity

    # Siparişi stok kontrolü yaparak onaylar ve approved durumuna geçirir
    def approve_order(self, order_id: str) -> OrderBase:
        order = self._repository.get_by_id_or_raise(order_id)
        if not OrderStatus.can_transition(order.status, OrderStatus.APPROVED):
            raise InvalidOrderStateError(order.order_id, order.status, OrderStatus.APPROVED)
        self._verify_and_reserve_stock(order)
        order.transition_to(OrderStatus.APPROVED)
        return self._repository.update(order)

    # Onaylanmış siparişi paketleyerek kargoya hazır duruma getirir
    def pack_order(self, order_id: str) -> OrderBase:
        order = self._repository.get_by_id_or_raise(order_id)
        order.transition_to(OrderStatus.PACKED)
        return self._repository.update(order)

    # Siparişi iptal eder, onaylıysa depo stoklarını geri yükler
    def cancel_order(self, order_id: str) -> OrderBase:
        order = self._repository.get_by_id_or_raise(order_id)
        previous_status = order.status
        order.transition_to(OrderStatus.CANCELLED)
        if previous_status == OrderStatus.APPROVED:
            self._restore_warehouse_stock(order)
        return self._repository.update(order)

    # Modül 3 kargo entegrasyonu için siparişin paketlenmiş olduğunu doğrular
    def get_pack_ready_order(self, order_id: str) -> OrderBase:
        order = self._repository.get_by_id_or_raise(order_id)
        if not order.is_ready_for_shipment():
            raise InvalidOrderStateError(order.order_id, order.status, "shipment")
        return order

    # Siparişe yeni ürün kalemi ekleyip depoyu günceller
    def add_item_to_order(self, order_id: str, item: OrderItem) -> OrderBase:
        order = self._repository.get_by_id_or_raise(order_id)
        order.add_item(item)
        return self._repository.update(order)

    # ÇOK BİÇİMLİLİK ÖRNEĞİ 1: Farklı sipariş türlerinin nihai tutarını ortak arayüzle hesaplar
    def calculate_order_amount(self, order_id: str) -> float:
        order = self._repository.get_by_id_or_raise(order_id)
        return order.calculate_final_amount()

    # ÇOK BİÇİMLİLİK ÖRNEĞİ 1 (Toplu): Verilen tüm sipariş nesnelerinin toplam tutarını hesaplar
    def calculate_batch_revenue(self, orders: List[OrderBase], exclude_cancelled: bool = True) -> float:
        total = 0.0
        for order in orders:
            if exclude_cancelled and order.status == OrderStatus.CANCELLED:
                continue
            total += order.calculate_final_amount()
        return round(total, 2)

    # ÇOK BİÇİMLİLİK ÖRNEĞİ 2: Her sipariş türünün kendi teslimat özetini satır listesi olarak üretir
    def build_delivery_dispatch_lines(self, orders: List[OrderBase]) -> List[str]:
        lines = []
        for order in orders:
            summary = order.get_delivery_summary()
            amount = OrderBase.format_currency(order.calculate_final_amount())
            lines.append(f"{order.order_id} | {order.customer_name} | {OrderStatus.label(order.status)} | {amount} | {summary}")
        return lines

    # Belirli müşteriye ait tüm siparişleri listeler
    def list_orders_by_customer(self, customer_name: str, exact: bool = False) -> List[OrderBase]:
        return self._repository.filter_by_customer(customer_name, exact=exact)

    # Belirli müşterinin iptal edilmemiş toplam harcamasını hesaplar
    def get_customer_total_spending(self, customer_name: str) -> float:
        customer_orders = self._repository.filter_by_customer(customer_name, exact=True)
        return self.calculate_batch_revenue(customer_orders, exclude_cancelled=True)

    # Kargoya verilmeye hazır paketlenmiş tüm siparişleri listeler
    def list_ready_for_shipment(self) -> List[OrderBase]:
        return self._repository.filter_by_status(OrderStatus.PACKED)

    # Belirli bir gün için detaylı özet ve çok biçimli teslimat satırları içeren rapor üretir
    def generate_daily_report(self, report_date: str) -> Dict[str, Any]:
        valid_date = OrderAddress.validate_iso_date(report_date)
        daily_orders = self._repository.filter_by_date(valid_date)
        by_type: Dict[str, int] = {"standard": 0, "express": 0, "corporate": 0}
        by_status: Dict[str, int] = {status: 0 for status in OrderStatus.VALID_STATUSES}
        for order in daily_orders:
            kind = order.order_type_name()
            by_type[kind] = by_type.get(kind, 0) + 1
            by_status[order.status] = by_status.get(order.status, 0) + 1
        active_revenue = self.calculate_batch_revenue(daily_orders, exclude_cancelled=True)
        cancelled_count = by_status[OrderStatus.CANCELLED]
        active_count = len(daily_orders) - cancelled_count
        avg_order_value = round(active_revenue / active_count, 2) if active_count > 0 else 0.0
        return {
            "report_date": valid_date,
            "total_orders": len(daily_orders),
            "active_orders": active_count,
            "cancelled_orders": cancelled_count,
            "total_revenue": active_revenue,
            "average_order_value": avg_order_value,
            "breakdown_by_type": by_type,
            "breakdown_by_status": by_status,
            "dispatch_lines": self.build_delivery_dispatch_lines(daily_orders),
        }

    # Siparişten belirli bir SKU kalemini çıkarır ve depoyu günceller
    def remove_item_from_order(self, order_id: str, sku: str) -> OrderBase:
        order = self._repository.get_by_id_or_raise(order_id)
        order.remove_item(sku)
        return self._repository.update(order)

    # En çok harcama yapan müşterileri azalan tutara göre sıralayarak döndürür
    def get_top_customers(self, limit: int = 5) -> List[Dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
            raise OrderValidationError("Limit pozitif tam sayı olmalıdır", "limit")
        totals: Dict[str, float] = {}
        counts: Dict[str, int] = {}
        for order in self._repository.list_all():
            if order.status == OrderStatus.CANCELLED:
                continue
            name = order.customer_name
            totals[name] = round(totals.get(name, 0.0) + order.calculate_final_amount(), 2)
            counts[name] = counts.get(name, 0) + 1
        ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)[:limit]
        return [{"customer_name": name, "order_count": counts[name], "total_spending": total} for name, total in ranked]

    # Sipariş türlerine göre adet ve toplam ciro özetini sözlük olarak üretir
    def get_revenue_by_order_type(self) -> Dict[str, Dict[str, float]]:
        summary: Dict[str, Dict[str, float]] = {
            "standard": {"count": 0, "revenue": 0.0},
            "express": {"count": 0, "revenue": 0.0},
            "corporate": {"count": 0, "revenue": 0.0},
        }
        for order in self._repository.list_all():
            if order.status == OrderStatus.CANCELLED:
                continue
            kind = order.order_type_name()
            summary[kind]["count"] += 1
            summary[kind]["revenue"] = round(summary[kind]["revenue"] + order.calculate_final_amount(), 2)
        return summary

    # Günlük rapor sözlüğünü ekrana basılabilir biçimli metne dönüştürür
    @staticmethod
    def format_daily_report(report: Dict[str, Any]) -> str:
        lines = [
            f"=== GÜNLÜK SİPARİŞ RAPORU ({report['report_date']}) ===",
            f"Toplam Sipariş : {report['total_orders']} (Aktif: {report['active_orders']}, İptal: {report['cancelled_orders']})",
            f"Toplam Ciro    : {OrderBase.format_currency(report['total_revenue'])}",
            f"Ortalama Sepet : {OrderBase.format_currency(report['average_order_value'])}",
            f"Tür Dağılımı   : {report['breakdown_by_type']}",
            f"Durum Dağılımı : {report['breakdown_by_status']}",
            "--- Teslimat ve Tutar Detayları ---",
        ]
        if report["dispatch_lines"]:
            lines.extend(report["dispatch_lines"])
        else:
            lines.append("Bu tarihte kayıtlı sipariş bulunmamaktadır.")
        return "\n".join(lines)
