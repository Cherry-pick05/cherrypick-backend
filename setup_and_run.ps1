# 한 번에 모든 것을 설정하고 서버를 실행하는 스크립트
# PowerShell에서 실행: .\setup_and_run.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "CherryPick Backend 설정 및 실행" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Docker 서비스 확인 및 시작
Write-Host "[1/4] Docker 서비스 확인 중..." -ForegroundColor Yellow
$dockerRunning = docker ps --format "{{.Names}}" | Select-String -Pattern "cherrypick-backend-mysql|cherrypick-backend-redis|cherrypick-backend-localstack"

if (-not $dockerRunning) {
    Write-Host "Docker 서비스 시작 중..." -ForegroundColor Yellow
    docker-compose up -d
    Write-Host "Docker 서비스가 시작되었습니다. 30초 대기 중..." -ForegroundColor Yellow
    Start-Sleep -Seconds 30
} else {
    Write-Host "✓ Docker 서비스가 이미 실행 중입니다." -ForegroundColor Green
}

# 2. 데이터베이스 마이그레이션 실행
Write-Host ""
Write-Host "[2/4] 데이터베이스 마이그레이션 실행 중..." -ForegroundColor Yellow

# Alembic을 사용하여 마이그레이션 실행
$env:MYSQL_ROOT_MIGRATION = "true"
$migrationSuccess = $false

try {
    # alembic 명령어가 있는지 확인
    $alembicCheck = Get-Command alembic -ErrorAction SilentlyContinue
    if ($alembicCheck) {
        Write-Host "Alembic을 사용하여 마이그레이션 실행 중..." -ForegroundColor Yellow
        alembic upgrade head
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✓ 마이그레이션 완료!" -ForegroundColor Green
            $migrationSuccess = $true
        }
    }
} catch {
    Write-Host "⚠ Alembic 실행 중 오류: $_" -ForegroundColor Yellow
}

if (-not $migrationSuccess) {
    Write-Host "Python으로 Alembic 마이그레이션 실행 중..." -ForegroundColor Yellow
    try {
        python -m alembic upgrade head
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✓ 마이그레이션 완료!" -ForegroundColor Green
            $migrationSuccess = $true
        }
    } catch {
        Write-Host "⚠ Python Alembic 실행 중 오류: $_" -ForegroundColor Yellow
    }
}

if (-not $migrationSuccess) {
    Write-Host "⚠ 마이그레이션 실행 실패. 수동으로 실행해주세요:" -ForegroundColor Yellow
    Write-Host "  python -m alembic upgrade head" -ForegroundColor Yellow
}

# 3. 필요한 패키지 확인
Write-Host ""
Write-Host "[3/4] Python 패키지 확인 중..." -ForegroundColor Yellow
try {
    python -c "import fastapi, uvicorn, ultralytics" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ 필요한 패키지가 설치되어 있습니다." -ForegroundColor Green
    } else {
        Write-Host "⚠ 일부 패키지가 누락되었습니다. 설치 중..." -ForegroundColor Yellow
        pip install fastapi uvicorn[standard] pydantic-settings sqlalchemy pymysql alembic boto3 python-dotenv redis cryptography requests google-generativeai beautifulsoup4 lxml playwright pdfplumber airportsdata ultralytics opencv-python-headless pillow numpy
    }
} catch {
    Write-Host "⚠ 패키지 확인 중 오류 발생" -ForegroundColor Yellow
}

# 4. 서버 실행
Write-Host ""
Write-Host "[4/4] 서버 실행 중..." -ForegroundColor Yellow
Write-Host "서버가 http://localhost:8001 에서 실행됩니다." -ForegroundColor Cyan
Write-Host "종료하려면 Ctrl+C를 누르세요." -ForegroundColor Cyan
Write-Host ""

python -m uvicorn app.main:app --port 8001

