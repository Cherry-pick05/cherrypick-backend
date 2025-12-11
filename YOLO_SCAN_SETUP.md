# YOLOWorld 객체 탐지 API 설정 가이드

## 📌 개요

`yoloscan_back` 브랜치에 YOLOWorld 기반 객체 탐지 API가 추가되었습니다.
서버 실행 시 자동으로 포함됩니다.

---

## 🚀 빠른 시작

### 1. 브랜치 전환
```bash
git checkout yoloscan_back
git pull origin yoloscan_back
```

### 2. 의존성 설치
```bash
# Poetry 사용 (권장)
poetry install

# 또는 pip 직접 사용
pip install ultralytics pillow
```

### 3. YOLOWorld 모델 다운로드
```bash
# 자동 다운로드 스크립트 실행 (약 45MB)
python download_model.py

# 또는 서버 실행 시 자동 다운로드됨 (첫 요청 시)
```

### 4. 서버 실행
```bash
# Docker 서비스 시작
docker-compose up -d

# 데이터베이스 마이그레이션
python -m alembic upgrade head

# FastAPI 서버 시작
python -m uvicorn app.main:app --reload --port 8001
```

**또는 PowerShell 스크립트 사용 (Windows):**
```powershell
.\setup_and_run.ps1
```

---

## 📡 새로 추가된 API 엔드포인트

### 1. `/v1/detect` - 객체 탐지
**요청:**
```http
POST /v1/detect
Content-Type: multipart/form-data
X-Device-UUID: {device_uuid}
X-Device-Token: {device_token}

file: [이미지 파일]
```

**응답:**
```json
{
  "labels": [
    {
      "display": "칫솔",
      "count": 2
    },
    {
      "display": "치약",
      "count": 1
    }
  ]
}
```

### 2. `/v1/rules/check` - 규정 확인
기존 규정 체크 API와 동일하게 작동합니다.

---

## 🔧 설정 확인

### API가 정상적으로 등록되었는지 확인:

```bash
# 서버 실행 후
curl http://localhost:8001/docs
```

Swagger UI에서 다음 엔드포인트가 보여야 합니다:
- `POST /v1/detect` (detect 태그)
- `POST /v1/rules/check` (rules 태그)

---

## 📦 추가된 의존성

`pyproject.toml`에 다음이 추가되었습니다:

```toml
[tool.poetry.dependencies]
ultralytics = "^8.3.50"  # YOLOWorld 모델
pillow = "^11.0.0"       # 이미지 처리
```

---

## 🤖 YOLOWorld 모델 정보

- **모델:** `yolov8s-worldv2.pt` (45MB)
- **저장 위치:** `models/yolov8s-worldv2.pt` 또는 `~/.ultralytics/weights/`
- **첫 실행:** 모델이 없으면 자동으로 다운로드됨 (약 10-30초 소요)

### 감지 가능한 물체 목록 (커스텀 클래스):
```python
CUSTOM_CLASSES = [
    "toothpaste",    # 치약
    "toothbrush",    # 칫솔
    "clothes",       # 의류
    "fan",           # 선풍기
    "battery",       # 배터리
    "person",        # 사람
    "bottle",        # 보틀
    "glasses",       # 안경
    "cell phone",    # 휴대폰
    "power bank",    # 보조배터리
    "cosmetics",     # 화장품
]
```

---

## 🐛 트러블슈팅

### 1. 모델 다운로드 실패
```bash
# 수동 다운로드
python download_model.py

# 또는 직접 다운로드
# https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8s-worldv2.pt
# 다운로드 후 models/ 폴더에 저장
```

### 2. 의존성 설치 오류
```bash
# Poetry 캐시 클리어
poetry cache clear --all pypi

# Poetry 재설치
poetry install --no-cache
```

### 3. 메모리 부족 에러
- YOLOWorld 모델은 약 200-500MB 메모리 사용
- 서버 메모리가 충분한지 확인 (최소 2GB 권장)
- 이미지 리사이징이 자동으로 적용됨 (최대 1280x1280)

### 4. CUDA/GPU 관련 에러
```bash
# CPU 모드로 강제 실행 (자동)
# YOLOWorld는 CPU에서도 잘 작동합니다
# GPU가 있으면 자동으로 사용됩니다
```

---

## 🔒 보안 참고사항

### 디바이스 인증 필수
`/v1/detect` API는 디바이스 인증이 필요합니다:
- `X-Device-UUID` 헤더
- `X-Device-Token` 헤더

디바이스가 등록되지 않으면 `401 device_not_registered` 에러 반환.

---

## 📊 성능

### 응답 시간:
- CPU: 150-500ms per image
- GPU (CUDA): 50-150ms per image

### 처리 용량:
- 동시 처리: 모델은 싱글톤으로 로드되어 메모리 효율적
- 클라이언트는 0.5-1초 간격으로 이미지 전송 권장

---

## 📝 코드 구조

```
app/api/
├── detect.py          # 객체 탐지 API
│   ├── get_yolo_model()        # 모델 싱글톤 로드
│   ├── detect_objects()        # 메인 엔드포인트
│   ├── _normalize_yolo_label() # 라벨 정규화
│   └── _get_display_name()     # 한국어 변환
│
├── rules.py           # 규정 확인 API (기존)
└── routes.py          # 라우터 등록

models/
└── yolov8s-worldv2.pt # YOLOWorld 모델 (다운로드 후)

download_model.py      # 모델 다운로드 스크립트
test_detect_api.py     # API 테스트 스크립트
```

---

## ✅ 확인 체크리스트

서버 실행 전 확인:

- [ ] `yoloscan_back` 브랜치로 전환
- [ ] `poetry install` 또는 `pip install ultralytics pillow` 실행
- [ ] `python download_model.py` 실행 (선택사항)
- [ ] `docker-compose up -d` 실행
- [ ] `python -m alembic upgrade head` 실행

서버 실행 후 확인:

- [ ] `http://localhost:8001/docs` 접속 가능
- [ ] Swagger UI에 `/v1/detect` 엔드포인트 표시
- [ ] 테스트 이미지로 API 호출 성공

---

## 🔗 관련 문서

- [Ultralytics YOLOWorld 문서](https://docs.ultralytics.com/models/yolo-world/)
- [FastAPI 문서](https://fastapi.tiangolo.com/)
- [Docker 설정 가이드](./DOCKER_SETUP.md)
- [서버 시작 가이드](./START_SERVER.md)

---

## 💬 문의

문제가 발생하면 다음을 확인해주세요:

1. 서버 로그 (`INFO:     YOLOWorld model loaded successfully` 확인)
2. Docker 컨테이너 상태 (`docker ps`)
3. 모델 파일 존재 (`ls models/` 또는 `ls ~/.ultralytics/weights/`)

---

**업데이트:** 2024-12-12
**브랜치:** `yoloscan_back`
**담당자:** Backend Team

