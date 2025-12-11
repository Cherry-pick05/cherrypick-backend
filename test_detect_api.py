#!/usr/bin/env python3
"""
Detect API 테스트 스크립트
이미지 파일을 서버에 전송하여 Object Detection을 테스트합니다.
"""

import sys
import requests
from pathlib import Path

# 설정
BASE_URL = "http://localhost:8000"
DEVICE_UUID = "test-device-123"
IMAGE_PATH = "C:/Users/ljy57/Desktop/test12111938.png"


def bootstrap_device():
    """디바이스 등록 및 토큰 받기"""
    url = f"{BASE_URL}/v1/bootstrap"
    payload = {
        "device_uuid": DEVICE_UUID,
        "app_version": "1.0.0",
        "os": "test",
        "model": "test",
        "locale": "ko-KR",
        "timezone": "Asia/Seoul",
    }
    
    print("🔹 디바이스 등록 중...")
    response = requests.post(url, json=payload)
    
    if response.status_code not in [200, 201]:
        print(f"❌ 디바이스 등록 실패: {response.status_code}")
        print(response.text)
        return None
    
    data = response.json()
    device_token = data.get("device_token")
    print(f"✅ 디바이스 토큰 받음: {device_token[:20]}...")
    return device_token


def test_detect_api(image_path: str, device_token: str):
    """Detect API 테스트"""
    url = f"{BASE_URL}/v1/detect"
    headers = {
        "X-Device-Token": device_token,
    }
    
    print(f"\n🔹 이미지 전송 중: {image_path}")
    
    with open(image_path, "rb") as f:
        files = {"file": (Path(image_path).name, f, "image/jpeg")}
        response = requests.post(url, headers=headers, files=files)
    
    if response.status_code != 200:
        print(f"❌ Detect API 실패: {response.status_code}")
        print(response.text)
        return
    
    data = response.json()
    labels = data.get("labels", [])
    
    print(f"✅ 감지된 라벨: {labels}")
    print(f"   총 {len(labels)}개 물체 감지됨")


def main():
    """메인 함수"""
    print("=" * 50)
    print("Detect API 테스트")
    print("=" * 50)
    
    # 1. 디바이스 등록
    device_token = bootstrap_device()
    if not device_token:
        print("\n❌ 디바이스 등록 실패. 서버가 실행 중인지 확인하세요.")
        sys.exit(1)
    
    # 2. 이미지 경로 확인
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    elif IMAGE_PATH:
        image_path = IMAGE_PATH
    else:
        print("\n❌ 이미지 경로를 제공해주세요.")
        print("사용법: python test_detect_api.py <이미지_경로>")
        print("예시: python test_detect_api.py test_image.jpg")
        sys.exit(1)
    
    if not Path(image_path).exists():
        print(f"\n❌ 이미지 파일을 찾을 수 없습니다: {image_path}")
        sys.exit(1)
    
    # 3. Detect API 테스트
    test_detect_api(image_path, device_token)
    
    print("\n✅ 테스트 완료!")


if __name__ == "__main__":
    main()

