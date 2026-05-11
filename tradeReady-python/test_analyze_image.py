"""
/analyze-image endpoint'ini test eder.
Kullanım:
    python test_analyze_image.py                  # örnek PNG üretir ve gönderir
    python test_analyze_image.py resim.jpg        # dosyadan okur
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import sys

import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s [%(name)s] %(message)s",
)

BASE_URL = "http://localhost:8000"


def _make_dummy_image_b64() -> str:
    """Hızlı test için 1x1 sarı piksel PNG (Remove.bg ve Vision için yeterli)."""
    # 1x1 sarı piksel PNG (binary, hardcoded)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00"
        b"\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8"
        b"\xff\xc0\x00\x00\x00\x03\x00\x01 \x9d\xc5\x9d\x00\x00\x00\x00IEND"
        b"\xaeB`\x82"
    )
    return base64.b64encode(png_bytes).decode()


def _load_image_b64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


async def test_health() -> bool:
    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10) as client:
        r = await client.get("/health")
        ok = r.status_code == 200
        print(f"[health] {r.status_code} → {'OK' if ok else 'FAIL'}")
        return ok


async def test_analyze_image(image_b64: str) -> None:
    payload = {"image_base64": image_b64}
    print("\n[analyze-image] İstek gönderiliyor...")

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=120) as client:
        r = await client.post("/analyze-image", json=payload)

    print(f"[analyze-image] HTTP {r.status_code}")

    if r.status_code != 200:
        print("HATA DETAYI:", r.text[:500])
        return

    data = r.json()

    # Özet çıktı
    oa = data.get("original_analysis", {})
    ea = data.get("enhanced_analysis", {})

    print("\n── Orijinal Analiz ──────────────────────────")
    print(f"  Tespit edilen ürün  : {oa.get('detected_product')}")
    print(f"  Arka plan türü      : {oa.get('background_type')}")
    print(f"  Kalite skoru        : {oa.get('quality_score')}")
    print(f"  Işık kalitesi       : {oa.get('lighting_quality')}")
    print(f"  Sorunlar            : {oa.get('issues')}")
    print(f"  Öneriler            : {oa.get('improvement_suggestions')}")

    print("\n── Geliştirilmiş Analiz ─────────────────────")
    print(f"  Arka plan temizlendi: {ea.get('background_removed')}")
    print(f"  E-ticaret hazır     : {ea.get('ecommerce_ready')}")
    print(f"  Final kalite skoru  : {ea.get('final_quality_score')}")
    print(f"  Kalan sorunlar      : {ea.get('remaining_issues')}")

    print("\n── Reklam Üretimi ───────────────────────────")
    print(f"  Tespit edilen kategori : {data.get('detected_category')}")
    print(f"  Kullanılan prompt      : {data.get('ad_prompt_used', '')[:100]}...")
    ad_img = data.get("generated_ad_image_base64", "")
    print(f"  Reklam görseli üretildi: {'Evet' if ad_img else 'Hayır'}")
    if ad_img:
        out_file = "generated_ad.png"
        with open(out_file, "wb") as f:
            f.write(base64.b64decode(ad_img))
        print(f"  Dosyaya kaydedildi     : {out_file}")

    proc_img = data.get("processed_image_base64", "")
    if proc_img:
        with open("processed_image.png", "wb") as f:
            f.write(base64.b64decode(proc_img))
        print("\n  İşlenmiş görsel        : processed_image.png")

    print(f"\n  İşlem süresi           : {data.get('processing_time_ms')} ms")

    if data.get("imagen_error"):
        print(f"\n[UYARI] Görsel üretim hatası: {data['imagen_error']}")


async def main() -> None:
    healthy = await test_health()
    if not healthy:
        print("Sunucu ayakta değil. `uvicorn app.main:app --reload` ile başlat.")
        return

    if len(sys.argv) > 1:
        image_b64 = _load_image_b64(sys.argv[1])
        print(f"Görsel yüklendi: {sys.argv[1]}")
    else:
        image_b64 = _make_dummy_image_b64()
        print("Örnek (dummy) görsel kullanılıyor.")

    await test_analyze_image(image_b64)


if __name__ == "__main__":
    asyncio.run(main())
