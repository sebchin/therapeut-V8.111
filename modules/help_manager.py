# modules/help_manager.py
import json
import os
import logging
from datetime import datetime
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QLineEdit, QListWidget, QLabel, QHBoxLayout, QSplitter
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt

logging.basicConfig(level=logging.INFO)

class HelpManager:
    def __init__(self, help_dir: str = "data/help", db_manager=None):
        self.help_dir = help_dir
        self.db_manager = db_manager
        self.help_data = self.load_help_data()
        self.log_file = os.path.join(self.help_dir, "help_usage.log")
        self._active_dialogs = set()  # Pour éviter les dialogues multiples

    def load_help_data(self) -> dict:
        """Charge le contenu de l'aide depuis help.json."""
        try:
            with open(os.path.join(self.help_dir, 'help.json'), 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"Erreur chargement aide: {e}")
            return {"sections": {}, "faq": []}

    def log_help_usage(self, section: str):
        """Enregistre l'utilisation de l'aide pour analyse."""
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(f"{datetime.now()}: Section consultée - {section}\n")
        except Exception as e:
            logging.error(f"Erreur journalisation aide: {e}")

    def get_help_for_section(self, section: str) -> str:
        """Récupère l'aide pour une section spécifique."""
        self.log_help_usage(section)
        return self.help_data.get("sections", {}).get(section, {}).get("text", "Aide non disponible pour cette section.")

    def get_faq(self, search_term: str = "") -> list:
        """Récupère les FAQs, filtrées par mot-clé si fourni."""
        faqs = self.help_data.get("faq", [])
        if search_term:
            return [faq for faq in faqs if search_term.lower() in faq["q"].lower() or search_term.lower() in faq["a"].lower()]
        return faqs

    def show_interactive_help(self, section: str, parent=None):
        """Affiche une fenêtre d'aide contextuelle avec texte et screenshot."""
        # Vérifier si l'aide est activée
        if not self.is_help_enabled() or not self.is_context_help_enabled():
            return
        
        # Vérifier si un dialogue est déjà ouvert pour cette section
        dialog_key = f"help_{section}"
        if dialog_key in self._active_dialogs:
            return
        
        dialog = QDialog(parent)
        dialog.setWindowTitle(f"Aide - {section.capitalize()}")
        dialog.setModal(True)
        dialog.resize(800, 600)
        
        # Ajouter le dialogue à la liste des dialogues actifs
        self._active_dialogs.add(dialog_key)
        
        # Connecter la fermeture pour nettoyer la liste
        dialog.finished.connect(lambda: self._active_dialogs.discard(dialog_key))
        
        layout = QVBoxLayout()
        
        # Créer un splitter pour diviser la fenêtre
        splitter = QSplitter(Qt.Horizontal)
        
        # Panneau de gauche : Texte de l'aide
        left_panel = QVBoxLayout()
        text_widget = QTextEdit()
        text_widget.setReadOnly(True)
        text_widget.setFont(QFont("Arial", 10))
        text_widget.setPlainText(self.get_help_for_section(section))
        left_panel.addWidget(text_widget)
        
        left_widget = QLabel()
        left_widget.setLayout(left_panel)
        splitter.addWidget(left_widget)
        
        # Panneau de droite : Image (screenshot)
        right_panel = QVBoxLayout()
        image_path = os.path.join(self.help_dir, f"{section}.png")
        if os.path.exists(image_path):
            img_label = QLabel()
            pixmap = QPixmap(image_path)
            # Redimensionner l'image pour qu'elle s'adapte à la fenêtre
            scaled_pixmap = pixmap.scaled(400, 300, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            img_label.setPixmap(scaled_pixmap)
            img_label.setAlignment(Qt.AlignCenter)
            right_panel.addWidget(img_label)
        else:
            no_image_label = QLabel("Aucune image disponible pour cette section")
            no_image_label.setAlignment(Qt.AlignCenter)
            no_image_label.setStyleSheet("color: gray; font-style: italic;")
            right_panel.addWidget(no_image_label)
        
        right_widget = QLabel()
        right_widget.setLayout(right_panel)
        splitter.addWidget(right_widget)
        
        # Définir les proportions du splitter
        splitter.setSizes([400, 400])
        
        layout.addWidget(splitter)
        
        # Boutons en bas
        button_layout = QHBoxLayout()
        close_btn = QPushButton("Fermer")
        close_btn.clicked.connect(dialog.close)
        close_btn.setDefault(True)
        button_layout.addStretch()
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        dialog.exec_()

    def show_faq(self, parent=None):
        """Affiche une fenêtre FAQ avec recherche."""
        # Vérifier si l'aide et la FAQ sont activées
        if not self.is_help_enabled() or not self.is_faq_enabled():
            return
        
        # Vérifier si un dialogue FAQ est déjà ouvert
        if "faq" in self._active_dialogs:
            return
        
        dialog = QDialog(parent)
        dialog.setWindowTitle("Foire Aux Questions")
        dialog.setModal(True)
        dialog.resize(700, 500)
        
        # Ajouter le dialogue à la liste des dialogues actifs
        self._active_dialogs.add("faq")
        
        # Connecter la fermeture pour nettoyer la liste
        dialog.finished.connect(lambda: self._active_dialogs.discard("faq"))
        
        layout = QVBoxLayout()
        
        # Barre de recherche
        search_layout = QHBoxLayout()
        search_label = QLabel("Rechercher :")
        search_bar = QLineEdit()
        search_bar.setPlaceholderText("Tapez un mot-clé pour filtrer les questions...")
        search_layout.addWidget(search_label)
        search_layout.addWidget(search_bar)
        layout.addLayout(search_layout)
        
        # Liste des FAQs
        faq_list = QListWidget()
        faq_list.setFont(QFont("Arial", 9))
        layout.addWidget(faq_list)
        
        def update_faq_list():
            faq_list.clear()
            faqs = self.get_faq(search_bar.text())
            for faq in faqs:
                item_text = f"Q: {faq['q']}\nA: {faq['a']}\n"
                faq_list.addItem(item_text)
        
        search_bar.textChanged.connect(update_faq_list)
        update_faq_list()
        
        # Boutons en bas
        button_layout = QHBoxLayout()
        close_btn = QPushButton("Fermer")
        close_btn.clicked.connect(dialog.close)
        close_btn.setDefault(True)
        button_layout.addStretch()
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
        dialog.setLayout(layout)
        dialog.exec_()

    def show_onboarding_help(self, parent=None):
        """Affiche l'aide d'onboarding pour les nouveaux utilisateurs."""
        # Vérifier si l'onboarding est activé
        if not self.is_help_enabled() or not self.is_onboarding_enabled():
            return
        
        # Vérifier si un dialogue d'onboarding est déjà ouvert
        if "onboarding" in self._active_dialogs:
            return
        
        return self.show_interactive_help("onboarding", parent)

    def is_help_enabled(self) -> bool:
        """Vérifie si l'aide est activée"""
        if not self.db_manager:
            return True  # Par défaut activé si pas de DB
        return self.db_manager.get_help_setting('help_enabled', 'true').lower() == 'true'

    def is_onboarding_enabled(self) -> bool:
        """Vérifie si l'onboarding est activé"""
        if not self.db_manager:
            return True  # Par défaut activé si pas de DB
        return self.db_manager.get_help_setting('help_show_onboarding', 'true').lower() == 'true'

    def is_tooltips_enabled(self) -> bool:
        """Vérifie si les tooltips sont activés"""
        if not self.db_manager:
            return True  # Par défaut activé si pas de DB
        return self.db_manager.get_help_setting('help_show_tooltips', 'true').lower() == 'true'

    def is_context_help_enabled(self) -> bool:
        """Vérifie si l'aide contextuelle est activée"""
        if not self.db_manager:
            return True  # Par défaut activé si pas de DB
        return self.db_manager.get_help_setting('help_show_context_help', 'true').lower() == 'true'

    def is_faq_enabled(self) -> bool:
        """Vérifie si la FAQ est activée"""
        if not self.db_manager:
            return True  # Par défaut activé si pas de DB
        return self.db_manager.get_help_setting('help_show_faq', 'true').lower() == 'true'

    def disable_help(self) -> bool:
        """Désactive complètement l'aide"""
        if not self.db_manager:
            return False
        return self.db_manager.set_help_setting('help_enabled', 'false')

    def enable_help(self) -> bool:
        """Active l'aide"""
        if not self.db_manager:
            return False
        return self.db_manager.set_help_setting('help_enabled', 'true')

    def configure_help_settings(self, settings: dict) -> bool:
        """Configure les paramètres d'aide"""
        if not self.db_manager:
            return False
        
        success = True
        for key, value in settings.items():
            if not self.db_manager.set_help_setting(key, str(value).lower()):
                success = False
        
        return success

    def get_help_settings(self) -> dict:
        """Récupère tous les paramètres d'aide"""
        if not self.db_manager:
            return {
                'help_enabled': 'true',
                'help_show_onboarding': 'true',
                'help_show_tooltips': 'true',
                'help_show_context_help': 'true',
                'help_show_faq': 'true'
            }
        return self.db_manager.get_all_help_settings()

    def set_tooltip_if_enabled(self, widget, tooltip_text):
        """Configure un tooltip seulement si les tooltips sont activés"""
        if self.is_tooltips_enabled():
            widget.setToolTip(tooltip_text)
        else:
            widget.setToolTip("")
