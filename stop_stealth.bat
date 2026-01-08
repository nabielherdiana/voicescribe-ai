@echo off
REM Stop stealth interview recorder

echo Stopping Interview Recorder...

REM Kill pythonw processes running stealth_recorder
taskkill /F /IM pythonw.exe 2>nul

REM Also try regular python
for /f "tokens=2" %%a in ('tasklist /FI "IMAGENAME eq python.exe" /FO LIST ^| find "PID:"') do (
    wmic process where "ProcessId=%%a" get CommandLine 2>nul | find "stealth_recorder" >nul && taskkill /F /PID %%a 2>nul
)

echo Done! Check recordings folder for transcript.
pause
