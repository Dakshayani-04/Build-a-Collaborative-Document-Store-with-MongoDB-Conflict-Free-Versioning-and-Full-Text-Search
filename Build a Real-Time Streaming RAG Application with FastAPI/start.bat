@echo off
REM Quick start script for Windows

echo ==========================================
echo Real-Time Streaming RAG Application
echo Quick Start Script (Windows)
echo ==========================================
echo.

REM Check Docker
where docker >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo Error: Docker is not installed or not in PATH
    exit /b 1
)

where docker-compose >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo Error: Docker Compose is not installed or not in PATH
    exit /b 1
)

REM Check .env file
if not exist .env (
    echo Creating .env from template...
    copy .env.example .env
    echo Please edit .env and add your OpenAI API key
    exit /b 1
)

echo [+] Environment checks passed
echo.

REM Build and start services
echo [*] Building Docker images...
docker-compose build

echo.
echo [*] Starting services...
docker-compose up -d

echo.
echo [*] Waiting for services...
timeout /t 10

echo.
echo [*] Checking service health...

powershell -Command "try { Invoke-WebRequest http://localhost:8000/health | Out-Null; Write-Host '[+] Backend is running' } catch { Write-Host '[-] Backend failed'; exit 1 }"

echo.
echo ==========================================
echo [+] All services started!
echo ==========================================
echo.
echo Access the application:
echo   Frontend:  http://localhost:3000
echo   API:       http://localhost:8000
echo   API Docs:  http://localhost:8000/docs
echo.
echo View logs:
echo   docker-compose logs -f backend
echo.
echo Stop services:
echo   docker-compose down
echo.
