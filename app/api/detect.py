"""
Object Detection API
이미지를 받아서 YOLOWorld 모델로 물체를 감지하고 라벨 리스트를 반환합니다.
YOLOWorld는 Open Vocabulary Detection (OVD) 기능을 제공하여 커스텀 클래스를 설정할 수 있습니다.
"""

import logging
from io import BytesIO
from pathlib import Path
from collections import Counter
from typing import List

import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from PIL import Image
from pydantic import BaseModel, Field
from ultralytics import YOLOWorld

from app.api.deps import DeviceAuthContext, require_device_auth
from app.core.config import settings

router = APIRouter(prefix="/detect", tags=["detect"])
logger = logging.getLogger(__name__)

# YOLOWorld 모델은 전역으로 한 번만 로드 (서버 시작 시)
_yolo_model: YOLOWorld | None = None

# 커스텀 클래스 설정 (찾고 싶은 물체 목록)
CUSTOM_CLASSES = [
    "toothpaste",
    "toothbrush",
    "clothes",
    "fan",
    "battery",
    "person",
    "bottle",
    "glasses",
    "cell phone",
    "power bank",
    "cosmetics",
]


def get_yolo_model() -> YOLOWorld:
    """
    YOLOWorld 모델을 싱글톤으로 로드합니다.
    서버 시작 시 한 번만 로드하여 메모리 효율성을 높입니다.
    
    YOLOWorld는 Open Vocabulary Detection (OVD) 기능을 제공하여
    사용자가 원하는 커스텀 클래스를 설정할 수 있습니다.
    
    Returns:
        YOLOWorld: 로드된 YOLOWorld 모델 인스턴스
    """
    global _yolo_model
    if _yolo_model is None:
        try:
            # YOLOv8s-worldv2 모델 사용
            # 모델 파일 경로: 프로젝트 루트의 models 디렉토리 또는 자동 다운로드
            model_path = "yolov8s-worldv2.pt"
            
            # models 디렉토리에 모델 파일이 있는지 확인
            models_dir = Path(__file__).parent.parent.parent / "models"
            local_model_path = models_dir / "yolov8s-worldv2.pt"
            if local_model_path.exists():
                model_path = str(local_model_path)
                logger.info(f"Loading YOLOWorld model from local path: {model_path}")
            else:
                logger.info(f"Loading YOLOWorld model (will auto-download if needed): {model_path}")
            
            _yolo_model = YOLOWorld(model_path)
            
            # 커스텀 클래스 설정 (OVD 기능)
            logger.info(f"Setting custom classes: {CUSTOM_CLASSES}")
            _yolo_model.set_classes(CUSTOM_CLASSES)
            
            logger.info("YOLOWorld model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load YOLOWorld model: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to initialize detection model: {str(e)}"
            )
    return _yolo_model


class DetectedLabel(BaseModel):
    """
    감지된 물체의 정보
    """
    display: str = Field(..., description="표시용 라벨 이름 (한국어)")
    count: int = Field(..., description="감지된 개수", ge=1)


class DetectResponse(BaseModel):
    """
    Object Detection 응답 모델
    
    다이어그램에 맞춰 display와 count를 포함한 형식으로 반환합니다.
    예: {"labels": [{"display": "헤어 스프레이", "count": 2}, {"display": "보조배터리", "count": 1}]}
    """
    labels: List[DetectedLabel] = Field(default_factory=list, description="감지된 물체 리스트")


