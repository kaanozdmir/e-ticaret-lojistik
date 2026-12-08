import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.modules.module_3 import (
    CourierShipment,
    DeliveryConstraintError,
    DroneShipment,
    DuplicateShipmentError,
    InvalidDateError,
    InvalidStatusTransitionError,
    InvalidTrackingNumberError,
    InvalidWeightError,
    LockerShipment,
    OrderNotPackedError,
    ShipmentBase,
    ShipmentNotFoundError,
    ShipmentRepository,
    ShipmentService,
    ShipmentValidationError,
    TrackingEvent,
)


# Kargo oluşturma, kapsülleme, doğrulama ve temel sınıf metotlarını test eder
class TestShipmentCreationAndEncapsulation(unittest.TestCase):
    # Soyut ShipmentBase sınıfının doğrudan örneklenemediğini doğrular
    def test_abstract_base_cannot_be_instantiated(self) -> None:
        with self.assertRaises(TypeError):
            ShipmentBase("SHP-0", "ORD-0", "TRK-000001", "Yurtiçi", 2.0, "2026-12-10")

    # Geçerli alanlarla üç alt sınıfın doğru biçimde oluşturulduğunu doğrular
    def test_create_all_three_subclasses_successfully(self) -> None:
        courier = CourierShipment(
            "SHP-1", "ORD-1", "trk-100001", "  Yurtiçi   Kargo ", 4.5, "2026-12-12", "Ahmet Yılmaz", True
        )
        locker = LockerShipment(
            "SHP-2", "ORD-2", "TRK-100002", "Aras Kargo", 3.2, date(2026, 12, 13), " lck-05 ", "4829", "small"
        )
        drone = DroneShipment(
            "SHP-3", "ORD-3", "TRK-100003", "SkyDrop", 2.0, "2026-12-11", 10.0, "Kampüs Terası"
        )
        self.assertEqual(courier.tracking_no, "TRK-100001")
        self.assertEqual(courier.carrier, "Yurtiçi Kargo")
        self.assertEqual(courier.status, "preparing")
        self.assertEqual(locker.locker_id, "LCK-05")
        self.assertEqual(locker.compartment_size, "small")
        self.assertEqual(drone.estimate_flight_minutes(), 13.3)
        self.assertEqual(DroneShipment.estimate_battery_usage(2.0, 10.0), 34.0)

    # Negatif, sıfır veya mantıksal ağırlık girişlerinin reddedildiğini doğrular
    def test_invalid_weight_raises_error(self) -> None:
        for bad_weight in (-3.5, 0, 1500.0, True):
            with self.assertRaises(InvalidWeightError):
                CourierShipment("SHP-1", "ORD-1", "TRK-100001", "Yurtiçi", bad_weight, "2026-12-12", "Ali Kaya")

    # Geçersiz tarih formatı veya türünün InvalidDateError fırlattığını doğrular
    def test_invalid_date_raises_error(self) -> None:
        for bad_date in ("2026/12/12", "gecersiz", 12345):
            with self.assertRaises(InvalidDateError):
                CourierShipment("SHP-1", "ORD-1", "TRK-100001", "Yurtiçi", 2.0, bad_date, "Ali Kaya")

    # Biçim kurallarına uymayan takip numaralarının reddedildiğini doğrular
    def test_invalid_tracking_number_raises_error(self) -> None:
        for bad_tracking in ("TRK", "TRK 12345", "TRK@12345"):
            with self.assertRaises(InvalidTrackingNumberError):
                CourierShipment("SHP-1", "ORD-1", bad_tracking, "Yurtiçi", 2.0, "2026-12-12", "Ali Kaya")

    # Alt sınıflara özgü PIN, bölme boyutu ve kurye adı doğrulamalarını test eder
    def test_subclass_specific_field_validations(self) -> None:
        with self.assertRaises(ShipmentValidationError):
            LockerShipment("SHP-2", "ORD-2", "TRK-100002", "Aras", 2.0, "2026-12-12", "LCK-1", "12AB")
        with self.assertRaises(ShipmentValidationError):
            LockerShipment("SHP-2", "ORD-2", "TRK-100002", "Aras", 2.0, "2026-12-12", "LCK-1", "4829", "xlarge")
        with self.assertRaises(ShipmentValidationError):
            CourierShipment("SHP-1", "ORD-1", "TRK-100001", "Aras", 2.0, "2026-12-12", "   ")
        with self.assertRaises(ShipmentValidationError):
            DroneShipment("SHP-3", "ORD-3", "TRK-100003", "SkyDrop", 2.0, "2026-12-12", -5.0, "Teras")

    # Kargo türlerinin ağırlık ve menzil kısıtları aşıldığında hata fırlattığını doğrular
    def test_delivery_constraints_enforced_on_creation(self) -> None:
        with self.assertRaises(DeliveryConstraintError):
            CourierShipment("SHP-1", "ORD-1", "TRK-100001", "Yurtiçi", 65.0, "2026-12-12", "Ali Kaya")
        with self.assertRaises(DeliveryConstraintError):
            LockerShipment("SHP-2", "ORD-2", "TRK-100002", "Aras", 6.0, "2026-12-12", "LCK-1", "4829", "small")
        with self.assertRaises(DeliveryConstraintError):
            DroneShipment("SHP-3", "ORD-3", "TRK-100003", "SkyDrop", 6.0, "2026-12-12", 10.0, "Teras")
        with self.assertRaises(DeliveryConstraintError):
            DroneShipment("SHP-4", "ORD-4", "TRK-100004", "SkyDrop", 2.0, "2026-12-12", 30.0, "Teras")

    # Sınıf ve statik metotların beklenen çıktıları ürettiğini doğrular
    def test_class_and_static_helper_methods(self) -> None:
        self.assertEqual(ShipmentBase.get_valid_statuses(), ("preparing", "in_transit", "delivered", "failed"))
        self.assertEqual(ShipmentBase.get_allowed_transitions("preparing"), ("in_transit", "failed"))
        self.assertEqual(ShipmentBase.get_allowed_transitions("delivered"), ())
        self.assertTrue(LockerShipment.is_valid_pin("482910"))
        self.assertFalse(LockerShipment.is_valid_pin("123"))


