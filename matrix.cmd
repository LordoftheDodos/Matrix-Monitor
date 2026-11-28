@echo off
rem Runs matrix.exe if you built it, otherwise the Python version.
rem Examples:  matrix | matrix --fullscreen | matrix open notes | matrix learn | matrix help
if exist "%~dp0matrix.exe" (
  start "" "%~dp0matrix.exe" %*
  exit /b
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
  start "" pythonw "%~dp0matrix_monitor.py" %*
) else (
  python "%~dp0matrix_monitor.py" %*
)
