@echo off
setlocal
set "PYTHONPATH=%~dp0selenium_lib;%~dp0..\deps"
set "SE_CACHE_PATH=%~dp0drivers"
set "SE_AVOID_STATS=true"
set "PYTHONDONTWRITEBYTECODE=1"
"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" "%~dp0ia_whats_new.py" %*
if errorlevel 1 echo No update. Drag a saved IA What's New HTML page onto this launcher to import it.
pause
