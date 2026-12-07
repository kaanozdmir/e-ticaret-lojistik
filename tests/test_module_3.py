import sys
import unittest
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.modules.module_3 import (
    CourierShipment,
    DeliveryConstraintError,
    DroneShipment,
    InvalidDateError,
    InvalidStatusTransitionError,
    InvalidTrackingNumberError,
    InvalidWeightError,
    LockerShipment,
    ShipmentBase,
    ShipmentService,
    ShipmentValidationError,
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


if __name__ == "__main__":
    unittest.main()