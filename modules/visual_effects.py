#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module d'effets visuels pour l'application Thérapeute
Ajoute des effets d'ombre et de relief programmatiques
"""

from PyQt5.QtWidgets import QGraphicsDropShadowEffect, QWidget, QLabel, QPushButton, QGroupBox
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor

class VisualEffectsManager:
    """Gestionnaire d'effets visuels pour l'application."""
    
    @staticmethod
    def add_drop_shadow(widget, blur_radius=10, x_offset=2, y_offset=2, color=None):
        """Ajoute un effet d'ombre portée à un widget."""
        if color is None:
            color = QColor(0, 0, 0, 60)  # Noir transparent
        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(blur_radius)
        shadow.setXOffset(x_offset)
        shadow.setYOffset(y_offset)
        shadow.setColor(color)
        
        widget.setGraphicsEffect(shadow)
        return shadow
    
    @staticmethod
    def add_card_shadow(widget):
        """Ajoute une ombre de carte moderne."""
        return VisualEffectsManager.add_drop_shadow(
            widget, 
            blur_radius=15, 
            x_offset=0, 
            y_offset=3, 
            color=QColor(0, 0, 0, 30)
        )
    
    @staticmethod
    def add_button_shadow(widget):
        """Ajoute une ombre de bouton."""
        return VisualEffectsManager.add_drop_shadow(
            widget,
            blur_radius=8,
            x_offset=1,
            y_offset=2,
            color=QColor(0, 0, 0, 40)
        )
    
    @staticmethod
    def add_title_shadow(widget):
        """Ajoute une ombre légère pour les titres."""
        return VisualEffectsManager.add_drop_shadow(
            widget,
            blur_radius=5,
            x_offset=1,
            y_offset=1,
            color=QColor(0, 0, 0, 20)
        )
    
    @staticmethod
    def apply_financial_section_effects(widget):
        """Applique des effets spéciaux aux sections financières."""
        # Effet d'ombre pour les conteneurs financiers
        if hasattr(widget, 'objectName'):
            name = widget.objectName()
            
            if 'revenue' in name.lower():
                # Ombre verte pour les revenus
                return VisualEffectsManager.add_drop_shadow(
                    widget,
                    blur_radius=12,
                    x_offset=2,
                    y_offset=3,
                    color=QColor(39, 174, 96, 50)  # Vert transparent
                )
            elif 'expense' in name.lower():
                # Ombre rouge pour les dépenses
                return VisualEffectsManager.add_drop_shadow(
                    widget,
                    blur_radius=12,
                    x_offset=2,
                    y_offset=3,
                    color=QColor(231, 76, 60, 50)  # Rouge transparent
                )
            elif 'benefit' in name.lower():
                # Ombre bleue pour les bénéfices
                return VisualEffectsManager.add_drop_shadow(
                    widget,
                    blur_radius=12,
                    x_offset=2,
                    y_offset=3,
                    color=QColor(52, 152, 219, 50)  # Bleu transparent
                )
        
        # Effet par défaut
        return VisualEffectsManager.add_card_shadow(widget)
    
    @staticmethod
    def configure_financial_dashboard_effects(financial_dashboard):
        """Configure les effets visuels pour le dashboard financier."""
        try:
            # Parcourir tous les widgets enfants
            for child in financial_dashboard.findChildren(QWidget):
                widget_name = child.objectName().lower()
                
                # Appliquer des effets selon le type de widget
                if isinstance(child, QGroupBox):
                    VisualEffectsManager.add_card_shadow(child)
                elif isinstance(child, QPushButton):
                    VisualEffectsManager.add_button_shadow(child)
                elif isinstance(child, QLabel) and ('title' in widget_name or 'header' in widget_name):
                    VisualEffectsManager.add_title_shadow(child)
                elif 'section' in widget_name or 'container' in widget_name:
                    VisualEffectsManager.apply_financial_section_effects(child)
            
            print("✓ Effets visuels appliqués au dashboard financier")
            return True
            
        except Exception as e:
            print(f"❌ Erreur lors de l'application des effets visuels : {e}")
            return False
    
    @staticmethod
    def fix_financial_spacing(financial_dashboard):
        """Corrige l'espacement dans le dashboard financier."""
        try:
            # Rechercher et corriger les labels avec chevauchement
            labels = financial_dashboard.findChildren(QLabel)
            
            for label in labels:
                # Augmenter les marges pour éviter les chevauchements
                label.setContentsMargins(8, 6, 8, 6)
                
                # Ajuster la hauteur minimale
                if label.minimumHeight() < 24:
                    label.setMinimumHeight(24)
                
                # Si c'est un titre de section, donner plus d'espace
                if 'title' in label.objectName().lower() or label.font().bold():
                    label.setContentsMargins(12, 10, 12, 10)
                    label.setMinimumHeight(30)
            
            print("✓ Espacement corrigé dans le dashboard financier")
            return True
            
        except Exception as e:
            print(f"❌ Erreur lors de la correction de l'espacement : {e}")
            return False

def apply_visual_effects_to_window(main_window):
    """Applique tous les effets visuels à la fenêtre principale."""
    try:
        effects_manager = VisualEffectsManager()
        
        # Effets pour le dashboard financier
        if hasattr(main_window, 'financial_dashboard'):
            effects_manager.configure_financial_dashboard_effects(main_window.financial_dashboard)
            effects_manager.fix_financial_spacing(main_window.financial_dashboard)
        
        # Effets pour les boutons principaux
        for button in main_window.findChildren(QPushButton):
            if button.property("styleClass") == "primary":
                effects_manager.add_button_shadow(button)
        
        # Effets pour les conteneurs principaux
        for groupbox in main_window.findChildren(QGroupBox):
            effects_manager.add_card_shadow(groupbox)
        
        print("✓ Tous les effets visuels appliqués à l'interface")
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de l'application des effets visuels globaux : {e}")
        return False