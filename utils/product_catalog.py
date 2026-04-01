import json
import os
import re
import unicodedata
from uuid import uuid4

from werkzeug.utils import secure_filename

from config import ALLOWED_IMAGE_EXTENSIONS, DATA_SOURCE, PRODUCT_CATALOG_PATH, PRODUCT_UPLOAD_DIR
from utils.data_loader import MySQLError, is_mysql_available, load_product_catalog_from_db, upsert_product_catalog_in_db
from utils.product_labels import PRODUCT_LABELS_EN, PRODUCT_PART_LABELS_VI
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

LOCAL_IMAGE_MAP_CACHE = {
    "dir_mtime": None,
    "images": {},
}

VIETNAMESE_ASCII_TRANSLATION = str.maketrans(
    {
        chr(272): "D",
        chr(273): "d",
    }
)

PRODUCT_IMAGE_ALIASES = {
    "Pullover - 1/4 Zip": ["AoChuiDauKhoa1phan4"],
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


def slugify_product_name(value):
    normalized = normalize_product_name(value)
    ascii_text = (
        unicodedata.normalize("NFKD", normalized.translate(VIETNAMESE_ASCII_TRANSLATION))
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug


def compact_product_name(value):
    return re.sub(r"[^a-z0-9]+", "", slugify_product_name(value))


def build_lookup_keys(value):
    slug = slugify_product_name(value)
    compact = compact_product_name(value)

    keys = []
    if slug:
        keys.append(slug)
    if compact and compact not in keys:
        keys.append(compact)
    return keys


def build_product_image_lookup_keys(product_name):
    normalized = normalize_product_name(product_name)
    keys = build_lookup_keys(normalized)

    if " - " not in normalized:
        return keys

    brand_name, product_part = normalized.split(" - ", 1)
    translated_part = repair_mojibake(PRODUCT_PART_LABELS_VI.get(product_part, ""))
    if translated_part:
        for value in (translated_part, f"{brand_name} {translated_part}"):
            for key in build_lookup_keys(value):
                if key not in keys:
                    keys.append(key)

    for alias in PRODUCT_IMAGE_ALIASES.get(product_part, []):
        for value in (alias, f"{brand_name} {alias}"):
            for key in build_lookup_keys(value):
                if key not in keys:
                    keys.append(key)

    return keys


def get_upload_dir_signature():
    signatures = []
    for dir_path, _, filenames in os.walk(PRODUCT_UPLOAD_DIR):
        try:
            dir_mtime = os.path.getmtime(dir_path)
        except OSError:
            dir_mtime = None
        signatures.append((dir_path, dir_mtime, len(filenames)))
    return tuple(signatures)


def build_local_image_map():
    ensure_catalog_storage()
    try:
        dir_signature = get_upload_dir_signature()
    except OSError:
        return {}

    if LOCAL_IMAGE_MAP_CACHE["dir_mtime"] == dir_signature:
        return LOCAL_IMAGE_MAP_CACHE["images"]

    image_map = {}
    for dir_path, _, filenames in os.walk(PRODUCT_UPLOAD_DIR):
        for filename in filenames:
            file_path = os.path.join(dir_path, filename)
            if not os.path.isfile(file_path):
                continue

            lower_name = filename.lower()
            if "." not in lower_name:
                continue

            relative_path = os.path.relpath(file_path, PRODUCT_UPLOAD_DIR).replace("\\", "/")
            slug_parts = []
            name_part = lower_name
            while "." in name_part:
                name_part, extension = name_part.rsplit(".", 1)
                if extension in ALLOWED_IMAGE_EXTENSIONS or extension == "svg":
                    if name_part:
                        slug_parts.append(name_part)
                    continue
                break

            candidate_values = [part for part in slug_parts if part]
            if name_part and name_part not in candidate_values:
                candidate_values.append(name_part)

            for value in candidate_values:
                for key in build_lookup_keys(value):
                    image_map.setdefault(key, f"uploads/products/{relative_path}")

    LOCAL_IMAGE_MAP_CACHE["dir_mtime"] = dir_signature
    LOCAL_IMAGE_MAP_CACHE["images"] = image_map
    return image_map


def find_local_product_image(product_name):
    image_map = build_local_image_map()
    for key in build_product_image_lookup_keys(product_name):
        if key in image_map:
            return image_map[key]
    return None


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

    local_image = find_local_product_image(product_name)
    if local_image:
        return local_image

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
