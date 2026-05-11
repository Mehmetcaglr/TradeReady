from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import google.generativeai as genai

from app.core.config import get_settings
from app.models.schemas import AnalysisReport, ProductInput

logger = logging.getLogger(__name__)


def _build_prompt(product: ProductInput, search_results: list[dict[str, Any]]) -> str:
    payload = {
        "product": product.model_dump(mode="json"),
        "search_results": search_results,
    }

    return (
        "Sen bir e-ticaret pazar analisti yapay zekasısın.\n"
        "Kullanıcının ürününü rakip ürünlerle karşılaştır ve analiz et.\n"
        "ÖNEMLI KURALLAR:\n"
        "1. Yanıtını YALNIZCA geçerli JSON olarak ver, başka hiçbir şey yazma.\n"
        "2. Markdown kod bloğu (``` veya ```json) KULLANMA.\n"
        "3. JSON dışında hiçbir açıklama, başlık veya metin ekleme.\n"
        "4. Tüm Türkçe alanları Türkçe yaz (reasoning, demand_reasoning, "
        "target_audience, user_product_rank, differentiators, description, opportunity_areas).\n"
        "5. Fiyatları Türk Lirası (TL) cinsinden float sayı olarak ver.\n\n"
        "Döndürmen gereken JSON şeması (tam olarak bu yapıya uy):\n"
        "{\n"
        '  "competitors": [\n'
        "    {\n"
        '      "platform": "string",\n'
        '      "title": "string",\n'
        '      "price": "string veya null",\n'
        '      "url": "string"\n'
        "    }\n"
        "  ],\n"
        '  "market_saturation": "low|medium|high",\n'
        '  "risk_score": 1-10 (sayı),\n'
        '  "recommendation": "sell|hold|avoid",\n'
        '  "reasoning": "string (TÜRKÇE)",\n'
        '  "price_analysis": {\n'
        '    "min_price": float (TL, piyasadaki en düşük fiyat),\n'
        '    "max_price": float (TL, piyasadaki en yüksek fiyat),\n'
        '    "avg_price": float (TL, ortalama fiyat),\n'
        '    "recommended_price": float (TL, kullanıcı ürünü için önerilen satış fiyatı),\n'
        '    "price_position": "budget|mid-range|premium"\n'
        "  },\n"
        '  "demand_analysis": {\n'
        '    "demand_level": "low|medium|high",\n'
        '    "demand_reasoning": "string (TÜRKÇE, 2-3 cümle, neden bu talep seviyesi)",\n'
        '    "seasonal_trend": "yes|no|unknown",\n'
        '    "target_audience": "string (TÜRKÇE, kısa hedef kitle tanımı)"\n'
        "  },\n"
        '  "market_position": {\n'
        '    "user_product_rank": "string (TÜRKÇE, kullanıcı ürününün rakipler arasındaki tahmini konumu)",\n'
        '    "differentiators": ["string (TÜRKÇE)", "string (TÜRKÇE)", "string (TÜRKÇE)"],\n'
        '    "entry_difficulty": "easy|medium|hard"\n'
        "  },\n"
        '  "competitor_weaknesses": {\n'
        '    "description": "string (TÜRKÇE, rakip ürün yorumlarındaki ortak şikayetler ve eksiklikler)",\n'
        '    "opportunity_areas": ["string (TÜRKÇE)", "string (TÜRKÇE)", "string (TÜRKÇE)"]\n'
        "  }\n"
        "}\n\n"
        "Girdi verisi:\n"
        f"{json.dumps(payload, ensure_ascii=False)}"
    )


def _extract_json(text: str) -> dict[str, Any] | None:
    # Model bazen başına/sonuna metin koyabilir; en dış { } aralığını yakala.
    try:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        candidate = text[start : end + 1]
        obj = json.loads(candidate)
        if isinstance(obj, dict):
            return obj
        return None
    except Exception:
        return None


async def analyze_with_gemini(product: ProductInput, search_results: list[dict[str, Any]]) -> AnalysisReport:
    """
    Gemini 2.0 Flash ile analiz yapar. Her durumda AnalysisReport döndürür.
    Ham exception fırlatmaz.
    """
    try:
        s = get_settings()
        if not s.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is missing")
        genai.configure(api_key=s.GEMINI_API_KEY)
        prompt = _build_prompt(product, search_results)

        def _run() -> str:
            # Prefer requested model, but fall back if the account can't access it.
            model_candidates = [
                "gemini-2.0-flash",
                # Commonly available fallbacks:
                "gemini-2.5-flash",
                "gemini-1.5-flash",
            ]

            last_err: Exception | None = None
            for model_name in model_candidates:
                try:
                    model = genai.GenerativeModel(model_name)

                    # Some SDK versions don't support response_mime_type; retry safely.
                    try:
                        resp = model.generate_content(
                            prompt,
                            generation_config={
                                "temperature": 0.4,
                                "response_mime_type": "application/json",
                            },
                        )
                    except TypeError:
                        resp = model.generate_content(
                            prompt,
                            generation_config={
                                "temperature": 0.4,
                            },
                        )

                    text = getattr(resp, "text", None)
                    if isinstance(text, str) and text.strip():
                        return text
                    return str(resp)
                except Exception as e:
                    last_err = e
                    msg = str(e).lower()
                    # If it's a "model not found / not available" kind of error, try next model.
                    if "notfound" in msg or "404" in msg or "no longer available" in msg or "not available" in msg:
                        continue
                    raise

            if last_err is not None:
                raise last_err
            raise RuntimeError("No Gemini model candidates available")

        text = await asyncio.to_thread(_run)
        parsed = _extract_json(text)
        if parsed is None:
            raise ValueError("Gemini JSON parse failed")

        return AnalysisReport.model_validate(parsed)
    except Exception as e:
        s = get_settings()
        if s.DEBUG:
            logger.exception("Gemini analysis failed")
            reasoning = f"Gemini analysis failed: {type(e).__name__}: {e}"
        else:
            reasoning = "Analysis could not be generated due to an upstream error or invalid model output."
        return AnalysisReport(
            competitors=[],
            market_saturation="high",
            risk_score=10,
            recommendation="avoid",
            reasoning=reasoning,
        )

