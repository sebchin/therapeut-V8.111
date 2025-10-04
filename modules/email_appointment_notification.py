# Fichier : modules/email_appointment_notification.py

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                            QTextEdit, QPushButton, QProgressBar, QMessageBox,
                            QGroupBox, QFormLayout, QCheckBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap, QIcon
from datetime import datetime
import logging

class AppointmentNotificationThread(QThread):
    """Thread pour envoyer les notifications de changement de rendez-vous"""
    
    progress = pyqtSignal(str)  # Message de progression
    finished = pyqtSignal(bool, str)  # (success, message)
    
    def __init__(self, notification_type, appointment_data, client_data, db_manager, email_manager, old_data=None):
        super().__init__()
        self.notification_type = notification_type  # 'moved', 'deleted', 'modified'
        self.appointment_data = appointment_data
        self.client_data = client_data
        self.db_manager = db_manager
        self.email_manager = email_manager
        self.old_data = old_data  # Pour les modifications
    
    def run(self):
        """Exécute l'envoi de notification en arrière-plan"""
        try:
            self.progress.emit("🔄 Initialisation de l'envoi de notification...")
            
            # Vérifier la configuration email
            if not self.email_manager.is_email_configured():
                self.finished.emit(False, "Configuration email manquante")
                return
            
            self.progress.emit("👤 Vérification des données client...")
            
            # Vérifier l'email du client
            if not self.client_data.get('email'):
                self.finished.emit(False, "Le client n'a pas d'adresse email renseignée")
                return
            
            self.progress.emit("📧 Préparation de l'email de notification...")
            
            # Préparer le contenu selon le type de notification
            subject, body = self.prepare_email_content()
            
            self.progress.emit("📨 Envoi de l'email en cours...")
            
            # Envoyer l'email
            success, message = self.email_manager.send_email(
                self.client_data['email'],
                subject,
                body
            )
            
            if success:
                # Enregistrer dans les logs
                self.log_notification()
                self.progress.emit("✅ Email envoyé avec succès!")
                self.finished.emit(True, "Notification envoyée avec succès")
            else:
                self.progress.emit(f"❌ Erreur: {message}")
                self.finished.emit(False, f"Erreur envoi: {message}")
                
        except Exception as e:
            logging.error(f"Erreur thread notification: {e}")
            self.finished.emit(False, f"Erreur inattendue: {str(e)}")
    
    def prepare_email_content(self):
        """Prépare le contenu de l'email selon le type de notification"""
        try:
            # Informations de base
            client_name = self.client_data.get('name', 'Client')
            civility = self.client_data.get('civility', 'Monsieur')
            
            # Récupérer les informations du thérapeute
            therapist_info = self.db_manager.get_therapist_info()
            therapist_name = therapist_info.get('name', 'Thérapeute') if therapist_info else 'Thérapeute'
            cabinet_address = therapist_info.get('address', 'Adresse non renseignée') if therapist_info else 'Adresse non renseignée'
            
            if self.notification_type == 'moved':
                return self.prepare_moved_email(client_name, civility, therapist_name, cabinet_address)
            elif self.notification_type == 'deleted':
                return self.prepare_deleted_email(client_name, civility, therapist_name, cabinet_address)
            elif self.notification_type == 'modified':
                return self.prepare_modified_email(client_name, civility, therapist_name, cabinet_address)
            else:
                raise ValueError(f"Type de notification non supporté: {self.notification_type}")
                
        except Exception as e:
            logging.error(f"Erreur préparation email: {e}")
            raise
    
    def prepare_moved_email(self, client_name, civility, therapist_name, cabinet_address):
        """Prépare l'email pour un rendez-vous déplacé"""
        old_start = datetime.fromisoformat(self.old_data['start_time'])
        new_start = datetime.fromisoformat(self.appointment_data['start_time'])
        new_end = datetime.fromisoformat(self.appointment_data['end_time'])
        
        old_date = old_start.strftime('%A %d %B %Y')
        old_time = old_start.strftime('%H:%M')
        
        new_date = new_start.strftime('%A %d %B %Y')
        new_time = new_start.strftime('%H:%M')
        
        duration = int((new_end - new_start).total_seconds() / 60)
        
        subject = f"Rendez-vous déplacé - {new_date}"
        
        body = f"""{civility} {client_name},

Je vous informe que votre rendez-vous a été déplacé.

📅 ANCIEN RENDEZ-VOUS :
• Date : {old_date}
• Heure : {old_time}

📅 NOUVEAU RENDEZ-VOUS :
• Date : {new_date}
• Heure : {new_time}
• Durée : {duration} minutes
• Type : {self.appointment_data.get('title', 'Consultation')}

📍 Adresse du cabinet :
{cabinet_address}

Si ce nouveau créneau ne vous convient pas, merci de me contacter au plus tôt pour convenir d'un autre rendez-vous.

Cordialement,
{therapist_name}

---
Ce message a été envoyé automatiquement suite au déplacement de votre rendez-vous.
Pour toute question, vous pouvez répondre à cet email."""
        
        return subject, body
    
    def prepare_deleted_email(self, client_name, civility, therapist_name, cabinet_address):
        """Prépare l'email pour un rendez-vous annulé"""
        start_dt = datetime.fromisoformat(self.appointment_data['start_time'])
        formatted_date = start_dt.strftime('%A %d %B %Y')
        formatted_time = start_dt.strftime('%H:%M')
        
        subject = f"Annulation de rendez-vous - {formatted_date}"
        
        body = f"""{civility} {client_name},

Je vous informe de l'annulation de votre rendez-vous.

📅 RENDEZ-VOUS ANNULÉ :
• Date : {formatted_date}
• Heure : {formatted_time}
• Type : {self.appointment_data.get('title', 'Consultation')}

Cette annulation peut être due à diverses raisons. Je vous invite à me contacter pour convenir d'un nouveau rendez-vous si nécessaire.

📍 Adresse du cabinet :
{cabinet_address}

Cordialement,
{therapist_name}

---
Ce message a été envoyé automatiquement suite à l'annulation de votre rendez-vous.
Pour prendre un nouveau rendez-vous, vous pouvez répondre à cet email."""
        
        return subject, body
    
    def prepare_modified_email(self, client_name, civility, therapist_name, cabinet_address):
        """Prépare l'email pour un rendez-vous modifié"""
        new_start = datetime.fromisoformat(self.appointment_data['start_time'])
        new_end = datetime.fromisoformat(self.appointment_data['end_time'])
        
        formatted_date = new_start.strftime('%A %d %B %Y')
        formatted_time = new_start.strftime('%H:%M')
        duration = int((new_end - new_start).total_seconds() / 60)
        
        subject = f"Modification de rendez-vous - {formatted_date}"
        
        # Identifier les changements
        changes = []
        if self.old_data:
            old_start = datetime.fromisoformat(self.old_data['start_time'])
            old_end = datetime.fromisoformat(self.old_data['end_time'])
            
            if self.old_data['start_time'] != self.appointment_data['start_time']:
                old_date_time = f"{old_start.strftime('%A %d %B %Y')} à {old_start.strftime('%H:%M')}"
                new_date_time = f"{formatted_date} à {formatted_time}"
                changes.append(f"• Date/Heure : {old_date_time} → {new_date_time}")
            
            if self.old_data.get('title') != self.appointment_data.get('title'):
                changes.append(f"• Type : {self.old_data.get('title', '')} → {self.appointment_data.get('title', '')}")
        
        changes_text = "\n".join(changes) if changes else "• Détails du rendez-vous mis à jour"
        
        body = f"""{civility} {client_name},

Je vous informe que votre rendez-vous a été modifié.

📅 MODIFICATIONS APPORTÉES :
{changes_text}

📅 RENDEZ-VOUS CONFIRMÉ :
• Date : {formatted_date}
• Heure : {formatted_time}
• Durée : {duration} minutes
• Type : {self.appointment_data.get('title', 'Consultation')}

📍 Adresse du cabinet :
{cabinet_address}

Si ces modifications ne vous conviennent pas, merci de me contacter au plus tôt.

Cordialement,
{therapist_name}

---
Ce message a été envoyé automatiquement suite à la modification de votre rendez-vous.
Pour toute question, vous pouvez répondre à cet email."""
        
        return subject, body
    
    def log_notification(self):
        """Enregistre la notification dans les logs"""
        try:
            # Utiliser le système de log des emails existant
            if hasattr(self.email_manager, 'log_appointment_email'):
                status_map = {
                    'moved': 'moved',
                    'deleted': 'cancelled', 
                    'modified': 'modified'
                }
                status = status_map.get(self.notification_type, 'notification')
                
                self.email_manager.log_appointment_email(
                    self.client_data['email'],
                    self.appointment_data['id'],
                    status
                )
        except Exception as e:
            logging.error(f"Erreur enregistrement log notification: {e}")


