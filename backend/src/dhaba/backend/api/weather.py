"""Weather API routes."""

from fastapi import APIRouter, Query

from dhaba.backend.services.weather import WeatherService
from dhaba.backend.schemas.weather import WeatherEstimateResponse

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("/estimate", response_model=WeatherEstimateResponse)
async def get_weather_estimate(lat: float | None = Query(None, ge=-90, le=90),
                               lng: float | None = Query(None, ge=-180, le=180)):
    """Get weather-based delivery estimate.

    Rain: 50 minutes, No rain: 30 minutes.
    API unavailable: 30-minute default + warning.
    """
    service = WeatherService()
    return await service.get_delivery_estimate(lat=lat, lng=lng)
