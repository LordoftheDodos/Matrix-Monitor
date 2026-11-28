@echo off
rem Puts a "Matrix Rain" shortcut with your logo on the Desktop (uses matrix.exe if built).
set "T=%~dp0matrix.exe"
if not exist "%T%" set "T=%~dp0matrix.cmd"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Matrix Rain.lnk'); $s.TargetPath='%T%'; $s.WorkingDirectory='%~dp0'; $s.IconLocation='%~dp0matrix.ico'; $s.WindowStyle=7; $s.Save()"
echo Desktop shortcut created.
pause
