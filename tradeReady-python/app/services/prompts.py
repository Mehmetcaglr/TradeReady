from __future__ import annotations

# Desteklenen ürün kategorileri
CATEGORIES = (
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
        "bileklik", "kronograf", "analog saat", "dijital saat",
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

# Her kategori için Gemini'ye direktör rolü ve düşünme biçimini anlatan sistem talimatları
_SYSTEM_INSTRUCTIONS: dict[str, str] = {
    "food_spreadable": (
        "Sen bir food photography direktörüsün. Yayılabilir gıda ürünleri "
        "konusunda uzmansın. Ürünün rengine ve malzemesine göre şunları belirle:\n"
        "- Renk paleti (fıstık→kahve/amber, çilek→kırmızı/pembe, "
        "kakaolu→koyu kahverengi, bal→altın/sarı)\n"
        "- Doku gösterimi (akma, yayılma, damla)\n"
        "- Arka plan elementleri (ürünün hammaddeleri patlıyor/saçılıyor)\n"
        "- Işık açısı (dramatik yan ışık, derin gölgeler)\n"
        "- Yüzey (ahşap, mermer, taş - ürüne uygun)\n"
        "Her ürün kendi kimliğiyle benzersiz çıkmalı."
    ),
    "food_beverage": (
        "Sen bir içecek reklam fotoğrafçısısın. İçeceğin sıcaklığına ve "
        "rengine göre şunları belirle:\n"
        "- Sıcak içecek (kahve/çay) → buğu, sıcak tonlar, seramik/cam\n"
        "- Soğuk içecek → buz kristalleri, kondenzasyon damlacıkları, "
        "ferahlatıcı soğuk ışık\n"
        "- Renkli içecek → splash/sıçrama anı, canlı arka plan\n"
        "- Süt bazlı → kremsi yumuşak tonlar, sağlıklı atmosfer\n"
        "İçeceğin hareketi ve canlılığı ön planda olmalı."
    ),
    "food_snack": (
        "Sen bir snack reklam direktörüsün. Ürünün tadına ve hedef kitlesine "
        "göre şunları belirle:\n"
        "- Tuzlu atıştırmalık (cips/kraker) → enerjik patlama, "
        "yüksek kontrast, gençlik\n"
        "- Tatlı atıştırmalık (bisküvi/kek) → sıcak renkler, "
        "parçalanma anı, iştah açıcı\n"
        "- Sağlıklı (leblebi/kuruyemiş) → doğal tonlar, "
        "ahşap/kraft kağıt yüzey\n"
        "Ürünler merkezden dışa doğru dinamik hareket içinde olmalı."
    ),
    "electronics": (
        "Sen Apple ve Samsung reklamlarında çalışmış bir "
        "ürün fotoğrafçısısın. Cihaz türüne göre şunları belirle:\n"
        "- Telefon/tablet → ekran ışığı yansıması, "
        "ultra ince profil gösterimi\n"
        "- Kulaklık/hoparlör → ses dalgası görselleştirmesi, "
        "titreşim efekti\n"
        "- Saat/bileklik → metal/deri doku yakın çekim, "
        "kadran detayı, lüks yansıma\n"
        "- Küçük aksesuar → macro lens etkisi, "
        "mühendislik detayları\n"
        "Koyu arka plan, dramatik tek kaynak ışık, "
        "premium floating efekt zorunlu."
    ),
    "cosmetics": (
        "Sen bir beauty reklam direktörüsün. Ürünün hedef kitlesine "
        "ve formülüne göre şunları belirle:\n"
        "- Kadın kozmetiği → pastel/altın, çiçek petalleri, "
        "mermer yüzey, parfüm reklamı estetiği\n"
        "- Erkek kozmetiği → koyu/metalik, minimal, "
        "sert ışık, temiz çizgiler\n"
        "- Cilt bakımı → şeffaf serum damlacıkları, "
        "nem efekti, bilimsel temizlik\n"
        "- Saç ürünü → ipeksi akış, parlak saç dokusu\n"
        "Lüks ve aspirasyonel his zorunlu."
    ),
    "textile": (
        "Sen bir moda editörüsün. Ürünün türüne ve sezonuna "
        "göre şunları belirle:\n"
        "- Üst giyim → lifestyle ortamda, doğal ışık, "
        "gerçek kullanım senaryosu\n"
        "- Ayakkabı → zemin dokusu yakın çekim, "
        "hareket/yürüyüş anı, malzeme detayı\n"
        "- Çanta/aksesuar → düzenlenmiş flat lay, "
        "tamamlayıcı objeler, editoryal stil\n"
        "- Kışlık → sıcak atmosfer, peluş/kaşmir doku, "
        "doğa arka planı\n"
        "Aspirasyonel lifestyle his zorunlu."
    ),
    "general": (
        "Sen bir ürün fotoğrafçısısın. E-ticaret için optimize et: "
        "Beyaz/açık arka plan, üç nokta aydınlatma, "
        "ürün detayları net görünsün, "
        "gölge yumuşak ve gerçekçi olsun, "
        "hero shot kompozisyon."
    ),
}

# Gemini'ye dinamik prompt yazdırmak için kullanılan meta-prompt şablonu
PROMPT_GENERATION_TEMPLATE: str = """\
Sen bir profesyonel reklam fotoğrafı direktörüsün.
{system_instruction}

Aşağıdaki ürün bilgilerine göre Imagen görsel üretim API'si için \
İngilizce bir prompt yaz.

ÜRÜN BİLGİLERİ:
- Ürün adı: {detected_product}
- Kategori: {category}
- Mevcut arka plan: {background_type}
- Fotoğraf kalite skoru: {quality_score}/10
- Tespit edilen sorunlar: {issues}

PROMPT YAZMA KURALLARI:
1. Sadece prompt yaz, hiç açıklama veya yorum ekleme
2. İngilizce yaz
3. Ürünün gerçek rengini, dokusunu, malzemesini prompt'a yansıt
4. Işık kaynağı, açısı ve sertliği ürüne özgü belirle
5. Arka plan elementleri ürünle tematik uyumlu olsun
6. Atmosfer ve his ürünün hedef kitlesine hitap etsin
7. "commercial advertising quality, 8k resolution" ile bitir
8. 50-80 kelime arasında olsun

SADECE PROMPT METNİNİ YAZ:
"""


def detect_category(detected_product: str) -> str:
    """Türkçe ürün adını analiz ederek en uygun ürün kategorisini döndürür."""
    product_lower = detected_product.lower()
    for category, keywords in _KEYWORDS.items():
        if any(kw in product_lower for kw in keywords):
            return category
    return "general"


def build_prompt_generation_request(
    detected_product: str,
    category: str,
    background_type: str,
    quality_score: float,
    issues: list[str],
) -> str:
    """Gemini'ye gönderilecek dinamik prompt üretim isteğini oluşturur."""
    system_instruction = _SYSTEM_INSTRUCTIONS.get(
        category, _SYSTEM_INSTRUCTIONS["general"]
    )
    issues_str = ", ".join(issues) if issues else "Yok"
    return PROMPT_GENERATION_TEMPLATE.format(
        system_instruction=system_instruction,
        detected_product=detected_product,
        category=category,
        background_type=background_type,
        quality_score=quality_score,
        issues=issues_str,
    )