# Kargo ücret hesaplamalarını ve çok biçimlilik davranışlarını test eder
class TestShippingCostAndPolymorphism(unittest.TestCase):
    # Her test öncesinde temiz bir ShipmentService örneği hazırlar
    def setUp(self) -> None:
        self.service = ShipmentService()

    # Kurye kargo ücretinin imza seçeneğine göre doğru hesaplandığını doğrular
    def test_courier_shipping_cost_with_and_without_signature(self) -> None:
        with_sig = self.service.create_courier_shipment(
            "ORD-1", "Yurtiçi", 4.0, "2026-12-12", courier_name="Ali Kaya", requires_signature=True
        )
        without_sig = self.service.create_courier_shipment(
            "ORD-2", "Yurtiçi", 4.0, "2026-12-12", courier_name="Ali Kaya", requires_signature=False
        )
        self.assertEqual(with_sig.calculate_shipping_cost(), 81.0)
        self.assertEqual(without_sig.calculate_shipping_cost(), 71.0)
        self.assertEqual(self.service.calculate_shipment_cost(with_sig.shipment_id), 81.0)

    # Kargo dolabı ücretinin bölme boyutuna ve ağırlığa göre hesaplandığını doğrular
    def test_locker_shipping_cost_across_compartment_sizes(self) -> None:
        small = self.service.create_locker_shipment("ORD-1", "Aras", 2.0, "2026-12-12", "LCK-1", "1111", "small")
        medium = self.service.create_locker_shipment("ORD-2", "Aras", 5.0, "2026-12-12", "LCK-2", "2222", "medium")
        large = self.service.create_locker_shipment("ORD-3", "Aras", 10.0, "2026-12-12", "LCK-3", "3333", "large")
        self.assertEqual(small.calculate_shipping_cost(), 31.0)
        self.assertEqual(medium.calculate_shipping_cost(), 50.0)
        self.assertEqual(large.calculate_shipping_cost(), 80.0)

    # Drone kargo ücretinin mesafe ve ağırlık katsayılarına göre hesaplandığını doğrular
    def test_drone_shipping_cost_calculation(self) -> None:
        drone = self.service.create_drone_shipment("ORD-1", "SkyDrop", 2.0, "2026-12-12", 10.0, "Çatı Pisti")
        self.assertEqual(drone.calculate_shipping_cost(), 129.0)

    # Çok biçimli toplam maliyet ve teslimat talimatı üretimini doğrular
    def test_polymorphic_total_cost_and_dispatch_instructions(self) -> None:
        self.service.create_courier_shipment("ORD-1", "Yurtiçi", 4.0, "2026-12-12", courier_name="Ahmet Yılmaz")
        self.service.create_locker_shipment("ORD-2", "Aras", 5.0, "2026-12-12", "LCK-10", "5544", "medium")
        self.service.create_drone_shipment("ORD-3", "SkyDrop", 2.0, "2026-12-12", 10.0, "Bahçe Pisti")
        self.assertEqual(self.service.calculate_total_shipping_cost(), 260.0)
        self.assertEqual(self.service.calculate_total_shipping_cost([]), 0.0)
        instructions = self.service.generate_dispatch_instructions()
        self.assertEqual(len(instructions), 3)
        by_type = {row["shipment_type"]: row["instruction"] for row in instructions}
        self.assertIn("Ahmet Yılmaz", by_type["CourierShipment"])
        self.assertIn("LCK-10", by_type["LockerShipment"])
        self.assertIn("Bahçe Pisti", by_type["DroneShipment"])

    # Çok biçimli kısıt doğrulamanın geçerli ve ihlalli kargoları ayırdığını doğrular
    def test_polymorphic_constraint_validation_report(self) -> None:
        self.service.create_courier_shipment("ORD-1", "Yurtiçi", 4.0, "2026-12-12", courier_name="Ali")
        drone = self.service.create_drone_shipment("ORD-2", "SkyDrop", 2.0, "2026-12-12", 10.0, "Teras")
        drone.weight_kg = 8.0
        result = self.service.validate_all_shipments()
        self.assertEqual(len(result["valid"]), 1)
        self.assertEqual(len(result["invalid"]), 1)
        self.assertEqual(result["invalid"][0]["shipment_id"], drone.shipment_id)


