# 🚀 백엔드 개발 환경 설정 가이드

새로운 개발자가 로컬 환경에서 백엔드를 실행하기 위한 가이드입니다.

---

## 📋 필수 사항

### 1. 코드 받기
```bash
git clone https://github.com/your-org/cherrypick-backend.git
cd cherrypick-backend
```

### 2. 환경 설정 파일 (.env)

**⚠️ 중요: `.env` 파일은 GitHub에 올라가지 않습니다!**

기존 개발자에게 다음 정보를 받아야 합니다:

#### 필수 항목:
- `MYSQL_PASSWORD`: DB 비밀번호
- `GEMINI_API_KEY`: Google Gemini API 키 (LLM 분류기용)
- `GUEST_HMAC_SECRET`: 디바이스 토큰 서명용 시크릿

#### 선택 항목 (기능별):
- `MOLIT_SERVICE_KEY`: 국토교통부 공항 데이터 API 키
  - **없으면**: 최소 데이터만 사용 (아래 참조)
- `WEATHER_API_KEY`: OpenWeather API 키 (날씨 정보용)
- `AIRLABS_API_KEY`: AirLabs API 키 (항공편 조회용)
- `METEOSTAT_API_KEY`: Meteostat API 키 (기후 데이터용)

#### .env 파일 예시:
```env
# 필수
APP_ENV=local
MYSQL_PASSWORD=cp_pass
GEMINI_API_KEY=AIza...
GUEST_HMAC_SECRET=your-secret-key-here

# 선택 (없으면 해당 기능 비활성화)
MOLIT_SERVICE_KEY=your-molit-key
WEATHER_API_KEY=your-weather-key
AIRLABS_API_KEY=your-airlabs-key
```

---

## 🛠️ 설치 및 실행

### 옵션 A: PowerShell 스크립트 (권장, Windows)

```powershell
# 1. Docker 서비스 시작, DB 마이그레이션, 서버 실행 한번에
.\setup_and_run.ps1

# 2. FastAPI 서버만 재시작
python -m uvicorn app.main:app --port 8001
```

### 옵션 B: 수동 실행

```bash
# 1. Docker Compose로 MySQL, Redis, LocalStack 실행
docker-compose up -d

# 2. Python 패키지 설치 (Poetry 사용)
poetry install

# 또는 pip로 직접 설치
pip install fastapi uvicorn pydantic-settings sqlalchemy pymysql redis pillow ultralytics

# 3. DB 마이그레이션
python -m alembic upgrade head

# 4. 최소 데이터 넣기 (MOLIT API 키 없을 때)
python seed_minimal_data.py

# 5. 규정 데이터 로드
python load_regulations.py

# 6. FastAPI 서버 실행
python -m uvicorn app.main:app --port 8001
```

---

## 🗄️ 데이터 초기화

### Case 1: MOLIT API 키가 있는 경우

```bash
# 전체 공항/국가 데이터 동기화 (국토교통부 API 사용)
python -m app.tasks.sync_airports

# 규정 데이터 로드
python load_regulations.py
```

**결과:**
- 국가: ~200개
- 공항: ~1000개
- 규정: 636개

### Case 2: MOLIT API 키가 없는 경우 (빠른 테스트용)

```bash
# 최소 데이터만 넣기 (KR, US 국가 + 주요 공항 6개)
python seed_minimal_data.py

# 규정 데이터 로드
python load_regulations.py
```

**결과:**
- 국가: 2개 (KR, US)
- 공항: 6개 (ICN, GMP, CJU, LAX, JFK, SFO)
- 규정: 636개

---

## ✅ 동작 확인

### 1. 서버 상태 확인
```bash
curl http://localhost:8001/health
# {"status":"ok"}
```

### 2. 국가 목록 조회
```bash
curl http://localhost:8001/v1/reference/countries
# {"items":[{"code":"KR","name_en":"South Korea",...},...]}
```

### 3. 디바이스 등록 테스트
```bash
curl -X POST http://localhost:8001/v1/devices/register \
  -H "Content-Type: application/json" \
  -d '{"uuid":"test-device-123"}'
# {"device_uuid":"test-device-123","device_token":"..."}
```

---

## 🔧 트러블슈팅

### 1. `ModuleNotFoundError: No module named 'uvicorn'`
```bash
pip install uvicorn fastapi pydantic-settings
```

### 2. `error while attempting to bind on address ('127.0.0.1', 8000): 각 소켓 주소...`
→ 포트 8000이 이미 사용 중입니다. 포트 8001 사용:
```bash
python -m uvicorn app.main:app --port 8001
```

### 3. `Table 'cherrypick.users' doesn't exist`
→ DB 마이그레이션이 안 됨:
```bash
python -m alembic upgrade head
```

### 4. `국가 목록이 비어있음 (items: [])`
→ 초기 데이터가 없음:
```bash
python seed_minimal_data.py
python load_regulations.py
```

### 5. Docker 컨테이너가 안 켜짐
```bash
# Docker Desktop 실행 확인
docker ps

# 컨테이너 재시작
docker-compose down
docker-compose up -d
```

---

## 📚 추가 문서

- **YOLO 스캔 기능**: `YOLO_SCAN_SETUP.md`
- **서버 시작**: `START_SERVER.md`
- **API 문서**: http://localhost:8001/docs (서버 실행 후)

---

## 🤝 팀원에게 받아야 할 파일들

### 1. .env 파일 (필수)
- GEMINI_API_KEY
- GUEST_HMAC_SECRET
- MYSQL_PASSWORD

### 2. API 키들 (선택)
- MOLIT_SERVICE_KEY (공항 데이터 전체 동기화용)
- WEATHER_API_KEY (날씨 정보용)
- AIRLABS_API_KEY (항공편 조회용)

### 3. DB 덤프 (선택, 빠른 시작용)
전체 DB 데이터를 받으면 초기 설정이 더 빠릅니다:
```bash
# 기존 개발자가 덤프 생성
mysqldump -u cp_user -p cherrypick > cherrypick_dump.sql

# 새 개발자가 로드
mysql -u cp_user -p cherrypick < cherrypick_dump.sql
```

---

## 📞 문의

설정 중 문제가 생기면 백엔드 팀 채널에 문의하세요!

