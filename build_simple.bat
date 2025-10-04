@echo off
echo ===============================================
echo    THERAPEUTE 8.1.11 - BUILD SIMPLE
echo ===============================================
echo.

REM Nettoyer les anciens builds
echo [1/4] Nettoyage...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist *.spec del *.spec

REM Test du script Python
echo [2/4] Test du script...
python -c "import main; print('✅ Script validé')"
if errorlevel 1 (
    echo ❌ ERREUR: Script Python invalide
    pause
    exit /b 1
)

REM Build PyInstaller
echo [3/4] Création exécutable...
echo Ceci peut prendre 2-5 minutes...
pyinstaller --onefile --windowed --name "Therapeute" main.py --noconfirm

REM Vérification
echo [4/4] Vérification...
if exist dist\Therapeute.exe (
    echo.
    echo ✅ SUCCÈS ! Exécutable créé :
    dir dist\Therapeute.exe
    echo.
    echo Voulez-vous tester l'exécutable ? (O/N)
    set /p CHOICE=
    if /i "!CHOICE!"=="O" (
        echo Lancement test...
        start dist\Therapeute.exe
    )
) else (
    echo ❌ ERREUR: Exécutable non créé
    echo Vérifiez les erreurs ci-dessus
)

echo.
pause