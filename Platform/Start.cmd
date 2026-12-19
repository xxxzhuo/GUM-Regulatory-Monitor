@echo off
cd /d "%~dp0"
set "PY=..\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
 py -3.12 -m venv .venv
 if errorlevel 1 goto error
)
"%PY%" -c "import flask,requests,bs4,onnxruntime,tokenizers,pypdf,dotenv,waitress,numpy; assert hasattr(tokenizers.Tokenizer,'enable_padding')" 2>nul
if errorlevel 1 (
 "%PY%" -m pip install -r requirements.txt
 if errorlevel 1 goto error
)
"%PY%" start_local.py
if errorlevel 1 goto error
exit /b 0
:error
echo Check Python 3.12 and the installation messages above.
pause
