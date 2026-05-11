from __future__ import annotations

from typing import Any

from playwright.async_api import TimeoutError as PlaywrightTimeoutError
from playwright.async_api import async_playwright


def _looks_like_bot_block(page_text: str) -> bool:
    lowered = page_text.lower()
    signals = [
        "captcha",
        "robot",
        "verify you are human",
        "security check",
        "unusual traffic",
        "access denied",
        "bot detection",
    ]
    return any(s in lowered for s in signals)


async def scrape_product_details(url: str) -> dict[str, Any]:
    """
    Playwright ile sayfayı açıp başlık + fiyat almaya çalışır.
    Bot korumasına takılırsa veya içerik okunamazsa {} döndürür.
    """
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            try:
                context = await browser.new_context()
                page = await context.new_page()
                await page.goto(url, wait_until="domcontentloaded", timeout=30_000)

                # Bot/captcha sinyali varsa erken dön.
                try:
                    text_sample = await page.inner_text("body")
                except Exception:
                    text_sample = ""
                if text_sample and _looks_like_bot_block(text_sample):
                    return {}

                title = ""
                try:
                    title = (await page.title()).strip()
                except Exception:
                    title = ""

                price = None
                # Fiyat için çok genel seçiciler: olabildiğince güvenli şekilde dene.
                selectors = [
                    '[itemprop="price"]',
                    'meta[property="product:price:amount"]',
                    'meta[itemprop="price"]',
                    '[data-testid*="price"]',
                    '[class*="price"]',
                ]
                for sel in selectors:
                    try:
                        el = await page.query_selector(sel)
                        if el is None:
                            continue
                        if sel.startswith("meta"):
                            content = await el.get_attribute("content")
                            if content:
                                price = content.strip()
                                break
                        else:
                            txt = (await el.inner_text()).strip()
                            if txt:
                                price = txt
                                break
                    except Exception:
                        continue

                if not title and not price:
                    # İçerik yoksa veya bloklandıysa boş dön.
                    if text_sample and _looks_like_bot_block(text_sample):
                        return {}

                result: dict[str, Any] = {}
                if title:
                    result["title"] = title
                if price is not None:
                    result["price"] = price
                return result
            except (PlaywrightTimeoutError, RuntimeError):
                return {}
            except Exception:
                return {}
            finally:
                try:
                    await browser.close()
                except Exception:
                    pass
    except Exception:
        return {}

