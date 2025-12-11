#!/usr/bin/env python3
"""
최소한의 국가/공항 데이터를 DB에 직접 넣는 스크립트
(MOLIT API 없이 빠르게 테스트하기 위한 임시 방편)
"""
import logging
from app.db.session import SessionLocal
from app.db.models.country import Country
from app.db.models.airport import Airport
from sqlalchemy import delete

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 최소한의 한국/미국 데이터
COUNTRIES = [
    {
        "code": "KR",
        "name_en": "South Korea",
        "name_ko": "대한민국",
        "region_group": "동북아시아",
        "iso3_code": "KOR"
    },
    {
        "code": "US",
        "name_en": "United States",
        "name_ko": "미국",
        "region_group": "북미",
        "iso3_code": "USA"
    },
]

AIRPORTS = [
    # 한국 공항
    {
        "iata_code": "ICN",
        "icao_code": "RKSI",
        "name_en": "Incheon International Airport",
        "name_ko": "인천국제공항",
        "city_en": "Seoul",
        "city_ko": "서울",
        "region_group": "동북아시아",
        "country_code": "KR"
    },
    {
        "iata_code": "GMP",
        "icao_code": "RKSS",
        "name_en": "Gimpo International Airport",
        "name_ko": "김포국제공항",
        "city_en": "Seoul",
        "city_ko": "서울",
        "region_group": "동북아시아",
        "country_code": "KR"
    },
    {
        "iata_code": "CJU",
        "icao_code": "RKPC",
        "name_en": "Jeju International Airport",
        "name_ko": "제주국제공항",
        "city_en": "Jeju",
        "city_ko": "제주",
        "region_group": "동북아시아",
        "country_code": "KR"
    },
    # 미국 주요 공항
    {
        "iata_code": "LAX",
        "icao_code": "KLAX",
        "name_en": "Los Angeles International Airport",
        "name_ko": "로스앤젤레스 국제공항",
        "city_en": "Los Angeles",
        "city_ko": "로스앤젤레스",
        "region_group": "북미",
        "country_code": "US"
    },
    {
        "iata_code": "JFK",
        "icao_code": "KJFK",
        "name_en": "John F. Kennedy International Airport",
        "name_ko": "존 F. 케네디 국제공항",
        "city_en": "New York",
        "city_ko": "뉴욕",
        "region_group": "북미",
        "country_code": "US"
    },
    {
        "iata_code": "SFO",
        "icao_code": "KSFO",
        "name_en": "San Francisco International Airport",
        "name_ko": "샌프란시스코 국제공항",
        "city_en": "San Francisco",
        "city_ko": "샌프란시스코",
        "region_group": "북미",
        "country_code": "US"
    },
]

def main():
    db = SessionLocal()
    try:
        logger.info("🧹 기존 데이터 삭제 중...")
        db.execute(delete(Airport))
        db.execute(delete(Country))
        db.commit()
        
        logger.info(f"🌍 {len(COUNTRIES)}개 국가 데이터 삽입 중...")
        for country_data in COUNTRIES:
            country = Country(**country_data)
            db.add(country)
        
        logger.info(f"✈️ {len(AIRPORTS)}개 공항 데이터 삽입 중...")
        for airport_data in AIRPORTS:
            airport = Airport(**airport_data)
            db.add(airport)
        
        db.commit()
        logger.info("✅ 최소 데이터 삽입 완료!")
        logger.info(f"   - 국가: {len(COUNTRIES)}개 (KR, US)")
        logger.info(f"   - 공항: {len(AIRPORTS)}개 (ICN, GMP, CJU, LAX, JFK, SFO)")
        
    except Exception as e:
        logger.error(f"❌ 에러 발생: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()

