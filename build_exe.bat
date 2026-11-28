@echo off
rem Builds a single-file matrix.exe with your logo (no Python needed to run it afterwards).
cd /d "%~dp0"
echo Installing build tools...
python -m pip install --upgrade pyinstaller pygame psutil pystray pillow
if errorlevel 1 goto fail
echo.
echo Building matrix.exe ...
python -m PyInstaller --noconfirm --clean --onefile --noconsole --name matrix --icon matrix.ico --add-data "glyphs.png;." --add-data "glyphs.json;." --add-data "icon.png;." --hidden-import pystray._win32 matrix_monitor.py
if errorlevel 1 goto fail
copy /y dist\matrix.exe matrix.exe >nul
echo.
echo Done: %~dp0matrix.exe  (icon: matrix.ico)
echo Next: run install_command.bat so you can type "matrix" in any terminal.
echo If the icon looks stale in Explorer, it is Windows caching - restart Explorer or rename the file.
pause
exit /b 0

:fail
echo.
echo Build failed - see the messages above.
pause
exit /b 1