# Kargo durum geçiş kurallarını, takip geçmişini ve gecikme hesaplamalarını test eder
class TestShipmentStatusTransitions(unittest.TestCase):
    # Her test öncesinde temiz bir servis ve örnek bir kargo kaydı oluşturur
    def setUp(self) -> None:
        self.service = ShipmentService()
        self.shipment = self.service.create_courier_shipment(
            "ORD-50", "Yurtiçi Kargo", 5.0, "2026-12-10", courier_name="Mehmet Demir"
        )

    # Hazırlık -> yolda -> teslim edildi akışını ve takip geçmişini doğrular
    def test_valid_delivery_lifecycle_and_tracking_history(self) -> None:
        self.service.dispatch_shipment(self.shipment.shipment_id, "Çorum Hub")
        self.assertEqual(self.shipment.status, "in_transit")
        self.service.mark_delivered(self.shipment.shipment_id, "Ankara Şube", delivered_date="2026-12-09")
        self.assertEqual(self.shipment.status, "delivered")
        self.assertEqual(self.shipment.delivered_at, date(2026, 12, 9))
        self.assertFalse(self.shipment.is_delayed("2026-12-15"))
        self.assertEqual(self.shipment.days_overdue("2026-12-15"), 0)
        tracked = self.service.track_shipment(self.shipment.tracking_no)
        self.assertEqual([ev.status for ev in tracked["history"]], ["preparing", "in_transit", "delivered"])

    # Geç teslim edilen veya teslim edilmemiş gecikmiş kargolarda gün hesabını doğrular
    def test_delayed_shipment_detection_and_overdue_days(self) -> None:
        self.service.dispatch_shipment(self.shipment.shipment_id, "Çorum Hub")
        self.assertTrue(self.shipment.is_delayed("2026-12-13"))
        self.assertEqual(self.shipment.days_overdue("2026-12-13"), 3)
        self.service.mark_delivered(self.shipment.shipment_id, "Ankara Şube", delivered_date="2026-12-12")
        self.assertTrue(self.shipment.is_delayed("2026-12-15"))
        self.assertEqual(self.shipment.days_overdue("2026-12-15"), 2)

    # Kargonun yolda iken başarısız teslimat durumuna geçebildiğini doğrular
    def test_valid_transition_to_failed_status(self) -> None:
        self.service.dispatch_shipment(self.shipment.shipment_id, "Çorum Hub")
        self.service.mark_failed(self.shipment.shipment_id, "Alıcı Adresi", "Alıcı adreste bulunamadı.")
        self.assertEqual(self.shipment.status, "failed")
        with self.assertRaises(ShipmentValidationError):
            self.service.mark_failed(self.shipment.shipment_id, "Alıcı Adresi", "   ")

    # İzin verilmeyen tüm durum geçişlerinin InvalidStatusTransitionError fırlattığını doğrular
    def test_invalid_status_transitions_raise_error(self) -> None:
        with self.assertRaises(InvalidStatusTransitionError):
            self.service.mark_delivered(self.shipment.shipment_id, "Ankara Şube")
        self.service.dispatch_shipment(self.shipment.shipment_id, "Çorum Hub")
        self.service.mark_delivered(self.shipment.shipment_id, "Ankara Şube", delivered_date="2026-12-10")
        with self.assertRaises(InvalidStatusTransitionError):
            self.service.dispatch_shipment(self.shipment.shipment_id, "Tekrar Transfer")
        with self.assertRaises(InvalidStatusTransitionError):
            self.service.mark_failed(self.shipment.shipment_id, "Ankara Şube", "Geçersiz iptal")

    # Bilinmeyen durum değerine geçiş denemesinin doğrulama hatası verdiğini doğrular
    def test_unknown_status_raises_validation_error(self) -> None:
        with self.assertRaises(ShipmentValidationError):
            self.service.update_shipment_status(self.shipment.shipment_id, "lost", "Depo")


