from __future__ import annotations

import base64

from google import genai
from google.genai import types


_IMAGEN_MODELS = [
    "imagen-4.0-generate-001",
    "imagen-4.0-fast-generate-001",
]


def generate_ad_image(prompt: str, api_key: str) -> str:
    client = genai.Client(api_key=api_key)

    try:
        response = client.models.generate_images(
            model="imagen-4.0-generate-001",
            prompt=prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio="1:1",
                safety_filter_level="block_low_and_above",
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
