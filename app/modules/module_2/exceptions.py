# Sipariş modülündeki tüm özel istisnaların temel sınıfı
class OrderError(Exception):
    # Temel sipariş hatasını mesaj ve hata koduyla başlatır
    def __init__(self, message: str, error_code: str = "ORDER_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(f"[{error_code}] {message}")

# Geçersiz sipariş alanı veya doğrulama hatasında fırlatılır
class OrderValidationError(OrderError):
    # Hatalı alan bilgisiyle doğrulama istisnası oluşturur
    def __init__(self, message: str, field_name: str = "unknown"):
        self.field_name = field_name
        super().__init__(f"{field_name}: {message}", "VALIDATION_ERROR")

# İstenen kimlikte sipariş bulunamadığında fırlatılır
class OrderNotFoundError(OrderError):
    # Bulunamayan sipariş kimliğini içeren hata oluşturur
    def __init__(self, order_id: str):
        self.order_id = order_id
        super().__init__(f"Sipariş bulunamadı: {order_id}", "ORDER_NOT_FOUND")

# Siparişin mevcut durumundan geçersiz bir duruma geçişte fırlatılır
class InvalidOrderStateError(OrderError):
    # Mevcut ve hedef durum bilgisiyle durum geçiş hatası oluşturur
    def __init__(self, order_id: str, current_status: str, target_status: str):
        self.order_id = order_id
        self.current_status = current_status
        self.target_status = target_status
        msg = f"{order_id} siparişi '{current_status}' durumundan '{target_status}' durumuna geçemez"
        super().__init__(msg, "INVALID_STATE")

# Sipariş onayında depo stoğu yetersiz kaldığında fırlatılır
class InsufficientStockError(OrderError):
    # Eksik ürün SKU, istenen ve mevcut stok bilgisiyle hata oluşturur
    def __init__(self, sku: str, requested: int, available: int):
        self.sku = sku
        self.requested = requested
        self.available = available
        msg = f"Yetersiz stok ({sku}): istenen={requested}, mevcut={available}"
        super().__init__(msg, "INSUFFICIENT_STOCK")

# Depolama veya JSON okuma/yazma hatalarında fırlatılır
class OrderStorageError(OrderError):
    # dosya yolu ve detay bilgisiyle depolama hatası oluşturur
    def __init__(self, message: str, file_path: str = ""):
        self.file_path = file_path
        detail = f"{message} ({file_path})" if file_path else message
        super().__init__(detail, "STORAGE_ERROR")