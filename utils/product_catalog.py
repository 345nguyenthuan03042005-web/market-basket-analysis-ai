import json
import os
from uuid import uuid4

from werkzeug.utils import secure_filename

from config import ALLOWED_IMAGE_EXTENSIONS, DATA_SOURCE, PRODUCT_CATALOG_PATH, PRODUCT_UPLOAD_DIR
from utils.data_loader import MySQLError, is_mysql_available, load_product_catalog_from_db, upsert_product_catalog_in_db
from utils.product_labels import PRODUCT_LABELS_EN
from utils.text_utils import normalize_product_name, repair_mojibake

BRAND_IMAGE_MAP = {
    "Adidas": "uploads/products/brand-adidas.svg",
    "New Balance": "uploads/products/brand-new-balance.svg",
    "Nike": "uploads/products/brand-nike.svg",
    "Under Armour": "uploads/products/brand-under-armour.svg",
    "Silkies": "uploads/products/brand-silkies.svg",
    "Ted Baker": "uploads/products/brand-ted-baker.svg",
    "Puma": "uploads/products/brand-puma.svg",
    "Diadora": "uploads/products/brand-diadora.svg",
}


def ensure_catalog_storage():
    os.makedirs(os.path.dirname(PRODUCT_CATALOG_PATH), exist_ok=True)
    os.makedirs(PRODUCT_UPLOAD_DIR, exist_ok=True)
    if not os.path.exists(PRODUCT_CATALOG_PATH):
        with open(PRODUCT_CATALOG_PATH, "w", encoding="utf-8") as file_obj:
            json.dump([], file_obj, ensure_ascii=False, indent=4)


def get_catalog_source():
    source = str(DATA_SOURCE).strip().lower()
    return source if source in {"csv", "mysql"} else "csv"


def load_product_catalog_from_json():
    ensure_catalog_storage()
    with open(PRODUCT_CATALOG_PATH, encoding="utf-8") as file_obj:
        return json.load(file_obj)


def migrate_json_catalog_to_db():
    json_entries = load_product_catalog_from_json()
    if not json_entries:
        return []

    for entry in json_entries:
        name_vi = str(entry.get("name_vi", "")).strip()
        if not name_vi:
            continue
        upsert_product_catalog_in_db(
            name_vi=name_vi,
            name_en=entry.get("name_en"),
            image_url=entry.get("image_url"),
            created_by=entry.get("created_by"),
        )

    return load_product_catalog_from_db()


def load_product_catalog():
    if get_catalog_source() == "mysql" and is_mysql_available():
        try:
            rows = load_product_catalog_from_db()
            if rows:
                return rows
            migrated_rows = migrate_json_catalog_to_db()
            if migrated_rows:
                return migrated_rows
            return []
        except MySQLError:
            pass

    return load_product_catalog_from_json()


def save_product_catalog(entries):
    ensure_catalog_storage()
    sorted_entries = sorted(entries, key=lambda entry: entry["name_vi"])
    with open(PRODUCT_CATALOG_PATH, "w", encoding="utf-8") as file_obj:
        json.dump(sorted_entries, file_obj, ensure_ascii=False, indent=4)


def is_allowed_image(filename):
    if not filename or "." not in filename:
        return False
    return filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def save_product_image(upload):
    if upload is None or not upload.filename:
        return None
    if not is_allowed_image(upload.filename):
        raise ValueError("invalid_image_extension")

    ensure_catalog_storage()
    original_name = secure_filename(upload.filename)
    extension = original_name.rsplit(".", 1)[1].lower()
    stored_name = f"{uuid4().hex}.{extension}"
    file_path = os.path.join(PRODUCT_UPLOAD_DIR, stored_name)
    upload.save(file_path)
    return f"uploads/products/{stored_name}"


def build_catalog_map():
    catalog_map = {}
    for entry in load_product_catalog():
        key = normalize_product_name(entry.get("name_vi", ""))
        if key:
            catalog_map[key] = entry
    return catalog_map


def get_catalog_entry(product_name):
    key = normalize_product_name(product_name)
    return build_catalog_map().get(key)


def get_en_label(product_name):
    normalized = normalize_product_name(product_name)
    catalog_entry = get_catalog_entry(normalized)
    if catalog_entry and catalog_entry.get("name_en"):
        return repair_mojibake(catalog_entry["name_en"])
    return PRODUCT_LABELS_EN.get(normalized, normalized)


def get_product_image(product_name):
    catalog_entry = get_catalog_entry(product_name)
    if catalog_entry and catalog_entry.get("image_url"):
        return catalog_entry.get("image_url")

    normalized = normalize_product_name(product_name)
    if " - " in normalized:
        brand_name, _ = normalized.split(" - ", 1)
        return BRAND_IMAGE_MAP.get(brand_name)

    return None


def list_catalog_products(model_items):
    catalog_entries = build_catalog_map()
    model_name_set = {normalize_product_name(item) for item in model_items if str(item).strip()}
    names = set(model_name_set)
    names.update(catalog_entries.keys())

    products = []
    for name in sorted(names):
        entry = catalog_entries.get(name, {})
        products.append(
            {
                "name_vi": name,
                "name_en": repair_mojibake(entry.get("name_en")) or PRODUCT_LABELS_EN.get(name, name),
                "image_url": get_product_image(name),
                "in_model": name in model_name_set,
            }
        )
    return products


def upsert_catalog_product(name_vi, name_en=None, image_url=None, created_by=None):
    normalized_name_vi = normalize_product_name(name_vi)
    normalized_name_en = repair_mojibake(name_en) if name_en else get_en_label(normalized_name_vi)

    if get_catalog_source() == "mysql" and is_mysql_available():
        try:
            upsert_product_catalog_in_db(
                name_vi=normalized_name_vi,
                name_en=normalized_name_en,
                image_url=image_url,
                created_by=created_by,
            )
            return
        except MySQLError:
            pass

    entries = load_product_catalog()
    updated = False
    for entry in entries:
        if normalize_product_name(entry.get("name_vi", "")) == normalized_name_vi:
            entry["name_vi"] = normalized_name_vi
            entry["name_en"] = normalized_name_en
            if image_url:
                entry["image_url"] = image_url
            updated = True
            break

    if not updated:
        entries.append(
            {
                "name_vi": normalized_name_vi,
                "name_en": normalized_name_en,
                "image_url": image_url,
            }
        )

    save_product_catalog(entries)
