@echo off
setlocal
set "PYTHONPATH="
set "PYTHONHOME="

if defined PINDOU_PYTHON (
  "%PINDOU_PYTHON%" "%~dp0pindou_generate.py" %*
) else (
  py -3 "%~dp0pindou_generate.py" %*
)

exit /b %ERRORLEVEL%
