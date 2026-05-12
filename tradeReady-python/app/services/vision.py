from __future__ import annotations

import base64
import imghdr
import json
import logging
import re
import time

from google import genai
from google.genai import types

from app.services.prompts import detect_category, get_edit_prompt

logger = logging.getLogger(__name__)

# Gemini Vision model fallback sırası
_VISION_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
]

# Görsel düzenleme modeli
_IMAGE_EDIT_MODEL = "gemini-2.5-flash-image"

_ANALYSIS_SYSTEM_PROMPT = """\
Sen bir ürün görsel analiz uzmanısın. Sana verilen görseldeki ürünü analiz et ve 
YALNIZCA aşağıdaki JSON formatında yanıt ver, başka hiçbir şey ekleme:

{
  "detected_product": "Türkçe ürün adı",
  "background_type": "arka plan türü",
  "quality_score": 7.5,
  "lighting_quality": "poor|fair|good|excellent",
  "issues": ["sorun1", "sorun2"],
  "improvement_suggestions": ["öneri1", "öneri2"]
}
"""


async def analyze_and_generate(
    image_base64: str,
    gemini_api_key: str,
    remove_bg_api_key: str,
    imagen_api_key: str,
    background_preference: str = "",
) -> dict:
    """3 aşamalı görsel analiz ve reklam görseli üretim pipeline'ı."""
    start_time = time.time()

    # Orijinal görselin mime_type'ını en başta tespit et
    original_image_bytes = base64.b64decode(image_base64)
    original_fmt = imghdr.what(None, h=original_image_bytes) or "png"
    original_mime_type = f"image/{original_fmt}"

    # ------------------------------------------------------------------ #
    # AŞAMA 1 – Orijinal Görsel Analizi (Gemini Vision)
    # ------------------------------------------------------------------ #
    original_analysis: dict = {}
    detected_product: str = "Ürün"

    try:
        client = genai.Client(api_key=gemini_api_key)

        last_error: Exception | None = None
        for model_name in _VISION_MODELS:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[
                        types.Content(
                            role="user",
                            parts=[
                                types.Part.from_bytes(
                                    data=original_image_bytes,
                                    mime_type=original_mime_type,
                                ),
                                types.Part.from_text(text="Bu ürün görselini analiz et."),
                            ],
                        )
                    ],
                    config=types.GenerateContentConfig(
                        system_instruction=_ANALYSIS_SYSTEM_PROMPT,
                    ),
                )
                raw_text = response.text.strip()
                raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text)
                raw_text = re.sub(r"\s*```$", "", raw_text)
                start = raw_text.find("{")
                end = raw_text.rfind("}")
                if start != -1 and end > start:
                    raw_text = raw_text[start: end + 1]
                original_analysis = json.loads(raw_text)
                detected_product = original_analysis.get("detected_product", "Ürün")
                last_error = None
                break
            except Exception as exc:
                last_error = exc
                logger.warning("Gemini modeli %s başarısız: %s", model_name, exc)

        if last_error and not original_analysis:
            logger.error("Tüm Gemini modelleri başarısız oldu: %s", last_error)
            original_analysis = {
                "detected_product": "Ürün",
                "background_type": "bilinmiyor",
                "quality_score": 5.0,
                "lighting_quality": "fair",
                "issues": [],
                "improvement_suggestions": [],
            }
    except Exception as exc:
        logger.error("Aşama 1 genel hata: %s", exc)
        original_analysis = {
            "detected_product": "Ürün",
            "background_type": "bilinmiyor",
            "quality_score": 5.0,
            "lighting_quality": "fair",
            "issues": [],
            "improvement_suggestions": [],
        }

    # ------------------------------------------------------------------ #
    # AŞAMA 2 – Kategori tespiti ve edit promptu seç
    # ------------------------------------------------------------------ #
    detected_category = detect_category(detected_product)
    edit_prompt = get_edit_prompt(detected_category, background_preference)
    logger.info("Kategori: %s | Edit prompt seçildi.", detected_category)

    # ------------------------------------------------------------------ #
    # AŞAMA 3 – Görsel Düzenleme (gemini-2.5-flash-image)
    # ------------------------------------------------------------------ #
    generated_ad_image_base64: str = ""
    edit_error: str = ""

    try:
        edit_client = genai.Client(api_key=imagen_api_key)
        flash_resp = edit_client.models.generate_content(
            model=_IMAGE_EDIT_MODEL,
            contents=[
                types.Part.from_bytes(
                    data=original_image_bytes,
                    mime_type=original_mime_type,
                ),
                edit_prompt,
            ],
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            ),
        )

        for part in flash_resp.candidates[0].content.parts:
            inline = getattr(part, "inline_data", None)
            if inline and getattr(inline, "data", None):
                raw_bytes = inline.data
                if isinstance(raw_bytes, (bytes, bytearray)):
                    generated_ad_image_base64 = base64.b64encode(raw_bytes).decode()
                else:
                    generated_ad_image_base64 = str(raw_bytes)
                break

        if generated_ad_image_base64:
            logger.info("Görsel düzenleme başarılı.")
        else:
            edit_error = "Görsel parçası bulunamadı."
            logger.warning(edit_error)

    except Exception as exc:
        edit_error = str(exc)
        logger.error("Görsel düzenleme başarısız: %s", exc)

    processing_time_ms = int((time.time() - start_time) * 1000)
    quality_score = float(original_analysis.get("quality_score", 5.0))

    result: dict = {
        "original_analysis": original_analysis,
        "enhanced_analysis": {
            "background_removed": False,
            "ecommerce_ready": quality_score >= 6.0,
            "final_quality_score": quality_score,
            "remaining_issues": original_analysis.get("issues", []),
        },
        "detected_category": detected_category,
        "ad_prompt_used": edit_prompt,
        "generated_ad_image_base64": generated_ad_image_base64,
        "processing_time_ms": processing_time_ms,
    }
    if edit_error:
        result["imagen_error"] = edit_error
    return result
