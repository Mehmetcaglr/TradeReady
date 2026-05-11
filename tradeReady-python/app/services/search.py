from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

SERPAPI_ENDPOINT = "https://serpapi.com/search"

PLATFORMS: list[tuple[str, str]] = [
    ("trendyol", "trendyol.com"),
    ("hepsiburada", "hepsiburada.com"),
    ("amazon_tr", "amazon.com.tr"),
]


async def _search_serpapi(query: str, *, num: int = 5) -> list[dict[str, Any]]:
    try:
        s = get_settings()
        if not s.SERPAPI_KEY:
            if s.DEBUG:
                logger.warning("SERPAPI_KEY missing; returning empty results")
            return []
        params: dict[str, Any] = {
            "api_key": s.SERPAPI_KEY,
            "engine": "google",
            "q": query,
            "num": max(1, min(int(num), 10)),
            "hl": "tr",
            "gl": "tr",
        }
        timeout = httpx.Timeout(20.0, connect=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(SERPAPI_ENDPOINT, params=params)
            if resp.status_code >= 400:
                if s.DEBUG:
                    logger.warning("SerpAPI error: %s %s", resp.status_code, resp.text[:400])
                return []
            data: dict[str, Any] = resp.json()
            results = data.get("organic_results", [])
            if not isinstance(results, list):
                return []
            return [r for r in results if isinstance(r, dict)]
    except (httpx.HTTPError, ValueError, TypeError):
        return []
    except Exception:
        return []


async def search_competitors(product_name: str) -> list[dict[str, Any]]:
    """
    SerpAPI üzerinden her platform için ayrı Google araması yapar.
    Sonuçları platform etiketiyle birleştirip döndürür.
    """
    try:
        async def _run_one(platform_key: str, domain: str) -> list[dict[str, Any]]:
            try:
                query = f"{product_name} site:{domain}"
                items = await _search_serpapi(query, num=5)
                return [{**item, "platform": platform_key} for item in items]
            except Exception:
                return []

        batches = await asyncio.gather(*[_run_one(k, d) for k, d in PLATFORMS])
        return [item for batch in batches for item in batch]
    except Exception:
        return []
