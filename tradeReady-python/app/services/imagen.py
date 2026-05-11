from __future__ import annotations

import base64

from google import genai
from google.genai import types


def generate_ad_image(prompt: str, api_key: str) -> str:
    """Verilen prompt ile Imagen API kullanarak reklam görseli üretir ve base64 PNG string döndürür."""
    client = genai.Client(api_key=api_key)

    try:
        response = client.models.generate_images(
            model="imagen-3.0-generate-002",
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio="1:1",
                safety_filter_level="block_few",
            ),
        )
    except Exception as exc:
        raise ValueError(f"Imagen API görsel üretim hatası: {exc}") from exc

    images = getattr(response, "generated_images", None)
    if not images:
        raise ValueError("Imagen API görsel döndürmedi. Lütfen tekrar deneyin.")

    image_bytes = images[0].image.image_bytes
    if not image_bytes:
        raise ValueError("Imagen API'den alınan görsel verisi okunamadı.")

    return base64.b64encode(image_bytes).decode("utf-8")
