# 공항 데이터 동기화 상태 확인 가이드

DB에 공항 데이터가 제대로 동기화되어 있는지 확인하는 방법입니다.

## 1. Python 스크립트로 확인

### 실행 방법
```bash
# Poetry 환경에서 실행
poetry run python check_airport_sync_status.py

# 또는 직접 실행 (poetry 환경 활성화 후)
python check_airport_sync_status.py
```

### 확인 항목
- ✅ DB에 저장된 국가 데이터 개수
- ✅ DB에 저장된 공항 데이터 개수
- ✅ 국가별 공항 수 (US, KR)
- ✅ 주요 공항 포함 여부 (JFK, LAX, ICN 등)
- ✅ JFK 공항 상세 정보
- ✅ MOLIT API 설정 상태
- ✅ 서비스 설정 확인

## 2. 직접 DB 쿼리로 확인

### MySQL 접속
```bash
# Docker Compose로 실행 중인 경우
docker exec -it cherrypick-backend-mysql-1 mysql -u cp_user -pcp_pass cherrypick

# 또는 직접 접속
mysql -h 127.0.0.1 -u cp_user -pcp_pass cherrypick
```

### 확인 쿼리

#### 국가 데이터 확인
```sql
-- 국가 데이터 개수
SELECT COUNT(*) as country_count FROM countries;

-- 국가 목록
SELECT code, name_en, name_ko FROM countries ORDER BY code;

-- 서비스 국가 확인
SELECT code, name_en FROM countries WHERE code IN ('KR', 'US');
```

#### 공항 데이터 확인
```sql
-- 공항 데이터 개수
SELECT COUNT(*) as airport_count FROM airports;

-- 국가별 공항 수
SELECT country_code, COUNT(*) as count 
FROM airports 
GROUP BY country_code 
ORDER BY count DESC;

-- 미국 공항 개수
SELECT COUNT(*) as us_airport_count 
FROM airports 
WHERE country_code = 'US';

-- 한국 공항 개수
SELECT COUNT(*) as kr_airport_count 
FROM airports 
WHERE country_code = 'KR';
```

#### 주요 공항 확인
```sql
-- JFK 공항 확인
SELECT * FROM airports WHERE iata_code = 'JFK';

-- 주요 미국 공항 확인
SELECT iata_code, name_en, city_en, country_code 
FROM airports 
WHERE country_code = 'US' 
  AND iata_code IN ('JFK', 'LAX', 'ORD', 'ATL', 'DFW', 'DEN', 'SFO', 'LAS', 'SEA', 'MIA')
ORDER BY iata_code;

-- 주요 한국 공항 확인
SELECT iata_code, name_en, city_en, country_code 
FROM airports 
WHERE country_code = 'KR' 
  AND iata_code IN ('ICN', 'GMP', 'CJU', 'PUS', 'TAE')
ORDER BY iata_code;
```

#### 전체 공항 목록 (제한)
```sql
-- 미국 공항 목록 (처음 50개)
SELECT iata_code, icao_code, name_en, name_ko, city_en, country_code 
FROM airports 
WHERE country_code = 'US' 
ORDER BY name_en 
LIMIT 50;

-- 한국 공항 목록
SELECT iata_code, icao_code, name_en, name_ko, city_en, country_code 
FROM airports 
WHERE country_code = 'KR' 
ORDER BY name_en;
```

## 3. API를 통한 확인

### curl 명령어
```bash
# 전체 공항 개수 확인 (활성 국가만)
curl "http://localhost:8000/v1/reference/airports?limit=1" | jq '.items | length'

# 미국 공항 개수 확인
curl "http://localhost:8000/v1/reference/airports?country_code=US&limit=200" | jq '.items | length'

# JFK 검색
curl "http://localhost:8000/v1/reference/airports?q=JFK" | jq

# 모든 미국 공항 (active_only=false)
curl "http://localhost:8000/v1/reference/airports?country_code=US&active_only=false&limit=200" | jq '.items | length'
```

## 4. 동기화 실행

### 공항 데이터 동기화
```bash
# Poetry 환경에서 실행
poetry run python -m app.tasks.sync_airports --log-level INFO

# 동기화 결과 확인
# - 동기화된 국가 개수
# - 동기화된 공항 개수
# - 스킵된 공항 개수
```

### 동기화 전 확인 사항
1. **MOLIT API Key 설정 확인**
   ```bash
   # .env 파일에 MOLIT_SERVICE_KEY가 설정되어 있는지 확인
   grep MOLIT_SERVICE_KEY .env
   ```

2. **DB 연결 확인**
   ```bash
   # MySQL이 실행 중인지 확인
   docker ps | grep mysql
   ```

3. **네트워크 연결 확인**
   - MOLIT API 서버 접근 가능 여부 확인

## 5. 문제 해결

### 문제: 공항 데이터가 0개
**원인:**
- 동기화가 실행되지 않았음
- MOLIT API Key가 설정되지 않음
- DB 연결 실패

**해결:**
1. MOLIT API Key 설정 확인
2. 동기화 실행: `poetry run python -m app.tasks.sync_airports`
3. DB 연결 확인

### 문제: JFK가 목록에 없음
**원인:**
- MOLIT API 데이터에 JFK가 포함되지 않았을 수 있음
- 동기화 과정에서 스킵됨
- 국가 코드 매핑 실패

**해결:**
1. 동기화 로그 확인 (스킵된 공항 확인)
2. DB에서 직접 확인: `SELECT * FROM airports WHERE iata_code = 'JFK';`
3. MOLIT API 원본 데이터 확인

### 문제: 미국 공항이 적음
**원인:**
- MOLIT API가 모든 미국 공항을 제공하지 않을 수 있음
- 동기화 과정에서 많은 공항이 스킵됨

**해결:**
1. 동기화 로그의 "skipped" 개수 확인
2. MOLIT API 원본 데이터 확인
3. `resolve_country_code` 함수 로직 확인

## 6. 예상 결과

정상적으로 동기화된 경우:
- 국가: 최소 2개 이상 (KR, US 포함)
- 미국 공항: 최소 10개 이상 (주요 공항 포함)
- 한국 공항: 최소 5개 이상 (ICN, GMP 등)
- JFK 공항: 반드시 포함되어야 함

## 7. 추가 디버깅

### 동기화 과정 상세 로그
```bash
poetry run python -m app.tasks.sync_airports --log-level DEBUG
```

### 캐시 초기화 (동기화 후)
```python
from app.services.airport_directory import invalidate_directory_cache
invalidate_directory_cache()
```

### 수동으로 공항 추가 테스트
테스트 코드 참고: `tests/test_airport_directory.py`




