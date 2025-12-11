"""
Rules Check API
라벨 리스트를 받아서 각 라벨에 대한 항공 규정 정보를 반환합니다.
"""

import logging
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import DeviceAuthContext, require_device_auth
from app.db.session import get_db
from app.schemas.decision import (
    DutyFreeInfo,
    ItemParams,
    ItineraryInfo,
    RuleEngineRequest,
    RuleEngineResponse,
    SegmentInfo,
)
from app.schemas.preview import PreviewRequest, PreviewResponse
from app.services.ai_tips import generate_ai_tips
from app.services.classifier_data import get_benign_keys
from app.services.item_classifier import classify_label
from app.services.llm_decision import LLMDecisionError, fetch_llm_decision
from app.services.narration import build_narration
from app.services.risk_guard import merge_layers
from app.services.rule_engine import RuleEngine

router = APIRouter(prefix="/rules", tags=["rules"])
logger = logging.getLogger(__name__)

BENIGN_KEY = "benign_general"
BENIGN_CATEGORIES = set(get_benign_keys())


class LabelCheckRequest(BaseModel):
    """라벨 리스트와 여정 정보를 받습니다."""
    
    labels: list[str] = Field(..., description="확인할 라벨 리스트")
    itinerary: ItineraryInfo = Field(..., description="여정 정보 (출발지, 도착지 등)")
    segments: list[SegmentInfo] = Field(
        default_factory=list,
        description="항공편 구간 정보",
    )
    locale: str | None = Field(default="ko-KR", description="로케일")


class LabelCheckResult(BaseModel):
    """각 라벨에 대한 규정 확인 결과"""
    
    label: str
    """원본 라벨"""
    canonical: str | None = None
    """정규화된 라벨 (위험군 등)"""
    carry_on_allowed: bool = False
    """기내 수하물 허용 여부"""
    checked_allowed: bool = False
    """위탁 수하물 허용 여부"""
    restrictions: list[str] = Field(default_factory=list)
    """제한사항 리스트"""
    needs_review: bool = False
    """검토 필요 여부"""
    error: str | None = None
    """에러 메시지 (있는 경우)"""


class RulesCheckResponse(BaseModel):
    """규정 확인 응답"""
    
    results: list[LabelCheckResult] = Field(..., description="각 라벨별 규정 확인 결과")


@router.post("/check", response_model=RulesCheckResponse, status_code=status.HTTP_200_OK)
def check_rules(
    req: LabelCheckRequest,
    db: Session = Depends(get_db),
    auth: DeviceAuthContext = Depends(require_device_auth),
) -> RulesCheckResponse:
    """
    라벨 리스트를 받아서 각 라벨에 대한 항공 규정 정보를 반환합니다.
    
    각 라벨에 대해:
    1. 라벨 분류 (위험군/비위험군)
    2. LLM 기반 판정 (파라미터 추출 등)
    3. 규칙 엔진으로 최종 판정
    4. 기내/위탁 수하물 허용 여부 및 제한사항 반환
    
    Args:
        req: 라벨 리스트와 여정 정보
        db: 데이터베이스 세션
        auth: 디바이스 인증 컨텍스트
        
    Returns:
        RulesCheckResponse: 각 라벨별 규정 확인 결과
    """
    if not req.labels:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="labels must not be empty",
        )
    
    results: list[LabelCheckResult] = []
    
    for label in req.labels:
        label = label.strip()
        if not label:
            continue
        
        try:
            result = _check_single_label(
                label=label,
                itinerary=req.itinerary,
                segments=req.segments,
                locale=req.locale or "ko-KR",
                db=db,
            )
            results.append(result)
        except Exception as e:
            logger.exception(f"Error checking label '{label}': {e}")
            results.append(
                LabelCheckResult(
                    label=label,
                    error=f"규정 확인 중 오류가 발생했습니다: {str(e)}",
                    needs_review=True,
                )
            )
    
    return RulesCheckResponse(results=results)


