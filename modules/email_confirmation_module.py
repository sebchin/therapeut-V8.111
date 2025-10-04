#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module d'envoi d'email de confirmation de rendez-vous - Version indépendante
Ce module se lance à la demande, récupère toutes les données nécessaires,
envoie l'email et se ferme automatiquement.

Utilisation: Lancé via un bouton lors de la création d'un RDV
Avantage: N'interfère pas avec l'interface principale, évite les freezes
"""

import sys
import os
import json
import logging
from datetime import datetime
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QProgressBar, QTextEdit, QApplication)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont, QIcon

# Configuration d'encodage pour Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

# Ajouter le dossier parent au path pour les imports
current_dir = os.path.dirname(__file__)
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from modules.database import DatabaseManager
from modules.email_manager import EmailManager

class EmailSenderThread(QThread):
    """Thread pour l'envoi d'email en arrière-plan"""
    progress = pyqtSignal(str)  # Signal pour les messages de progression
    finished = pyqtSignal(bool, str)  # Signal de fin (succès, message)
    
    def __init__(self, appointment_id, client_id, parent=None):
        super().__init__(parent)
        self.appointment_id = appointment_id
        self.client_id = client_id
        self.db_manager = None
        self.email_manager = None
    
    def run(self):
        """Exécute l'envoi d'email en arrière-plan"""
        try:
            self.progress.emit("🔄 Initialisation des gestionnaires...")
            
            # Initialiser les gestionnaires avec nouvelles connexions
            self.db_manager = DatabaseManager()
            self.email_manager = EmailManager(self.db_manager)
            
            self.progress.emit("📄 Récupération des données du rendez-vous...")
            
            # Récupérer les données du rendez-vous
            appointment_data = self.db_manager.get_appointment_by_id(self.appointment_id)
            if not appointment_data:
                self.finished.emit(False, "Rendez-vous non trouvé")
                return
            
            self.progress.emit("👤 Récupération des données du client...")
            
            # Récupérer les données du client
            client_data = self.db_manager.get_client_by_id(self.client_id)
            if not client_data:
                self.finished.emit(False, "Client non trouvé")
                return
            
            if not client_data.get('email'):
                self.finished.emit(False, "Adresse email du client manquante")
                return
            
            self.progress.emit("🏥 Récupération des informations du thérapeute...")
            
            # Récupérer les informations du thérapeute
            therapist_info = self.db_manager.get_therapist_info()
            cabinet_address = therapist_info.get('address', 'Adresse non renseignée') if therapist_info else 'Adresse non renseignée'
            therapist_name = therapist_info.get('name', 'Thérapeute') if therapist_info else 'Thérapeute'
            
            self.progress.emit("⚙️ Vérification de la configuration email...")
            
            # Vérifier la configuration email
            if not self.email_manager.is_email_configured():
                self.finished.emit(False, "Configuration email manquante - Vérifiez les paramètres SMTP")
                return
            
            self.progress.emit("📧 Envoi de l'email en cours...")
            
            # Préparer les données pour l'email
            email_appointment_data = {
                'id': self.appointment_id,
                'title': appointment_data.get('title', 'Consultation'),
                'start_time': appointment_data.get('start_time', ''),
                'end_time': appointment_data.get('end_time', ''),
                'notes': appointment_data.get('notes', '')
            }
            
            # Log détaillé des données avant envoi
            self.progress.emit(f"🔍 Données email préparées:")
            self.progress.emit(f"   • Destinataire: {client_data['email']}")
            self.progress.emit(f"   • Client: {client_data['name']}")
            self.progress.emit(f"   • RDV: {email_appointment_data['title']}")
            self.progress.emit(f"   • Début: {email_appointment_data['start_time']}")
            self.progress.emit(f"   • Thérapeute: {therapist_name}")
            self.progress.emit(f"   • Adresse cabinet: {cabinet_address}")
            
            # Vérifier les paramètres SMTP avant envoi
            smtp_config = self.email_manager.get_smtp_config()
            if smtp_config:
                self.progress.emit(f"🔧 Config SMTP détectée:")
                self.progress.emit(f"   • Serveur: {smtp_config.get('server', 'Non défini')}")
                self.progress.emit(f"   • Port: {smtp_config.get('port', 'Non défini')}")
                self.progress.emit(f"   • Utilisateur: {smtp_config.get('username', 'Non défini')}")
                self.progress.emit(f"   • SSL: {smtp_config.get('use_ssl', False)}")
            else:
                self.progress.emit("❌ Aucune configuration SMTP trouvée !")
            
            self.progress.emit("📨 Tentative d'envoi...")
            
            # Envoyer l'email
            success, message = self.email_manager.send_appointment_confirmation(
                client_data['email'],
                client_data['name'],
                email_appointment_data,
                cabinet_address,
                therapist_name,
                client_data.get('civility', 'Monsieur')
            )
            
            # Log du résultat détaillé
            self.progress.emit(f"📊 Résultat envoi: Succès={success}")
            self.progress.emit(f"💬 Message retour: {message}")
            
            if success:
                self.progress.emit("✅ Email envoyé avec succès !")
                self.finished.emit(True, f"Email de confirmation envoyé à {client_data['email']}")
            else:
                self.progress.emit("❌ Échec de l'envoi")
                self.finished.emit(False, f"Échec envoi email: {message}")
                
        except Exception as e:
            error_msg = f"Erreur lors de l'envoi: {str(e)}"
            self.progress.emit(f"❌ {error_msg}")
            self.finished.emit(False, error_msg)


class EmailConfirmationDialog(QDialog):
    """Dialog pour l'envoi d'email de confirmation"""
    
    def __init__(self, appointment_id, client_id, client_name="", parent=None):
        super().__init__(parent)
        self.appointment_id = appointment_id
        self.client_id = client_id
        self.client_name = client_name
        self.email_thread = None
        
        self.setWindowTitle("📧 Envoi Email de Confirmation")
        self.setModal(True)
        self.resize(500, 400)
        
        # Appliquer un style moderne
        self.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel {
                color: #333;
                padding: 5px;
            }
            QPushButton {
                background-color: #007ACC;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #005A9E;
            }
            QPushButton:pressed {
                background-color: #003D6B;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
            QTextEdit {
                border: 1px solid #ddd;
                border-radius: 5px;
                padding: 10px;
                background-color: white;
            }
            QProgressBar {
                border: 2px solid #ddd;
                border-radius: 5px;
                text-align: center;
                background-color: #f0f0f0;
            }
            QProgressBar::chunk {
                background-color: #007ACC;
                border-radius: 3px;
            }
        """)
        
        self.init_ui()
    
    def init_ui(self):
        """Initialise l'interface utilisateur"""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Titre
        title_label = QLabel(f"📧 Envoi d'email de confirmation")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Informations
        info_label = QLabel(f"Client: {self.client_name}\nRendez-vous ID: {self.appointment_id}")
        info_label.setStyleSheet("background-color: #e8f4fd; padding: 10px; border-radius: 5px; border: 1px solid #b3d9ff;")
        layout.addWidget(info_label)
        
        # Barre de progression
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Barre indéterminée
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Zone de log
        self.log_text = QTextEdit()
        self.log_text.setMaximumHeight(200)
        self.log_text.setPlainText("Prêt à envoyer l'email de confirmation...")
        layout.addWidget(self.log_text)
        
        # Boutons
        button_layout = QHBoxLayout()
        
        self.send_button = QPushButton("📧 Envoyer l'Email")
        self.send_button.clicked.connect(self.start_email_sending)
        button_layout.addWidget(self.send_button)
        
        self.close_button = QPushButton("❌ Fermer")
        self.close_button.clicked.connect(self.close)
        button_layout.addWidget(self.close_button)
        
        layout.addLayout(button_layout)
    
    def add_log(self, message):
        """Ajoute un message au log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
        
        # Auto-scroll vers le bas
        cursor = self.log_text.textCursor()
        cursor.movePosition(cursor.End)
        self.log_text.setTextCursor(cursor)
    
    def start_email_sending(self):
        """Démarre l'envoi d'email en arrière-plan"""
        self.send_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        
        self.add_log("🚀 Démarrage de l'envoi d'email...")
        
        # Créer et démarrer le thread d'envoi
        self.email_thread = EmailSenderThread(self.appointment_id, self.client_id)
        self.email_thread.progress.connect(self.add_log)
        self.email_thread.finished.connect(self.on_email_finished)
        self.email_thread.start()
    
    def on_email_finished(self, success, message):
        """Gestionnaire de fin d'envoi d'email"""
        self.progress_bar.setVisible(False)
        self.send_button.setEnabled(True)
        
        if success:
            self.add_log(f"✅ SUCCÈS: {message}")
            self.send_button.setText("✅ Email Envoyé")
            self.send_button.setStyleSheet("""
                QPushButton {
                    background-color: #28a745;
                    color: white;
                    border: none;
                    padding: 10px 20px;
                    border-radius: 5px;
                    font-weight: bold;
                }
            """)
        else:
            self.add_log(f"❌ ÉCHEC: {message}")
            self.send_button.setText("🔄 Réessayer")
    
    def closeEvent(self, event):
        """Gestionnaire de fermeture de la fenêtre"""
        if self.email_thread and self.email_thread.isRunning():
            self.email_thread.terminate()
            self.email_thread.wait()
        event.accept()


def send_appointment_confirmation_dialog(appointment_id, client_id, client_name="", parent=None):
    """
    Lance le dialog d'envoi d'email de confirmation
    
    Args:
        appointment_id (int): ID du rendez-vous
        client_id (int): ID du client
        client_name (str): Nom du client (optionnel)
        parent (QWidget): Widget parent (optionnel)
    
    Returns:
        bool: True si l'utilisateur a choisi d'envoyer l'email
    """
    dialog = EmailConfirmationDialog(appointment_id, client_id, client_name, parent)
    result = dialog.exec_()
    return result == QDialog.Accepted


if __name__ == "__main__":
    """Test du module en mode standalone"""
    
    # Créer l'application Qt si elle n'existe pas
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    # Tester avec des données d'exemple
    # Remplacer par des vrais IDs pour tester
    test_appointment_id = 1
    test_client_id = 1
    test_client_name = "Client Test"
    
    dialog = EmailConfirmationDialog(test_appointment_id, test_client_id, test_client_name)
    dialog.show()
    
    sys.exit(app.exec_())