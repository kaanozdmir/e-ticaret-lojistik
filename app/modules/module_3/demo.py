import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.modules.module_3 import (
    DeliveryConstraintError,
    InvalidStatusTransitionError,
    InvalidWeightError,
    OrderNotPackedError,
    ShipmentBase,
    ShipmentNotFoundError,
    ShipmentRepository,
    ShipmentService,
)


# Konsol çıktısında okunabilir bölüm başlığı yazdırır
def print_section(title: str) -> None:
    line = "=" * 72
    print(f"\n{line}\n{title}\n{line}")


# Demo senaryosu için dışarıdan sağlanan örnek paketlenmiş sipariş verilerini üretir
def build_demo_orders() -> List[Dict[str, str]]:
    return [
        {"order_id": "ORD-301", "status": "packed"},
        {"order_id": "ORD-302", "status": "packed"},
        {"order_id": "ORD-303", "status": "packed"},
        {"order_id": "ORD-304", "status": "packed"},
        {"order_id": "ORD-305", "status": "packed"},
        {"order_id": "ORD-306", "status": "packed"},
    ]


# Paketlenmiş siparişlerden üç farklı kargo türünde örnek gönderiler oluşturur
def create_demo_shipments(service: ShipmentService, orders: List[Dict[str, str]]) -> List[ShipmentBase]:
    print_section("1. KARGO KAYITLARI OLUŞTURMA (PACKED SİPARİŞ KONTROLÜ)")
    shipments: List[ShipmentBase] = [
        service.create_shipment_for_order(
            order=orders[0],
            shipment_type="courier",
            carrier="Yurtiçi Kargo",
            weight_kg=6.5,
            expected_delivery_date="2026-12-08",
            courier_name="Ahmet Yılmaz",
            requires_signature=True,
        ),
        service.create_shipment_for_order(
            order=orders[1],
            shipment_type="courier",
            carrier="Yurtiçi Kargo",
            weight_kg=12.0,
            expected_delivery_date="2026-12-04",
            courier_name="Selin Kaya",
            requires_signature=False,
        ),
        service.create_shipment_for_order(
            order=orders[2],
            shipment_type="locker",
            carrier="Aras Kargo",
            weight_kg=4.2,
            expected_delivery_date="2026-12-03",
            locker_id="LCK-CORUM-01",
            pickup_pin="482910",
            compartment_size="medium",
        ),
        service.create_shipment_for_order(
            order=orders[3],
            shipment_type="drone",
            carrier="SkyDrop",
            weight_kg=2.4,
            expected_delivery_date="2026-12-05",
            flight_distance_km=14.5,
            landing_zone="Kampüs Batı Terası",
        ),
        service.create_shipment_for_order(
            order=orders[4],
            shipment_type="locker",
            carrier="Aras Kargo",
            weight_kg=1.8,
            expected_delivery_date="2026-12-10",
            locker_id="LCK-ANKARA-07",
            pickup_pin="7391",
            compartment_size="small",
        ),
        service.create_shipment_for_order(
            order=orders[5],
            shipment_type="drone",
            carrier="SkyDrop",
            weight_kg=1.5,
            expected_delivery_date="2026-12-09",
            flight_distance_km=8.0,
            landing_zone="Teknokent Bahçe Pisti",
        ),
    ]
    for shipment in shipments:
        print(
            f"- {shipment.shipment_id} | {shipment.get_shipment_type():<15} | "
            f"Sipariş: {shipment.order_id} | Takip: {shipment.tracking_no} | Taşıyıcı: {shipment.carrier}"
        )
    return shipments


# Kargoların durum geçişlerini, taşıyıcı değişikliğini ve takip geçmişini simüle eder
def simulate_lifecycle(service: ShipmentService, shipments: List[ShipmentBase]) -> None:
    print_section("2. DURUM GEÇİŞLERİ VE TAKİP GEÇMİŞİ")
    service.dispatch_shipment(shipments[0].shipment_id, "Çorum Transfer Merkezi")
    service.mark_delivered(shipments[0].shipment_id, "Ankara Çankaya Şubesi", delivered_date="2026-12-06")

    service.dispatch_shipment(shipments[1].shipment_id, "Çorum Transfer Merkezi")
    service.mark_delivered(shipments[1].shipment_id, "İstanbul Kadıköy", delivered_date="2026-12-06")

    service.dispatch_shipment(shipments[2].shipment_id, "Samsun Dağıtım Merkezi")

    service.dispatch_shipment(shipments[3].shipment_id, "Drone Üssü A")
    service.mark_failed(shipments[3].shipment_id, "Kampüs Yakını", "Şiddetli rüzgar nedeniyle uçuş iptal edildi.")

    service.reassign_carrier(shipments[4].shipment_id, "MNG Kargo", "Çorum Ana Depo")

    service.dispatch_shipment(shipments[5].shipment_id, "Drone Üssü B")
    service.mark_delivered(shipments[5].shipment_id, "Teknokent Bahçe Pisti", delivered_date="2026-12-06")

    tracked = service.track_shipment(shipments[0].tracking_no)
    print(f"Örnek Takip Sorgusu -> {tracked['tracking_no']} (Durum: {tracked['status']}, Taşıyıcı: {tracked['carrier']})")
    for event in tracked["history"]:
        print(f"   * [{event.status:<10}] {event.location} - {event.note}")


