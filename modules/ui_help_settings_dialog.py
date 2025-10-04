# modules/ui_help_settings_dialog.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                             QCheckBox, QPushButton, QGroupBox, QLabel, 
                             QMessageBox, QDialogButtonBox)
from PyQt5.QtCore import Qt

class HelpSettingsDialog(QDialog):
    """Dialogue de configuration des paramètres d'aide"""
    
    def __init__(self, help_manager, parent=None):
        super().__init__(parent)
        self.help_manager = help_manager
        self.setWindowTitle("Configuration de l'Aide")
        self.setModal(True)
        self.resize(500, 400)
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Groupe principal
        main_group = QGroupBox("Paramètres de l'Aide")
        main_layout = QFormLayout(main_group)
        
        # Aide générale
        self.help_enabled_cb = QCheckBox("Activer l'aide interactive")
        self.help_enabled_cb.setToolTip("Active ou désactive complètement l'aide")
        main_layout.addRow(self.help_enabled_cb)
        
        # Onboarding
        self.onboarding_cb = QCheckBox("Afficher l'aide d'onboarding au premier lancement")
        self.onboarding_cb.setToolTip("Affiche le wizard d'accueil pour les nouveaux utilisateurs")
        main_layout.addRow(self.onboarding_cb)
        
        # Tooltips
        self.tooltips_cb = QCheckBox("Afficher les tooltips sur les éléments d'interface")
        self.tooltips_cb.setToolTip("Affiche des informations d'aide au survol des éléments")
        main_layout.addRow(self.tooltips_cb)
        
        # Aide contextuelle
        self.context_help_cb = QCheckBox("Activer l'aide contextuelle (boutons '? Aide')")
        self.context_help_cb.setToolTip("Active les boutons d'aide contextuelle dans l'interface")
        main_layout.addRow(self.context_help_cb)
        
        # FAQ
        self.faq_cb = QCheckBox("Activer la FAQ")
        self.faq_cb.setToolTip("Active la foire aux questions")
        main_layout.addRow(self.faq_cb)
        
        layout.addWidget(main_group)
        
        # Groupe d'actions
        actions_group = QGroupBox("Actions")
        actions_layout = QVBoxLayout(actions_group)
        
        # Bouton pour réinitialiser
        self.reset_btn = QPushButton("Réinitialiser les paramètres par défaut")
        self.reset_btn.setToolTip("Remet tous les paramètres d'aide à leurs valeurs par défaut")
        self.reset_btn.clicked.connect(self.reset_to_defaults)
        actions_layout.addWidget(self.reset_btn)
        
        # Bouton pour désactiver complètement
        self.disable_btn = QPushButton("Désactiver complètement l'aide")
        self.disable_btn.setToolTip("Désactive tous les éléments d'aide")
        self.disable_btn.clicked.connect(self.disable_all_help)
        actions_layout.addWidget(self.disable_btn)
        
        # Bouton pour réactiver
        self.enable_btn = QPushButton("Réactiver l'aide")
        self.enable_btn.setToolTip("Réactive tous les éléments d'aide")
        self.enable_btn.clicked.connect(self.enable_all_help)
        actions_layout.addWidget(self.enable_btn)
        
        layout.addWidget(actions_group)
        
        # Boutons de dialogue
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        # Connecter les changements pour activer/désactiver les options
        self.help_enabled_cb.toggled.connect(self.on_help_enabled_changed)
    
    def load_settings(self):
        """Charge les paramètres actuels"""
        settings = self.help_manager.get_help_settings()
        
        self.help_enabled_cb.setChecked(settings.get('help_enabled', 'true').lower() == 'true')
        self.onboarding_cb.setChecked(settings.get('help_show_onboarding', 'true').lower() == 'true')
        self.tooltips_cb.setChecked(settings.get('help_show_tooltips', 'true').lower() == 'true')
        self.context_help_cb.setChecked(settings.get('help_show_context_help', 'true').lower() == 'true')
        self.faq_cb.setChecked(settings.get('help_show_faq', 'true').lower() == 'true')
        
        # Mettre à jour l'état des options
        self.on_help_enabled_changed(self.help_enabled_cb.isChecked())
    
    def on_help_enabled_changed(self, enabled):
        """Gère le changement de l'état de l'aide principale"""
        # Désactiver/activer les autres options selon l'état de l'aide principale
        self.onboarding_cb.setEnabled(enabled)
        self.tooltips_cb.setEnabled(enabled)
        self.context_help_cb.setEnabled(enabled)
        self.faq_cb.setEnabled(enabled)
    
    def reset_to_defaults(self):
        """Remet les paramètres par défaut"""
        reply = QMessageBox.question(
            self, 
            "Confirmer la réinitialisation",
            "Êtes-vous sûr de vouloir remettre tous les paramètres d'aide à leurs valeurs par défaut ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.help_enabled_cb.setChecked(True)
            self.onboarding_cb.setChecked(True)
            self.tooltips_cb.setChecked(True)
            self.context_help_cb.setChecked(True)
            self.faq_cb.setChecked(True)
            self.on_help_enabled_changed(True)
    
    def disable_all_help(self):
        """Désactive complètement l'aide"""
        reply = QMessageBox.question(
            self, 
            "Confirmer la désactivation",
            "Êtes-vous sûr de vouloir désactiver complètement l'aide ?\n\nVous pourrez la réactiver à tout moment depuis ce dialogue.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.help_enabled_cb.setChecked(False)
            self.onboarding_cb.setChecked(False)
            self.tooltips_cb.setChecked(False)
            self.context_help_cb.setChecked(False)
            self.faq_cb.setChecked(False)
            self.on_help_enabled_changed(False)
    
    def enable_all_help(self):
        """Réactive complètement l'aide"""
        self.help_enabled_cb.setChecked(True)
        self.onboarding_cb.setChecked(True)
        self.tooltips_cb.setChecked(True)
        self.context_help_cb.setChecked(True)
        self.faq_cb.setChecked(True)
        self.on_help_enabled_changed(True)
    
    def get_settings(self):
        """Retourne les paramètres sélectionnés"""
        return {
            'help_enabled': str(self.help_enabled_cb.isChecked()).lower(),
            'help_show_onboarding': str(self.onboarding_cb.isChecked()).lower(),
            'help_show_tooltips': str(self.tooltips_cb.isChecked()).lower(),
            'help_show_context_help': str(self.context_help_cb.isChecked()).lower(),
            'help_show_faq': str(self.faq_cb.isChecked()).lower()
        }
    
    def accept(self):
        """Sauvegarde les paramètres et ferme le dialogue"""
        settings = self.get_settings()
        
        if self.help_manager.configure_help_settings(settings):
            QMessageBox.information(
                self, 
                "Succès", 
                "Les paramètres d'aide ont été sauvegardés avec succès.\n\nLes modifications prendront effet immédiatement."
            )
            super().accept()
        else:
            QMessageBox.critical(
                self, 
                "Erreur", 
                "Impossible de sauvegarder les paramètres d'aide.\n\nVeuillez réessayer."
            )
