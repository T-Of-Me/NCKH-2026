@echo off

if "%~1"=="" (
    echo Usage: patch.bat ^<version^> ^(1.4.3^|1.4.7^|1.4.9^)
    exit /b 1
)

set "version=%~1"
if not "%version%"=="1.4.3" if not "%version%"=="1.4.7" if not "%version%"=="1.4.9" (
    echo Invalid version. Please use 1.4.3, 1.4.7 or 1.4.9
    exit /b 1
)

for %%i in ("%~dp0") do set script_dir=%%~fi
for /f "tokens=1" %%i in ('docker ps ^| findstr /i "web"') do set container_name=%%i

if not "%container_name%"=="" (
    for /f "tokens=*" %%a in ('docker cp "%script_dir%\about_%version%.inc" "%container_name%:/var/www/html/webmail/program/steps/settings/about.inc"') do echo %%a
    for /f "tokens=*" %%a in ('docker exec -it "%container_name%" chown 501:cdrw /var/www/html/webmail/program/steps/settings/about.inc') do echo %%a
    for /f "tokens=*" %%a in ('docker cp "%script_dir%\rcube_washtml_%version%.php" "%container_name%:/var/www/html/webmail/program/lib/Roundcube/rcube_washtml.php"') do echo %%a
    for /f "tokens=*" %%a in ('docker exec -it "%container_name%" chown 501:cdrw /var/www/html/webmail/program/lib/Roundcube/rcube_washtml.php') do echo %%a
) else (
    echo No container found with 'web' in its name.
)

echo Patch %version% applied successfully.