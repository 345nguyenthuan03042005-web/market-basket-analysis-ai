from utils.text_utils import normalize_product_name


PRODUCT_LABELS_EN = {
    "Bao Rác": "Trash Bags",
    "Bim Bim": "Chips",
    "Bàn Chải Đánh Răng": "Toothbrush",
    "Bánh Crackers": "Crackers",
    "Bánh Mì": "Bread",
    "Bánh Mì Burger": "Burger Buns",
    "Bánh Mì Hot Dog": "Hot Dog Buns",
    "Bánh Mì Tỏi": "Garlic Bread",
    "Bánh Quy": "Cookies",
    "Bánh Quy Ngọt": "Sweet Cookies",
    "Bánh Thưởng Cho Chó": "Dog Treats",
    "Bát Ăn Thú Cưng": "Pet Bowl",
    "Bơ": "Butter",
    "Bột Bánh": "Cake Mix",
    "Bột Mì": "Flour",
    "Cà Chua": "Tomatoes",
    "Cà Phê": "Coffee",
    "Cánh Gà": "Chicken Wings",
    "Cát Vệ Sinh": "Cat Litter",
    "Chanh": "Lime",
    "Chuối": "Bananas",
    "Cola": "Cola",
    "Coca Cola": "Coca Cola",
    "Cơm": "Rice",
    "Dâu Tây": "Strawberries",
    "Dưa Chuột Muối": "Pickles",
    "Dưa Leo": "Cucumber",
    "Dầu Gội": "Shampoo",
    "Dầu Gội Thú Cưng": "Pet Shampoo",
    "Dầu Xả": "Conditioner",
    "Dầu Ô Liu": "Olive Oil",
    "Giấy Lau": "Paper Towels",
    "Giấy Vệ Sinh": "Toilet Paper",
    "Hạt": "Nuts",
    "Hộp Nước Ép": "Juice Box",
    "Kem": "Ice Cream",
    "Kem Béo": "Creamer",
    "Kem Em Bé": "Baby Cream",
    "Kem Đánh Răng": "Toothpaste",
    "Khăn Khử Khuẩn": "Disinfecting Wipes",
    "Khăn Ướt Em Bé": "Baby Wipes",
    "Khoai Tây Chiên Đông Lạnh": "Frozen Fries",
    "Lược Chải Lông": "Pet Brush",
    "Mì Gói": "Instant Noodles",
    "Mì Gói Ăn Liền": "Ready-to-Eat Noodles",
    "Mì Spaghetti": "Spaghetti",
    "Mì Ý": "Pasta",
    "Miếng Rửa Chén": "Dish Sponge",
    "Mù Tạt": "Mustard",
    "Mật Ong": "Honey",
    "Mứt Trái Cây": "Fruit Jam",
    "Ngũ Cốc": "Cereal",
    "Ngũ Cốc Ăn Sáng": "Breakfast Cereal",
    "Nho": "Grapes",
    "Nước Cam": "Orange Juice",
    "Nước Có Ga": "Sparkling Water",
    "Nước Giặt": "Laundry Detergent",
    "Nước Rửa Chén": "Dish Soap",
    "Nước Rửa Tay": "Hand Soap",
    "Nước Suối": "Bottled Water",
    "Nước Súc Miệng": "Mouthwash",
    "Nước Tăng Lực": "Energy Drink",
    "Nước Tương": "Soy Sauce",
    "Nước Xả": "Fabric Softener",
    "Phô Mai Feta": "Feta Cheese",
    "Phô Mai Lát": "Cheese Slices",
    "Phô Mai Parmesan": "Parmesan Cheese",
    "Phô Mai Viên": "Cheese Bites",
    "Pizza": "Pizza",
    "Rau Củ": "Vegetables",
    "Salad": "Salad",
    "Si Rô Sô Cô La": "Chocolate Syrup",
    "Sô Cô La": "Chocolate",
    "Sốt BBQ": "BBQ Sauce",
    "Sốt Cà Chua": "Tomato Sauce",
    "Sốt Salsa": "Salsa Dip",
    "Sữa": "Milk",
    "Sữa Chua": "Yogurt",
    "Sữa Tắm": "Body Wash",
    "Thanh Sô Cô La": "Chocolate Bar",
    "Thức Ăn Mèo": "Cat Food",
    "Thức Ăn Thú Cưng": "Pet Food",
    "Thịt Burger": "Burger Patty",
    "Thịt Bò Xay": "Ground Beef",
    "Thưởng Cho Thú Cưng": "Pet Treats",
    "Trà": "Tea",
    "Trà Xanh": "Green Tea",
    "Trứng": "Eggs",
    "Tã Em Bé": "Baby Diapers",
    "Táo": "Apples",
    "Tương Cà": "Ketchup",
    "Vết Tẩy": "Stain Remover",
    "Xà Lách": "Lettuce",
    "Xúc Xích": "Sausage",
    "Xúc Xích Nóng": "Hot Dogs",
    "Đá Viên": "Ice Cubes",
    "Đĩa Giấy": "Paper Plates",
    "Đường": "Sugar",
    "Đồ Chơi Mèo": "Cat Toy",
    "Ức Gà": "Chicken Breast",
}
def get_product_label(item, lang):
    normalized = normalize_product_name(item)
    if lang == "en":
        from utils.product_catalog import get_en_label

        return get_en_label(normalized)
    return normalized


def build_product_options(items, lang):
    from utils.product_catalog import build_catalog_map

    catalog_map = build_catalog_map()
    options = []
    for item in items:
        normalized = normalize_product_name(item)
        options.append(
            {
                "value": normalized,
                "label": get_product_label(normalized, lang),
                "image_url": (catalog_map.get(normalized) or {}).get("image_url"),
            }
        )
    return options


def localize_product_names(items, lang):
    return [get_product_label(item, lang) for item in items]


def localize_recommendations(recommendations, lang):
    from utils.product_catalog import build_catalog_map

    catalog_map = build_catalog_map()
    localized = []
    for recommendation in recommendations:
        normalized = normalize_product_name(recommendation["item"])
        localized.append(
            {
                **recommendation,
                "item_label": get_product_label(normalized, lang),
                "image_url": (catalog_map.get(normalized) or {}).get("image_url"),
            }
        )
    return localized