@router.post("", response_model=DetectResponse, status_code=status.HTTP_200_OK)
async def detect_objects(
    file: UploadFile = File(..., description="이미지 파일 (JPEG, PNG 등)"),
    auth: DeviceAuthContext = Depends(require_device_auth),
) -> DetectResponse:
    """
    이미지에서 물체를 감지하고 라벨 리스트를 반환합니다.
    
    이 API는 실시간 스캔 플로우에서 사용됩니다:
    - 클라이언트가 0.5~1초 간격으로 프레임을 전송
    - 서버는 각 프레임에서 물체를 감지
    - 감지된 라벨 리스트를 반환 (중복 제거는 클라이언트에서 처리)
    
    Args:
        file: 업로드된 이미지 파일
        auth: 디바이스 인증 컨텍스트
        
    Returns:
        DetectResponse: 감지된 라벨 리스트
        
    Raises:
        HTTPException: 이미지 처리 실패 시
    """
    # 1. 파일 타입 검증
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an image"
        )
    
    try:
        # 2. 이미지 파일 읽기
        image_bytes = await file.read()
        if len(image_bytes) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty file"
            )
        
        # 3. PIL Image로 변환
        image = Image.open(BytesIO(image_bytes))
        
        # 4. RGB로 변환 (RGBA나 다른 포맷도 처리)
        if image.mode != "RGB":
            image = image.convert("RGB")
        
        # 5. 이미지 리사이징 (메모리 효율성 및 처리 속도 향상)
        # YOLO 모델은 일반적으로 640x640 크기로 처리하므로, 
        # 큰 이미지는 미리 리사이징하여 메모리 사용량을 줄입니다.
        # 최대 크기: 1280x1280 (더 큰 이미지는 비율 유지하며 리사이징)
        MAX_SIZE = 1280
        if image.width > MAX_SIZE or image.height > MAX_SIZE:
            # 비율 유지하며 리사이징
            ratio = min(MAX_SIZE / image.width, MAX_SIZE / image.height)
            new_width = int(image.width * ratio)
            new_height = int(image.height * ratio)
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            logger.debug(f"Resized image from {image.width}x{image.height} to {new_width}x{new_height}")
        
        # 6. YOLO 모델로 추론
        model = get_yolo_model()
        results = model(image, verbose=False)  # verbose=False로 로그 최소화
        
        # 이미지 객체 명시적으로 해제 (메모리 즉시 해제)
        del image
        
        # 7. 결과에서 클래스 이름 추출 및 개수 계산
        # 다이어그램에 맞춰 display와 count를 포함한 형식으로 반환
        detected_label_counts: Counter[str] = Counter()
        
        if results and len(results) > 0:
            result = results[0]
            # YOLOWorld는 설정한 커스텀 클래스 이름을 직접 반환합니다
            if result.boxes is not None and len(result.boxes.cls) > 0:
                class_ids = result.boxes.cls.cpu().numpy().astype(int)
                for class_id in class_ids:
                    # YOLOWorld는 커스텀 클래스 이름을 직접 반환
                    class_name = result.names[class_id]
                    # 클래스 이름을 우리 라벨 형식으로 정규화
                    normalized_label = _normalize_yolo_label(class_name)
                    if normalized_label:
                        # 같은 라벨의 개수를 세기 위해 Counter 사용
                        detected_label_counts[normalized_label] += 1
        
        # DetectedLabel 객체 리스트로 변환
        detected_labels_list = [
            DetectedLabel(
                display=_get_display_name(label),
                count=count
            )
            for label, count in detected_label_counts.items()
        ]
        
        logger.info(f"Detected {len(detected_labels_list)} unique objects: {detected_labels_list}")
        
        return DetectResponse(labels=detected_labels_list)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Error processing image: {e}")
        # 개발 환경에서는 상세한 에러 메시지 반환
        error_detail = f"Failed to process image: {str(e)}" if settings.app_env == "local" else "Failed to process image"
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_detail
        )


def _get_display_name(label: str) -> str:
    """
    라벨을 한국어 표시명으로 변환합니다.
    
    다이어그램에 맞춰 한국어 display 이름을 반환합니다.
    예: "toothbrush" -> "칫솔", "water_bottle" -> "보틀 물"
    
    Args:
        label: 정규화된 라벨 이름 (예: "toothbrush", "water_bottle")
        
    Returns:
        한국어 표시명
    """
    # 라벨 -> 한국어 표시명 매핑
    display_mapping = {
        "toothbrush": "칫솔",
        "toothpaste": "치약",
        "water_bottle": "보틀 물",
        "bottle": "보틀 물",
        "clothes": "의류",
        "fan": "선풍기",
        "battery": "배터리",
        "person": "사람",
        "glasses": "안경",
        "phone": "휴대폰",
        "cell_phone": "휴대폰",
        "power_bank": "보조배터리",
        "powerbank": "보조배터리",
        "cosmetics": "화장품",
        # 필요한 만큼 추가 가능
    }
    
    # 매핑이 있으면 사용, 없으면 원본 라벨을 그대로 사용
    return display_mapping.get(label, label)


def _normalize_yolo_label(yolo_class_name: str) -> str | None:
    """
    YOLOWorld 모델의 클래스 이름을 우리 시스템의 라벨 형식으로 변환합니다.
    
    YOLOWorld는 커스텀 클래스를 직접 반환하므로,
    대부분의 경우 그대로 사용하되 일부 특수 케이스만 변환합니다.
    
    예:
    - "toothbrush" -> "toothbrush" (그대로)
    - "bottle" -> "water_bottle" (변환)
    - "cell phone" -> "phone" (변환)
    - "power bank" -> "power_bank" (공백을 언더스코어로)
    
    Args:
        yolo_class_name: YOLOWorld 모델이 반환한 클래스 이름
        
    Returns:
        변환된 라벨 이름, 또는 None (매핑되지 않은 경우)
    """
    # 특수 케이스 매핑
    label_mapping = {
        "bottle": "water_bottle",
        "cell phone": "phone",
        "power bank": "power_bank",
        # 필요한 만큼 추가 가능
    }
    
    # 매핑이 있으면 변환
    normalized = label_mapping.get(yolo_class_name.lower())
    if normalized:
        return normalized
    
    # 매핑이 없으면 공백을 언더스코어로 변환하여 반환
    return yolo_class_name.lower().replace(" ", "_")