def _check_single_label(
    label: str,
    itinerary: ItineraryInfo,
    segments: list[SegmentInfo],
    locale: str,
    db: Session,
) -> LabelCheckResult:
    """
    단일 라벨에 대한 규정 확인을 수행합니다.
    
    이 함수는 기존 preview_item 로직을 재사용합니다.
    """
    req_id = uuid.uuid4().hex
    
    # PreviewRequest 생성
    preview_req = PreviewRequest(
        label=label,
        locale=locale,
        req_id=req_id,
        itinerary=itinerary,
        segments=segments,
        item_params=ItemParams(),  # 기본값, LLM이 파라미터 추출
        duty_free=DutyFreeInfo(),
    )
    
    # LLM 기반 판정 시도
    try:
        llm_payload = fetch_llm_decision(preview_req)
        canonical = llm_payload.canonical
    except LLMDecisionError as exc:
        logger.warning(f"LLM decision failed for label '{label}': {exc}")
        # LLM 실패 시 기본 분류 사용
        classification = classify_label(label, locale=locale)
        canonical = classification.canonical or BENIGN_KEY
        llm_payload = None
    
    # 비위험군인 경우 즉시 허용
    if canonical in BENIGN_CATEGORIES:
        # 기본 안내 메시지 추가
        basic_info = []
        if "toiletry" in canonical:
            basic_info.append("💧 액체/젤류는 100ml(3.4oz) 이하로 제한됩니다")
            basic_info.append("📦 투명 지퍼백(1L 이하)에 담아주세요")
        elif "accessory" in canonical or "electronics" in canonical.lower():
            basic_info.append("🔋 리튬 배터리 포함 시 100Wh 이하만 기내 반입 가능")
            basic_info.append("📱 보조배터리는 위탁 수하물 불가")
        else:
            basic_info.append("✅ 일반적으로 제한 없이 반입 가능합니다")
            basic_info.append("📏 크기/무게 제한은 항공사 규정을 확인하세요")
        
        return LabelCheckResult(
            label=label,
            canonical=canonical,
            carry_on_allowed=True,
            checked_allowed=True,
            restrictions=basic_info,
            needs_review=False,
        )
    
    # 위험군인 경우 규칙 엔진으로 판정
    if llm_payload is None:
        return LabelCheckResult(
            label=label,
            canonical=canonical,
            needs_review=True,
            error="판정 정보를 가져올 수 없습니다.",
        )
    
    try:
        outcome = merge_layers(llm_payload, preview_req, req_id=req_id, db=db)
        engine_response = outcome.engine
        
        # 기내/위탁 수하물 허용 여부 판정
        carry_on_allowed = engine_response.decision.carry_on.status == "allow"
        checked_allowed = engine_response.decision.checked.status == "allow"
        
        # 제한사항 추출
        restrictions: list[str] = []
        if engine_response.decision.carry_on.status == "limit":
            restrictions.append("기내 수하물: 제한 있음")
        if engine_response.decision.checked.status == "limit":
            restrictions.append("위탁 수하물: 제한 있음")
        if engine_response.decision.carry_on.status == "deny":
            restrictions.append("기내 수하물: 불가")
        if engine_response.decision.checked.status == "deny":
            restrictions.append("위탁 수하물: 불가")
        
        # AI 팁을 제한사항에 추가
        if engine_response.ai_tips:
            for tip in engine_response.ai_tips:
                if tip.text:
                    restrictions.append(tip.text)
        
        needs_review = bool(
            outcome.conflict
            or outcome.missing_params
            or llm_payload.needs_review
        )
        
        return LabelCheckResult(
            label=label,
            canonical=canonical,
            carry_on_allowed=carry_on_allowed,
            checked_allowed=checked_allowed,
            restrictions=restrictions,
            needs_review=needs_review,
        )
    except Exception as e:
        logger.exception(f"Rule engine error for label '{label}': {e}")
        return LabelCheckResult(
            label=label,
            canonical=canonical,
            needs_review=True,
            error=f"규칙 엔진 오류: {str(e)}",
        )

