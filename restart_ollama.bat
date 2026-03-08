@echo off
echo ========================================
echo Restarting Ollama Service
echo ========================================

echo.
echo [1/3] Stopping Ollama...
taskkill /IM ollama.exe /F 2>nul
timeout /t 2 /nobreak >nul

echo [2/3] Cleaning up locks...
REM 删除可能的锁文件
del /F /Q "%USERPROFILE%\.ollama\models\blobs\*.lock" 2>nul

echo [3/3] Starting Ollama...
start "" ollama serve

echo.
echo Waiting for Ollama to start...
timeout /t 5 /nobreak >nul

echo.
echo Testing connection...
curl -s http://localhost:11434/api/version
echo.

echo ========================================
echo Ollama restarted successfully!
echo ========================================
pause
