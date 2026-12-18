@echo off
setlocal
set "PYTHONPATH=%~dp0..\..\deps"
set "PYTHONDONTWRITEBYTECODE=1"
"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" "%~dp0merge.py" %*
pause