# ShipmentRepository CRUD, filtreleme, takip geçmişi ve JSON kalıcılığını test eder
class TestShipmentRepository(unittest.TestCase):
    # Her test öncesinde boş bir depo ve örnek gönderiler hazırlar
    def setUp(self) -> None:
        self.repo = ShipmentRepository()
        self.courier = CourierShipment("SHP-1", "ORD-1", "TRK-100001", "Yurtiçi Kargo", 4.0, "2026-12-10", "Ali Kaya")
        self.locker = LockerShipment("SHP-2", "ORD-1", "TRK-100002", "Aras Kargo", 3.0, "2026-12-05", "LCK-01", "4829")
        self.drone = DroneShipment("SHP-3", "ORD-2", "TRK-100003", "SkyDrop", 2.0, "2026-12-12", 9.0, "Teras")

    # Kayıt ekleme, kimlikle bulma, takip/sipariş arama ve silme işlemlerini doğrular
    def test_add_find_and_delete_shipments(self) -> None:
        self.repo.add(self.courier)
        self.repo.add(self.locker)
        self.assertEqual(self.repo.count(), 2)
        self.assertEqual(self.repo.get_by_id("SHP-1"), self.courier)
        self.assertEqual(self.repo.find_by_tracking_no("trk-100002"), self.locker)
        self.assertEqual(len(self.repo.find_by_order_id("ORD-1")), 2)
        removed = self.repo.delete("SHP-1")
        self.assertEqual(removed.shipment_id, "SHP-1")
        self.assertIsNone(self.repo.find_by_id("SHP-1"))
        with self.assertRaises(ShipmentNotFoundError):
            self.repo.get_by_id("SHP-1")
        with self.assertRaises(ShipmentNotFoundError):
            self.repo.delete("SHP-1")

    # Mükerrer kargo kimliği veya takip numarası eklenmesinin engellendiğini doğrular
    def test_duplicate_id_and_tracking_no_rejected(self) -> None:
        self.repo.add(self.courier)
        same_id = CourierShipment("SHP-1", "ORD-9", "TRK-999999", "Aras", 2.0, "2026-12-10", "Veli")
        same_tracking = CourierShipment("SHP-9", "ORD-9", "TRK-100001", "Aras", 2.0, "2026-12-10", "Veli")
        with self.assertRaises(DuplicateShipmentError):
            self.repo.add(same_id)
        with self.assertRaises(DuplicateShipmentError):
            self.repo.add(same_tracking)

    # Kayıt güncelleme ve olmayan kayıt güncellemesinde hata fırlatılmasını doğrular
    def test_update_shipment_and_missing_record_error(self) -> None:
        self.repo.add(self.courier)
        self.courier.carrier = "MNG Kargo"
        self.repo.update(self.courier)
        self.assertEqual(self.repo.get_by_id("SHP-1").carrier, "MNG Kargo")
        with self.assertRaises(ShipmentNotFoundError):
            self.repo.update(self.drone)

    # Durum, taşıyıcı, tür ve gecikme filtrelerinin doğru çalıştığını doğrular
    def test_filter_by_status_carrier_type_and_delay(self) -> None:
        self.courier.update_status("in_transit")
        self.repo.add(self.courier)
        self.repo.add(self.locker)
        self.repo.add(self.drone)
        self.assertEqual([s.shipment_id for s in self.repo.filter_by_status("in_transit")], ["SHP-1"])
        self.assertEqual([s.shipment_id for s in self.repo.filter_by_carrier("aras kargo")], ["SHP-2"])
        self.assertEqual([s.shipment_id for s in self.repo.filter_by_type(DroneShipment)], ["SHP-3"])
        self.assertEqual([s.shipment_id for s in self.repo.filter_delayed("2026-12-08")], ["SHP-2"])
        with self.assertRaises(ShipmentValidationError):
            self.repo.filter_by_status("unknown")
        with self.assertRaises(ShipmentValidationError):
            self.repo.filter_by_carrier("   ")

    # Takip geçmişi kaydı ve geçersiz kayıt doğrulamalarını test eder
    def test_tracking_history_storage_and_validation(self) -> None:
        self.repo.add(self.courier)
        event = TrackingEvent("SHP-1", "preparing", "Çorum Depo", "Kargo kabul edildi")
        self.repo.add_tracking_event(event)
        history = self.repo.get_tracking_history("SHP-1")
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0].location, "Çorum Depo")
        with self.assertRaises(ShipmentNotFoundError):
            self.repo.add_tracking_event(TrackingEvent("SHP-404", "preparing", "Depo"))
        with self.assertRaises(ShipmentNotFoundError):
            self.repo.get_tracking_history("SHP-404")

    # JSON kaydetme ve geri yüklemenin alt sınıfları ve takip geçmişini koruduğunu doğrular
    def test_json_save_and_reload_preserves_subclasses_and_history(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            json_path = Path(temp_dir) / "shipments.json"
            repo = ShipmentRepository(json_path)
            repo.add(self.courier)
            repo.add(self.locker)
            repo.add(self.drone)
            repo.add_tracking_event(TrackingEvent("SHP-1", "preparing", "Ana Depo", "Hazırlandı"))

            reloaded = ShipmentRepository(json_path)
            self.assertEqual(reloaded.count(), 3)
            reloaded_courier = reloaded.get_by_id("SHP-1")
            reloaded_locker = reloaded.get_by_id("SHP-2")
            reloaded_drone = reloaded.get_by_id("SHP-3")
            self.assertIsInstance(reloaded_courier, CourierShipment)
            self.assertIsInstance(reloaded_locker, LockerShipment)
            self.assertIsInstance(reloaded_drone, DroneShipment)
            self.assertEqual(reloaded_courier.courier_name, "Ali Kaya")
            self.assertEqual(reloaded_locker.pickup_pin, "4829")
            self.assertEqual(reloaded_drone.landing_zone, "Teras")
            self.assertEqual(len(reloaded.get_tracking_history("SHP-1")), 1)

    # Eksik veya bozuk JSON dosyalarında kontrollü hata fırlatıldığını doğrular
    def test_corrupted_or_missing_json_raises_validation_error(self) -> None:
        with self.assertRaises(ShipmentValidationError):
            self.repo.save_to_json()
        with tempfile.TemporaryDirectory() as temp_dir:
            missing_path = Path(temp_dir) / "olmayan.json"
            with self.assertRaises(ShipmentValidationError):
                self.repo.load_from_json(missing_path)
            bad_path = Path(temp_dir) / "bozuk.json"
            bad_path.write_text("{bozuk-json", encoding="utf-8")
            with self.assertRaises(ShipmentValidationError):
                self.repo.load_from_json(bad_path)


# Servis entegrasyon kurallarını, gecikme özetlerini ve performans raporlarını test eder
class TestShipmentServiceReportsAndIntegration(unittest.TestCase):
    # Her test öncesinde temiz bir ShipmentService örneği hazırlar
    def setUp(self) -> None:
        self.service = ShipmentService()

    # Yalnızca packed durumundaki sipariş nesnesi ve sözlüğü ile kargo oluşturulduğunu doğrular
    def test_create_shipment_for_packed_order_dict_and_object(self) -> None:
        dict_order = {"order_id": "ORD-70", "status": "packed"}
        obj_order = SimpleNamespace(order_id="ORD-71", status="packed")
        s1 = self.service.create_shipment_for_order(
            dict_order, "courier", "Yurtiçi Kargo", 3.0, "2026-12-15", courier_name="Can Yılmaz"
        )
        s2 = self.service.create_shipment_for_order(
            obj_order, "locker", "Aras Kargo", 2.0, "2026-12-15", locker_id="LCK-9", pickup_pin="9900"
        )
        self.assertEqual(s1.order_id, "ORD-70")
        self.assertEqual(s2.order_id, "ORD-71")

    # Paketlenmemiş siparişler için OrderNotPackedError fırlatıldığını doğrular
    def test_unpacked_order_raises_order_not_packed_error(self) -> None:
        for bad_status in ("created", "approved", "cancelled"):
            order = SimpleNamespace(order_id="ORD-88", status=bad_status)
            with self.assertRaises(OrderNotPackedError):
                self.service.create_shipment_for_order(
                    order, "courier", "Yurtiçi Kargo", 2.0, "2026-12-15", courier_name="Ali"
                )

    # Takip numarası üretiminin benzersiz ve geçerli formatta olduğunu doğrular
    def test_generate_tracking_no_format_and_uniqueness(self) -> None:
        t1 = self.service.generate_tracking_no("Yurtiçi Kargo")
        t2 = self.service.generate_tracking_no("Yurtiçi Kargo")
        self.assertTrue(t1.startswith("TRK-YUR-"))
        self.assertEqual(ShipmentBase.validate_tracking_no(t1), t1)
        self.assertNotEqual(t1, t2)

    # Taşıyıcı değiştirme ve iptal işlemlerinin yalnızca hazırlık aşamasında izinli olduğunu doğrular
    def test_reassign_carrier_and_cancel_only_when_preparing(self) -> None:
        s1 = self.service.create_courier_shipment("ORD-1", "Aras", 3.0, "2026-12-15", courier_name="Ali")
        self.service.reassign_carrier(s1.shipment_id, "MNG Kargo", "Çorum Depo")
        self.assertEqual(s1.carrier, "MNG Kargo")
        self.service.dispatch_shipment(s1.shipment_id, "Çorum Hub")
        with self.assertRaises(InvalidStatusTransitionError):
            self.service.reassign_carrier(s1.shipment_id, "Yurtiçi", "Ankara")
        with self.assertRaises(InvalidStatusTransitionError):
            self.service.cancel_preparing_shipment(s1.shipment_id)
        s2 = self.service.create_courier_shipment("ORD-2", "Aras", 2.0, "2026-12-15", courier_name="Veli")
        cancelled = self.service.cancel_preparing_shipment(s2.shipment_id)
        self.assertEqual(cancelled.shipment_id, s2.shipment_id)
        self.assertIsNone(self.service.repository.find_by_id(s2.shipment_id))

    # Geciken kargolar, taşıyıcı performans raporu ve tür dağılımı hesaplarını doğrular
    def test_delayed_summary_and_carrier_performance_report(self) -> None:
        s1 = self.service.create_courier_shipment("ORD-1", "Yurtiçi Kargo", 4.0, "2026-12-08", "Ali", True)
        s2 = self.service.create_courier_shipment("ORD-2", "Yurtiçi Kargo", 6.0, "2026-12-05", "Veli", False)
        s3 = self.service.create_locker_shipment("ORD-3", "Aras Kargo", 5.0, "2026-12-06", "LCK-2", "1234", "medium")
        self.service.create_drone_shipment("ORD-4", "SkyDrop", 2.0, "2026-12-09", 10.0, "Teras")

        self.service.dispatch_shipment(s1.shipment_id, "Hub")
        self.service.mark_delivered(s1.shipment_id, "Ankara", delivered_date="2026-12-07")
        self.service.dispatch_shipment(s2.shipment_id, "Hub")
        self.service.mark_delivered(s2.shipment_id, "İzmir", delivered_date="2026-12-08")
        self.service.dispatch_shipment(s3.shipment_id, "Hub")

        delayed_all = self.service.list_delayed_shipments("2026-12-08")
        self.assertEqual([s.shipment_id for s in delayed_all], [s2.shipment_id, s3.shipment_id])
        delayed_active = self.service.list_delayed_shipments("2026-12-08", include_delivered=False)
        self.assertEqual([s.shipment_id for s in delayed_active], [s3.shipment_id])

        carrier_report = self.service.generate_carrier_performance_report("2026-12-08")
        yurtici = carrier_report["Yurtiçi Kargo"]
        self.assertEqual(yurtici["total_shipments"], 2)
        self.assertEqual(yurtici["delivered_count"], 2)
        self.assertEqual(yurtici["on_time_delivered_count"], 1)
        self.assertEqual(yurtici["delayed_count"], 1)
        self.assertEqual(yurtici["delivery_success_rate"], 100.0)
        self.assertEqual(yurtici["on_time_rate"], 50.0)
        self.assertEqual(yurtici["total_shipping_cost"], 165.0)

        type_report = self.service.generate_type_breakdown_report()
        self.assertEqual(type_report["CourierShipment"]["count"], 2)
        self.assertEqual(type_report["LockerShipment"]["total_shipping_cost"], 50.0)
        self.assertEqual(type_report["DroneShipment"]["total_shipping_cost"], 129.0)

    # Bilinmeyen takip numarası veya desteklenmeyen kargo türünde hata fırlatıldığını doğrular
    def test_missing_tracking_and_invalid_type_errors(self) -> None:
        with self.assertRaises(ShipmentNotFoundError):
            self.service.track_shipment("TRK-YOK-999999")
        with self.assertRaises(ShipmentValidationError):
            self.service.create_shipment("submarine", "ORD-9", "Aras", 2.0, "2026-12-15")


if __name__ == "__main__":
    unittest.main()