@echo off
echo ========================================
echo    AlgoCompiler Web Server
echo ========================================
echo.
echo Clearing parser cache...
del /Q src\compiler\parser.out 2>nul
del /Q src\compiler\parsetab.py 2>nul
echo.
echo Starting AlgoCompiler web server...
echo Server will be available at: http://localhost:5000
echo Press Ctrl+C to stop the server
echo.
set FLASK_DEBUG=1
set PYTHONPATH=src
venv\Scripts\python.exe -m web.app
pause
