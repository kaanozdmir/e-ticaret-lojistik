import tempfile
from pathlib import Path
from app.modules.module_2.base import OrderBase
from app.modules.module_2.exceptions import OrderError
from app.modules.module_2.models import OrderItem, OrderAddress, OrderStatus
from app.modules.module_2.repository import OrderRepository
from app.modules.module_2.implementations import (
    StandardOrder,
    ExpressOrder,
    CorporateOrder,
    OrderService,
)

# Modül 2 için bağımsız uçtan uca kullanım senaryosunu çalıştıran fonksiyon
def run_demo() -> None:
    print("=== MODÜL 2: SİPARİŞ YÖNETİM MODÜLÜ DEMOSU ===\n")
    OrderBase.reset_created_count()
    repository = OrderRepository()
    service = OrderService(repository)
    report_date = "2026-12-07"

    corum_addr = OrderAddress("Çorum", "Merkez", "Gazi Caddesi No: 42", "19000")
    ankara_addr = OrderAddress("Ankara", "Çankaya", "Atatürk Bulvarı No: 118", "06680")
    istanbul_addr = OrderAddress("İstanbul", "Kadıköy", "Bağdat Caddesi No: 210", "34728")

    std_order = service.create_order(
        order_type="standard",
        customer_name="Ahmet Yılmaz",
        items=[
            OrderItem("SKU-101", "Mekanik Klavye", 1, 1200.0, 1.1),
            OrderItem("SKU-102", "Oyuncu Mousepad", 2, 250.0, 0.4),
        ],
        order_date=report_date,
        delivery_days=3,
        gift_wrap=True,
        address=corum_addr,
    )
    exp_order = service.create_order(
        order_type="express",
        customer_name="Zeynep Kaya",
        items=[
            OrderItem("SKU-201", "Kablosuz Kulaklık", 1, 2400.0, 0.35),
        ],
        order_date=report_date,
        express_fee=150.0,
        priority_level="urgent",
        address=ankara_addr,
    )
    corp_order = service.create_order(
        order_type="corporate",
        customer_name="Mehmet Demir",
        items=[
            OrderItem("SKU-301", "27 İnç Monitör", 12, 6500.0, 4.8),
            OrderItem("SKU-302", "HDMI Kablo", 12, 180.0, 0.2),
        ],
        order_date=report_date,
        corporate_discount=0.15,
        company_name="Anadolu Teknoloji A.Ş.",
        tax_number="3216549870",
        address=istanbul_addr,
    )
    cancel_candidate = service.create_order(
        order_type="standard",
        customer_name="Ahmet Yılmaz",
        items=[OrderItem("SKU-105", "USB Hub", 1, 320.0, 0.2)],
        order_date=report_date,
        delivery_days=4,
    )

    print("1) Oluşturulan Siparişler ve Çok Biçimli Tutar Hesapları:")
    for order in repository.list_all():
        print(f" - {order.order_id} [{order.order_type_name().upper()}]:")
        print(f"   Ara Toplam   : {OrderBase.format_currency(order.total_amount)}")
        print(f"   Nihai Tutar  : {OrderBase.format_currency(order.calculate_final_amount())}")
        print(f"   Teslimat     : {order.get_delivery_summary()}")

    print("\n2) Durum Geçişleri (Onaylama -> Paketleme -> İptal):")
    service.approve_order(std_order.order_id)
    service.pack_order(std_order.order_id)
    service.approve_order(exp_order.order_id)
    service.pack_order(exp_order.order_id)
    service.approve_order(corp_order.order_id)
    service.cancel_order(cancel_candidate.order_id)
    for order in repository.list_all():
        print(f" - {order.order_id}: {OrderStatus.label(order.status)} (Kargoya Hazır: {order.is_ready_for_shipment()})")

    print("\n3) Hata Yönetimi Testleri (Kapsülleme ve Durum Makinesi):")
    try:
        service.cancel_order(std_order.order_id)
    except OrderError as err:
        print(f" - Beklenen durum hatası yakalandı: {err}")
    try:
        exp_order.express_fee = -50
    except OrderError as err:
        print(f" - Beklenen doğrulama hatası yakalandı: {err}")

    print("\n4) Müşteri Filtreleme ve Harcama Özeti:")
    ahmet_orders = service.list_orders_by_customer("Ahmet Yılmaz")
    ahmet_total = service.get_customer_total_spending("Ahmet Yılmaz")
    print(f" - Ahmet Yılmaz sipariş sayısı: {len(ahmet_orders)}, aktif toplam harcama: {OrderBase.format_currency(ahmet_total)}")

    print("\n5) Günlük Sipariş Raporu:")
    report = service.generate_daily_report(report_date)
    print(OrderService.format_daily_report(report))

    print("\n6) JSON Kalıcılık (Kaydetme ve Geri Yükleme):")
    with tempfile.TemporaryDirectory() as tmp_dir:
        json_file = Path(tmp_dir) / "orders_backup.json"
        saved_path = repository.save_to_json(str(json_file))
        restored_repo = OrderRepository()
        loaded, skipped = restored_repo.load_from_json(OrderService.deserialize_order, saved_path)
        print(f" - Kaydedildi ve geri yüklendi: {loaded} kayıt (atlanan: {len(skipped)})")

    print(f"\nToplam üretilen sipariş nesnesi (classmethod): {OrderBase.get_created_count()}")
    print("Desteklenen ekspres öncelikler (staticmethod):", ExpressOrder.supported_priorities())
    print("Kurumsal VKN geçerlilik kontrolü (staticmethod):", CorporateOrder.is_valid_tax_number("3216549870"))

if __name__ == "__main__":
    run_demo()