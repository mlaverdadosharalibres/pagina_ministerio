@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Falta el entorno Python. Consulte la instalacion en README.md.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" vista_previa.py
if errorlevel 1 (
  echo No se pudo abrir la vista previa. Revise el error anterior.
  pause
  exit /b 1
)
