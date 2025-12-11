from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Dict

import logging
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.deps import DeviceAuthContext
from app.schemas.climate import ClimateRecentResponse
from app.schemas.recommendation import (
    OutfitRecommendationBody,
    OutfitRecommendationRequest,
    OutfitRecommendationResponse,
    RecommendationFacts,
    RecommendationItem,
    TemperatureRange,
)
from app.services.airport_lookup import get_airport_info
from app.services.outfit_llm import generate_outfit_recommendation
from app.services.trip_service import TripService
from app.services.climate_service import TripClimateService


logger = logging.getLogger(__name__)


@dataclass(slots=True)
class OutfitContext:
    locale: str
    years: int
    aggregation: str


class OutfitRecommendationService:
    def __init__(self, db: Session, auth: DeviceAuthContext) -> None:
        self.trip_service = TripService(db, auth)
        self.climate_service = TripClimateService(db, auth)

    def recommend(self, trip_id: int, payload: OutfitRecommendationRequest) -> OutfitRecommendationResponse:
        trip = self.trip_service.get_trip_detail(trip_id)
        climate = self.climate_service.get_trip_climate(trip_id, payload.years, payload.aggregation)

        llm_input = self._build_llm_input(trip, climate, payload.locale)
        try:
            raw_output = generate_outfit_recommendation(llm_input)
            recommendation = self._parse_output(raw_output)
        except HTTPException as exc:
            if exc.status_code in {502, 503}:
                logger.warning("Falling back to heuristic outfit recommendation: %s", exc.detail)
                recommendation = self._fallback_recommendation(trip, climate)
            else:
                raise

        return OutfitRecommendationResponse(
            trip_id=trip.trip_id,
            climate=climate,
            recommendation=recommendation,
        )

    def _build_llm_input(self, trip, climate: ClimateRecentResponse, locale: str) -> Dict[str, Any]:
        city, country = self._resolve_region(trip)
        start = trip.start_date
        end = trip.end_date
        if not start or not end:
            raise HTTPException(status_code=409, detail="trip_duration_required")
        duration_days = (end - start).days + 1
        season = _season_of(start)
        summary = climate.recent_stats
        temp_range = {
            "min": summary.t_min_c,
            "max": summary.t_max_c,
            "mean": summary.t_mean_c,
        }

        daily_signal = []
        if summary.t_min_c is not None or summary.t_max_c is not None:
            daily_signal.append(
                {
                    "date": str(start),
                    "min_c": summary.t_min_c,
                    "max_c": summary.t_max_c,
                    "pop": None,
                    "uv_index": None,
                    "condition": "Historical normals",
                }
            )

        return {
            "locale": locale,
            "region": {"city": city, "country": country},
            "date_range": {"start": str(start), "days": duration_days},
            "basis": "historical_normals",
            "season": season,
            "daily_signal": daily_signal,
            "climate_summary": {
                "t_mean_c": summary.t_mean_c,
                "t_min_c": summary.t_min_c,
                "t_max_c": summary.t_max_c,
                "precip_sum_mm": summary.precip_sum_mm,
            },
            "home_region": {"city": "Seoul", "country": "KR", "seasonal_hint": "서울은 계절별 일교차가 커요"},
            "user_profile": {"cold_sensitive": False, "baggage_pref": "either"},
            "facts": {
                "basis": "historical_normals",
                "date_span": [str(start), str(end)],
                "temp_c": temp_range,
                "precip_mm": summary.precip_sum_mm,
                "pop": None,
                "condition": "Historical normals",
            },
        }

    def _parse_output(self, data: Dict[str, Any]) -> OutfitRecommendationBody:
        try:
            return OutfitRecommendationBody.model_validate(data)
        except Exception as exc:
            raise HTTPException(status_code=502, detail="llm_invalid_payload") from exc

    def _resolve_region(self, trip) -> tuple[str, str]:
        airport_code = trip.itinerary.to_airport
        info = get_airport_info(airport_code) if airport_code else None
        city = info.get("city_en") if info else airport_code or "Unknown"
        country = info.get("country_code") if info else trip.country_to or "Unknown"
        return city, country

    def _fallback_recommendation(
        self, trip, climate: ClimateRecentResponse
    ) -> OutfitRecommendationBody:
        summary = climate.recent_stats
        city, country = self._resolve_region(trip)
        temp_range = TemperatureRange(
            min=summary.t_min_c,
            max=summary.t_max_c,
            mean=summary.t_mean_c,
        )

        mean_temp = summary.t_mean_c
        max_temp = summary.t_max_c
        min_temp = summary.t_min_c
        precip = summary.precip_sum_mm

        items: list[RecommendationItem] = [
            RecommendationItem(
                key="layers",
                label="레이어드 가능한 이너웨어 2-3벌",
                priority="high",
                why="일교차 대응 및 번갈아 착용",
            ),
            RecommendationItem(
                key="footwear",
                label="장시간 이동용 편한 워킹화 한 켤레",
                priority="medium",
                why="기본 보행 및 대중교통 이용에 무난",
            ),
        ]

        # Outerwear choice by temperature band
        if mean_temp is not None:
            if mean_temp < 10:
                outer_label = "경량 패딩 또는 도톰한 재킷"
            elif mean_temp < 20:
                outer_label = "바람막이/얇은 자켓 한 벌"
            else:
                outer_label = "얇은 셔츠/가디건 한 벌"
        else:
            outer_label = "레이어드 가능한 아우터 한 벌"
        items.append(
            RecommendationItem(
                key="outer",
                label=outer_label,
                priority="high",
                why="기온 변동에 맞춰 체온 유지",
            )
        )

        if precip is not None and precip > 30:
            items.append(
                RecommendationItem(
                    key="rain",
                    label="방수 재킷 또는 우비 + 작은 우산",
                    priority="medium",
                    why="강수량 평균이 높아 비 대비 필요",
                )
            )

        if max_temp is not None and max_temp >= 28:
            items.append(
                RecommendationItem(
                    key="sun",
                    label="햇빛 차단 모자/선글라스/얇은 반팔",
                    priority="low",
                    why="한낮 고온 대비 자외선/열기 완화",
                )
            )
        elif min_temp is not None and min_temp <= 5:
            items.append(
                RecommendationItem(
                    key="thermal",
                    label="보온 이너웨어와 목도리",
                    priority="medium",
                    why="아침·저녁 저온 대비",
                )
            )

        date_span = [str(trip.start_date), str(trip.end_date)]
        temp_text = None
        if min_temp is not None and max_temp is not None:
            temp_text = f"{min_temp:.0f}~{max_temp:.0f}℃"
        elif mean_temp is not None:
            temp_text = f"평균 {mean_temp:.0f}℃"

        title = f"{city or country or '여행지'} 여행 짐 추천 (베이직)"
        desc_parts = ["Gemini LLM 한도 초과로 기본 추천을 제공합니다."]
        if temp_text:
            desc_parts.append(f"최근 기후 기준 예상 기온 {temp_text}.")
        if precip is not None:
            desc_parts.append(f"예상 강수량 약 {precip:.0f}mm 참고.")
        description = " ".join(desc_parts)

        facts = RecommendationFacts(
            basis="historical_normals",
            date_span=date_span,
            temp_c=temp_range,
            precip_mm=precip,
            pop=None,
            condition="Historical normals 기반 간이 추천",
        )

        return OutfitRecommendationBody(
            title=title,
            description=description,
            items=items,
            facts=facts,
        )


def _season_of(day: date) -> str:
    month = day.month
    if month in {12, 1, 2}:
        return "winter"
    if month in {3, 4, 5}:
        return "spring"
    if month in {6, 7, 8}:
        return "summer"
    return "autumn"


__all__ = ["OutfitRecommendationService"]

