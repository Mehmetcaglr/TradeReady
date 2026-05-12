from __future__ import annotations

import asyncio
import time
from typing import Any

from fastapi import FastAPI, HTTPException

from app.core.config import get_settings
from app.models.schemas import AnalyzeResponse, ImageAnalysisRequest, ImageAnalysisResponse, ProductInput
from app.services.gemini import analyze_with_gemini
from app.services.scraper import scrape_product_details
from app.services.search import search_competitors
from app.services.vision import analyze_and_generate


app = FastAPI(title="TradeReady Analyzer", version="0.1.0")
settings = get_settings()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


def _normalize_url(item: dict[str, Any]) -> str | None:
    link = item.get("link")
    if isinstance(link, str) and link.startswith(("http://", "https://")):
        return link
    return None


async def _enrich_with_scrape(item: dict[str, Any]) -> dict[str, Any]:
    try:
        url = _normalize_url(item)
        if url is None:
            return item
        details = await scrape_product_details(url)
        if not details:
            return item
        return {**item, **details}
    except Exception:
        return item


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(product: ProductInput) -> AnalyzeResponse:
    start = time.perf_counter()
    try:
        results = await search_competitors(product.name)

        # Scrape adımı: arama sonuçlarındaki linkleri paralel zenginleştir.
        enriched: list[dict[str, Any]] = []
        if results:
            enriched = await asyncio.gather(*[_enrich_with_scrape(r) for r in results])

        report = await analyze_with_gemini(product, enriched)
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        return AnalyzeResponse(product_name=product.name, report=report, processing_time_ms=elapsed_ms)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Unexpected error while processing the request.")


@app.post("/analyze-image", response_model=ImageAnalysisResponse)
async def analyze_image(request: ImageAnalysisRequest):
    """Ürün görselini analiz eder, arka planı temizler ve reklam görseli üretir"""
    try:
        result = await analyze_and_generate(
            image_base64=request.image_base64,
            gemini_api_key=settings.GEMINI_API_KEY,
            remove_bg_api_key=settings.REMOVE_BG_API_KEY,
            imagen_api_key=settings.GEMINI_API_KEY,
            background_preference=request.background_preference,

        )
        return ImageAnalysisResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

