"""Weather-related schemas."""

from typing import Optional
from pydantic import BaseModel


class WeatherEstimateResponse(BaseModel):
    estimated_minutes: int  # 30 or 50
    weather: str  # rain, no_rain, api_unavailable
    temperature: Optional[float] = None
    source: str  # weather_api, fallback

    model_config = {"from_attributes": True}


class WeatherConfig(BaseModel):
    weather_url: str
    api_key: Optional[str] = None