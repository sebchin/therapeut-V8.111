#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gestionnaire de Thèmes pour l'application Thérapeute V8.1.1
Système de thèmes avec sélecteur et persistance base de données
"""

from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QComboBox, QLabel, QGroupBox, QButtonGroup,
                             QRadioButton, QFrame, QDialog, QDialogButtonBox,
                             QColorDialog, QTabWidget, QSpinBox, QCheckBox,
                             QSlider, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal, QSettings
from PyQt5.QtGui import QFont, QColor, QPalette, QPixmap, QPainter, QIcon
import json
import os

class ThemeManager:
    """Gestionnaire central des thèmes de l'application"""
    
    def __init__(self, db_manager=None):
        self.db_manager = db_manager
        self.current_theme = "light"
        self.custom_themes = {}
        self.load_user_preferences()
        
    def get_available_themes(self):
        """Retourne la liste des thèmes disponibles"""
        return {
            "light": {
                "name": "Clair",
                "description": "Thème clair classique pour un usage quotidien",
                "icon": "☀️",
                "colors": {
                    "primary": "#3498DB",
                    "secondary": "#2C3E50",
                    "success": "#27AE60",
                    "warning": "#F39C12",
                    "danger": "#E74C3C",
                    "background": "#FFFFFF",
                    "surface": "#F8F9FA",
                    "text": "#2C3E50",
                    "text_secondary": "#7F8C8D",
                    "border": "#E9ECEF"
                }
            },
            "dark": {
                "name": "Sombre",
                "description": "Thème sombre moderne pour réduire la fatigue oculaire",
                "icon": "🌙",
                "colors": {
                    "primary": "#3498DB",
                    "secondary": "#34495E",
                    "success": "#27AE60",
                    "warning": "#F39C12",
                    "danger": "#E74C3C",
                    "background": "#2C3E50",
                    "surface": "#34495E",
                    "text": "#FFFFFF",
                    "text_secondary": "#BDC3C7",
                    "border": "#455A64"
                }
            },
            "blue": {
                "name": "Bleu Professionnel",
                "description": "Thème bleu pour un environnement professionnel",
                "icon": "💙",
                "colors": {
                    "primary": "#1E88E5",
                    "secondary": "#0D47A1",
                    "success": "#43A047",
                    "warning": "#FB8C00",
                    "danger": "#E53935",
                    "background": "#F3F7FF",
                    "surface": "#E3F2FD",
                    "text": "#0D47A1",
                    "text_secondary": "#546E7A",
                    "border": "#BBDEFB"
                }
            },
            "green": {
                "name": "Vert Médical",
                "description": "Thème vert apaisant pour l'environnement médical",
                "icon": "💚",
                "colors": {
                    "primary": "#4CAF50",
                    "secondary": "#2E7D32",
                    "success": "#66BB6A",
                    "warning": "#FF9800",
                    "danger": "#F44336",
                    "background": "#F1F8E9",
                    "surface": "#E8F5E8",
                    "text": "#1B5E20",
                    "text_secondary": "#4E7B56",
                    "border": "#C8E6C9"
                }
            },
            "purple": {
                "name": "Violet Élégant",
                "description": "Thème violet élégant et moderne",
                "icon": "💜",
                "colors": {
                    "primary": "#9C27B0",
                    "secondary": "#6A1B9A",
                    "success": "#4CAF50",
                    "warning": "#FF9800",
                    "danger": "#F44336",
                    "background": "#FAF4FF",
                    "surface": "#F3E5F5",
                    "text": "#4A148C",
                    "text_secondary": "#7B1FA2",
                    "border": "#E1BEE7"
                }
            }
        }
        
    def get_theme_stylesheet(self, theme_name):
        """Génère le stylesheet QSS pour le thème spécifié"""
        themes = self.get_available_themes()
        if theme_name not in themes:
            theme_name = "light"
            
        theme = themes[theme_name]
        colors = theme["colors"]
        
        return f"""
        /* THEME: {theme['name']} */
        
        /* === VARIABLES DE COULEURS === */
        * {{
            color: {colors['text']};
        }}
        
        /* === WIDGET PRINCIPAL === */
        QMainWindow, QWidget {{
            background-color: {colors['background']};
            color: {colors['text']};
            font-family: 'Segoe UI', Arial, sans-serif;
        }}
        
        /* === LIVRE DES RECETTES MODERNE === */
        #ModernRevenueBookWidget {{
            background-color: {colors['background']};
            border: none;
        }}
        
        #revenueHeaderFrame {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 {colors['surface']}, stop:1 {colors['background']});
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 10px;
        }}
        
        #revenuePageTitle {{
            color: {colors['primary']};
            font-size: 24px;
            font-weight: bold;
            padding: 10px 0;
        }}
        
        #revenueStatsContainer {{
            background: transparent;
        }}
        
        #revenueStatCard {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['surface']}, stop:1 {colors['background']});
            border: 2px solid {colors['border']};
            border-radius: 12px;
            padding: 15px;
            margin: 5px;
            min-width: 140px;
        }}
        
        #revenueStatCard:hover {{
            border-color: {colors['primary']};
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['primary']}, stop:1 {colors['surface']});
        }}
        
        #monthlyRevenue, #yearlyRevenue, #entryCount {{
            color: {colors['success']};
            font-weight: bold;
            font-size: 16px;
        }}
        
        #revenueStatTitle {{
            color: {colors['text_secondary']};
            font-size: 11px;
            font-weight: normal;
        }}
        
        /* === FILTRES ET GROUPES === */
        #revenueFiltersGroup {{
            background: {colors['surface']};
            border: 2px solid {colors['border']};
            border-radius: 12px;
            font-weight: bold;
            color: {colors['text']};
            padding-top: 15px;
        }}
        
        #revenueTableGroup {{
            background: {colors['surface']};
            border: 2px solid {colors['border']};
            border-radius: 12px;
            font-weight: bold;
            color: {colors['text']};
            padding-top: 15px;
        }}
        
        /* === CONTRÔLES MODERNES === */
        #revenueModernDateEdit {{
            background: {colors['background']};
            border: 2px solid {colors['border']};
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 13px;
            color: {colors['text']};
        }}
        
        #revenueModernDateEdit:focus {{
            border-color: {colors['primary']};
            background: {colors['surface']};
        }}
        
        #revenueModernComboBox {{
            background: {colors['background']};
            border: 2px solid {colors['border']};
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 13px;
            color: {colors['text']};
            min-width: 120px;
        }}
        
        #revenueModernComboBox:focus {{
            border-color: {colors['primary']};
        }}
        
        #revenueModernComboBox::drop-down {{
            border: none;
            width: 30px;
        }}
        
        #revenueModernComboBox::down-arrow {{
            image: none;
            border: 2px solid {colors['text']};
            width: 8px;
            height: 8px;
            border-top: none;
            border-right: none;
            transform: rotate(-45deg);
        }}
        
        #revenueModernSearchInput {{
            background: {colors['background']};
            border: 2px solid {colors['border']};
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 13px;
            color: {colors['text']};
        }}
        
        #revenueModernSearchInput:focus {{
            border-color: {colors['primary']};
            background: {colors['surface']};
        }}
        
        /* === BOUTONS MODERNES === */
        #revenueSearchButton {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['primary']}, stop:1 {colors['secondary']});
            color: white;
            border: none;
            border-radius: 8px;
            padding: 10px 20px;
            font-weight: bold;
            font-size: 13px;
        }}
        
        #revenueSearchButton:hover {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['secondary']}, stop:1 {colors['primary']});
        }}
        
        #revenueResetButton {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['text_secondary']}, stop:1 {colors['border']});
            color: {colors['text']};
            border: 2px solid {colors['border']};
            border-radius: 8px;
            padding: 10px 20px;
            font-weight: bold;
            font-size: 13px;
        }}
        
        #revenueResetButton:hover {{
            background: {colors['border']};
            border-color: {colors['text']};
        }}
        
        /* === TABLEAU MODERNE === */
        #modernRevenueTable {{
            background: {colors['background']};
            alternate-background-color: {colors['surface']};
            border: 2px solid {colors['border']};
            border-radius: 12px;
            gridline-color: {colors['border']};
            color: {colors['text']};
        }}
        
        #modernRevenueTable::item {{
            padding: 8px;
            border: none;
        }}
        
        #modernRevenueTable::item:selected {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['primary']}, stop:1 {colors['secondary']});
            color: white;
        }}
        
        #modernRevenueTable QHeaderView::section {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['secondary']}, stop:1 {colors['primary']});
            color: white;
            font-weight: bold;
            font-size: 12px;
            padding: 12px 8px;
            border: 1px solid {colors['border']};
        }}
        
        #modernRevenueTable QHeaderView::section:hover {{
            background: {colors['primary']};
        }}
        
        /* === BOUTONS D'ACTION === */
        QPushButton[styleClass="primary"] {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['primary']}, stop:1 {colors['secondary']});
            color: white;
            border: none;
            border-radius: 10px;
            padding: 12px 20px;
            font-weight: bold;
            font-size: 14px;
        }}
        
        QPushButton[styleClass="primary"]:hover {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['secondary']}, stop:1 {colors['primary']});
        }}
        
        QPushButton[styleClass="secondary"] {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['text_secondary']}, stop:1 {colors['border']});
            color: {colors['text']};
            border: 2px solid {colors['border']};
            border-radius: 10px;
            padding: 12px 20px;
            font-weight: bold;
            font-size: 14px;
        }}
        
        QPushButton[styleClass="secondary"]:hover {{
            background: {colors['border']};
            border-color: {colors['text']};
        }}
        
        QPushButton[styleClass="danger"] {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['danger']}, stop:1 #C0392B);
            color: white;
            border: none;
            border-radius: 10px;
            padding: 12px 20px;
            font-weight: bold;
            font-size: 14px;
        }}
        
        QPushButton[styleClass="danger"]:hover {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #C0392B, stop:1 {colors['danger']});
        }}
        
        QPushButton[styleClass="success"] {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 {colors['success']}, stop:1 #219A52);
            color: white;
            border: none;
            border-radius: 10px;
            padding: 12px 20px;
            font-weight: bold;
            font-size: 14px;
        }}
        
        QPushButton[styleClass="success"]:hover {{
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                stop:0 #219A52, stop:1 {colors['success']});
        }}
        
        /* === STYLES GÉNÉRAUX === */
        QGroupBox {{
            background: {colors['surface']};
            border: 2px solid {colors['border']};
            border-radius: 8px;
            font-weight: bold;
            color: {colors['text']};
            padding-top: 15px;
            margin-top: 10px;
        }}
        
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 20px;
            padding: 0 10px 0 10px;
            color: {colors['primary']};
        }}
        
        QLabel {{
            color: {colors['text']};
        }}
        
        /* === SCROLLBARS === */
        QScrollBar:vertical {{
            background: {colors['surface']};
            width: 12px;
            border-radius: 6px;
        }}
        
        QScrollBar::handle:vertical {{
            background: {colors['text_secondary']};
            border-radius: 6px;
            min-height: 30px;
        }}
        
        QScrollBar::handle:vertical:hover {{
            background: {colors['primary']};
        }}
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            border: none;
            background: none;
        }}
        """
        
    def apply_theme(self, app, theme_name):
        """Applique le thème spécifié à l'application"""
        try:
            stylesheet = self.get_theme_stylesheet(theme_name)
            app.setStyleSheet(stylesheet)
            self.current_theme = theme_name
            self.save_user_preferences()
            return True
        except Exception as e:
            print(f"Erreur application thème: {e}")
            return False
            
    def load_user_preferences(self):
        """Charge les préférences utilisateur depuis la base de données"""
        try:
            if self.db_manager:
                theme = self.db_manager.get_help_setting('theme', 'light')
                self.current_theme = theme
        except Exception as e:
            print(f"Erreur chargement préférences thème: {e}")
            self.current_theme = "light"
            
    def save_user_preferences(self):
        """Sauvegarde les préférences utilisateur dans la base de données"""
        try:
            if self.db_manager:
                success = self.db_manager.set_help_setting('theme', self.current_theme)
                if not success:
                    print("Erreur lors de la sauvegarde du thème")
        except Exception as e:
            print(f"Erreur sauvegarde préférences thème: {e}")

