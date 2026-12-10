from datetime import date
from typing import Any, Optional

from app.modules.module_1.exceptions import UrunBulunamadiHatasi
from app.modules.module_1.implementations import (
    KirilabilirUrun,
    SogukZincirUrun,
    StandartUrun,
)
from app.modules.module_1.service import DepoServisi
from app.modules.module_2.base import OrderBase
from app.modules.module_2.exceptions import OrderError
from app.modules.module_2.implementations import OrderService
from app.modules.module_2.models import OrderAddress, OrderItem, OrderStatus
from app.modules.module_2.repository import OrderRepository
from app.modules.module_3 import (
    OrderNotPackedError,
    ShipmentRepository,
    ShipmentService,
)


# Konsol çıktısında okunabilir bölüm başlığı yazdırır
def print_banner(title: str) -> None:
    line = "=" * 74
    print(f"\n{line}\n{title}\n{line}")


# Modül 1 ürün nesnesinin miktar alanını Modül 2 için quantity olarak sunar
class _StockItemProxy:
    # Depo ürün nesnesini sarmalar
    def __init__(self, item: Any) -> None:
        self._item = item

    # Ürünün güncel stok miktarını döndürür
    @property
    def quantity(self) -> int:
        return self._item.miktar


# Modül 1 DepoServisi ile Modül 2 OrderService arasında arayüz köprüsü kurar
class WarehouseOrderAdapter:
    # DepoServisi örneğini saklar
    def __init__(self, depo_servisi: DepoServisi) -> None:
        self._depo = depo_servisi

    # SKU koduna göre depoda ürün arar, bulunamazsa None döndürür
    def find_by_sku(self, sku: str) -> Optional[_StockItemProxy]:
        try:
            urun = self._depo.sku_ile_ara(sku)
            return _StockItemProxy(urun) if urun is not None else None
        except UrunBulunamadiHatasi:
            return None

    # SKU koduna ait ürünün stoğunu DepoServisi üzerinden düşürür
    def decrease_stock(self, sku: str, quantity: int) -> None:
        urun = self._depo.sku_ile_ara(sku)
        self._depo.stok_azalt(urun.urun_id, quantity)

    # SKU koduna ait ürünün stoğunu DepoServisi üzerinden geri artırır
    def increase_stock(self, sku: str, quantity: int) -> None:
        urun = self._depo.sku_ile_ara(sku)
        self._depo.stok_artir(urun.urun_id, quantity)


