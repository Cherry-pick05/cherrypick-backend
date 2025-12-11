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




