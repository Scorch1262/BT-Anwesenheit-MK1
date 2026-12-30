@echo off
REM ============================================================
REM  BT-Anwesenheit-MK1 Offline-Build-Kit v2.0.0
REM  Schritt 3 von 3 - auf dem Windows-10-PC ausfuehren.
REM
REM  Baut aus dem Quellcode die exe - genauso wie der
REM  GitHub-Actions-Workflow (BT-Anwesenheit-MK1.spec, eine einzelne exe)
REM  und stellt dasselbe Paket zusammen wie das GitHub-Release:
REM    fertige_exe\Bosch-WP-Dashboard-MK1-v<Version>-windows\
REM    fertige_exe\Bosch-WP-Dashboard-MK1-v<Version>-windows.zip
REM
REM  Quelle: eine Projekt-ZIP neben diesen Skripten (z. B. "Source
REM  code (zip)" eines Releases) - oder, falls keine ZIP daliegt,
REM  der Projektordner, in dem dieses Kit liegt.
REM ============================================================

setlocal EnableDelayedExpansion
cd /d "%~dp0"
set "KITDIR=%~dp0"
set "APPNAME=BT-Anwesenheit-MK1"

echo.
echo === %APPNAME% Offline-Build-Kit v1.1.0 ===
echo === Schritt 3: exe bauen ===
echo.

if not exist "venv\Scripts\pyinstaller.exe" (
    echo [FEHLER] venv mit PyInstaller wurde nicht gefunden.
    echo Bitte zuerst "2_win10_pakete_installieren.bat" ausfuehren.
    pause
    exit /b 1
)

REM --- Quelle suchen: 1) Projekt-ZIP im Kit-Ordner  2) Projektordner eine Ebene hoeher ---
set "APPDIR="
set "ZIPANZ=0"
set "ZIPDATEI="
for %%Z in ("%KITDIR%*.zip") do (
    set /a ZIPANZ+=1
    set "ZIPDATEI=%%~fZ"
)
if !ZIPANZ! GTR 1 (
    echo [FEHLER] Im Kit-Ordner liegen mehrere ZIP-Dateien - bitte nur eine Projekt-ZIP hineinlegen.
    pause
    exit /b 1
)
if !ZIPANZ! EQU 1 (
    echo Entpacke !ZIPDATEI! ...
    if exist "projekt" rmdir /s /q "projekt"
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Expand-Archive -LiteralPath $env:ZIPDATEI -DestinationPath 'projekt' -Force"
    if errorlevel 1 (
        echo [FEHLER] ZIP konnte nicht entpackt werden.
        pause
        exit /b 1
    )
    for /r "projekt" %%F in (app.py) do (
        if exist "%%F" (
            findstr /m /c:"%APPNAME%" "%%F" >nul 2>nul
            if not errorlevel 1 if not defined APPDIR set "APPDIR=%%~dpF"
        )
    )
    if not defined APPDIR (
        echo [FEHLER] In der ZIP wurde keine app.py von %APPNAME% gefunden.
        pause
        exit /b 1
    )
)
if not defined APPDIR if exist "%KITDIR%..\app.py" set "APPDIR=%KITDIR%..\"
if not defined APPDIR (
    echo [FEHLER] Quellcode nicht gefunden.
    echo Entweder liegt dieser Ordner offline_build_kit im Projektordner
    echo ^(neben app.py^) - oder eine Projekt-ZIP liegt hier im Kit-Ordner.
    pause
    exit /b 1
)
for %%I in ("!APPDIR!.") do set "APPDIR=%%~fI\"
for %%N in (app.py anwesenheit\__init__.py anwesenheit\web.py %APPNAME%.spec icon.ico) do (
    if not exist "!APPDIR!%%N" (
        echo [FEHLER] Datei fehlt: !APPDIR!%%N
        pause
        exit /b 1
    )
)
echo Quelle: !APPDIR!

REM --- Version lesen ---
set "APPVER="
set "AW_INIT=!APPDIR!anwesenheit\__init__.py"
for /f "usebackq delims=" %%V in (`venv\Scripts\python.exe -c "import re,os;m=re.search(r'APP_VERSION\s*=\s*\x22([0-9A-Za-z.\-]+)',open(os.environ['AW_INIT'],encoding='utf-8').read());print(m.group(1) if m else '')"`) do set "APPVER=%%V"
if not defined APPVER (
    echo [FEHLER] Versionsnummer nicht gefunden.
    pause
    exit /b 1
)
echo Version: !APPVER!

set "PKG=%APPNAME%-v!APPVER!-windows"
if not exist "fertige_exe" mkdir "fertige_exe"
if exist "build_tmp" rmdir /s /q "build_tmp"

pushd "!APPDIR!"
echo.
echo Pruefe den Quellcode ^(Tests^) ...
"!KITDIR!venv\Scripts\python.exe" -m unittest discover -s tests
if errorlevel 1 (
    popd
    echo [FEHLER] Tests fehlgeschlagen - Build abgebrochen.
    pause
    exit /b 1
)
echo.
echo Baue %APPNAME%.exe ...
"!KITDIR!venv\Scripts\pyinstaller.exe" --noconfirm --clean ^
    --distpath "!KITDIR!build_tmp\dist" --workpath "!KITDIR!build_tmp\work" "%APPNAME%.spec"
set "PYIERR=!errorlevel!"
popd
if not "!PYIERR!"=="0" (
    echo [FEHLER] Build fehlgeschlagen - siehe Meldungen oben.
    pause
    exit /b 1
)
if not exist "build_tmp\dist\%APPNAME%.exe" (
    echo [FEHLER] PyInstaller lief durch, aber die exe fehlt.
    pause
    exit /b 1
)

echo Selbsttest der exe ...
start "" /wait "build_tmp\dist\%APPNAME%.exe" --selbsttest
if errorlevel 1 (
    echo [FEHLER] Selbsttest der exe fehlgeschlagen.
    pause
    exit /b 1
)

REM --- Paket wie beim GitHub-Release zusammenstellen ---
if exist "fertige_exe\!PKG!" rmdir /s /q "fertige_exe\!PKG!"
if exist "fertige_exe\!PKG!.zip" del /q "fertige_exe\!PKG!.zip"
mkdir "fertige_exe\!PKG!\docs"
move /y "build_tmp\dist\%APPNAME%.exe" "fertige_exe\!PKG!\%APPNAME%.exe" >nul
copy /y "!APPDIR!README.md" "fertige_exe\!PKG!\" >nul
copy /y "!APPDIR!docs\*.*" "fertige_exe\!PKG!\docs\" >nul
powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path 'fertige_exe\!PKG!' -DestinationPath 'fertige_exe\!PKG!.zip' -Force"

if exist "build_tmp" rmdir /s /q "build_tmp"
if exist "projekt" rmdir /s /q "projekt"

echo.
echo ============================================================
echo  FERTIG: %~dp0fertige_exe
dir /b "fertige_exe"
echo ============================================================
echo.
pause
