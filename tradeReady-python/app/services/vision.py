from __future__ import annotations

import base64
import json
import logging
import time

import httpx
from google import genai
from google.genai import types

from app.services.imagen import generate_ad_image
from app.services.prompts import build_prompt_generation_request, detect_category

logger = logging.getLogger(__name__)

import imghdr



# Gemini Vision model fallback sırası (yeni SDK model adları)
_VISION_MODELS = [
    "gemini-2.0-flash",
    "gemini-2.5-flash-preview-05-20",
    "gemini-1.5-flash",
]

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
) -> dict:
    """4 aşamalı görsel analiz ve reklam görseli üretim pipeline'ı."""
    start_time = time.time()

    # ------------------------------------------------------------------ #
    # AŞAMA 1 – Orijinal Görsel Analizi (Gemini Vision)
    # ------------------------------------------------------------------ #
    original_analysis: dict = {}
    detected_product: str = "Ürün"

    try:
        client = genai.Client(api_key=gemini_api_key)
        image_bytes = base64.b64decode(image_base64)

        last_error: Exception | None = None
        for model_name in _VISION_MODELS:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[
                        types.Part.from_bytes(
                            data=image_bytes,
                            mime_type="image/png",
                        ),
                        "Bu ürün görselini analiz et.",
                    ],
                    config=types.GenerateContentConfig(
                        system_instruction=_ANALYSIS_SYSTEM_PROMPT,
                        response_mime_type="application/json",
                    ),
                )
                raw_text = response.text.strip()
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
    # AŞAMA 2 – Arka Plan Temizleme (Remove.bg)
    # ------------------------------------------------------------------ #
    processed_image_base64: str = image_base64
    background_removed: bool = False

    """yeni eklenen"""
    image_bytes = base64.b64decode(processed_image_base64)
    fmt = imghdr.what(None, h=image_bytes) or "png"
    mime_type = f"image/{fmt}"  # "image/png" veya "image/jpeg" otomatik

    try:
        async with httpx.AsyncClient(timeout=30.0) as http_client:
            response = await http_client.post(
                "https://api.remove.bg/v1.0/removebg",
                data={"image_base64": image_base64, "size": "auto"},
                headers={"X-Api-Key": remove_bg_api_key},
            )
        if response.status_code == 200:
            processed_image_base64 = base64.b64encode(response.content).decode("utf-8")
            background_removed = True
            mime_type = "image/png"
            logger.info("Arka plan başarıyla temizlendi.")
        else:
            logger.warning(
                "Remove.bg hata kodu %s – orijinal görsel kullanılacak.",
                response.status_code,
            )
    except Exception as exc:
        logger.warning("Arka plan temizleme başarısız: %s – orijinal görsel kullanılacak.", exc)

    # ------------------------------------------------------------------ #
    # AŞAMA 3 – Gemini ile Dinamik Reklam Promptu Üretimi
    # ------------------------------------------------------------------ #
    detected_category = detect_category(detected_product)

    prompt_request = build_prompt_generation_request(
        detected_product=detected_product,
        category=detected_category,
        background_type=original_analysis.get("background_type", "bilinmiyor"),
        quality_score=original_analysis.get("quality_score", 5.0),
        issues=original_analysis.get("issues", []),
    )

    # Gemini'ye prompt yazdır (aynı model fallback sırası)
    ad_prompt: str = ""
    for model_name in _VISION_MODELS:
        try:
            prompt_client = genai.Client(api_key=gemini_api_key)
            prompt_response = prompt_client.models.generate_content(
                model=model_name,
                contents=prompt_request,
            )
            ad_prompt = prompt_response.text.strip()
            logger.info("Reklam promptu '%s' modeli ile üretildi.", model_name)
            break
        except Exception as prompt_exc:
            logger.warning("Prompt üretimi '%s' başarısız: %s", model_name, prompt_exc)
            continue

    if not ad_prompt:
        # Fallback: basit sabit prompt
        ad_prompt = (
            f"Professional product photography of {detected_product}, "
            f"commercial advertising quality, 8k resolution"
        )
        logger.warning("Tüm modeller başarısız, fallback prompt kullanılıyor.")

    # ------------------------------------------------------------------ #
    # AŞAMA 4 – Reklam Görseli Üretimi (Imagen → Gemini Flash fallback)
    # ------------------------------------------------------------------ #
    generated_ad_image_base64: str = ""
    imagen_error: str = ""

    try:
        generated_ad_image_base64 = generate_ad_image(ad_prompt, imagen_api_key)
        logger.info("Reklam görseli başarıyla üretildi.")
    except Exception as exc:
        imagen_error = str(exc)
        logger.warning("Imagen başarısız (%s), Gemini Flash ile deneniyor…", exc)
        # Fallback: gemini-2.0-flash-exp-image-generation ile görsel üret
        try:
            fallback_client = genai.Client(api_key=imagen_api_key)
            flash_resp = fallback_client.models.generate_content(
                model="gemini-2.5-flash-image",
                contents=[
                    types.Part.from_bytes(
                        data=base64.b64decode(processed_image_base64),  # ← orijinal görsel
                        mime_type=mime_type,
                    ),
                    f"Bu görseldeki ürünü ({detected_product}) profesyonel reklam fotoğrafına dönüştür. "
                    f"Ürünün şekli, rengi ve detayları birebir korunmalı. "
                    f"Beyaz stüdyo arka planı, profesyonel ışıklandırma ekle."
                ],
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE", "TEXT"],
                ),
            )
            generated_ad_image_base64 = ""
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
                logger.info("Gemini Flash image-generation fallback başarılı.")
                imagen_error = ""
            else:
                imagen_error = f"Imagen: {exc} | Gemini Flash: görsel parçası bulunamadı"
        except Exception as fallback_exc:
            imagen_error = f"Imagen: {exc} | Gemini Flash: {fallback_exc}"
            logger.error("Her iki görsel üretim yöntemi de başarısız: %s", imagen_error)

    processing_time_ms = int((time.time() - start_time) * 1000)

    quality_score = float(original_analysis.get("quality_score", 5.0))
    ecommerce_ready = background_removed and quality_score >= 6.0

    result: dict = {
        "original_analysis": original_analysis,
        "processed_image_base64": processed_image_base64,
        "enhanced_analysis": {
            "background_removed": background_removed,
            "ecommerce_ready": ecommerce_ready,
            "final_quality_score": quality_score,
            "remaining_issues": original_analysis.get("issues", []),
        },
        "detected_category": detected_category,
        "ad_prompt_used": ad_prompt,
        "generated_ad_image_base64": generated_ad_image_base64,
        "processing_time_ms": processing_time_ms,
    }
    if imagen_error:
        result["imagen_error"] = imagen_error
    return result
