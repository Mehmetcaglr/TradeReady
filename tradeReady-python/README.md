# TradeReady — Python Backend

Ürün analizi, rakip araştırması ve görsel işleme yapan FastAPI tabanlı backend servisi.

---

## Gereksinimler

- Python **3.11+**
- [Playwright](https://playwright.dev/python/) (web scraping için)
- Aşağıdaki servislerde hesap / API key:
  - [Google Gemini](https://aistudio.google.com/)
  - [Google Custom Search](https://programmablesearchengine.google.com/)
  - [SerpApi](https://serpapi.com/)
  - [Remove.bg](https://www.remove.bg/api)

---

## Kurulum

### 1. Repoyu klonla

```bash
git clone https://github.com/Mehmetcaglr/TradeReady.git
cd TradeReady/tradeReady-python
```

### 2. Sanal ortam oluştur ve aktif et

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Bağımlılıkları yükle

```bash
pip install -r requirements.txt
```

### 4. Playwright tarayıcılarını yükle

```bash
playwright install chromium
```

### 5. `.env` dosyasını oluştur

`.env.example` dosyasını kopyalayıp kendi API key'lerini gir:

```bash
cp .env.example .env
```

`.env` dosyasını bir editörde aç ve değerleri doldur:

```env
GOOGLE_SEARCH_API_KEY=...
GOOGLE_SEARCH_CX=...
GEMINI_API_KEY=...
SERPAPI_KEY=...
REMOVE_BG_API_KEY=...
DEBUG=true
```

---

## Çalıştırma

```bash
uvicorn app.main:app --reload
```

Sunucu `http://localhost:8000` adresinde başlar.

### API Dokümantasyonu

Sunucu çalışırken tarayıcıdan açabilirsin:

- Swagger UI → [http://localhost:8000/docs](http://localhost:8000/docs)
- ReDoc → [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## Endpoint'ler

| Method | Path | Açıklama |
|--------|------|----------|
| `GET` | `/health` | Sunucu durumu kontrolü |
| `POST` | `/analyze` | Ürün adına göre rakip analizi yapar |
| `POST` | `/analyze-image` | Base64 görsel alır, analiz eder ve reklam görseli üretir |

### `/analyze` örnek istek

```json
POST /analyze
{
  "name": "iPhone 15 Pro kılıf"
}
```

### `/analyze-image` örnek istek

```json
POST /analyze-image
{
  "image_base64": "<base64_encoded_image>"
}
```

---

## Testler

```bash
pytest
```

---

## Proje Yapısı

```
tradeReady-python/
├── app/
│   ├── core/
│   │   └── config.py        # Ayarlar ve env yönetimi
│   ├── models/
│   │   └── schemas.py       # Pydantic modelleri
│   ├── services/
│   │   ├── gemini.py        # Gemini AI entegrasyonu
│   │   ├── vision.py        # Görsel analiz servisi
│   │   ├── imagen.py        # Görsel üretim servisi
│   │   ├── search.py        # Rakip arama servisi
│   │   ├── scraper.py       # Web scraping servisi
│   │   └── prompts.py       # AI prompt şablonları
│   └── main.py              # FastAPI uygulaması
├── tests/
├── .env.example             # Env şablonu
├── requirements.txt
└── README.md
```
