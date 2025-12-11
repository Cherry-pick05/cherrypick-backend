# 서버를 백그라운드로 실행하는 스크립트
# PowerShell에서 실행: .\start_server_background.ps1

Write-Host "서버를 백그라운드로 시작합니다..." -ForegroundColor Yellow

# 서버를 새 창에서 실행
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD'; python -m uvicorn app.main:app --port 8001"

Write-Host "서버가 새 창에서 실행되었습니다." -ForegroundColor Green
Write-Host "이 터미널에서는 Flutter 앱을 실행할 수 있습니다." -ForegroundColor Cyan

