#!/usr/bin/env python3
"""공항 캐시 무효화 스크립트"""

import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

from app.services.airport_directory import invalidate_directory_cache

if __name__ == "__main__":
    print("공항 캐시를 무효화합니다...")
    invalidate_directory_cache()
    print("✓ 캐시 무효화 완료")




