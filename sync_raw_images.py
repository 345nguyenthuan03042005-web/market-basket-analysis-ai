import argparse
import csv
import json
import re
import shutil
import unicodedata
from pathlib import Path

from config import PRODUCT_CATALOG_PATH, PRODUCT_UPLOAD_DIR, RAW_PRODUCT_IMAGE_DIR, get_data_path
from utils.product_labels import PRODUCT_LABELS_EN
from utils.text_utils import normalize_product_name


RAW_IMAGE_ALIASES = {
    "banh-mi-hamburger": "Bánh Mì Burger",
    "banh-quy-crackers": "Bánh Crackers",
    "banh-thuong-cho-dog": "Bánh Thưởng Cho Chó",
    "botbanh": "Bột Bánh",
    "cf": "Cà Phê",
    "coca": "Coca Cola",
    "da-vien": "Đá Viên",
    "dau-goi-cho-cho": "Dầu Gội Thú Cưng",
    "dia-giay": "Đĩa Giấy",
    "do-choi-meo": "Đồ Chơi Mèo",
    "dua-leo-muoi-chua-ngot": "Dưa Chuột Muối",
    "giay-vs": "Giấy Vệ Sinh",
    "hop-nc-ep": "Hộp Nước Ép",
    "khoai-tay-dong-lanh": "Khoai Tây Chiên Đông Lạnh",
    "milk": "Sữa",
    "mu-tac": "Mù Tạt",
    "muc-trai-cay": "Mứt Trái Cây",
    "nc-co-ga": "Nước Có Ga",
    "nc-giat": "Nước Giặt",
    "nc-rua-chen": "Nước Rửa Chén",
    "nc-suoi": "Nước Suối",
    "nc-tang-luc": "Nước Tăng Lực",
    "nc-xa": "Nước Xả",
    "nccam": "Nước Cam",
    "si-ro-scl": "Si Rô Sô Cô La",
    "socola": "Sô Cô La",
    "sugar": "Đường",
    "traxanh": "Trà Xanh",
}

TARGET_SLUG_OVERRIDES = {
    "Đá Viên": "da-vien",
    "Đĩa Giấy": "dia-giay",
    "Đường": "duong",
    "Đồ Chơi Mèo": "do-choi-meo",
    "Khoai Tây Chiên Đông Lạnh": "khoai-tay-chien-dong-lanh",
}


def slugify(text):
    text = normalize_product_name(text)
    text = text.replace("Đ", "D").replace("đ", "d")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")


def canonical_slug(product_name):
    normalized = normalize_product_name(product_name)
    return TARGET_SLUG_OVERRIDES.get(normalized, slugify(normalized))


def load_products(csv_path):
    products = set()
    with open(csv_path, encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            for item in str(row.get("items", "")).split(","):
                normalized = normalize_product_name(item)
                if normalized:
                    products.add(normalized)
    return sorted(products)


def build_image_map(products, raw_dir):
    product_lookup = {canonical_slug(product): product for product in products}
    image_map = {}

    for path in sorted(raw_dir.glob("*.*")):
        direct_key = slugify(path.stem.replace("_", " ").replace("-", " "))
        raw_key = slugify(path.stem.replace("_", "-"))
        product_name = product_lookup.get(direct_key)

        if not product_name:
            alias_name = RAW_IMAGE_ALIASES.get(raw_key) or RAW_IMAGE_ALIASES.get(direct_key)
            if alias_name:
                product_name = normalize_product_name(alias_name)

        if product_name in product_lookup.values() and product_name not in image_map:
            image_map[product_name] = path

    return image_map


def load_existing_catalog(catalog_path):
    if not catalog_path.exists():
        return []
    with open(catalog_path, encoding="utf-8") as file_obj:
        return json.load(file_obj)


def cleanup_old_generated_files(existing_catalog, upload_dir, keep_names):
    for entry in existing_catalog:
        image_url = str(entry.get("image_url") or "").strip()
        if not image_url.startswith("uploads/products/"):
            continue
        file_name = Path(image_url).name
        if file_name in keep_names:
            continue
        old_path = upload_dir / file_name
        if old_path.exists():
            old_path.unlink()


def sync_images(csv_path):
    project_root = Path(__file__).resolve().parent
    raw_dir = project_root / RAW_PRODUCT_IMAGE_DIR
    upload_dir = project_root / PRODUCT_UPLOAD_DIR
    catalog_path = project_root / PRODUCT_CATALOG_PATH
    missing_path = project_root / "data" / "missing_product_images.txt"

    products = load_products(csv_path)
    image_map = build_image_map(products, raw_dir)

    upload_dir.mkdir(parents=True, exist_ok=True)

    entries = []
    keep_names = set()
    for product in products:
        image_url = None
        raw_image_path = image_map.get(product)
        if raw_image_path:
            target_name = f"{canonical_slug(product)}{raw_image_path.suffix.lower()}"
            shutil.copy2(raw_image_path, upload_dir / target_name)
            image_url = f"uploads/products/{target_name}"
            keep_names.add(target_name)

        entries.append(
            {
                "name_vi": product,
                "name_en": PRODUCT_LABELS_EN.get(product, product),
                "image_url": image_url,
            }
        )

    cleanup_old_generated_files(load_existing_catalog(catalog_path), upload_dir, keep_names)

    with open(catalog_path, "w", encoding="utf-8") as file_obj:
        json.dump(entries, file_obj, ensure_ascii=False, indent=4)

    missing_products = [entry["name_vi"] for entry in entries if not entry["image_url"]]
    with open(missing_path, "w", encoding="utf-8") as file_obj:
        file_obj.write("\n".join(missing_products))

    print(f"CSV source: {csv_path}")
    print(f"Raw image dir: {raw_dir}")
    print(f"Catalog entries: {len(entries)}")
    print(f"Mapped images: {len(entries) - len(missing_products)}")
    print(f"Missing images: {len(missing_products)}")
    if missing_products:
        print("Missing sample:")
        for product in missing_products[:12]:
            print(f"  {product}")


def main():
    parser = argparse.ArgumentParser(description="Sync raw product images into the web uploads directory.")
    parser.add_argument(
        "--csv",
        default=get_data_path(),
        help="Path to the transaction CSV file to align product images with.",
    )
    args = parser.parse_args()
    sync_images(args.csv)


if __name__ == "__main__":
    main()
