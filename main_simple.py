# -*- coding: utf-8 -*-
# Fichier : main.py

import sys
import os

# Force l'encodage UTF-8 pour éviter les erreurs avec les caractères Unicode
import codecs
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from PyQt5.QtWidgets import QApplication
from modules.ui_main_window import MainWindow
from modules.debug_logger import debug_logger, start_freeze_monitoring, heartbeat

# Ajoute le dossier des modules au chemin de recherche de Python
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'modules'))

# NOUVEAU: Import pour les styles QSS
from modules.style_manager import apply_application_style

# Feuille de style globale améliorée pour une meilleure lisibilité
APP_STYLESHEET = """
QWidget {
    background-color: #e0e5ec;
    color: #3B4861;
    font-family: Arial;
}
QMainWindow, QDialog, QWizard {
    background-color: #e0e5ec;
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

if __name__ == '__main__':
    # Initialisation du système de debug
    logger = debug_logger.get_logger('main')
    logger.info("🚀 Début du programme")
    
    try:
        logger.info("Création QApplication...")
        app = QApplication(sys.argv)
        logger.info("QApplication créé")
        
        # NOUVEAU: Application du style QSS moderne
        logger.info("🎨 Application du style QSS moderne...")
        if apply_application_style():
            logger.info("✅ Style QSS moderne appliqué avec succès")
        else:
            logger.warning("⚠️ Échec du style QSS, fallback vers style legacy")
            app.setStyleSheet(APP_STYLESHEET)
        
        logger.info("Création MainWindow...")
        main_window = MainWindow()
        logger.info("MainWindow créé")
        
        # Démarrer le monitoring des freezes (réactivé avec seuil plus élevé)
        logger.info("Démarrage du monitoring des freezes...")
        start_freeze_monitoring()
        
        # Timer pour le heartbeat (évite les faux positifs de freeze)
        from PyQt5.QtCore import QTimer
        heartbeat_timer = QTimer()
        heartbeat_timer.timeout.connect(heartbeat)
        heartbeat_timer.start(1000)  # Heartbeat toutes les secondes
        
        logger.info("Affichage de la fenêtre...")
        main_window.show()
        logger.info("Fenêtre affichée")
        
        logger.info("Démarrage de la boucle d'événements...")
        sys.exit(app.exec_())
        
    except Exception as e:
        logger.critical(f"Erreur fatale dans main.py: {e}")
        debug_logger.log_error_with_context(e, {'module': 'main', 'function': '__main__'})
        raise
