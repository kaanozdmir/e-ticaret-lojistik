import json
import tempfile
import unittest
from pathlib import Path
from app.modules.module_2.base import OrderBase
from app.modules.module_2.exceptions import (
    OrderValidationError,
    OrderNotFoundError,
    InvalidOrderStateError,
    InsufficientStockError,
    OrderStorageError,
)
from app.modules.module_2.models import OrderItem, OrderStatus, OrderAddress
from app.modules.module_2.repository import OrderRepository
from app.modules.module_2.implementations import (
    StandardOrder,
    ExpressOrder,
    CorporateOrder,
    OrderService,
)

# Modül 1 entegrasyon testleri için basit sahte stok kalemi sınıfı
class FakeStockItem:
    # SKU ve stok adedini başlatır
    def __init__(self, sku: str, quantity: int):
        self.sku = sku
        self.quantity = quantity

# Modül 1 depo servisini simüle eden sahte depo servisi sınıfı
class FakeWarehouseService:
    # Başlangıç stok sözlüğünü kurar
    def __init__(self, initial_stock: dict):
        self._items = {sku.upper(): FakeStockItem(sku.upper(), qty) for sku, qty in initial_stock.items()}

    # SKU koduna göre stok nesnesini döndürür
    def find_by_sku(self, sku: str):
        return self._items.get(sku.upper())

    # Verilen SKU için stok miktarını azaltır
    def decrease_stock(self, sku: str, quantity: int) -> None:
        item = self._items[sku.upper()]
        item.quantity -= quantity

    # Verilen SKU için stok miktarını artırır
    def increase_stock(self, sku: str, quantity: int) -> None:
        item = self._items[sku.upper()]
        item.quantity += quantity

