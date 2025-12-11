# 서버와 Flutter 앱을 모두 실행하는 스크립트
# PowerShell에서 실행: .\start_all.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "CherryPick 개발 환경 시작" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 1. 서버를 새 창에서 실행
Write-Host "[1/2] 백엔드 서버 시작 중..." -ForegroundColor Yellow
$backendPath = $PWD
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$backendPath'; Write-Host '백엔드 서버 실행 중...' -ForegroundColor Green; python -m uvicorn app.main:app --port 8001"

Write-Host "✓ 서버가 새 창에서 실행되었습니다." -ForegroundColor Green
Write-Host ""

# 2. Flutter 앱 실행 (현재 터미널에서)
Write-Host "[2/2] Flutter 앱 시작 중..." -ForegroundColor Yellow
Write-Host ""

$flutterPath = Join-Path $backendPath "..\cherrypick-app"
if (Test-Path $flutterPath) {
    cd $flutterPath
    Write-Host "Flutter 앱 디렉토리로 이동: $flutterPath" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Flutter 앱을 실행합니다..." -ForegroundColor Yellow
    flutter run
} else {
    Write-Host "❌ Flutter 앱 디렉토리를 찾을 수 없습니다: $flutterPath" -ForegroundColor Red
    Write-Host "수동으로 Flutter 앱을 실행해주세요." -ForegroundColor Yellow
}

