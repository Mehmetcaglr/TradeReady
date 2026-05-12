from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from google import genai  # ← yeni SDK
from google.genai import types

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
        "4. Tüm Türkçe alanları Türkçe yaz.\n"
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
        '    "min_price": float,\n'
        '    "max_price": float,\n'
        '    "avg_price": float,\n'
        '    "recommended_price": float,\n'
        '    "price_position": "budget|mid-range|premium"\n'
        "  },\n"
        '  "demand_analysis": {\n'
        '    "demand_level": "low|medium|high",\n'
        '    "demand_reasoning": "string (TÜRKÇE)",\n'
        '    "seasonal_trend": "yes|no|unknown",\n'
        '    "target_audience": "string (TÜRKÇE)"\n'
        "  },\n"
        '  "market_position": {\n'
        '    "user_product_rank": "string (TÜRKÇE)",\n'
        '    "differentiators": ["string", "string", "string"],\n'
        '    "entry_difficulty": "easy|medium|hard"\n'
        "  },\n"
        '  "competitor_weaknesses": {\n'
        '    "description": "string (TÜRKÇE)",\n'
        '    "opportunity_areas": ["string", "string", "string"]\n'
        "  }\n"
        "}\n\n"
        "Girdi verisi:\n"
        f"{json.dumps(payload, ensure_ascii=False)}"
    )


def _extract_json(text: str) -> dict[str, Any] | None:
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
    try:
        s = get_settings()
        if not s.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is missing")

        prompt = _build_prompt(product, search_results)

        model_candidates = [
            "gemini-2.5-flash",   # ← güncellendi
            "gemini-2.0-flash",
            "gemini-2.0-flash-lite",
        ]

        def _run() -> str:
            last_err: Exception | None = None
            for model_name in model_candidates:
                try:
                    client = genai.Client(api_key=s.GEMINI_API_KEY)  # ← yeni SDK
                    resp = client.models.generate_content(
                        model=model_name,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            temperature=0.4,
                            response_mime_type="application/json",
                        ),
                    )
                    text = resp.text
                    if isinstance(text, str) and text.strip():
                        return text
                    return str(resp)
                except Exception as e:
                    last_err = e
                    msg = str(e).lower()
                    if "404" in msg or "not found" in msg or "not available" in msg:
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
            reasoning = "Analysis could not be generated due to an upstream error."
        return AnalysisReport(
            competitors=[],
            market_saturation="high",
            risk_score=10,
            recommendation="avoid",
            reasoning=reasoning,
        )