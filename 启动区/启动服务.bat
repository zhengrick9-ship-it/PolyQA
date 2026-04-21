@echo off
title Poly Q&A v3 Launcher

echo ========================================
echo   Poly Q&A v3 - Start Services
echo ========================================
echo.

echo Releasing ports 3000 and 8011...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ports = @(3000, 8011); " ^
  "Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | " ^
  "Where-Object { $ports -contains $_.LocalPort } | " ^
  "Select-Object -ExpandProperty OwningProcess -Unique | " ^
  "ForEach-Object { Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue }"

timeout /t 2 /nobreak >nul

cd /d G:\AI\Project\PolyQAv3\backend
start "PolyQAv3-Backend" cmd /c "uvicorn main:app --host 0.0.0.0 --port 8011"

timeout /t 3 /nobreak >nul

cd /d G:\AI\Project\PolyQAv3\frontend
start "PolyQAv3-Frontend" cmd /c "npm run dev"

echo.
echo ========================================
echo   Services Started!
echo ========================================
echo   Backend: http://192.168.101.218:8011
echo   Frontend: http://192.168.101.218:3000
echo ========================================
echo.
pause
