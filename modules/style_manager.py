#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gestionnaire de styles QSS pour l'application Thérapeute
Fournit une interface unifiée pour appliquer des styles cohérents
"""

import os
import logging
from pathlib import Path
from PyQt5.QtWidgets import QApplication, QWidget, QPushButton, QTableWidget, QTabWidget, QStatusBar
from PyQt5.QtCore import QFile, QTextStream

class StyleManager:
    """Gestionnaire de styles QSS pour l'application Thérapeute."""
    
    def __init__(self):
        """Initialise le gestionnaire de styles."""
        self.style_file_path = Path(__file__).parent.parent / "styles" / "style.qss"
        self.qss_content = ""
        self.load_qss_styles()
    
    def load_qss_styles(self):
        """Charge les styles QSS depuis le fichier."""
        try:
            if not self.style_file_path.exists():
                print(f"❌ Fichier QSS non trouvé : {self.style_file_path}")
                return False
            
            with open(self.style_file_path, 'r', encoding='utf-8') as f:
                self.qss_content = f.read()
            
            print(f"✓ Styles QSS chargés : {len(self.qss_content)} caractères")
            return True
            
        except Exception as e:
            print(f"❌ Erreur chargement QSS : {e}")
            return False
    
    def apply_application_styles(self, app=None):
        """Applique les styles globaux à l'application."""
        try:
            if app is None:
                app = QApplication.instance()
            
            if app and self.qss_content:
                app.setStyleSheet(self.qss_content)
                print("✓ Styles globaux appliqués à l'application")
                return True
            else:
                print("❌ Impossible d'appliquer les styles (app ou contenu manquant)")
                return False
                
        except Exception as e:
            print(f"❌ Erreur application styles globaux : {e}")
            return False
    
    def configure_primary_button(self, button):
        """Configure un bouton comme bouton primaire."""
        if isinstance(button, QPushButton):
            button.setProperty("styleClass", "primary")
            button.setObjectName("PrimaryButton")
            button.style().unpolish(button)
            button.style().polish(button)
    
    def configure_secondary_button(self, button):
        """Configure un bouton comme bouton secondaire.""" 
        if isinstance(button, QPushButton):
            button.setProperty("styleClass", "secondary")
            button.setObjectName("SecondaryButton")
            button.style().unpolish(button)
            button.style().polish(button)
    
    def configure_success_button(self, button):
        """Configure un bouton comme bouton de succès."""
        if isinstance(button, QPushButton):
            button.setProperty("styleClass", "success")
            button.setObjectName("SuccessButton")
            button.style().unpolish(button)
            button.style().polish(button)
    
    def configure_danger_button(self, button):
        """Configure un bouton comme bouton de danger."""
        if isinstance(button, QPushButton):
            button.setProperty("styleClass", "danger")
            button.setObjectName("DangerButton")
            button.style().unpolish(button)
            button.style().polish(button)
    
    def configure_table(self, table):
        """Configure les styles pour un tableau."""
        if isinstance(table, QTableWidget):
            table.setObjectName("StyledTable")
            table.setAlternatingRowColors(True)
            table.style().unpolish(table)
            table.style().polish(table)
    
    def configure_tab_widget(self, tab_widget):
        """Configure les styles pour un widget d'onglets."""
        if isinstance(tab_widget, QTabWidget):
            tab_widget.setObjectName("StyledTabWidget")
            tab_widget.style().unpolish(tab_widget)
            tab_widget.style().polish(tab_widget)
    
    def configure_main_window(self, window):
        """Configure les styles pour la fenêtre principale."""
        if isinstance(window, QWidget):
            window.setObjectName("MainApplicationWindow")
            window.style().unpolish(window)
            window.style().polish(window)
    
    def configure_status_bar(self, status_bar):
        """Configure les styles pour la barre de statut."""
        if isinstance(status_bar, QStatusBar):
            status_bar.setObjectName("ApplicationStatusBar")
            status_bar.style().unpolish(status_bar)
            status_bar.style().polish(status_bar)
    
    def configure_drag_drop_widget(self, widget):
        """Configure les styles pour les widgets de drag & drop."""
        if isinstance(widget, QWidget):
            widget.setProperty("dragDropEnabled", True)
            widget.setObjectName("DragDropWidget")
            widget.style().unpolish(widget)
            widget.style().polish(widget)
    
    def set_widget_state(self, widget, state):
        """Définit l'état d'un widget (active, inactive, hover, etc.)."""
        if isinstance(widget, QWidget):
            widget.setProperty("widgetState", state)
            widget.style().unpolish(widget)
            widget.style().polish(widget)

# Fonction utilitaire pour appliquer les styles à l'application
def apply_application_style(app=None):
    """Applique les styles globaux à l'application."""
    try:
        style_manager = StyleManager()
        return style_manager.apply_application_styles(app)
    except Exception as e:
        print(f"❌ Erreur application des styles : {e}")
        return False