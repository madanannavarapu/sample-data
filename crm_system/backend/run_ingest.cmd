@echo off
REM Scheduled ingest job. Usage: run_ingest.cmd telegram|beegru|due
REM Writes one appended log: logs\ingest.log
setlocal
cd /d "%~dp0"
if not exist logs mkdir logs

set JOB=%~1
set SCRIPT=
if /i "%JOB%"=="telegram" set SCRIPT=ingest_telegram.py --media
if /i "%JOB%"=="beegru" set SCRIPT=ingest_beegru.py
if /i "%JOB%"=="due" set SCRIPT=services\scheduler.py --run-due
if "%SCRIPT%"=="" (
  echo usage: run_ingest.cmd telegram^|beegru^|due
  exit /b 2
)

echo ==== %DATE% %TIME% %JOB% ====>> logs\ingest.log
docker start crm-pg >nul 2>&1
REM ping-wait: timeout.exe kills the script when stdin isn't a console (task sessions)
ping -n 6 127.0.0.1 >nul 2>&1
C:\Windows\py.exe %SCRIPT% >> logs\ingest.log 2>&1
echo exit=%ERRORLEVEL%>> logs\ingest.log
