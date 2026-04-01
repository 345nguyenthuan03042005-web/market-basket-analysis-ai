import json
import os

# Thu muc chua cac file du lieu CSV.
DATA_DIR = "data"
# File JSON dung de luu dataset dang duoc chon tren giao dien.
DATASET_STATE_PATH = os.path.join(DATA_DIR, "active_dataset.json")
# Danh sach dataset uu tien hien thi trong cau hinh/demo.
AVAILABLE_CSV_FILES = [
    "transactions_online_retailer.csv",
    "transactions.csv",
]
# Dataset mac dinh neu chua chon tren giao dien.
ACTIVE_CSV_FILE = "transactions_online_retailer.csv"
# Demo chi chay 1 file CSV tai mot thoi diem theo config.py.
LOCK_ACTIVE_CSV_TO_CONFIG = True


def list_available_csv_files():
    configured = [name for name in AVAILABLE_CSV_FILES if name.lower().endswith(".csv")]

    discovered = []
    if os.path.isdir(DATA_DIR):
        discovered = sorted(
            name
            for name in os.listdir(DATA_DIR)
            if name.lower().endswith(".csv") and os.path.isfile(os.path.join(DATA_DIR, name))
        )

    merged = []
    for name in configured + discovered:
        if name not in merged:
            merged.append(name)
    return merged


def get_active_csv_file():
    available = list_available_csv_files()

    if LOCK_ACTIVE_CSV_TO_CONFIG:
        if ACTIVE_CSV_FILE in available:
            return ACTIVE_CSV_FILE
        raise ValueError(f"ACTIVE_CSV_FILE must be one of: {available}")

    if os.path.exists(DATASET_STATE_PATH):
        try:
            with open(DATASET_STATE_PATH, encoding="utf-8") as file_obj:
                payload = json.load(file_obj)
            selected = str(payload.get("active_csv_file", "")).strip()
            if selected in available:
                return selected
        except (OSError, ValueError, TypeError):
            pass

    if ACTIVE_CSV_FILE in available:
        return ACTIVE_CSV_FILE

    if available:
        return available[0]

    raise ValueError("No CSV datasets were found in the data directory.")


def set_active_csv_file(filename):
    filename = str(filename).strip()
    available = list_available_csv_files()
    if LOCK_ACTIVE_CSV_TO_CONFIG:
        if ACTIVE_CSV_FILE not in available:
            raise ValueError(f"ACTIVE_CSV_FILE must be one of: {available}")
        return ACTIVE_CSV_FILE
    if filename not in available:
        raise ValueError(f"ACTIVE_CSV_FILE must be one of: {available}")

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DATASET_STATE_PATH, "w", encoding="utf-8") as file_obj:
        json.dump({"active_csv_file": filename}, file_obj, indent=4, ensure_ascii=False)

    return filename


def get_data_path():
    return os.path.join(DATA_DIR, get_active_csv_file())


# Duong dan du lieu hien tai. Neu doi dataset trong giao dien, hay dung get_data_path().
DATA_PATH = get_data_path()
RULES_PATH = "model/rules.pkl"
FP_RULES_PATH = "model/fp_rules.pkl"
ITEMS_PATH = "model/all_items.pkl"
BASKET_COLUMNS_PATH = "model/basket_columns.pkl"
KMEANS_MODEL_PATH = "model/kmeans_model.pkl"
DECISION_TREES_PATH = "model/decision_trees.pkl"
METADATA_PATH = "model/metadata.json"
PRODUCT_CATALOG_PATH = "data/product_catalog.json"
# Thu muc chua anh goc de doi chieu, doi ten, va dong bo vao thu muc web.
RAW_PRODUCT_IMAGE_DIR = "assets/raw_products"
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

MIN_SUPPORT = 0.002
MIN_CONFIDENCE = 0.2
TOP_N = 5
USE_FALLBACK_RECOMMENDATIONS = True
KMEANS_CLUSTERS = 3
DECISION_TREE_MAX_DEPTH = 4
DECISION_TREE_TARGET_LIMIT = 20
