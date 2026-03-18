DATA_PATH = "data/transactions.csv"
RULES_PATH = "model/rules.pkl"
ITEMS_PATH = "model/all_items.pkl"
METADATA_PATH = "model/metadata.json"
PRODUCT_CATALOG_PATH = "data/product_catalog.json"
PRODUCT_UPLOAD_DIR = "static/uploads/products"
DATA_SOURCE = "csv"

SECRET_KEY = "market-basket-ai-secret-key"
ADMIN_EMAILS = ["admin@mba.local", "admin@gmail.com", "345nguyenthuan03042005@gmail.com"]
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
ADMIN_SEED_USERS = [
    {
        "full_name": "Be Thuan",
        "email": "345nguyenthuan03042005@gmail.com",
        "password": "123",
        "is_admin": True,
    }
]

DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = "123456"
DB_NAME = "mba"
DB_CONNECT_TIMEOUT = 5

MIN_SUPPORT = 0.08
MIN_CONFIDENCE = 0.35
TOP_N = 5
USE_FALLBACK_RECOMMENDATIONS = False
