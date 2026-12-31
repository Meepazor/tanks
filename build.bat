@echo off
rem Double-click to make the version to share. The zip to upload ends up in the dist folder.
setlocal
cd /d "%~dp0"
set "NAME=Barter 4 Battle"
set "TOOLS=build\tools\Scripts\python.exe"

if not exist "%TOOLS%" (
    echo Getting the build tools. This only happens the first time.
    py -3 -m venv build\tools || goto failed
)
"%TOOLS%" -m pip install --quiet --disable-pip-version-check pyinstaller==6.22.3 pygame-ce==2.5.8 || goto failed

"%TOOLS%" -m PyInstaller main.py --name "%NAME%" --windowed --noconfirm --clean --log-level WARN ^
    --specpath build --workpath build\work --distpath dist --add-data "%CD%\settings;settings" || goto failed
copy /y "HOW TO PLAY.txt" "dist\%NAME%\" >nul || goto failed

echo Making the zip...
"%TOOLS%" -c "import shutil, sys; shutil.make_archive('dist/' + sys.argv[1], 'zip', 'dist', sys.argv[1])" "%NAME%" || goto failed

echo.
echo Done. Upload this file to itch.io:
echo   %CD%\dist\%NAME%.zip
if not "%~1"=="nopause" pause
exit /b 0

:failed
echo.
echo The build failed. The reason should be shown above.
if not "%~1"=="nopause" pause
exit /b 1
