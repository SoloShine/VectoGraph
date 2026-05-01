@echo off
echo Starting VectoGraph...
echo.
echo  Dev mode (hot reload):
echo    1. Terminal 1: cd backend ^&^& python main.py
echo    2. Terminal 2: cd frontend ^&^& npm run dev
echo    3. Open http://localhost:5173
echo.
echo  Production mode (single process):
echo    1. cd frontend ^&^& npm run build
echo    2. cd backend ^&^& python main.py
echo    3. Open http://localhost:8000
echo.

if "%1"=="dev" goto dev
if "%1"=="build" goto build
goto prod

:dev
echo Starting in DEV mode...
start "Backend" cmd /k "cd /d %~dp0backend && python main.py"
start "Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"
goto end

:build
echo Building frontend...
cd /d %~dp0frontend
call npm run build
echo Starting backend...
cd /d %~dp0backend
python main.py
goto end

:prod
echo Checking if frontend is built...
if not exist "%~dp0backend\static\index.html" (
    echo Frontend not built. Building now...
    cd /d %~dp0frontend
    call npm run build
)
echo Starting VectoGraph at http://localhost:8000
cd /d %~dp0backend
python main.py
goto end

:end