# Modül 2 için kapsamlı birim ve entegrasyon test sınıfı
class TestModule2OrderManagement(unittest.TestCase):
    # Her test öncesinde temiz repo, servis ve örnek kalemler hazırlar
    def setUp(self) -> None:
        OrderBase.reset_created_count()
        OrderBase.set_default_tax_rate(0.20)
        StandardOrder.set_free_shipping_limit(1500.0)
        self.repo = OrderRepository()
        self.service = OrderService(self.repo)
        self.sample_item = OrderItem("SKU-001", "Mekanik Klavye", 2, 500.0, 1.0)
        self.second_item = OrderItem("SKU-002", "Oyuncu Faresi", 1, 800.0, 0.3)
        self.sample_address = OrderAddress("Çorum", "Merkez", "İnönü Caddesi No: 10", "19000")

    # Standart siparişin doğru özellik ve başlangıç durumuyla oluşturulduğunu doğrular
    def test_create_standard_order(self) -> None:
        order = self.service.create_order(
            order_type="standard",
            customer_name="Kaan Kaya",
            items=[self.sample_item],
            order_date="2026-12-02",
            delivery_days=4,
            gift_wrap=True,
            address=self.sample_address,
        )
        self.assertIsInstance(order, StandardOrder)
        self.assertEqual(order.customer_name, "Kaan Kaya")
        self.assertEqual(order.status, OrderStatus.CREATED)
        self.assertEqual(order.total_amount, 1000.0)
        self.assertEqual(order.delivery_days, 4)
        self.assertTrue(order.gift_wrap)

    # Ekspres siparişin hızlı teslimat ücreti ve öncelik seviyesiyle oluştuğunu doğrular
    def test_create_express_order(self) -> None:
        order = self.service.create_order(
            order_type="express",
            customer_name="Selin Ak",
            items=[self.second_item],
            order_date="2026-12-03",
            express_fee=100.0,
            priority_level="urgent",
        )
        self.assertIsInstance(order, ExpressOrder)
        self.assertEqual(order.express_fee, 100.0)
        self.assertEqual(order.priority_level, "urgent")
        self.assertEqual(order.effective_express_fee(), 150.0)

    # Kurumsal siparişin şirket adı, vergi no ve indirim oranıyla oluştuğunu doğrular
    def test_create_corporate_order(self) -> None:
        order = self.service.create_order(
            order_type="corporate",
            customer_name="Burak Şahin",
            items=[OrderItem("SKU-010", "Ofis Sandalyesi", 25, 1000.0, 8.0)],
            order_date="2026-12-03",
            corporate_discount=0.15,
            company_name="Hitit Yazılım A.Ş.",
            tax_number="9876543210",
        )
        self.assertIsInstance(order, CorporateOrder)
        self.assertEqual(order.company_name, "Hitit Yazılım A.Ş.")
        self.assertEqual(order.tax_number, "9876543210")
        self.assertEqual(order.effective_discount_rate(), 0.18)

    # Soyut temel sınıf OrderBase üzerinden doğrudan örnek alınamadığını doğrular
    def test_abstract_order_base_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            OrderBase("ORD-0001", "Test", [self.sample_item], "2026-12-01")

    # Geçersiz giriş değerlerinin kapsülleme doğrulamasıyla istisna ürettiğini doğrular
    def test_validation_errors_on_invalid_inputs(self) -> None:
        with self.assertRaises(OrderValidationError):
            OrderItem("", "Ürün", 1, 100.0)
        with self.assertRaises(OrderValidationError):
            OrderItem("SKU-1", "Ürün", 0, 100.0)
        with self.assertRaises(OrderValidationError):
            OrderItem("SKU-1", "Ürün", 1, -10.0)
        with self.assertRaises(OrderValidationError):
            OrderAddress("Çorum", "Merkez", "Kısa", "19000")
        with self.assertRaises(OrderValidationError):
            OrderAddress("Çorum", "Merkez", "Atatürk Cad. 5", "19A00")
        with self.assertRaises(OrderValidationError):
            StandardOrder("ORD-1001", "Ali Can", [self.sample_item], "01-12-2026")
        with self.assertRaises(OrderValidationError):
            ExpressOrder("ORD-1002", "Ali Can", [self.sample_item], "2026-12-01", express_fee=-5)
        with self.assertRaises(OrderValidationError):
            CorporateOrder("ORD-1003", "Ali Can", [self.sample_item], "2026-12-01", tax_number="12345")
        with self.assertRaises(OrderValidationError):
            self.service.create_order("unknown", "Ali Can", [self.sample_item], "2026-12-01")

    # Siparişe ürün ekleme ve çıkarma işlemlerinin ara toplamı güncellediğini doğrular
    def test_add_and_remove_items_recalculates_subtotal(self) -> None:
        order = self.service.create_order("standard", "Mert Yıldız", [self.sample_item], "2026-12-04")
        self.assertEqual(order.total_amount, 1000.0)
        self.service.add_item_to_order(order.order_id, OrderItem("SKU-001", "Mekanik Klavye", 1, 500.0, 1.0))
        self.assertEqual(order.total_item_count(), 3)
        self.assertEqual(order.total_amount, 1500.0)
        self.service.add_item_to_order(order.order_id, self.second_item)
        self.assertEqual(order.total_amount, 2300.0)
        order.remove_item("SKU-002")
        self.assertEqual(order.total_amount, 1500.0)
        with self.assertRaises(OrderValidationError):
            order.remove_item("SKU-001")

    # Sipariş durum geçişlerinin created -> approved -> packed sırasıyla çalıştığını doğrular
    def test_valid_order_status_transitions(self) -> None:
        order = self.service.create_order("standard", "Deniz Arslan", [self.sample_item], "2026-12-05")
        self.assertFalse(order.is_ready_for_shipment())
        self.service.approve_order(order.order_id)
        self.assertEqual(order.status, OrderStatus.APPROVED)
        self.service.pack_order(order.order_id)
        self.assertEqual(order.status, OrderStatus.PACKED)
        self.assertTrue(order.is_ready_for_shipment())
        ready = self.service.get_pack_ready_order(order.order_id)
        self.assertEqual(ready.order_id, order.order_id)

    # Paketlenmemiş siparişin kargoya verilemediğini ve geçersiz geçişlerin engellendiğini doğrular
    def test_invalid_status_transitions_raise_error(self) -> None:
        order = self.service.create_order("express", "Ece Koç", [self.sample_item], "2026-12-05")
        with self.assertRaises(InvalidOrderStateError):
            self.service.pack_order(order.order_id)
        with self.assertRaises(InvalidOrderStateError):
            self.service.get_pack_ready_order(order.order_id)
        self.service.approve_order(order.order_id)
        self.service.pack_order(order.order_id)
        with self.assertRaises(InvalidOrderStateError):
            self.service.cancel_order(order.order_id)
        with self.assertRaises(InvalidOrderStateError):
            order.add_item(self.second_item)

    # Oluşturulan ve onaylanan siparişlerin iptal edilebildiğini doğrular
    def test_cancel_created_and_approved_orders(self) -> None:
        first = self.service.create_order("standard", "Caner Öz", [self.sample_item], "2026-12-05")
        self.service.cancel_order(first.order_id)
        self.assertEqual(first.status, OrderStatus.CANCELLED)
        with self.assertRaises(InvalidOrderStateError):
            self.service.approve_order(first.order_id)
        second = self.service.create_order("express", "Caner Öz", [self.second_item], "2026-12-05")
        self.service.approve_order(second.order_id)
        self.service.cancel_order(second.order_id)
        self.assertEqual(second.status, OrderStatus.CANCELLED)

    # Üç alt sınıfın tutar hesaplarını ve çok biçimli toplu ciro hesabını doğrular
    def test_polymorphic_final_amount_calculations(self) -> None:
        std_under = self.service.create_order(
            "standard", "Ali", [OrderItem("SKU-A", "Kitap", 1, 1000.0, 1.0)], "2026-12-06", gift_wrap=True
        )
        std_free = self.service.create_order(
            "standard", "Veli", [OrderItem("SKU-B", "Monitör", 1, 2000.0, 3.0)], "2026-12-06", gift_wrap=False
        )
        exp = self.service.create_order(
            "express", "Ayşe", [OrderItem("SKU-C", "Tablet", 1, 1000.0, 0.5)], "2026-12-06", express_fee=100.0, priority_level="high"
        )
        corp = self.service.create_order(
            "corporate", "Şirket", [OrderItem("SKU-D", "Mouse", 10, 100.0, 0.2)], "2026-12-06", corporate_discount=0.10
        )
        self.assertEqual(self.service.calculate_order_amount(std_under.order_id), 1274.90)
        self.assertEqual(self.service.calculate_order_amount(std_free.order_id), 2400.00)
        self.assertEqual(self.service.calculate_order_amount(exp.order_id), 1325.00)
        self.assertEqual(self.service.calculate_order_amount(corp.order_id), 1080.00)
        total_revenue = self.service.calculate_batch_revenue([std_under, std_free, exp, corp])
        self.assertEqual(total_revenue, 6079.90)

    # Çok biçimli teslimat özeti satırlarının her alt sınıf için özelleştiğini doğrular
    def test_polymorphic_delivery_dispatch_lines(self) -> None:
        o1 = self.service.create_order("standard", "Müşteri 1", [self.sample_item], "2026-12-06", delivery_days=2)
        o2 = self.service.create_order("express", "Müşteri 2", [self.sample_item], "2026-12-06", priority_level="urgent")
        o3 = self.service.create_order("corporate", "Müşteri 3", [self.sample_item], "2026-12-06", company_name="Mega Ltd.")
        lines = self.service.build_delivery_dispatch_lines([o1, o2, o3])
        self.assertEqual(len(lines), 3)
        self.assertIn("Standart Teslimat", lines[0])
        self.assertIn("Ekspres Teslimat", lines[1])
        self.assertIn("Kurumsal Sevkiyat", lines[2])

    # Depo servisi bağlıyken onayda stok düşümünü ve iptalde stok iadesini doğrular
    def test_warehouse_integration_stock_reserve_and_restore(self) -> None:
        warehouse = FakeWarehouseService({"SKU-001": 5, "SKU-002": 1})
        self.service.attach_warehouse_service(warehouse)
        order = self.service.create_order("standard", "Furkan", [self.sample_item], "2026-12-06")
        self.service.approve_order(order.order_id)
        self.assertEqual(warehouse.find_by_sku("SKU-001").quantity, 3)
        self.service.cancel_order(order.order_id)
        self.assertEqual(warehouse.find_by_sku("SKU-001").quantity, 5)
        too_many = self.service.create_order(
            "express", "Furkan", [OrderItem("SKU-002", "Oyuncu Faresi", 4, 800.0)], "2026-12-06"
        )
        with self.assertRaises(InsufficientStockError):
            self.service.approve_order(too_many.order_id)
        self.assertEqual(too_many.status, OrderStatus.CREATED)

    # Repository ekleme, güncelleme, silme, ID bulma ve filtreleme işlemlerini doğrular
    def test_repository_crud_and_filters(self) -> None:
        o1 = self.service.create_order("standard", "Ahmet Yılmaz", [self.sample_item], "2026-12-01")
        o2 = self.service.create_order("express", "Ahmet Yılmaz", [self.second_item], "2026-12-02")
        o3 = self.service.create_order("corporate", "Zeynep Demir", [self.sample_item], "2026-12-03")
        self.service.approve_order(o1.order_id)
        self.service.pack_order(o1.order_id)
        self.assertEqual(self.repo.count, 3)
        self.assertEqual(self.repo.find_by_id(o1.order_id), o1)
        self.assertIsNone(self.repo.find_by_id("YOK-9999"))
        self.assertEqual(len(self.repo.filter_by_customer("ahmet")), 2)
        self.assertEqual(len(self.repo.filter_by_status(OrderStatus.PACKED)), 1)
        self.assertEqual(len(self.repo.filter_by_date_range("2026-12-01", "2026-12-02")), 2)
        self.assertEqual(len(self.repo.filter_by_type("corporate")), 1)
        self.assertEqual(len(self.repo.filter_by_sku("SKU-002")), 1)
        self.assertEqual(len(self.repo.filter_by_amount_range(1000.0, 2000.0)), 3)
        deleted = self.repo.delete(o3.order_id)
        self.assertEqual(deleted.order_id, o3.order_id)
        self.assertEqual(self.repo.count, 2)
        with self.assertRaises(OrderNotFoundError):
            self.repo.delete("YOK-9999")
        with self.assertRaises(OrderValidationError):
            self.repo.add(o1)

    # Repository JSON kaydetme, yükleme ve bozuk dosya hata yönetimini doğrular
    def test_repository_json_persistence_and_errors(self) -> None:
        self.service.create_order("standard", "Ahmet", [self.sample_item], "2026-12-08", address=self.sample_address)
        self.service.create_order("express", "Buse", [self.second_item], "2026-12-08")
        self.service.create_order("corporate", "Cem", [self.sample_item], "2026-12-08", company_name="Test A.Ş.")
        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = str(Path(tmp_dir) / "orders.json")
            self.assertTrue(OrderRepository.is_json_path(json_path))
            self.repo.save_to_json(json_path)
            new_repo = OrderRepository()
            loaded, skipped = new_repo.load_from_json(OrderService.deserialize_order, json_path)
            self.assertEqual(loaded, 3)
            self.assertEqual(len(skipped), 0)
            self.assertEqual(new_repo.count, 3)
            loaded_again, skipped_again = new_repo.load_from_json(OrderService.deserialize_order, json_path)
            self.assertEqual(loaded_again, 0)
            self.assertEqual(len(skipped_again), 3)
            bad_file = Path(tmp_dir) / "broken.json"
            bad_file.write_text("{bozuk_json", encoding="utf-8")
            with self.assertRaises(OrderStorageError):
                new_repo.load_from_json(OrderService.deserialize_order, str(bad_file))

    # Günlük rapor ve müşteri harcama hesaplarının iptal kayıtlarını doğru ayırdığını doğrular
    def test_daily_report_and_customer_spending(self) -> None:
        o1 = self.service.create_order("standard", "Kaan", [self.sample_item], "2026-12-09")
        o2 = self.service.create_order("express", "Kaan", [self.second_item], "2026-12-09")
        self.service.cancel_order(o2.order_id)
        report = self.service.generate_daily_report("2026-12-09")
        self.assertEqual(report["total_orders"], 2)
        self.assertEqual(report["active_orders"], 1)
        self.assertEqual(report["cancelled_orders"], 1)
        self.assertEqual(report["total_revenue"], o1.calculate_final_amount())
        self.assertEqual(self.service.get_customer_total_spending("Kaan"), o1.calculate_final_amount())
        formatted = OrderService.format_daily_report(report)
        self.assertIn("GÜNLÜK SİPARİŞ RAPORU", formatted)

    # Sınıf metotları ve statik metotların beklenen biçimde çalıştığını doğrular
    def test_classmethods_and_staticmethods(self) -> None:
        self.service.create_order("standard", "Test Kullanıcı", [self.sample_item], "2026-12-09")
        self.assertEqual(OrderBase.get_created_count(), 1)
        self.assertTrue(OrderBase.is_valid_order_id("ORD-2026-0001"))
        self.assertFalse(OrderBase.is_valid_order_id("ab"))
        self.assertEqual(OrderBase.format_currency(1250.5), "1,250.50 TL")
        self.assertIn("urgent", ExpressOrder.supported_priorities())
        self.assertTrue(CorporateOrder.is_valid_tax_number("1234567890"))
        self.assertFalse(CorporateOrder.is_valid_tax_number("12345abcde"))
        copied_repo = OrderRepository.from_orders(self.repo.list_all())
        self.assertEqual(copied_repo.count, 1)

    # En çok harcama yapan müşteri sıralamasını ve türe göre ciro özetini doğrular
    def test_top_customers_and_revenue_by_type(self) -> None:
        o1 = self.service.create_order("standard", "Kaan", [self.sample_item], "2026-12-09")
        o2 = self.service.create_order("express", "Furkan", [self.second_item], "2026-12-09")
        o3 = self.service.create_order("corporate", "Kaan", [self.sample_item], "2026-12-09")
        self.service.add_item_to_order(o1.order_id, self.second_item)
        self.service.remove_item_from_order(o1.order_id, "SKU-002")
        top = self.service.get_top_customers(limit=2)
        self.assertEqual(len(top), 2)
        self.assertEqual(top[0]["customer_name"], "Kaan")
        self.assertEqual(top[0]["order_count"], 2)
        self.assertEqual(top[1]["customer_name"], "Furkan")
        revenue_map = self.service.get_revenue_by_order_type()
        self.assertEqual(revenue_map["standard"]["count"], 1)
        self.assertEqual(revenue_map["express"]["count"], 1)
        self.assertEqual(revenue_map["corporate"]["count"], 1)
        self.assertEqual(revenue_map["standard"]["revenue"], o1.calculate_final_amount())
        self.assertEqual(revenue_map["express"]["revenue"], o2.calculate_final_amount())
        self.assertEqual(revenue_map["corporate"]["revenue"], o3.calculate_final_amount())
        with self.assertRaises(OrderValidationError):
            self.service.get_top_customers(limit=0)

if __name__ == "__main__":
    unittest.main()
