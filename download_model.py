"""
YOLOWorld 모델 파일을 다운로드하는 스크립트
이 스크립트를 실행하면 yolov8s-worldv2.pt 모델 파일이 models/ 디렉토리에 다운로드됩니다.
"""

import logging
from pathlib import Path

from ultralytics import YOLOWorld

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 모델 저장 디렉토리 생성
models_dir = Path(__file__).parent / "models"
models_dir.mkdir(exist_ok=True)

model_path = models_dir / "yolov8s-worldv2.pt"

if model_path.exists():
    logger.info(f"Model already exists at {model_path}")
else:
    logger.info("Downloading YOLOWorld model: yolov8s-worldv2.pt")
    logger.info("This may take a few minutes...")
    
    try:
        # YOLOWorld 모델 로드 (자동 다운로드)
        model = YOLOWorld("yolov8s-worldv2.pt")
        
        # 모델 파일을 지정된 경로로 저장
        # ultralytics는 기본적으로 ~/.ultralytics/weights/ 에 저장하므로
        # 수동으로 복사해야 합니다
        import shutil
        from pathlib import Path as PathLib
        
        # ultralytics 기본 저장 경로
        default_model_path = PathLib.home() / ".ultralytics" / "weights" / "yolov8s-worldv2.pt"
        
        if default_model_path.exists():
            shutil.copy2(default_model_path, model_path)
            logger.info(f"Model saved to {model_path}")
        else:
            logger.warning(f"Model not found at default path: {default_model_path}")
            logger.info("Model will be downloaded automatically on first use")
            
    except Exception as e:
        logger.error(f"Failed to download model: {e}")
        logger.info("Model will be downloaded automatically on first use")

