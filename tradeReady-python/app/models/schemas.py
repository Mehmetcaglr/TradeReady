from __future__ import annotations

from typing import List, Literal, Optional, Union

from pydantic import BaseModel, Field, HttpUrl


class ProductInput(BaseModel):
    name: str
    description: str
    image_url: HttpUrl | None = None


class Competitor(BaseModel):
    platform: str
    title: str
    price: Optional[Union[str, float, int]] = None
    url: HttpUrl


class PriceAnalysis(BaseModel):
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    avg_price: Optional[float] = None
    recommended_price: Optional[float] = None
    price_position: Optional[Literal["budget", "mid-range", "premium"]] = None


class DemandAnalysis(BaseModel):
    demand_level: Optional[Literal["low", "medium", "high"]] = None
    demand_reasoning: Optional[str] = None
    seasonal_trend: Optional[Literal["yes", "no", "unknown"]] = None
    target_audience: Optional[str] = None


class MarketPosition(BaseModel):
    user_product_rank: Optional[str] = None
    differentiators: Optional[list[str]] = None
    entry_difficulty: Optional[Literal["easy", "medium", "hard"]] = None


class CompetitorWeaknesses(BaseModel):
    description: Optional[str] = None
    opportunity_areas: Optional[list[str]] = None


class AnalysisReport(BaseModel):
    competitors: list[Competitor] = Field(default_factory=list)
    market_saturation: Literal["low", "medium", "high"]
    risk_score: float = Field(ge=1, le=10)
    recommendation: Literal["sell", "hold", "avoid"]
    reasoning: str
    price_analysis: Optional[PriceAnalysis] = None
    demand_analysis: Optional[DemandAnalysis] = None
    market_position: Optional[MarketPosition] = None
    competitor_weaknesses: Optional[CompetitorWeaknesses] = None


class AnalyzeResponse(BaseModel):
    product_name: str
    report: AnalysisReport
    processing_time_ms: int = Field(ge=0)


class OriginalAnalysis(BaseModel):
    detected_product: str
    background_type: str
    quality_score: float
    lighting_quality: str
    issues: List[str]
    improvement_suggestions: List[str]


class EnhancedAnalysis(BaseModel):
    background_removed: bool
    ecommerce_ready: bool
    final_quality_score: float
    remaining_issues: List[str]


class ImageAnalysisResponse(BaseModel):
    original_analysis: OriginalAnalysis
    processed_image_base64: str | None = None
    enhanced_analysis: EnhancedAnalysis
    detected_category: str
    ad_prompt_used: str
    generated_ad_image_base64: str
    processing_time_ms: int
    imagen_error: str = ""


class ImageAnalysisRequest(BaseModel):
    image_base64: str  # base64 encoded görsel
    background_preference: str = ""

