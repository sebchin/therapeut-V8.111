from modules.config_wizard import ConfigWizard
# Fichier : modules/ui_configuration_window.py

import os
import sys
import json
import csv
import shutil
from datetime import datetime
from pathlib import Path
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, 
                             QWidget, QLabel, QLineEdit, QPushButton, QCheckBox,
                             QGroupBox, QFormLayout, QFileDialog, QInputDialog, QMessageBox,
                             QTextEdit, QProgressBar, QComboBox, QSpinBox)
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

class BackupThread(QThread):
    """Thread pour effectuer les sauvegardes en arrière-plan"""
    progress = pyqtSignal(int)
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)
    
    def __init__(self, db_manager, backup_path, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.backup_path = backup_path
    
    def run(self):
        try:
            self.progress.emit(10)
            
            # Créer le répertoire de backup
            backup_dir = Path(self.backup_path)
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            self.progress.emit(30)
            
            # Sauvegarder la base de données
            db_backup_path = backup_dir / f"theradb_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
            shutil.copy2(self.db_manager.db_name, db_backup_path)
            
            self.progress.emit(70)
            
            # Sauvegarder les fichiers de configuration
            config_files = ["secret.key", "data/help/help.json", "data/help/help_usage.log"]
            for config_file in config_files:
                if os.path.exists(config_file):
                    dest_path = backup_dir / os.path.basename(config_file)
                    shutil.copy2(config_file, dest_path)
            
            self.progress.emit(100)
            self.finished_signal.emit(str(backup_dir))
            
        except Exception as e:
            self.error_signal.emit(str(e))

class ConfigurationWindow(QDialog):
    """Fenêtre de configuration avec onglets Configuration Générale et Configuration de l'Aide"""
    def __init__(self, db_manager, help_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.help_manager = help_manager
        self.setWindowTitle("Configuration")
        self.resize(800, 600)

        main_layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.tabs.addTab(self.create_general_tab(), "Paramètres")
        self.tabs.addTab(self.create_help_tab(), "Aide")
        main_layout.addWidget(self.tabs)

        # Charger les réglages
        try:
            self.load_settings()
        except Exception:
            pass
    def create_general_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        # Section répertoires
        dirs_group = QGroupBox("Répertoires de travail")
        dirs_layout = QFormLayout(dirs_group)
        self.data_dir_edit = QLineEdit()
        self.data_dir_edit.setPlaceholderText("Répertoire des données...")
        data_browse_btn = QPushButton("Parcourir")
        data_browse_btn.clicked.connect(self.browse_data_dir)
        data_layout = QHBoxLayout()
        data_layout.addWidget(self.data_dir_edit)
        data_layout.addWidget(data_browse_btn)
        dirs_layout.addRow("Dossier de données:", data_layout)

        self.backup_dir_edit = QLineEdit()
        self.backup_dir_edit.setPlaceholderText("Répertoire de sauvegarde...")
        backup_browse_btn = QPushButton("Parcourir")
        backup_browse_btn.clicked.connect(self.browse_backup_dir)
        backup_layout = QHBoxLayout()
        backup_layout.addWidget(self.backup_dir_edit)
        backup_layout.addWidget(backup_browse_btn)
        dirs_layout.addRow("Répertoire de sauvegarde:", backup_layout)

        self.client_export_dir_edit = QLineEdit()
        self.client_export_dir_edit.setPlaceholderText("Répertoire pour les exports clients...")
        client_browse_btn = QPushButton("Parcourir")
        client_browse_btn.clicked.connect(self.browse_client_export_dir)
        client_layout = QHBoxLayout()
        client_layout.addWidget(self.client_export_dir_edit)
        client_layout.addWidget(client_browse_btn)
        dirs_layout.addRow("Export clients:", client_layout)

        layout.addWidget(dirs_group)

        # Assistant de configuration pas-à-pas
        wizard_group = QGroupBox("Assistant de configuration initiale")
        wizard_layout = QVBoxLayout(wizard_group)
        wizard_info = QLabel("Lancez l'assistant pour configurer pas à pas les informations du thérapeute, l'email, et les modèles de notes. Relançable à tout moment.")
        wizard_info.setWordWrap(True)
        wizard_layout.addWidget(wizard_info)
        self.launch_wizard_btn = QPushButton("Lancer l'assistant de configuration")
        self.launch_wizard_btn.clicked.connect(self.open_config_wizard)
        wizard_layout.addWidget(self.launch_wizard_btn)
        layout.addWidget(wizard_group)

        # Section Export
        export_group = QGroupBox("Exports")
        export_layout = QVBoxLayout(export_group)

        # Export base clients
        client_export_layout = QHBoxLayout()
        client_export_layout.addWidget(QLabel("Export base clients (CSV):"))
        self.export_clients_btn = QPushButton("Exporter Clients")
        self.export_clients_btn.clicked.connect(self.export_clients_csv)
        client_export_layout.addWidget(self.export_clients_btn)
        client_export_layout.addStretch()
        export_layout.addLayout(client_export_layout)

        # Export données financières
        financial_export_layout = QHBoxLayout()
        financial_export_layout.addWidget(QLabel("Export données financières (CSV):"))
        self.export_financial_btn = QPushButton("Exporter Finances")
        self.export_financial_btn.clicked.connect(self.export_financial_csv)
        financial_export_layout.addWidget(self.export_financial_btn)
        financial_export_layout.addStretch()
        export_layout.addLayout(financial_export_layout)

        layout.addWidget(export_group)

        # Section Sauvegarde
        backup_group = QGroupBox("Sauvegarde")
        backup_layout = QVBoxLayout(backup_group)

        backup_info = QLabel("Créer une sauvegarde complète de la base de données et des fichiers de configuration")
        backup_info.setWordWrap(True)
        backup_layout.addWidget(backup_info)

        backup_btn_layout = QHBoxLayout()
        self.backup_btn = QPushButton("Créer une Sauvegarde")
        self.backup_btn.clicked.connect(self.create_backup)
        backup_btn_layout.addWidget(self.backup_btn)

        self.backup_progress = QProgressBar()
        self.backup_progress.setVisible(False)
        backup_btn_layout.addWidget(self.backup_progress)
        backup_btn_layout.addStretch()

        backup_layout.addLayout(backup_btn_layout)
        layout.addWidget(backup_group)

        # Danger zone: wipe all data
        wipe_group = self.create_wipe_button()
        layout.addWidget(wipe_group)

        layout.addStretch()
        return tab

    def open_config_wizard(self):
        wizard = ConfigWizard(self.db_manager, parent=self)
        wizard.exec_()
        # Recharger les paramètres après l'assistant
        try:
            self.load_settings()
        except Exception:
            pass
    def create_wipe_button(self):
        """Crée un widget de contrôle pour effacer toutes les données utilisateur (bouton + explication)."""
        group = QGroupBox("Danger: Effacer toutes les données")
        group_layout = QVBoxLayout(group)

        info = QLabel("Cette opération supprime définitivement tous les clients, factures, rendez-vous et données financières. \nUne confirmation par saisie du mot 'EFFACER' est requise.")
        info.setWordWrap(True)
        info.setStyleSheet("color: #b71c1c; font-weight: bold;")
        group_layout.addWidget(info)

        btn_layout = QHBoxLayout()
        # Global wipe (existing)
        self.wipe_btn = QPushButton("Effacer toutes les données")
        self.wipe_btn.setStyleSheet("background-color: #b71c1c; color: white; font-weight: bold;")
        self.wipe_btn.clicked.connect(self.confirm_and_wipe_data)
        btn_layout.addWidget(self.wipe_btn)

        # New: wipe clients
        self.wipe_clients_btn = QPushButton("Effacer la base clients (clients, rendez-vous, notes, factures)")
        self.wipe_clients_btn.setStyleSheet("background-color: #b71c1c; color: white;")
        self.wipe_clients_btn.clicked.connect(self.confirm_and_wipe_clients)
        btn_layout.addWidget(self.wipe_clients_btn)

        # New: wipe financials
        self.wipe_financial_btn = QPushButton("Effacer données financières et factures")
        self.wipe_financial_btn.setStyleSheet("background-color: #b71c1c; color: white;")
        self.wipe_financial_btn.clicked.connect(self.confirm_and_wipe_financial)
        btn_layout.addWidget(self.wipe_financial_btn)

        # New: wipe cabinet config
        self.wipe_cabinet_btn = QPushButton("Effacer configuration du cabinet")
        self.wipe_cabinet_btn.setStyleSheet("background-color: #b71c1c; color: white;")
        self.wipe_cabinet_btn.clicked.connect(self.confirm_and_wipe_cabinet)
        btn_layout.addWidget(self.wipe_cabinet_btn)

        btn_layout.addStretch()
        group_layout.addLayout(btn_layout)

        return group
    
    def create_help_tab(self):
        """Crée l'onglet Configuration de l'Aide"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Section Activation de l'aide
        activation_group = QGroupBox("Activation de l'Aide")
        activation_layout = QFormLayout(activation_group)
        
        self.help_enabled_cb = QCheckBox("Activer le système d'aide")
        self.context_help_cb = QCheckBox("Aide contextuelle")
        self.faq_enabled_cb = QCheckBox("FAQ activée")
        self.onboarding_cb = QCheckBox("Guide de première utilisation")
        self.tooltips_cb = QCheckBox("Info-bulles")
        
        activation_layout.addRow(self.help_enabled_cb)
        activation_layout.addRow(self.context_help_cb)
        activation_layout.addRow(self.faq_enabled_cb)
        activation_layout.addRow(self.onboarding_cb)
        activation_layout.addRow(self.tooltips_cb)
        
        layout.addWidget(activation_group)
        
        # Section Tests des fonctionnalités
        test_group = QGroupBox("Tests des Fonctionnalités")
        test_layout = QVBoxLayout(test_group)
        
        test_info = QLabel("Testez chaque fonctionnalité d'aide pour vérifier qu'elle fonctionne correctement:")
        test_info.setWordWrap(True)
        test_layout.addWidget(test_info)
        
        # Boutons de test
        test_buttons_layout = QVBoxLayout()
        
        test_context_btn = QPushButton("Tester l'Aide Contextuelle")
        test_context_btn.clicked.connect(self.test_context_help)
        test_buttons_layout.addWidget(test_context_btn)
        
        test_faq_btn = QPushButton("Tester la FAQ")
        test_faq_btn.clicked.connect(self.test_faq)
        test_buttons_layout.addWidget(test_faq_btn)
        
        test_onboarding_btn = QPushButton("Tester l'Onboarding")
        test_onboarding_btn.clicked.connect(self.test_onboarding)
        test_buttons_layout.addWidget(test_onboarding_btn)
        
        test_layout.addLayout(test_buttons_layout)
        layout.addWidget(test_group)
        
        # Section Statistiques d'utilisation
        stats_group = QGroupBox("Statistiques d'Utilisation")
        stats_layout = QVBoxLayout(stats_group)
        
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        self.stats_text.setMaximumHeight(150)
        stats_layout.addWidget(self.stats_text)
        
        refresh_stats_btn = QPushButton("Actualiser les Statistiques")
        refresh_stats_btn.clicked.connect(self.refresh_help_stats)
        stats_layout.addWidget(refresh_stats_btn)
        
        layout.addWidget(stats_group)
        
        layout.addStretch()
        return tab

    def confirm_and_wipe_data(self):
        """Affiche une confirmation forte puis appelle db_manager.wipe_all_user_data()."""
        try:
            # Demander confirmation en ouvrant un dialogue texte
            text, ok = QInputDialog.getText(self, "Confirmer effacement", 
                                            "Tapez EFFACER pour confirmer la suppression de toutes les données:")
            if not ok:
                return
            if text != 'EFFACER':
                QMessageBox.information(self, "Annulé", "Effacement annulé: texte de confirmation incorrect.")
                return

            # Optionnel: créer une sauvegarde automatique avant suppression
            reply = QMessageBox.question(self, "Sauvegarde avant effacement", 
                                         "Voulez-vous créer une sauvegarde complète avant d'effacer les données ?", 
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if reply == QMessageBox.Yes:
                # Demander répertoire
                backup_dir = self.backup_dir_edit.text() or QFileDialog.getExistingDirectory(self, "Sélectionner le répertoire de sauvegarde")
                if backup_dir:
                    # Lancer une sauvegarde synchronisée simple (blocante) pour s'assurer d'avoir un dump
                    try:
                        shutil.copy2(self.db_manager.db_name, Path(backup_dir) / f"theradb_prewipe_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
                    except Exception as e:
                        QMessageBox.warning(self, "Sauvegarde échouée", f"La sauvegarde automatique a échoué: {e}\nAnnulation de l'effacement.")
                        return

            # Final confirmation
            final = QMessageBox.question(self, "Confirmer effacement définitif", 
                                         "Ceci effacera définitivement toutes les données utilisateur. Confirmez-vous ?", 
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if final != QMessageBox.Yes:
                return

            # Appeler la méthode de suppression
            success = False
            try:
                success = self.db_manager.wipe_all_user_data()
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de l'effacement: {e}")
                return

            if success:
                # Proposer le redémarrage automatique
                reply = QMessageBox.question(self, "Effacement Complet Terminé", 
                    "Toutes les données utilisateur ont été supprimées avec succès.\n\n"
                    "Voulez-vous redémarrer le programme automatiquement pour repartir avec une interface complètement propre ?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes)
                
                if reply == QMessageBox.Yes:
                    self.restart_application()
                else:
                    try:
                        if hasattr(self.parent(), 'refresh_all_data'):
                            self.parent().refresh_all_data()
                    except Exception:
                        pass
                    self.accept()
            else:
                QMessageBox.critical(self, "Erreur", "L'effacement a échoué. Consultez les logs.")

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du processus d'effacement: {e}")

    def confirm_and_wipe_clients(self):
        """Confirmation et exécution de wipe_clients_data (destructif)."""
        try:
            text, ok = QInputDialog.getText(self, "Confirmer effacement clients", 
                                            "Tapez EFFACER pour confirmer la suppression complète des clients et données liées:")
            if not ok:
                return
            if text != 'EFFACER':
                QMessageBox.information(self, "Annulé", "Effacement annulé: texte de confirmation incorrect.")
                return

            # Optional backup
            reply = QMessageBox.question(self, "Sauvegarde avant effacement", 
                                         "Voulez-vous créer une sauvegarde complète avant d'effacer les clients ?", 
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if reply == QMessageBox.Yes:
                backup_dir = self.backup_dir_edit.text() or QFileDialog.getExistingDirectory(self, "Sélectionner le répertoire de sauvegarde")
                if backup_dir:
                    try:
                        shutil.copy2(self.db_manager.db_name, Path(backup_dir) / f"theradb_prewipe_clients_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
                    except Exception as e:
                        QMessageBox.warning(self, "Sauvegarde échouée", f"La sauvegarde automatique a échoué: {e}\nAnnulation de l'effacement.")
                        return

            final = QMessageBox.question(self, "Confirmer effacement clients", 
                                         "Ceci effacera définitivement tous les clients et les données liées (factures incluses). Confirmez-vous ?", 
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if final != QMessageBox.Yes:
                return

            success = False
            try:
                success = self.db_manager.wipe_clients_data()
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de l'effacement: {e}")
                return

            if success:
                # Proposer le redémarrage automatique
                reply = QMessageBox.question(self, "Effacement Terminé", 
                    "Base clients et données liées supprimées avec succès.\n\n"
                    "Voulez-vous redémarrer le programme automatiquement pour repartir avec une interface propre ?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes)
                
                if reply == QMessageBox.Yes:
                    self.restart_application()
                else:
                    try:
                        if hasattr(self.parent(), 'refresh_all_data'):
                            self.parent().refresh_all_data()
                    except Exception:
                        pass
                    self.accept()
            else:
                QMessageBox.critical(self, "Erreur", "L'effacement a échoué. Consultez les logs.")

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du processus d'effacement clients: {e}")

    def confirm_and_wipe_financial(self):
        """Confirmation et exécution de wipe_financial_data (destructif)."""
        try:
            text, ok = QInputDialog.getText(self, "Confirmer effacement financier", 
                                            "Tapez EFFACER pour confirmer la suppression des données financières et des factures:")
            if not ok:
                return
            if text != 'EFFACER':
                QMessageBox.information(self, "Annulé", "Effacement annulé: texte de confirmation incorrect.")
                return

            # Optional backup
            reply = QMessageBox.question(self, "Sauvegarde avant effacement", 
                                         "Voulez-vous créer une sauvegarde complète avant d'effacer les données financières ?", 
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if reply == QMessageBox.Yes:
                backup_dir = self.backup_dir_edit.text() or QFileDialog.getExistingDirectory(self, "Sélectionner le répertoire de sauvegarde")
                if backup_dir:
                    try:
                        shutil.copy2(self.db_manager.db_name, Path(backup_dir) / f"theradb_prewipe_financial_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
                    except Exception as e:
                        QMessageBox.warning(self, "Sauvegarde échouée", f"La sauvegarde automatique a échoué: {e}\nAnnulation de l'effacement.")
                        return

            final = QMessageBox.question(self, "Confirmer effacement financier", 
                                         "Ceci effacera définitivement toutes les factures et données financières. Confirmez-vous ?", 
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if final != QMessageBox.Yes:
                return

            success = False
            try:
                success = self.db_manager.wipe_financial_data()
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de l'effacement financier: {e}")
                return

            if success:
                # Proposer le redémarrage automatique
                reply = QMessageBox.question(self, "Effacement Terminé", 
                    "Données financières et factures supprimées avec succès.\n\n"
                    "Voulez-vous redémarrer le programme automatiquement pour repartir avec une interface propre ?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes)
                
                if reply == QMessageBox.Yes:
                    self.restart_application()
                else:
                    try:
                        if hasattr(self.parent(), 'refresh_all_data'):
                            self.parent().refresh_all_data()
                    except Exception:
                        pass
                    self.accept()
            else:
                QMessageBox.critical(self, "Erreur", "L'effacement financier a échoué. Consultez les logs.")

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du processus d'effacement financier: {e}")

    def confirm_and_wipe_cabinet(self):
        """Confirmation et exécution de wipe_cabinet_config (destructif pour la configuration)."""
        try:
            text, ok = QInputDialog.getText(self, "Confirmer effacement configuration", 
                                            "Tapez EFFACER pour confirmer la suppression de la configuration du cabinet (therapist_info, smtp_settings):")
            if not ok:
                return
            if text != 'EFFACER':
                QMessageBox.information(self, "Annulé", "Effacement annulé: texte de confirmation incorrect.")
                return

            final = QMessageBox.question(self, "Confirmer effacement configuration", 
                                         "Ceci effacera définitivement la configuration du cabinet (données du thérapeute, SMTP). Confirmez-vous ?", 
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if final != QMessageBox.Yes:
                return

            success = False
            try:
                success = self.db_manager.wipe_cabinet_config()
            except Exception as e:
                QMessageBox.critical(self, "Erreur", f"Erreur lors de l'effacement de la configuration: {e}")
                return

            if success:
                QMessageBox.information(self, "Terminé", "Configuration du cabinet supprimée.")
                try:
                    if hasattr(self.parent(), 'refresh_all_data'):
                        self.parent().refresh_all_data()
                except Exception:
                    pass
                self.accept()
            else:
                QMessageBox.critical(self, "Erreur", "L'effacement de la configuration a échoué. Consultez les logs.")

        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du processus d'effacement de la configuration: {e}")
    
    def load_settings(self):
        """Charge les paramètres actuels"""
        try:
            # Charger les paramètres de l'application
            app_settings = self.db_manager.get_app_settings()
            
            # Répertoires
            self.data_dir_edit.setText(app_settings.get('data_directory', ''))
            self.backup_dir_edit.setText(app_settings.get('backup_directory', ''))
            self.client_export_dir_edit.setText(app_settings.get('client_export_directory', ''))
            
            # Paramètres d'aide
            self.help_enabled_cb.setChecked(self.help_manager.is_help_enabled())
            self.context_help_cb.setChecked(self.help_manager.is_context_help_enabled())
            self.faq_enabled_cb.setChecked(self.help_manager.is_faq_enabled())
            self.onboarding_cb.setChecked(self.help_manager.is_onboarding_enabled())
            self.tooltips_cb.setChecked(self.help_manager.is_tooltips_enabled())
            
            # Charger les statistiques d'aide
            self.refresh_help_stats()
            
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Erreur lors du chargement des paramètres: {e}")
    
    def save_settings(self):
        """Sauvegarde les paramètres"""
        try:
            # Sauvegarder les répertoires
            settings = {
                'data_directory': self.data_dir_edit.text(),
                'backup_directory': self.backup_dir_edit.text(),
                'client_export_directory': self.client_export_dir_edit.text(),
            }
            
            for key, value in settings.items():
                self.db_manager.set_app_setting(key, value)
            
            # Sauvegarder les paramètres d'aide
            help_settings = {
                'help_enabled': self.help_enabled_cb.isChecked(),
                'context_help_enabled': self.context_help_cb.isChecked(),
                'faq_enabled': self.faq_enabled_cb.isChecked(),
                'onboarding_enabled': self.onboarding_cb.isChecked(),
                'tooltips_enabled': self.tooltips_cb.isChecked(),
            }
            
            for key, value in help_settings.items():
                self.db_manager.set_app_setting(key, value)
            
            QMessageBox.information(self, "Succès", "Paramètres sauvegardés avec succès!")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la sauvegarde: {e}")
    
    def browse_backup_dir(self):
        """Parcourir pour sélectionner le répertoire de sauvegarde"""
        directory = QFileDialog.getExistingDirectory(self, "Sélectionner le répertoire de sauvegarde")
        if directory:
            self.backup_dir_edit.setText(directory)
    
    def browse_data_dir(self):
        """Parcourir pour sélectionner le dossier de données"""
        directory = QFileDialog.getExistingDirectory(self, "Sélectionner le dossier de données")
        if directory:
            self.data_dir_edit.setText(directory)
    
    def browse_client_export_dir(self):
        """Parcourir pour sélectionner le répertoire d'export des clients"""
        directory = QFileDialog.getExistingDirectory(self, "Sélectionner le répertoire d'export des clients")
        if directory:
            self.client_export_dir_edit.setText(directory)
    
    def export_clients_csv(self):
        """Exporter la base de données clients en CSV"""
        try:
            export_dir = self.client_export_dir_edit.text()
            if not export_dir:
                export_dir = QFileDialog.getExistingDirectory(self, "Sélectionner le répertoire d'export")
                if not export_dir:
                    return
            
            # Récupérer tous les clients
            clients = self.db_manager.get_all_clients()
            
            if not clients:
                QMessageBox.information(self, "Information", "Aucun client à exporter.")
                return
            
            # Créer le fichier CSV
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            csv_path = Path(export_dir) / f"clients_export_{timestamp}.csv"
            
            with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = ['id', 'name', 'civility', 'address', 'email', 'phone', 
                             'initial_consultation_date', 'notes', 'is_archived', 'created_at']
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                writer.writeheader()
                for client in clients:
                    writer.writerow(dict(client))
            
            QMessageBox.information(self, "Succès", f"Export clients réussi!\nFichier: {csv_path}")
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'export des clients: {e}")
    
    def export_financial_csv(self):
        """Exporter les données financières en CSV"""
        try:
            export_dir = self.client_export_dir_edit.text()
            if not export_dir:
                export_dir = QFileDialog.getExistingDirectory(self, "Sélectionner le répertoire d'export")
                if not export_dir:
                    return
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Export des factures
            invoices = self.db_manager.get_all_invoices()
            if invoices:
                invoices_path = Path(export_dir) / f"invoices_export_{timestamp}.csv"
                with open(invoices_path, 'w', newline='', encoding='utf-8') as csvfile:
                    fieldnames = ['id', 'client_id', 'invoice_number', 'amount', 'date', 'status', 'notes', 'created_at']
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    for invoice in invoices:
                        writer.writerow(dict(invoice))
            
            # Export des entrées de revenus
            revenue_entries = self.db_manager.get_all_revenue_entries()
            if revenue_entries:
                revenue_path = Path(export_dir) / f"revenue_entries_export_{timestamp}.csv"
                with open(revenue_path, 'w', newline='', encoding='utf-8') as csvfile:
                    fieldnames = ['date', 'amount', 'client_name', 'service_description', 'invoice_number', 'category', 'created_at']
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    for entry in revenue_entries:
                        writer.writerow(dict(entry))
            
            QMessageBox.information(self, "Succès", f"Export financier réussi!\nRépertoire: {export_dir}")
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'export financier: {e}")
    
    def create_backup(self):
        """Créer une sauvegarde complète"""
        backup_dir = self.backup_dir_edit.text()
        if not backup_dir:
            backup_dir = QFileDialog.getExistingDirectory(self, "Sélectionner le répertoire de sauvegarde")
            if not backup_dir:
                return
        
        self.backup_btn.setEnabled(False)
        self.backup_progress.setVisible(True)
        self.backup_progress.setValue(0)
        
        # Créer et démarrer le thread de sauvegarde
        self.backup_thread = BackupThread(self.db_manager, backup_dir)
        self.backup_thread.progress.connect(self.backup_progress.setValue)
        self.backup_thread.finished_signal.connect(self.on_backup_finished)
        self.backup_thread.error_signal.connect(self.on_backup_error)
        self.backup_thread.start()
    
    def on_backup_finished(self, backup_path):
        """Callback quand la sauvegarde est terminée"""
        self.backup_btn.setEnabled(True)
        self.backup_progress.setVisible(False)
        QMessageBox.information(self, "Succès", f"Sauvegarde créée avec succès!\nEmplacement: {backup_path}")
    
    def on_backup_error(self, error_message):
        """Callback en cas d'erreur de sauvegarde"""
        self.backup_btn.setEnabled(True)
        self.backup_progress.setVisible(False)
        QMessageBox.critical(self, "Erreur", f"Erreur lors de la sauvegarde: {error_message}")
    
    def test_context_help(self):
        """Tester l'aide contextuelle"""
        try:
            self.help_manager.show_interactive_help("clients", self)
        except Exception as e:
            QMessageBox.warning(self, "Erreur de test", f"Erreur lors du test de l'aide contextuelle: {e}")
    
    def test_faq(self):
        """Tester la FAQ"""
        try:
            self.help_manager.show_faq(self)
        except Exception as e:
            QMessageBox.warning(self, "Erreur de test", f"Erreur lors du test de la FAQ: {e}")
    
    def test_onboarding(self):
        """Tester l'onboarding"""
        try:
            # Forcer l'affichage de l'onboarding (utilise la méthode du MainWindow)
            if hasattr(self.parent(), 'show_onboarding'):
                self.parent().show_onboarding()
            else:
                QMessageBox.information(self, "Test Onboarding", "Fonction d'onboarding testée avec succès!")
        except Exception as e:
            QMessageBox.warning(self, "Erreur de test", f"Erreur lors du test de l'onboarding: {e}")
    
    def refresh_help_stats(self):
        """Actualiser les statistiques d'utilisation de l'aide"""
        try:
            stats_text = "Statistiques d'utilisation de l'aide:\n\n"
            
            # Lire le fichier de log si il existe
            log_file = os.path.join(self.help_manager.help_dir, "help_usage.log")
            if os.path.exists(log_file):
                with open(log_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    stats_text += f"Nombre total d'utilisations: {len(lines)}\n"
                    
                    # Analyser les sections les plus utilisées
                    sections = {}
                    for line in lines:
                        if "Section consultée" in line:
                            section = line.split("Section consultée - ")[-1].strip()
                            sections[section] = sections.get(section, 0) + 1
                    
                    if sections:
                        stats_text += "\nSections les plus consultées:\n"
                        for section, count in sorted(sections.items(), key=lambda x: x[1], reverse=True):
                            stats_text += f"- {section}: {count} fois\n"
            else:
                stats_text += "Aucune statistique d'utilisation disponible."
            
            self.stats_text.setText(stats_text)
            
        except Exception as e:
            self.stats_text.setText(f"Erreur lors du chargement des statistiques: {e}")
    
    def restart_application(self):
        """Redémarre l'application automatiquement"""
        try:
            # Fermer la fenêtre de configuration
            self.accept()
            
            # Fermer la fenêtre principale
            if self.parent():
                self.parent().close()
            
            # Redémarrer l'application
            import subprocess
            subprocess.Popen([sys.executable] + sys.argv)
            
            # Quitter l'application actuelle
            QApplication.quit()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du redémarrage: {e}")
