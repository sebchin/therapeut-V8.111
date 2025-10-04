# -*- coding: utf-8 -*-

"""
Fichier : main.py
Point d'entrée principal de l'application Therapeute.
Gère l'initialisation de l'environnement, l'encodage, le chargement des styles
et la boucle d'événements QApplication.
"""

import sys
import os
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
import codecs  # Maintenu pour la compatibilité explicite
import traceback # Ajout pour un meilleur logging des exceptions

# --- Imports des modules locaux ---
# Ajoute le dossier 'modules' au chemin de recherche pour les imports locaux.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'modules'))

try:
    from modules.ui_main_window import MainWindow
    from modules.debug_logger import debug_logger, start_freeze_monitoring, heartbeat
    from modules.style_manager import apply_application_style
except ImportError as e:
    # Le logger n'est peut-être pas encore initialisé, on utilise la console
    print(f"Erreur critique lors de l'import des modules locaux : {e}")
    sys.exit(1)


# --- Configuration d'Encodage et Styles Fallback ---

# Feuille de style de fallback simple (au cas où apply_application_style échoue)
SIMPLE_STYLESHEET = """
QWidget {
    background-color: #f0f0f0;
    color: #333;
    font-family: Arial;
    font-size: 12px;
}
QPushButton {
    background-color: #e1e1e1;
    border: 1px solid #999;
    border-radius: 4px;
    padding: 8px 16px;
}
QPushButton:hover {
    background-color: #d4d4d4;
}
QLineEdit, QTextEdit, QComboBox {
    background-color: white;
    border: 1px solid #ccc;
    border-radius: 3px;
    padding: 4px;
}
"""

# Feuille de style globale améliorée (ancien APP_STYLESHEET, utilisé en fallback moderne)
# Note: Le contenu QSS est long, son nettoyage a été effectué pour retirer les duplications illisibles.
APP_STYLESHEET = """
QMainWindow, QDialog, QWizard {
    background-color: #e0e5ec;
    color: #3B4861;
    font-family: Arial;
}
QTabWidget::pane {
    border: none;
}
QTabBar::tab {
    background-color: #e0e5ec;
    padding: 12px 25px;
    font-size: 15px;
    font-weight: bold;
    color: #526179;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-left: 2px;
}
QTabBar::tab:selected {
    background-color: #e0e5ec;
    color: #3498db;
    border-bottom: 2px solid #3498db;
}
QGroupBox {
    background-color: #e0e5ec;
    border: 1px solid #b4bbc7;
    border-radius: 10px;
    margin-top: 10px;
    font-size: 15px;
    font-weight: bold;
    color: #3B4861;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 10px;
    left: 10px;
}
QLabel {
    font-size: 14px;
    color: #3B4861;
}
QLineEdit, QTextEdit, QDateTimeEdit, QComboBox, QSpinBox {
    background-color: #ffffff;
    color: #2a3446;
    border: 1.5px solid #d1d9e6;
    border-radius: 7px;
    padding: 10px;
    font-size: 15px;
}
QLineEdit:focus, QTextEdit:focus, QDateTimeEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 2.5px solid #3498db;
    background-color: #f8fbfe;
}
QPushButton {
    background-color: #e0e5ec;
    color: #3498db;
    border: 1.2px solid #b4bbc7;
    border-radius: 8px;
    padding: 12px 20px;
    font-size: 14px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #d4e6fa;
    color: #2980b9;
    border: 1.5px solid #3498db;
}
QPushButton:pressed {
    background-color: #bcdfff;
}
QListWidget, QTableWidget {
    background-color: #f6f9fc;
    border: none;
    border-radius: 8px;
    padding: 5px;
}
QListWidget::item, QTableWidget::item {
    padding: 8px;
    border-radius: 5px;
}
QListWidget::item:hover, QTableWidget::item:hover {
    background-color: #d1d9e6;
}
QListWidget::item:selected, QTableWidget::item:selected {
    background-color: #3498db;
    color: white;
}
QHeaderView::section {
    background-color: #e0e5ec;
    padding: 8px;
    border: none;
    font-weight: bold;
}
QCalendarWidget QToolButton {
    color: black;
}
QCalendarWidget QWidget#qt_calendar_navigationbar {
    background-color: #d1d9e6;
}
"""

# Application des paramètres d'encodage Windows/PyInstaller (nettoyé)
if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
    except (AttributeError, OSError):
        pass


# --- Fonction Principale ---

if __name__ == '__main__':
    # Initialisation du logger
    logger = debug_logger.get_logger('main')
    logger.info("🚀 Début du programme")

    try:
        # Création de l'application
        logger.info("Création QApplication...")
        app = QApplication(sys.argv)
        logger.info("QApplication créé")

        # Application du style (avec fallback)
        logger.info("🎨 Application du style QSS moderne...")
        if 'apply_application_style' in locals() and apply_application_style():
            logger.info("✅ Style QSS moderne appliqué avec succès")
        else:
            logger.warning("⚠️ Échec du style QSS externe, fallback vers style intégré")
            app.setStyleSheet(APP_STYLESHEET)

        # Création et affichage de la fenêtre principale
        logger.info("Création MainWindow...")
        main_window = MainWindow()
        logger.info("MainWindow créé")
        
        # Démarrer le monitoring des freezes (si disponible)
        logger.info("Démarrage du monitoring des freezes...")
        start_freeze_monitoring()
        
        # Timer pour le heartbeat
        heartbeat_timer = QTimer()
        heartbeat_timer.timeout.connect(heartbeat)
        heartbeat_timer.start(1000)
        
        logger.info("Affichage de la fenêtre...")
        main_window.show()
        logger.info("Fenêtre affichée")
        
        logger.info("Démarrage de la boucle d'événements...")
        sys.exit(app.exec_())

    except Exception as e:
        logger.critical(f"Erreur fatale dans main.py: {e}")
        # Enregistrement du contexte d'erreur complet
        debug_logger.log_error_with_context(e, {
            'module': 'main', 
            'function': '__main__', 
            'traceback': traceback.format_exc()
        })
        raise