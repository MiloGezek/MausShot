@echo off
rem Beendet eine laufende MausShot-Instanz (auch die unsichtbare Autostart-Variante)
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and $_.CommandLine -like '*mausshot.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host ('beendet: PID ' + $_.ProcessId) }"
echo MausShot beendet.
pause