# Üç farklı alt sınıf üzerinde çok biçimlilik (polymorphism) örneklerini gösterir
def show_polymorphism_examples(service: ShipmentService) -> None:
    print_section("3. ÇOK BİÇİMLİLİK (POLYMORPHISM) ÖRNEKLERİ")
    instructions = service.generate_dispatch_instructions()
    for row in instructions:
        print(f"- {row['shipment_id']} ({row['shipment_type']:<15}) | Ücret: {row['cost']:>7.2f} TL")
        print(f"  Talimat: {row['instruction']}")
    total_cost = service.calculate_total_shipping_cost()
    validation_result = service.validate_all_shipments()
    print(f"\nToplam Polimorfik Kargo Maliyeti: {total_cost:.2f} TL")
    print(f"Kısıt Doğrulama Özeti -> Geçerli: {len(validation_result['valid'])}, Hatalı: {len(validation_result['invalid'])}")


# Geciken kargolar, taşıyıcı performans raporu ve tür dağılımını yazdırır
def show_reports(service: ShipmentService, reference_date: date) -> None:
    print_section(f"4. GECİKEN KARGOLAR VE PERFORMANS RAPORLARI (Referans: {reference_date.isoformat()})")
    delayed_rows = service.get_delay_summary(reference_date=reference_date)
    print("Geciken Kargolar:")
    for item in delayed_rows:
        print(
            f"- {item['shipment_id']} | {item['carrier']:<14} | Durum: {item['status']:<10} | "
            f"Beklenen: {item['expected_delivery_date']} | Gecikme: {item['days_overdue']} gün"
        )

    print("\nTaşıyıcı Performans Raporu:")
    carrier_report = service.generate_carrier_performance_report(reference_date=reference_date)
    for carrier_name, metrics in carrier_report.items():
        print(
            f"- {carrier_name:<14} | Toplam: {metrics['total_shipments']} | Teslim: {metrics['delivered_count']} | "
            f"Başarı: %{metrics['delivery_success_rate']:<6} | Zamanında: %{metrics['on_time_rate']:<6} | "
            f"Geciken: {metrics['delayed_count']} | Toplam Ücret: {metrics['total_shipping_cost']:.2f} TL"
        )

    print("\nKargo Türü Dağılımı:")
    type_report = service.generate_type_breakdown_report()
    for type_name, stats in type_report.items():
        print(
            f"- {type_name:<15} | Adet: {stats['count']} | Toplam Ağırlık: {stats['total_weight_kg']} kg | "
            f"Ortalama Ücret: {stats['average_shipping_cost']:.2f} TL"
        )


# Repository filtreleme ve JSON kaydetme-yükleme işlemlerini gösterir
def show_repository_and_persistence(repository: ShipmentRepository) -> None:
    print_section("5. REPOSITORY FİLTRELEME VE JSON KALICILIĞI")
    delivered = repository.filter_by_status("delivered")
    yurtici = repository.filter_by_carrier("yurtiçi kargo")
    print(f"Teslim edilen kargo sayısı : {len(delivered)}")
    print(f"Yurtiçi Kargo kayıt sayısı : {len(yurtici)}")

    with tempfile.TemporaryDirectory() as temp_dir:
        json_path = Path(temp_dir) / "shipments_snapshot.json"
        repository.save_to_json(json_path)
        reloaded_repo = ShipmentRepository(json_path)
        print(f"JSON kaydı başarılı -> Yeniden yüklenen kargo sayısı: {reloaded_repo.count()}")


# Geçersiz girişlerin özel istisnalarla program çökmeden yönetildiğini gösterir
def show_error_handling(service: ShipmentService, delivered_shipment_id: str) -> None:
    print_section("6. HATA YÖNETİMİ (EXCEPTION HANDLING)")
    try:
        service.create_shipment_for_order(
            order={"order_id": "ORD-999", "status": "approved"},
            shipment_type="courier",
            carrier="Yurtiçi Kargo",
            weight_kg=3.0,
            expected_delivery_date="2026-12-12",
            courier_name="Deneme Kurye",
        )
    except OrderNotPackedError as exc:
        print(f"[YAKALANDI - OrderNotPackedError] {exc}")

    try:
        service.create_courier_shipment(
            order_id="ORD-998",
            carrier="Aras Kargo",
            weight_kg=-5.0,
            expected_delivery_date="2026-12-12",
            courier_name="Deneme Kurye",
        )
    except InvalidWeightError as exc:
        print(f"[YAKALANDI - InvalidWeightError] {exc}")

    try:
        service.create_drone_shipment(
            order_id="ORD-997",
            carrier="SkyDrop",
            weight_kg=9.5,
            expected_delivery_date="2026-12-12",
            flight_distance_km=10.0,
            landing_zone="Çatı Pisti",
        )
    except DeliveryConstraintError as exc:
        print(f"[YAKALANDI - DeliveryConstraintError] {exc}")

    try:
        service.dispatch_shipment(delivered_shipment_id, "Tekrar Transfer Denemesi")
    except InvalidStatusTransitionError as exc:
        print(f"[YAKALANDI - InvalidStatusTransitionError] {exc}")

    try:
        service.track_shipment("TRK-YOK-000000")
    except ShipmentNotFoundError as exc:
        print(f"[YAKALANDI - ShipmentNotFoundError] {exc}")


# Modül 3 için uçtan uca demo senaryosunu çalıştırır
def run_demo() -> None:
    repository = ShipmentRepository()
    service = ShipmentService(repository)
    orders = build_demo_orders()
    shipments = create_demo_shipments(service, orders)
    simulate_lifecycle(service, shipments)
    show_polymorphism_examples(service)
    show_reports(service, reference_date=date(2026, 12, 6))
    show_repository_and_persistence(repository)
    show_error_handling(service, delivered_shipment_id=shipments[0].shipment_id)
    print("\nModül 3 demo senaryosu hatasız tamamlandı.")


if __name__ == "__main__":
    run_demo()