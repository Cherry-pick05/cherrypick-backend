#!/usr/bin/env python3
"""공항 데이터 동기화 상태 확인 스크립트

실행 방법:
    poetry run python check_airport_sync_status.py
    또는
    python -m check_airport_sync_status (poetry 환경에서)
"""

import sys
from pathlib import Path

# 프로젝트 루트를 sys.path에 추가
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from sqlalchemy import select, func
from app.db.session import SessionLocal
from app.db.models.airport import Airport
from app.db.models.country import Country
from app.services.airport_directory import AirportDirectorySynchronizer, MolitAirportClient
from app.core.config import settings

def check_db_status():
    """DB에 있는 공항 데이터 상태 확인"""
    print("=" * 70)
    print("공항 데이터 동기화 상태 확인")
    print("=" * 70)
    
    db = SessionLocal()
    try:
        # 1. 국가 데이터 확인
        country_count = db.scalar(select(func.count(Country.code)))
        print(f"\n[1] DB 국가 데이터: {country_count}개")
        
        if country_count > 0:
            countries = db.scalars(select(Country).limit(10)).all()
            print("   주요 국가:")
            for country in countries:
                print(f"     - {country.code}: {country.name_en} ({country.name_ko})")
        else:
            print("   ⚠️  국가 데이터가 없습니다!")
        
        # 2. 공항 데이터 확인
        airport_count = db.scalar(select(func.count(Airport.airport_id)))
        print(f"\n[2] DB 공항 데이터: {airport_count}개")
        
        if airport_count > 0:
            # 국가별 공항 수
            us_airport_count = db.scalar(
                select(func.count(Airport.airport_id))
                .where(Airport.country_code == "US")
            )
            kr_airport_count = db.scalar(
                select(func.count(Airport.airport_id))
                .where(Airport.country_code == "KR")
            )
            print(f"   - 미국(US): {us_airport_count}개")
            print(f"   - 한국(KR): {kr_airport_count}개")
            
            # 주요 공항 확인
            print("\n   [주요 공항 확인]")
            major_airports = ["JFK", "LAX", "ICN", "ORD", "ATL", "DFW", "DEN", "SFO"]
            for code in major_airports:
                airport = db.scalar(
                    select(Airport).where(Airport.iata_code == code)
                )
                if airport:
                    print(f"     ✓ {code}: {airport.name_en} ({airport.country_code})")
                else:
                    print(f"     ✗ {code}: 없음")
            
            # JFK 상세 정보
            jfk = db.scalar(select(Airport).where(Airport.iata_code == "JFK"))
            if jfk:
                print(f"\n   [JFK 상세 정보]")
                print(f"     - IATA: {jfk.iata_code}")
                print(f"     - ICAO: {jfk.icao_code or 'N/A'}")
                print(f"     - 이름(영문): {jfk.name_en}")
                print(f"     - 이름(한글): {jfk.name_ko or 'N/A'}")
                print(f"     - 도시: {jfk.city_en or 'N/A'}")
                print(f"     - 국가: {jfk.country_code}")
            else:
                print(f"\n   ✗ JFK 공항이 DB에 없습니다!")
        else:
            print("   ⚠️  공항 데이터가 없습니다!")
            print("   → 공항 동기화를 실행해야 합니다: python -m app.tasks.sync_airports")
        
        # 3. MOLIT API 설정 확인
        print(f"\n[3] MOLIT API 설정:")
        print(f"   - API Key: {'설정됨' if settings.molit_service_key else '⚠️  설정 안됨'}")
        print(f"   - Base URL: {settings.molit_airport_base_url}")
        print(f"   - Dataset ID: {settings.molit_airport_dataset_id}")
        
        if not settings.molit_service_key:
            print("   ⚠️  MOLIT API Key가 설정되지 않았습니다!")
            print("   → 환경 변수 MOLIT_SERVICE_KEY를 설정하세요.")
        
        # 4. 동기화 테스트 (실제 API 호출 없이 설정만 확인)
        print(f"\n[4] 동기화 준비 상태:")
        try:
            client = MolitAirportClient()
            print("   ✓ MOLIT 클라이언트 초기화 성공")
            print(f"   → 동기화 실행: python -m app.tasks.sync_airports")
        except Exception as e:
            print(f"   ✗ MOLIT 클라이언트 초기화 실패: {e}")
            print(f"   → API 설정을 확인하세요.")
        
        # 5. 서비스 중인 국가 설정 확인
        print(f"\n[5] 서비스 설정:")
        print(f"   - 서비스 중인 국가: {settings.supported_countries}")
        
        if "US" in settings.supported_countries and us_airport_count == 0:
            print("   ⚠️  미국이 서비스 국가로 설정되어 있지만 공항 데이터가 없습니다!")
        if "KR" in settings.supported_countries and kr_airport_count == 0:
            print("   ⚠️  한국이 서비스 국가로 설정되어 있지만 공항 데이터가 없습니다!")
            
    finally:
        db.close()

def test_sync():
    """동기화 테스트 (실제 실행은 하지 않고 준비 상태만 확인)"""
    print("\n" + "=" * 70)
    print("동기화 실행 테스트")
    print("=" * 70)
    print("\n실제 동기화를 실행하려면:")
    print("  python -m app.tasks.sync_airports --log-level INFO")
    print("\n또는:")
    print("  poetry run python -m app.tasks.sync_airports")

if __name__ == "__main__":
    check_db_status()
    test_sync()

