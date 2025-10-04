@echo off
echo ===============================================
echo    Construction de Therapeute OneFile
echo ===============================================
echo.

REM Vérification de Python et PyInstaller
echo [1/5] Vérification de l'environnement...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERREUR: Python n'est pas installé ou pas dans le PATH
    pause
    exit /b 1
)

pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [1/5] Installation de PyInstaller...
    pip install pyinstaller>=5.0.0
    if errorlevel 1 (
        echo ERREUR: Impossible d'installer PyInstaller
        pause
        exit /b 1
    )
)

echo [1/5] Environnement OK
echo.

REM Nettoyage des builds précédents
echo [2/5] Nettoyage des builds précédents...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if exist "__pycache__" rmdir /s /q "__pycache__"
for /d /r . %%d in (__pycache__) do @if exist "%%d" rmdir /s /q "%%d"
echo [2/5] Nettoyage terminé
echo.

REM Installation des dépendances
echo [3/5] Vérification des dépendances...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERREUR: Impossible d'installer les dépendances
    pause
    exit /b 1
)
echo [3/5] Dépendances OK
echo.

REM Construction avec PyInstaller
echo [4/5] Construction de l'exécutable onefile...
echo Ceci peut prendre plusieurs minutes...
echo.

pyinstaller --clean Therapeute_onefile.spec
if errorlevel 1 (
    echo.
    echo ERREUR: La construction a échoué
    echo Vérifiez les messages d'erreur ci-dessus
    pause
    exit /b 1
)

echo.
echo [4/5] Construction terminée avec succès
echo.

REM Vérification du résultat
echo [5/5] Vérification du résultat...
if exist "dist\Therapeute.exe" (
    echo ✓ Exécutable créé: dist\Therapeute.exe
    for %%I in ("dist\Therapeute.exe") do echo   Taille: %%~zI octets
    echo.
    echo ===============================================
    echo    CONSTRUCTION TERMINÉE AVEC SUCCÈS
    echo ===============================================
    echo.
    echo L'exécutable est disponible dans: dist\Therapeute.exe
    echo.
    echo Ce fichier contient:
    echo - Tous les modules de l'application
    echo - Les modèles de tests thérapeutiques
    echo - Les templates de dépenses par défaut
    echo - Les templates de rapports HTML
    echo - Le système d'aide intégré
    echo - Toutes les dépendances nécessaires
    echo.
    echo Vous pouvez copier cet exécutable sur n'importe quel
    echo ordinateur Windows pour utiliser l'application.
    echo.
) else (
    echo ERREUR: L'exécutable n'a pas été créé
    echo Vérifiez les erreurs dans les logs ci-dessus
)

echo Appuyez sur une touche pour fermer...
pause >nul

