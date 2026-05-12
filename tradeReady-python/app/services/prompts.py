from __future__ import annotations

# Desteklenen ürün kategorileri
CATEGORIES = (
    "home_decor",
    "jewelry",
    "food_spreadable",
    "food_beverage",
    "food_snack",
    "electronics",
    "cosmetics",
    "textile",
    "general",
)

# Kategori bazlı anahtar kelimeler (Türkçe) — detect_category tarafından kullanılır
_KEYWORDS: dict[str, list[str]] = {
    "home_decor": [
        "mum", "bal mumu", "mumluk", "dekor", "dekorasyon", "vazo",
        "çerçeve", "tablo", "heykel", "biblo", "fener", "kandil",
        "halı", "perde", "yastık", "kırlent", "ayna", "raf",
        "sepet", "saksı", "bitki", "kokulu mum", "aromatik",
    ],
    "jewelry": [
        "takı", "kolye", "bileklik", "bilezik", "yüzük", "küpe",
        "broş", "taç", "diadem", "zincir", "mücevher",
        "altın", "gümüş", "platin", "pırlanta", "elmas",
        "kristal", "swarovski", "inci", "mercan", "akik",
        "kolyeler", "yüzükler", "küpeler", "bileklikler",
    ],
    "food_spreadable": [
        "fıstık", "fındık", "tahin", "reçel", "marmelat", "bal", "pekmez",
        "çikolata", "nutella", "kakaolu", "sürme", "spread", "ezme",
        "tereyağ", "margarin", "yayma",
    ],
    "food_beverage": [
        "içecek", "meyve suyu", "su", "soda", "kola", "limonata", "çay",
        "kahve", "süt", "smoothie", "enerji içeceği", "ayran", "şalgam",
        "boza", "şerbet", "bitki çayı", "drink", "beverage",
    ],
    "food_snack": [
        "cips", "bisküvi", "kraker", "çekirdek", "leblebi", "mısır",
        "gofret", "wafer", "kek", "kurabiye", "pasta", "çikolata bar",
        "bar", "snack", "atıştırmalık", "kuruyemiş", "popcorn",
    ],
    "electronics": [
        "telefon", "bilgisayar", "laptop", "tablet", "kulaklık", "hoparlör",
        "kamera", "elektronik", "şarj", "kablosuz", "akıllı", "smart",
        "tv", "televizyon", "monitör", "klavye", "mouse", "yazıcı",
        "robot", "drone", "oyun", "konsol", "powerbank",
        "saat", "kol saati", "akıllı saat", "smartwatch", "watch",
        "kronograf", "analog saat", "dijital saat",
    ],
    "cosmetics": [
        "parfüm", "krem", "losyon", "serum", "makyaj", "ruj", "fondöten",
        "maskara", "oje", "şampuan", "saç", "cilt", "yüz", "kozmetik",
        "deodorant", "aftershave", "nemlendirici", "güneş kremi", "toner",
    ],
    "textile": [
        "tişört", "gömlek", "pantolon", "elbise", "ceket", "mont",
        "kazak", "hırka", "çorap", "iç çamaşır", "pijama", "şort",
        "etek", "eşofman", "kıyafet", "tekstil", "kumaş", "jean",
        "ayakkabı", "çanta", "kemer", "aksesuar",
    ],
}

# Kategori bazlı sabit edit promptları — kısa ve net
# Model bu promptu alıp görseli EDIT eder, yeniden üretmez
_CATEGORY_EDIT_PROMPTS: dict[str, str] = {
    "home_decor": (
        "Edit only the background and lighting of this product photo. "
        "Keep the product exactly as is — same shape, color, size, decorations. "
        "Replace background with a warm wooden surface, soft ambient candlelight, "
        "cozy home atmosphere. Do not change the product at all."
    ),
    "jewelry": (
        "Edit only the background and lighting of this product photo. "
        "Keep the product exactly as is — same shape, color, stones, metal. "
        "Replace background with black velvet surface, single dramatic spotlight, "
        "luxury jewelry display style. Do not change the product at all."
    ),
    "food_spreadable": (
        "Edit only the background and lighting of this product photo. "
        "Keep the product exactly as is — same shape, color, texture. "
        "Replace background with a rustic wooden surface, warm side lighting, "
        "natural food photography style. Do not change the product at all."
    ),
    "food_beverage": (
        "Edit only the background and lighting of this product photo. "
        "Keep the product exactly as is — same shape, color, label. "
        "Replace background with a clean light surface, soft studio lighting, "
        "refreshing beverage photography style. Do not change the product at all."
    ),
    "food_snack": (
        "Edit only the background and lighting of this product photo. "
        "Keep the product exactly as is — same shape, color, packaging. "
        "Replace background with a clean white or kraft paper surface, "
        "bright even lighting. Do not change the product at all."
    ),
    "electronics": (
        "Edit only the background and lighting of this product photo. "
        "Keep the product exactly as is — same shape, color, design details. "
        "Replace background with a dark gradient surface, single dramatic light source, "
        "premium tech product style. Do not change the product at all."
    ),
    "cosmetics": (
        "Edit only the background and lighting of this product photo. "
        "Keep the product exactly as is — same shape, color, label, packaging. "
        "Replace background with a clean white marble surface, soft diffused lighting, "
        "luxury beauty product style. Do not change the product at all."
    ),
    "textile": (
        "Edit only the background and lighting of this product photo. "
        "Keep the product exactly as is — same shape, color, fabric, design. "
        "Replace background with a clean neutral surface, soft natural lighting, "
        "professional fashion photography style. Do not change the product at all."
    ),
    "general": (
        "Edit only the background and lighting of this product photo. "
        "Keep the product exactly as is — same shape, color, size, all details. "
        "Replace background with a clean white studio background, soft even lighting, "
        "professional e-commerce product photography style. Do not change the product at all."
    ),
}


def detect_category(detected_product: str) -> str:
    """Türkçe ürün adını analiz ederek en uygun ürün kategorisini döndürür."""
    product_lower = detected_product.lower()
    for category, keywords in _KEYWORDS.items():
        if any(kw in product_lower for kw in keywords):
            return category
    return "general"


def get_edit_prompt(category: str, background_preference: str = "") -> str:
    """Kategori ve opsiyonel kullanıcı arka plan tercihine göre edit promptu döndürür."""
    base_prompt = _CATEGORY_EDIT_PROMPTS.get(category, _CATEGORY_EDIT_PROMPTS["general"])
    if background_preference:
        # Kullanıcı özel arka plan tercih ettiyse kategori promptunu override et
        return (
            "Edit only the background and lighting of this product photo. "
            "Keep the product exactly as is — same shape, color, size, all details. "
            f"Replace background with: {background_preference}. "
            "Do not change the product at all."
        )
    return base_prompt