class ThemePreviewWidget(QWidget):
    """Widget de prévisualisation d'un thème"""
    
    def __init__(self, theme_data, parent=None):
        super().__init__(parent)
        self.theme_data = theme_data
        self.init_ui()
        
    def init_ui(self):
        """Interface de prévisualisation"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Titre du thème
        title_layout = QHBoxLayout()
        icon_label = QLabel(self.theme_data["icon"])
        icon_label.setFont(QFont("Segoe UI", 16))
        
        name_label = QLabel(self.theme_data["name"])
        name_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        
        title_layout.addWidget(icon_label)
        title_layout.addWidget(name_label)
        title_layout.addStretch()
        
        layout.addLayout(title_layout)
        
        # Échantillons de couleurs
        colors_layout = QHBoxLayout()
        colors = self.theme_data["colors"]
        
        for color_name, color_value in colors.items():
            if color_name in ["primary", "success", "warning", "danger"]:
                color_sample = QFrame()
                color_sample.setFixedSize(30, 30)
                color_sample.setStyleSheet(f"""
                    QFrame {{
                        background-color: {color_value};
                        border: 2px solid #CCCCCC;
                        border-radius: 15px;
                    }}
                """)
                colors_layout.addWidget(color_sample)
        
        colors_layout.addStretch()
        layout.addLayout(colors_layout)
        
        # Description
        desc_label = QLabel(self.theme_data["description"])
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(desc_label)

class ThemeSelectorDialog(QDialog):
    """Dialogue de sélection de thème"""
    
    theme_changed = pyqtSignal(str)
    
    def __init__(self, theme_manager, parent=None):
        super().__init__(parent)
        self.theme_manager = theme_manager
        self.selected_theme = theme_manager.current_theme
        self.setWindowTitle("🎨 Sélecteur de Thèmes")
        self.setMinimumSize(700, 500)
        self.init_ui()
        
    def init_ui(self):
        """Interface du sélecteur de thème"""
        layout = QVBoxLayout(self)
        
        # Titre
        title_label = QLabel("🎨 Choisissez votre Thème")
        title_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Container des thèmes
        themes_layout = QVBoxLayout()
        self.theme_group = QButtonGroup()
        
        themes = self.theme_manager.get_available_themes()
        
        for i, (theme_id, theme_data) in enumerate(themes.items()):
            theme_widget = self.create_theme_option(theme_id, theme_data)
            themes_layout.addWidget(theme_widget)
            
        layout.addLayout(themes_layout)
        
        # Boutons
        buttons_layout = QHBoxLayout()
        
        preview_btn = QPushButton("👁️ Aperçu")
        preview_btn.clicked.connect(self.preview_theme)
        
        apply_btn = QPushButton("✅ Appliquer")
        apply_btn.clicked.connect(self.apply_theme)
        
        cancel_btn = QPushButton("❌ Annuler")
        cancel_btn.clicked.connect(self.reject)
        
        buttons_layout.addWidget(preview_btn)
        buttons_layout.addStretch()
        buttons_layout.addWidget(apply_btn)
        buttons_layout.addWidget(cancel_btn)
        
        layout.addLayout(buttons_layout)
        
    def create_theme_option(self, theme_id, theme_data):
        """Crée une option de thème"""
        container = QFrame()
        container.setFrameStyle(QFrame.StyledPanel)
        container.setStyleSheet("""
            QFrame {
                border: 2px solid #E0E0E0;
                border-radius: 10px;
                padding: 10px;
                margin: 5px;
            }
            QFrame:hover {
                border-color: #3498DB;
            }
        """)
        
        layout = QHBoxLayout(container)
        
        # Radio button
        radio = QRadioButton()
        radio.setProperty("theme_id", theme_id)
        if theme_id == self.theme_manager.current_theme:
            radio.setChecked(True)
        self.theme_group.addButton(radio)
        layout.addWidget(radio)
        
        # Prévisualisation
        preview = ThemePreviewWidget(theme_data)
        layout.addWidget(preview)
        
        return container
        
    def preview_theme(self):
        """Prévisualise le thème sélectionné"""
        checked_button = self.theme_group.checkedButton()
        if checked_button:
            theme_id = checked_button.property("theme_id")
            self.theme_changed.emit(theme_id)
            
    def apply_theme(self):
        """Applique le thème et ferme la dialog"""
        checked_button = self.theme_group.checkedButton()
        if checked_button:
            theme_id = checked_button.property("theme_id")
            self.selected_theme = theme_id
            self.theme_changed.emit(theme_id)
            self.accept()
        else:
            QMessageBox.information(self, "Sélection", "Veuillez sélectionner un thème.")
            
    def get_selected_theme(self):
        """Retourne le thème sélectionné"""
        return self.selected_theme

class ThemeSettingsWidget(QWidget):
    """Widget des paramètres de thème dans les préférences"""
    
    theme_changed = pyqtSignal(str)
    
    def __init__(self, theme_manager, parent=None):
        super().__init__(parent)
        self.theme_manager = theme_manager
        self.init_ui()
        
    def init_ui(self):
        """Interface des paramètres de thème"""
        layout = QVBoxLayout(self)
        
        # Section thème principal
        main_group = QGroupBox("🎨 Apparence")
        main_layout = QVBoxLayout(main_group)
        
        # Sélecteur de thème simple
        theme_layout = QHBoxLayout()
        theme_layout.addWidget(QLabel("Thème actuel:"))
        
        self.theme_combo = QComboBox()
        themes = self.theme_manager.get_available_themes()
        for theme_id, theme_data in themes.items():
            self.theme_combo.addItem(f"{theme_data['icon']} {theme_data['name']}", theme_id)
            
        # Sélectionner le thème actuel
        current_index = self.theme_combo.findData(self.theme_manager.current_theme)
        if current_index >= 0:
            self.theme_combo.setCurrentIndex(current_index)
            
        self.theme_combo.currentIndexChanged.connect(self.on_theme_changed)
        theme_layout.addWidget(self.theme_combo)
        
        # Bouton sélecteur avancé
        advanced_btn = QPushButton("🎛️ Options Avancées")
        advanced_btn.clicked.connect(self.open_advanced_selector)
        theme_layout.addWidget(advanced_btn)
        
        main_layout.addLayout(theme_layout)
        
        # Prévisualisation rapide
        preview_label = QLabel("Prévisualisation:")
        self.preview_area = QFrame()
        self.preview_area.setMinimumHeight(100)
        self.update_preview()
        
        main_layout.addWidget(preview_label)
        main_layout.addWidget(self.preview_area)
        
        layout.addWidget(main_group)
        layout.addStretch()
        
    def on_theme_changed(self):
        """Changement de thème via combo"""
        theme_id = self.theme_combo.currentData()
        if theme_id:
            self.theme_changed.emit(theme_id)
            self.update_preview()
            
    def update_preview(self):
        """Met à jour la prévisualisation"""
        theme_id = self.theme_combo.currentData()
        if theme_id:
            themes = self.theme_manager.get_available_themes()
            theme_data = themes.get(theme_id, themes["light"])
            colors = theme_data["colors"]
            
            self.preview_area.setStyleSheet(f"""
                QFrame {{
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                        stop:0 {colors['background']}, stop:1 {colors['surface']});
                    border: 2px solid {colors['border']};
                    border-radius: 8px;
                }}
            """)
            
    def open_advanced_selector(self):
        """Ouvre le sélecteur de thème avancé"""
        dialog = ThemeSelectorDialog(self.theme_manager, self)
        dialog.theme_changed.connect(self.theme_changed)
        
        if dialog.exec_() == QDialog.Accepted:
            selected_theme = dialog.get_selected_theme()
            # Mettre à jour le combo
            index = self.theme_combo.findData(selected_theme)
            if index >= 0:
                self.theme_combo.setCurrentIndex(index)
                self.update_preview()