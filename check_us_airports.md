# 미국 공항 목록 확인 방법

현재 서비스에 등록된 미국 공항 목록을 확인하는 여러 방법입니다.

## 1. API 호출 (curl)

### 모든 미국 공항 조회
```bash
curl -X GET "http://localhost:8000/v1/reference/airports?country_code=US&limit=200" \
  -H "Content-Type: application/json" | jq
```

### JFK 공항 검색
```bash
curl -X GET "http://localhost:8000/v1/reference/airports?q=JFK" \
  -H "Content-Type: application/json" | jq
```

### 케네디 공항 검색 (한글명)
```bash
curl -X GET "http://localhost:8000/v1/reference/airports?q=케네디" \
  -H "Content-Type: application/json" | jq
```

### New York 공항 검색
```bash
curl -X GET "http://localhost:8000/v1/reference/airports?q=New York" \
  -H "Content-Type: application/json" | jq
```

### active_only=false로 모든 미국 공항 조회 (DB에 있는 모든 공항)
```bash
curl -X GET "http://localhost:8000/v1/reference/airports?country_code=US&active_only=false&limit=200" \
  -H "Content-Type: application/json" | jq
```

## 2. Python 스크립트

### 방법 1: API 호출 방식
```python
import requests
import json

BASE_URL = "http://localhost:8000"

def get_us_airports(active_only=True, limit=200):
    """미국 공항 목록 조회"""
    url = f"{BASE_URL}/v1/reference/airports"
    params = {
        "country_code": "US",
        "active_only": active_only,
        "limit": limit
    }
    response = requests.get(url, params=params)
    response.raise_for_status()
    return response.json()

# 활성화된 미국 공항 조회
airports = get_us_airports(active_only=True, limit=200)
print(f"총 {len(airports['items'])}개의 미국 공항")
for airport in airports['items']:
    print(f"  {airport['iata_code']}: {airport['name_en']} ({airport.get('name_ko', 'N/A')})")
```

### 방법 2: 직접 DB 조회 방식
```python
from app.db.session import SessionLocal
from app.services.airport_directory import AirportDirectoryService

def list_us_airports_from_db(active_only=True):
    """DB에서 직접 미국 공항 조회"""
    db = SessionLocal()
    try:
        service = AirportDirectoryService(db)
        airports = service.search(
            q=None,
            country_code="US",
            limit=200,
            active_only=active_only
        )
        return airports
    finally:
        db.close()

# 활성화된 미국 공항
airports = list_us_airports_from_db(active_only=True)
print(f"총 {len(airports)}개의 미국 공항:")
for airport in airports:
    print(f"  {airport['iata_code']}: {airport['name_en']} ({airport.get('name_ko', 'N/A')})")

# JFK 포함 여부 확인
jfk_airports = [a for a in airports if a['iata_code'] == 'JFK']
if jfk_airports:
    print(f"\n✓ JFK 공항 발견: {jfk_airports[0]['name_en']}")
else:
    print("\n✗ JFK 공항이 목록에 없습니다.")
```

## 3. 간단한 디버깅 스크립트

파일명: `check_us_airports.py`

```python
#!/usr/bin/env python3
"""미국 공항 목록 확인 스크립트"""

import sys
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from app.db.session import SessionLocal
from app.services.airport_directory import AirportDirectoryService
from app.core.config import settings

def main():
    print("=" * 60)
    print("미국 공항 목록 확인")
    print("=" * 60)
    print(f"서비스 중인 국가: {settings.supported_countries}\n")
    
    db = SessionLocal()
    try:
        service = AirportDirectoryService(db)
        
        # active_only=True (서비스 중인 국가만)
        print("\n[1] active_only=True (서비스 중인 국가의 공항만)")
        print("-" * 60)
        active_airports = service.search(
            q=None,
            country_code="US",
            limit=200,
            active_only=True
        )
        print(f"총 {len(active_airports)}개 공항\n")
        for airport in active_airports[:20]:  # 처음 20개만 출력
            print(f"  {airport['iata_code']:3} | {airport['name_en']:40} | {airport.get('city_en', 'N/A')}")
        if len(active_airports) > 20:
            print(f"  ... 외 {len(active_airports) - 20}개 공항")
        
        # JFK 확인
        jfk_in_active = [a for a in active_airports if a['iata_code'] == 'JFK']
        if jfk_in_active:
            print(f"\n✓ JFK 공항 포함됨: {jfk_in_active[0]['name_en']}")
        else:
            print("\n✗ JFK 공항이 active_only=True 목록에 없습니다.")
        
        # active_only=False (DB에 있는 모든 공항)
        print("\n[2] active_only=False (DB의 모든 미국 공항)")
        print("-" * 60)
        all_airports = service.search(
            q=None,
            country_code="US",
            limit=200,
            active_only=False
        )
        print(f"총 {len(all_airports)}개 공항\n")
        
        # 주요 공항 코드 목록
        major_codes = ['JFK', 'LAX', 'ORD', 'DFW', 'DEN', 'ATL', 'SFO', 'LAS', 'SEA', 'MIA']
        found_major = [a for a in all_airports if a['iata_code'] in major_codes]
        print("주요 공항:")
        for airport in found_major:
            print(f"  {airport['iata_code']:3} | {airport['name_en']}")
        
        # JFK 확인
        jfk_in_all = [a for a in all_airports if a['iata_code'] == 'JFK']
        if jfk_in_all:
            print(f"\n✓ JFK 공항 DB에 존재: {jfk_in_all[0]['name_en']}")
        else:
            print("\n✗ JFK 공항이 DB에 없습니다. 공항 데이터 동기화가 필요합니다.")
            
    finally:
        db.close()

if __name__ == "__main__":
    main()
```

## 4. 실행 방법

### API 호출 테스트
```bash
# 서버가 실행 중이어야 함
curl -X GET "http://localhost:8000/v1/reference/airports?country_code=US&limit=200" | jq '.items[] | {iata_code, name_en, city_en}'
```

### Python 스크립트 실행
```bash
# 방법 1: 직접 실행
python check_us_airports.py

# 방법 2: 모듈로 실행
python -m check_us_airports
```

## 5. 주요 확인 사항

1. **JFK 포함 여부**: JFK가 목록에 있는지 확인
2. **공항 개수**: 미국 공항이 몇 개나 있는지 확인
3. **active_only 동작**: active_only=True/False에 따른 차이 확인
4. **데이터 동기화**: DB에 공항 데이터가 동기화되어 있는지 확인

## 6. 문제 해결

### JFK가 안 나오는 경우
1. 공항 데이터 동기화 확인:
   ```bash
   python -m app.tasks.sync_airports
   ```
2. 활성 국가 코드 확인:
   ```python
   from app.core.config import settings
   print(settings.supported_countries)  # ['KR', 'US'] 여야 함
   ```
3. DB에서 직접 확인:
   ```sql
   SELECT * FROM airports WHERE country_code = 'US' ORDER BY name_en;
   SELECT * FROM airports WHERE iata_code = 'JFK';
   ```




