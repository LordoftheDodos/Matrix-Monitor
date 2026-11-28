@echo off
rem Adds this folder to your user PATH so "matrix" works from any terminal.
rem (matrix.exe is used if you built it, otherwise matrix.cmd runs the Python version.)
powershell -NoProfile -Command "$d='%~dp0'.TrimEnd('\'); $p=[Environment]::GetEnvironmentVariable('Path','User'); if (($p -split ';') -notcontains $d) { [Environment]::SetEnvironmentVariable('Path', ($p.TrimEnd(';') + ';' + $d), 'User'); 'Added to PATH: ' + $d } else { 'Already on PATH: ' + $d }"
echo.
echo Open a NEW terminal and type:  matrix
pause
