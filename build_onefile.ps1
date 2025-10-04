# Script PowerShell pour construire Therapeute OneFile
# Compatible avec PowerShell 5.0+

param(
    [switch]$Clean,
    [switch]$Verbose
)

$ErrorActionPreference = "Stop"

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "    Construction de Therapeute OneFile" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host ""

function Write-Step {
    param([string]$Message, [int]$Step, [int]$Total)
    Write-Host "[$Step/$Total] $Message" -ForegroundColor Yellow
}

function Write-Success {
    param([string]$Message)
    Write-Host "✓ $Message" -ForegroundColor Green
}

function Write-Error {
    param([string]$Message)
    Write-Host "✗ $Message" -ForegroundColor Red
}

try {
    # Étape 1: Vérification de l'environnement
    Write-Step "Vérification de l'environnement..." 1 5
    
    # Vérifier Python
    try {
        $pythonVersion = python --version 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw "Python n'est pas installé ou pas dans le PATH"
        }
        Write-Success "Python détecté: $pythonVersion"
    }
    catch {
        Write-Error "Python n'est pas installé ou pas dans le PATH"
        exit 1
    }
    
    # Vérifier PyInstaller
    try {
        $pyinstallerInfo = pip show pyinstaller 2>&1
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Installation de PyInstaller..." -ForegroundColor Yellow
            pip install pyinstaller>=5.0.0
            if ($LASTEXITCODE -ne 0) {
                throw "Impossible d'installer PyInstaller"
            }
        }
        Write-Success "PyInstaller disponible"
    }
    catch {
        Write-Error "Impossible d'installer PyInstaller"
        exit 1
    }
    
    # Étape 2: Nettoyage
    Write-Step "Nettoyage des builds précédents..." 2 5
    
    $directoriesToClean = @("build", "dist", "__pycache__")
    foreach ($dir in $directoriesToClean) {
        if (Test-Path $dir) {
            Remove-Item -Path $dir -Recurse -Force -ErrorAction SilentlyContinue
            Write-Host "  Supprimé: $dir" -ForegroundColor Gray
        }
    }
    
    # Nettoyage des __pycache__ récursifs
    Get-ChildItem -Path . -Name "__pycache__" -Recurse -Directory | ForEach-Object {
        Remove-Item -Path $_ -Recurse -Force -ErrorAction SilentlyContinue
    }
    
    Write-Success "Nettoyage terminé"
    
    # Étape 3: Installation des dépendances
    Write-Step "Vérification des dépendances..." 3 5
    
    pip install -r requirements.txt --quiet
    if ($LASTEXITCODE -ne 0) {
        throw "Impossible d'installer les dépendances"
    }
    Write-Success "Dépendances installées"
    
    # Étape 4: Construction
    Write-Step "Construction de l'exécutable onefile..." 4 5
    Write-Host "Ceci peut prendre plusieurs minutes..." -ForegroundColor Yellow
    Write-Host ""
    
    $buildArgs = @("--clean", "Therapeute_onefile.spec")
    if ($Verbose) {
        $buildArgs += "--log-level=DEBUG"
    }
    
    & pyinstaller $buildArgs
    
    if ($LASTEXITCODE -ne 0) {
        throw "La construction a échoué"
    }
    
    Write-Success "Construction terminée"
    
    # Étape 5: Vérification du résultat
    Write-Step "Vérification du résultat..." 5 5
    
    $exePath = "dist\Therapeute.exe"
    if (Test-Path $exePath) {
        $fileInfo = Get-Item $exePath
        $sizeMB = [math]::Round($fileInfo.Length / 1MB, 2)
        
        Write-Host ""
        Write-Host "===============================================" -ForegroundColor Green
        Write-Host "    CONSTRUCTION TERMINÉE AVEC SUCCÈS" -ForegroundColor Green
        Write-Host "===============================================" -ForegroundColor Green
        Write-Host ""
        Write-Host "✓ Exécutable créé: $exePath" -ForegroundColor Green
        Write-Host "  Taille: $sizeMB MB" -ForegroundColor Gray
        Write-Host ""
        Write-Host "Ce fichier contient:" -ForegroundColor Cyan
        Write-Host "- Tous les modules de l'application" -ForegroundColor White
        Write-Host "- Les modèles de tests thérapeutiques" -ForegroundColor White
        Write-Host "- Les templates de dépenses par défaut" -ForegroundColor White
        Write-Host "- Les templates de rapports HTML" -ForegroundColor White
        Write-Host "- Le système d'aide intégré" -ForegroundColor White
        Write-Host "- Toutes les dépendances nécessaires" -ForegroundColor White
        Write-Host ""
        Write-Host "Vous pouvez copier cet exécutable sur n'importe quel" -ForegroundColor Yellow
        Write-Host "ordinateur Windows pour utiliser l'application." -ForegroundColor Yellow
        Write-Host ""
        
        # Optionnel: Ouvrir le dossier dist
        if ($PSBoundParameters.ContainsKey('Open')) {
            Invoke-Item "dist"
        }
    }
    else {
        Write-Error "L'exécutable n'a pas été créé"
        Write-Host "Vérifiez les erreurs dans les logs ci-dessus" -ForegroundColor Red
        exit 1
    }
}
catch {
    Write-Error "Erreur: $($_.Exception.Message)"
    Write-Host "Détails: $($_.Exception)" -ForegroundColor Red
    exit 1
}