class AppointmentNotificationDialog(QDialog):
    """Dialogue pour proposer l'envoi d'une notification de changement"""
    
    def __init__(self, notification_type, appointment_data, client_data, db_manager, email_manager, old_data=None, parent=None):
        super().__init__(parent)
        self.notification_type = notification_type
        self.appointment_data = appointment_data
        self.client_data = client_data
        self.db_manager = db_manager
        self.email_manager = email_manager
        self.old_data = old_data
        
        self.setModal(True)
        self.setWindowTitle("Notification par email")
        self.resize(600, 500)
        
        self.init_ui()
    
    def init_ui(self):
        """Initialise l'interface utilisateur"""
        layout = QVBoxLayout(self)
        
        # Titre
        title_text = {
            'moved': 'Rendez-vous déplacé',
            'deleted': 'Rendez-vous annulé',
            'modified': 'Rendez-vous modifié'
        }.get(self.notification_type, 'Notification')
        
        title_label = QLabel(f"📧 {title_text}")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Informations client
        client_group = QGroupBox("Destinataire")
        client_layout = QFormLayout(client_group)
        
        client_layout.addRow("Client:", QLabel(self.client_data.get('name', 'N/A')))
        client_layout.addRow("Email:", QLabel(self.client_data.get('email', 'N/A')))
        
        layout.addWidget(client_group)
        
        # Aperçu de l'email
        email_group = QGroupBox("Aperçu de l'email")
        email_layout = QVBoxLayout(email_group)
        
        # Générer l'aperçu
        try:
            thread = AppointmentNotificationThread(
                self.notification_type, self.appointment_data, 
                self.client_data, self.db_manager, self.email_manager, self.old_data
            )
            subject, body = thread.prepare_email_content()
            
            # Sujet
            subject_label = QLabel(f"Sujet : {subject}")
            subject_label.setStyleSheet("font-weight: bold; color: #2c3e50;")
            email_layout.addWidget(subject_label)
            
            # Corps de l'email
            body_preview = QTextEdit()
            body_preview.setPlainText(body)
            body_preview.setMaximumHeight(200)
            body_preview.setReadOnly(True)
            email_layout.addWidget(body_preview)
            
        except Exception as e:
            error_label = QLabel(f"Erreur génération aperçu: {str(e)}")
            error_label.setStyleSheet("color: red;")
            email_layout.addWidget(error_label)
        
        layout.addWidget(email_group)
        
        # Option d'envoi automatique futur
        self.auto_send_checkbox = QCheckBox("Envoyer automatiquement ce type de notification à l'avenir")
        layout.addWidget(self.auto_send_checkbox)
        
        # Barre de progression (cachée initialement)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel()
        self.status_label.setVisible(False)
        layout.addWidget(self.status_label)
        
        # Boutons
        buttons_layout = QHBoxLayout()
        
        self.send_button = QPushButton("📧 Envoyer la notification")
        self.send_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.send_button.clicked.connect(self.send_notification)
        
        skip_button = QPushButton("⏭️ Ignorer")
        skip_button.clicked.connect(self.reject)
        
        buttons_layout.addWidget(skip_button)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.send_button)
        
        layout.addLayout(buttons_layout)
        
        # Style général
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                margin-top: 1ex;
                padding: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                color: #2c3e50;
            }
        """)
    
    def send_notification(self):
        """Lance l'envoi de la notification"""
        # Vérifier la configuration email
        if not self.email_manager.is_email_configured():
            QMessageBox.warning(self, "Configuration manquante",
                              "La configuration email n'est pas configurée.\n"
                              "Veuillez configurer les paramètres SMTP avant d'envoyer des emails.")
            return
        
        # Afficher la barre de progression
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Mode indéterminé
        self.status_label.setVisible(True)
        self.send_button.setEnabled(False)
        
        # Lancer le thread d'envoi
        self.notification_thread = AppointmentNotificationThread(
            self.notification_type, self.appointment_data,
            self.client_data, self.db_manager, self.email_manager, self.old_data
        )
        
        self.notification_thread.progress.connect(self.update_progress)
        self.notification_thread.finished.connect(self.on_send_finished)
        self.notification_thread.start()
    
    def update_progress(self, message):
        """Met à jour l'affichage de progression"""
        self.status_label.setText(message)
    
    def on_send_finished(self, success, message):
        """Gère la fin de l'envoi"""
        self.progress_bar.setVisible(False)
        self.send_button.setEnabled(True)
        
        if success:
            self.status_label.setText("✅ " + message)
            QMessageBox.information(self, "Succès", "La notification a été envoyée avec succès.")
            self.accept()
        else:
            self.status_label.setText("❌ " + message)
            QMessageBox.critical(self, "Erreur", f"Erreur lors de l'envoi:\n{message}")


def show_appointment_notification(notification_type, appointment_data, client_data, db_manager, email_manager, old_data=None, parent=None):
    """Fonction utilitaire pour afficher le dialogue de notification"""
    
    # Vérifier si le client a un email
    if not client_data.get('email'):
        return False
    
    # Vérifier si l'email est configuré
    if not email_manager.is_email_configured():
        return False
    
    # Afficher le dialogue
    dialog = AppointmentNotificationDialog(
        notification_type, appointment_data, client_data, 
        db_manager, email_manager, old_data, parent
    )
    
    return dialog.exec_() == QDialog.Accepted