# Tüm modüllerin birlikte çalıştığı uçtan uca entegrasyon senaryosunu yürütür
def run_integration_scenario() -> None:
    print("E-TİCARET LOJİSTİK YÖNETİM SİSTEMİ - MODÜLLER ARASI ENTEGRASYON")

    # ADIM 1: Depoya ürün ekleme (Modül 1 - warehouse)
    print_banner("ADIM 1: ÜRÜNLERİN DEPOYA EKLENMESİ (MODÜL 1 - WAREHOUSE)")
    depo_servisi = DepoServisi.kapasite_ile_olustur("Çorum Merkez Depo", 500)
    depo_urunleri = [
        StandartUrun("U001", "SKU-101", "Mekanik Klavye", 25, "A-01", 1.1, 2.0),
        KirilabilirUrun("U002", "SKU-201", "Kablosuz Kulaklık", 15, "B-04", 0.5, 3),
        StandartUrun("U003", "SKU-301", "27 İnç Monitör", 10, "A-05", 4.8, 3.0),
        SogukZincirUrun("U004", "SKU-401", "Termal Gıda Kutusu", 12, "C-01", 1.5, -18.0),
    ]
    for urun in depo_urunleri:
        depo_servisi.urun_ekle(urun)
        print(f"- Eklendi: {urun.sku} | {urun.ad:<22} | Başlangıç Stok: {urun.miktar} | Raf: {urun.raf_konumu}")

    # ADIM 2: Sipariş oluşturma, stok kontrolü ile onaylama ve paketleme (Modül 2 -> Modül 1)
    print_banner("ADIM 2: SİPARİŞ ONAYLAMA, STOK DÜŞÜMÜ VE PAKETLEME (MODÜL 2 -> MODÜL 1)")
    OrderBase.reset_created_count()
    order_repo = OrderRepository()
    warehouse_adapter = WarehouseOrderAdapter(depo_servisi)
    order_service = OrderService(order_repo, warehouse_service=warehouse_adapter)
    today_str = "2026-12-10"

    std_order = order_service.create_order(
        order_type="standard",
        customer_name="Ahmet Yılmaz",
        items=[OrderItem("SKU-101", "Mekanik Klavye", 2, 1200.0, 1.1)],
        order_date=today_str,
        delivery_days=3,
        gift_wrap=True,
        address=OrderAddress("Çorum", "Merkez", "Gazi Caddesi No: 42", "19000"),
    )
    exp_order = order_service.create_order(
        order_type="express",
        customer_name="Zeynep Kaya",
        items=[OrderItem("SKU-201", "Kablosuz Kulaklık", 2, 2400.0, 0.5)],
        order_date=today_str,
        express_fee=150.0,
        priority_level="urgent",
        address=OrderAddress("Ankara", "Çankaya", "Atatürk Bulvarı No: 118", "06680"),
    )
    corp_order = order_service.create_order(
        order_type="corporate",
        customer_name="Mehmet Demir",
        items=[OrderItem("SKU-301", "27 İnç Monitör", 3, 6500.0, 4.8)],
        order_date=today_str,
        corporate_discount=0.15,
        company_name="Anadolu Teknoloji A.Ş.",
        tax_number="3216549870",
        address=OrderAddress("İstanbul", "Kadıköy", "Bağdat Caddesi No: 210", "34728"),
    )

    for order in (std_order, exp_order, corp_order):
        order_service.approve_order(order.order_id)
        print(
            f"- Onaylandı (Stok düşüldü): {order.order_id} | {order.customer_name:<15} | "
            f"Tutar: {OrderBase.format_currency(order.calculate_final_amount())}"
        )

    # Yetersiz stok kontrolü gösterimi (Modül 2 -> Modül 1 hata yönetimi)
    overstock_order = order_service.create_order(
        order_type="standard",
        customer_name="Test Müşteri",
        items=[OrderItem("SKU-201", "Kablosuz Kulaklık", 99, 2400.0, 0.5)],
        order_date=today_str,
    )
    try:
        order_service.approve_order(overstock_order.order_id)
    except OrderError as err:
        print(f"[STOK KONTROLÜ - YAKALANDI] {err}")

    # İlk iki sipariş paketlenir; kurumsal sipariş kural testi için geçici olarak approved bırakılır
    order_service.pack_order(std_order.order_id)
    order_service.pack_order(exp_order.order_id)
    print(f"- Paketlenen siparişler: {std_order.order_id} ({std_order.status}), {exp_order.order_id} ({exp_order.status})")
    print(f"- Henüz paketlenmemiş sipariş: {corp_order.order_id} ({corp_order.status})")

    # ADIM 3: Yalnızca paketlenmiş siparişler için kargo oluşturma (Modül 3 -> Modül 2)
    print_banner("ADIM 3: PAKETLENMİŞ SİPARİŞLER İÇİN KARGO OLUŞTURMA (MODÜL 3 -> MODÜL 2)")
    shipment_repo = ShipmentRepository()
    shipment_service = ShipmentService(shipment_repo)

    # Paketlenmemiş sipariş için kargo engeli kanıtı
    try:
        shipment_service.create_shipment_for_order(
            order=corp_order,
            shipment_type="locker",
            carrier="Aras Kargo",
            weight_kg=corp_order.total_weight_kg(),
            expected_delivery_date="2026-12-14",
            locker_id="LCK-IST-09",
            pickup_pin="4829",
            compartment_size="large",
        )
    except OrderNotPackedError as err:
        print(f"[KARGO KURALI - YAKALANDI] {err}")

    # Paketlenmiş siparişler için kargo oluşturma
    courier_shp = shipment_service.create_shipment_for_order(
        order=std_order,
        shipment_type="courier",
        carrier="Yurtiçi Kargo",
        weight_kg=std_order.total_weight_kg(),
        expected_delivery_date="2026-12-13",
        courier_name="Ali Kaya",
        requires_signature=True,
    )
    drone_shp = shipment_service.create_shipment_for_order(
        order=exp_order,
        shipment_type="drone",
        carrier="SkyDrop",
        weight_kg=exp_order.total_weight_kg(),
        expected_delivery_date="2026-12-11",
        flight_distance_km=9.5,
        landing_zone="Ankara Teknokent Pisti",
    )

    # Kurumsal sipariş paketlendikten sonra kargoya verilir
    order_service.pack_order(corp_order.order_id)
    locker_shp = shipment_service.create_shipment_for_order(
        order=corp_order,
        shipment_type="locker",
        carrier="Aras Kargo",
        weight_kg=corp_order.total_weight_kg(),
        expected_delivery_date="2026-12-14",
        locker_id="LCK-IST-09",
        pickup_pin="482910",
        compartment_size="large",
    )

    shipment_service.dispatch_shipment(courier_shp.shipment_id, "Çorum Transfer Merkezi")
    shipment_service.dispatch_shipment(drone_shp.shipment_id, "Ankara Drone Üssü")
    shipment_service.mark_delivered(drone_shp.shipment_id, "Ankara Teknokent Pisti", delivered_date="2026-12-10")

    for row in shipment_service.generate_dispatch_instructions():
        print(f"- {row['shipment_id']} ({row['shipment_type']:<15}) | Takip: {row['tracking_no']} | Ücret: {row['cost']:.2f} TL")
        print(f"  Talimat: {row['instruction']}")

    # ADIM 4: Güncel sistem özeti (Depo + Sipariş + Kargo)
    print_banner("ADIM 4: ENTEGRASYON SONRASI GÜNCEL SİSTEM ÖZETİ")
    print("Güncel Depo Stokları:")
    for sku in ("SKU-101", "SKU-201", "SKU-301", "SKU-401"):
        urun = depo_servisi.sku_ile_ara(sku)
        print(f"- {urun.sku} ({urun.ad:<20}) -> Kalan Stok: {urun.miktar} | Durum: {urun.durum}")

    print("\nSipariş Durumları:")
    for order in (std_order, exp_order, corp_order):
        print(f"- {order.order_id} ({order.customer_name:<15}) -> {OrderStatus.label(order.status)}")

    print(f"\nToplam Kargo Maliyeti (Polimorfik): {shipment_service.calculate_total_shipping_cost():.2f} TL")
    carrier_report = shipment_service.generate_carrier_performance_report(reference_date=date(2026, 12, 10))
    print("Taşıyıcı Özeti:", {k: f"toplam={v['total_shipments']}, teslim={v['delivered_count']}" for k, v in carrier_report.items()})
    print("\nEntegrasyon senaryosu hatasız tamamlandı.")


if __name__ == "__main__":
    run_integration_scenario()