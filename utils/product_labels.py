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

PRODUCT_PART_LABELS_VI = {
    "Ankle": "Tất Cổ Thấp",
    "Belt": "Thắt Lưng",
    "Bikini": "Quần Lót Bikini",
    "Bikini - String": "Quần Lót Bikini Dây",
    "Boxer": "Quan Boxer",
    "Boxer Brief": "Quan Boxer Brief",
    "Boyshort": "Quần Boyshort",
    "Brief": "Quần Lót Brief",
    "Brief - Full Rise": "Quần Brief Cạp Cao",
    "Brief - Mid Rise": "Quần Brief Cạp Vừa",
    "Cami": "Áo Hai Dây",
    "Cap": "Mũ Lưỡi Trai",
    "Capri": "Quần Capri",
    "Cardigan": "Áo Cardigan",
    "Crew": "Tất Cổ Vừa",
    "Crewneck": "Áo Cổ Tròn",
    "Cuff": "Bo Cổ Tay",
    "Cup/Band Sizes": "Cỡ Cúp Và Vòng Ngực",
    "Dress": "Váy",
    "Foot Cover": "Tất Nửa Bàn Chân",
    "Footie": "Tất Hài",
    "Full Zip": "Áo Khóa Kéo Toàn Phần",
    "Headband": "Băng Đô",
    "Henley": "Áo Henley",
    "Hi-Cut": "Quần Lót Cạp Cao",
    "Hipster": "Quần Hipster",
    "Hooded Jacket": "Áo Khoác Có Mũ",
    "Hoodie": "Áo Hoodie",
    "Jacket": "Áo Khoác",
    "Jeans": "Quần Jeans",
    "Jersey": "Áo Jersey",
    "Jogger": "Quần Jogger",
    "Knee High": "Tất Qua Gối",
    "LS Crewneck": "Áo Cổ Tròn Tay Dài",
    "LS V-Neck": "Áo Cổ Chữ V Tay Dài",
    "Leggings": "Quần Leggings",
    "Leggings/Tights": "Quần Leggings/Ôm",
    "Low Cut": "Tất Cổ Rất Thấp",
    "Low Rise Brief": "Quần Brief Cạp Thấp",
    "Mid-Thigh": "Đồ Dài Đến Giữa Đùi",
    "Mockneck": "Áo Cổ Lọ Thấp",
    "Over The Calf": "Tất Qua Bắp Chân",
    "Pajama Bottoms": "Quần Pyjama",
    "Pajama Set": "Bộ Pyjama",
    "Pants": "Quần Dài",
    "Pantyhose": "Quần Tất",
    "Polo": "Áo Polo",
    "Pullover - 1/4 Zip": "Áo Chui Đầu Khóa 1/4",
    "Racerback": "Áo Lưng Đua",
    "SS Crewneck": "Áo Cổ Tròn Tay Ngắn",
    "SS V-Neck": "Áo Cổ Chữ V Tay Ngắn",
    "Set": "Bộ Đồ",
    "Shorts": "Quần Short",
    "Skirt": "Chân Váy",
    "Skort": "Váy Quần",
    "Sleepshirt": "Áo Ngủ",
    "Socks": "Tất",
    "Sports Bra": "Áo Ngực Thể Thao",
    "Strapless": "Áo Không Dây",
    "Swim Top": "Áo Bơi",
    "Swimsuit": "Đồ Bơi",
    "Tank": "Áo Ba Lỗ",
    "Tank/Cami": "Áo Ba Lỗ/Hai Dây",
    "Thigh High": "Tất Qua Đùi",
    "Thigh Slimmer": "Đồ Ôm Đùi",
    "Tights": "Quần Ôm",
    "Toe Cover": "Tất Bọc Mũi Chân",
    "Trouser Socks": "Tất Quần Tây",
    "Trunk": "Quần Trunk",
    "Tunic": "Áo Tunic",
    "Underwire": "Áo Ngực Gọng",
    "Uniforms": "Đồng Phục",
    "Union Suit": "Bộ Liền Thân",
    "V-Neck": "Áo Cổ Chữ V",
    "Visor": "Mũ Nửa Đầu",
    "Windwear": "Áo Chống Gió",
    "Wire-Free": "Áo Ngực Không Gọng",
}


def get_vi_label(item):
    normalized = normalize_product_name(item)

    from utils.product_catalog import get_catalog_entry

    catalog_entry = get_catalog_entry(normalized)
    if catalog_entry and catalog_entry.get("name_vi"):
        return normalize_product_name(catalog_entry["name_vi"])

    if " - " in normalized:
        brand, product_part = normalized.split(" - ", 1)
        translated_part = PRODUCT_PART_LABELS_VI.get(product_part, product_part)
        return f"{brand} - {translated_part}"

    return normalized


def get_product_label(item, lang):
    normalized = normalize_product_name(item)
    if lang == "en":
        from utils.product_catalog import get_en_label

        return get_en_label(normalized)
    return get_vi_label(normalized)


def build_product_options(items, lang):
    from utils.product_catalog import get_product_image

    options = []
    for item in items:
        normalized = normalize_product_name(item)
        options.append(
            {
                "value": normalized,
                "label": get_product_label(normalized, lang),
                "image_url": get_product_image(normalized),
            }
        )
    return options


def localize_product_names(items, lang):
    return [get_product_label(item, lang) for item in items]


def localize_recommendations(recommendations, lang):
    from utils.product_catalog import get_product_image

    localized = []
    for recommendation in recommendations:
        normalized = normalize_product_name(recommendation["item"])
        localized.append(
            {
                **recommendation,
                "item_label": get_product_label(normalized, lang),
                "image_url": get_product_image(normalized),
            }
        )
    return localized
