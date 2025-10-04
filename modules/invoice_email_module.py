#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extension du Module Email pour l'envoi de Factures PDF
Envoie automatiquement la facture PDF quand elle est marquée comme payée
"""

import sys
import os
import json
import logging
import tempfile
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
from modules.pdf_generator import generate_invoice_pdf

class InvoiceSenderThread(QThread):
    """Thread pour l'envoi de facture PDF en arrière-plan"""
    progress = pyqtSignal(str)  # Signal pour les messages de progression
    finished = pyqtSignal(bool, str)  # Signal de fin (succès, message)
    
    def __init__(self, invoice_id, client_id, parent=None):
        super().__init__(parent)
        self.invoice_id = invoice_id
        self.client_id = client_id
        self.db_manager = None
        self.email_manager = None
        self.temp_pdf_path = None
    
    def run(self):
        """Exécute l'envoi de facture PDF en arrière-plan"""
        try:
            self.progress.emit("🔄 Initialisation des gestionnaires...")
            
            # Initialiser les gestionnaires
            self.db_manager = DatabaseManager()
            self.email_manager = EmailManager(self.db_manager)
            
            self.progress.emit("📄 Récupération des données de la facture...")
            
            # Récupérer les données de la facture
            invoice_data = self.db_manager.get_invoice_by_id(self.invoice_id)
            if not invoice_data:
                self.finished.emit(False, "Facture non trouvée")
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
            if not therapist_info:
                self.finished.emit(False, "Informations thérapeute manquantes")
                return
            
            self.progress.emit("⚙️ Vérification de la configuration email...")
            
            # Vérifier la configuration email
            if not self.email_manager.is_email_configured():
                self.finished.emit(False, "Configuration email manquante")
                return
            
            self.progress.emit("📋 Génération du PDF de facture...")
            
            # Générer le PDF dans un fichier temporaire
            self.temp_pdf_path = os.path.join(tempfile.gettempdir(), f"facture_{self.invoice_id}.pdf")
            
            try:
                generate_invoice_pdf(self.temp_pdf_path, therapist_info, client_data, invoice_data)
                
                if not os.path.exists(self.temp_pdf_path):
                    self.finished.emit(False, "Erreur génération PDF")
                    return
                    
                file_size = os.path.getsize(self.temp_pdf_path)
                self.progress.emit(f"✅ PDF généré ({file_size} octets)")
                
            except Exception as e:
                self.finished.emit(False, f"Erreur génération PDF: {str(e)}")
                return
            
            self.progress.emit("📧 Préparation de l'email...")
            
            # Préparer et envoyer l'email avec pièce jointe
            success, message = self.send_invoice_email(client_data, invoice_data, therapist_info)
            
            if success:
                self.progress.emit("✅ Email avec facture envoyé avec succès !")
                self.finished.emit(True, f"Facture envoyée par email à {client_data['email']}")
            else:
                self.progress.emit("❌ Échec de l'envoi")
                self.finished.emit(False, f"Échec envoi email: {message}")
                
        except Exception as e:
            error_msg = f"Erreur lors de l'envoi: {str(e)}"
            self.progress.emit(f"❌ {error_msg}")
            self.finished.emit(False, error_msg)
        finally:
            # Nettoyer le fichier temporaire
            if self.temp_pdf_path and os.path.exists(self.temp_pdf_path):
                try:
                    os.remove(self.temp_pdf_path)
                    self.progress.emit("🧹 Fichier temporaire nettoyé")
                except:
                    pass
    
    def send_invoice_email(self, client_data, invoice_data, therapist_info):
        """Envoie l'email avec la facture PDF en pièce jointe"""
        try:
            # Récupérer le template de facture ou utiliser le template par défaut
            template = self.get_invoice_template()
            
            # Formater la date de la facture
            try:
                invoice_date = datetime.fromisoformat(invoice_data['date'])
                formatted_date = invoice_date.strftime('%d/%m/%Y')
            except:
                formatted_date = invoice_data.get('date', 'Date inconnue')
            
            # Remplacer les placeholders dans le template
            body = template.format(
                client_civility=client_data.get('civility', 'Monsieur'),
                client_name=client_data.get('name', 'Client'),
                invoice_number=invoice_data.get('invoice_number', f"N°{invoice_data['id']}"),
                invoice_date=formatted_date,
                invoice_amount=f"{invoice_data.get('amount', 0):.2f}",
                prestation=invoice_data.get('notes', 'Prestation'),
                therapist_name=therapist_info.get('name', 'Thérapeute'),
                cabinet_address=therapist_info.get('address', 'Adresse non renseignée')
            )
            
            invoice_num = invoice_data.get('invoice_number', f"N°{invoice_data['id']}")
            subject = f"Facture {invoice_num} - {formatted_date}"
            
            # Envoyer avec pièce jointe
            attachment_name = f"Facture_{invoice_data.get('invoice_number', invoice_data['id'])}.pdf"
            return self.email_manager.send_email_with_attachment(
                client_data['email'],
                subject,
                body,
                self.temp_pdf_path,
                attachment_name
            )
            
        except Exception as e:
            return False, f"Erreur préparation email: {str(e)}"
    
    def get_invoice_template(self):
        """Récupère le template d'email pour les factures"""
        try:
            # Essayer de récupérer un template personnalisé depuis la base
            config = self.email_manager.get_email_config()
            if config and config.get('invoice_template'):
                return config['invoice_template']
        except Exception:
            pass
        
        # Template par défaut
        return """{client_civility} {client_name},

J'espère que vous allez bien.

Veuillez trouver ci-joint votre facture :
• Numéro : {invoice_number}
• Date : {invoice_date}
• Montant : {invoice_amount} €
• Prestation : {prestation}

Cette facture correspond à la consultation réalisée dans mon cabinet.

Merci pour votre confiance.

Cordialement,
{therapist_name}

{cabinet_address}

---
Ce message a été envoyé automatiquement. Pour toute question, n'hésitez pas à me contacter."""


class InvoiceEmailDialog(QDialog):
    """Dialog pour l'envoi de facture par email"""
    
    def __init__(self, invoice_id, client_id, invoice_number="", client_name="", parent=None):
        super().__init__(parent)
        self.invoice_id = invoice_id
        self.client_id = client_id
        self.invoice_number = invoice_number
        self.client_name = client_name
        self.email_thread = None
        
        self.setWindowTitle("📧 Envoi Facture par Email")
        self.setModal(True)
        self.resize(500, 400)
        
        # Style moderne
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
                background-color: #28a745;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:pressed {
                background-color: #1e7e34;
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
                background-color: #28a745;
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
        title_label = QLabel(f"📧 Envoi de facture par email")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Informations
        info_label = QLabel(f"Client: {self.client_name}\nFacture: {self.invoice_number}")
        info_label.setStyleSheet("background-color: #d4edda; padding: 10px; border-radius: 5px; border: 1px solid #c3e6cb;")
        layout.addWidget(info_label)
        
        # Barre de progression
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Zone de log
        self.log_text = QTextEdit()
        self.log_text.setMaximumHeight(200)
        self.log_text.setPlainText("Prêt à envoyer la facture par email...")
        layout.addWidget(self.log_text)
        
        # Boutons
        button_layout = QHBoxLayout()
        
        self.send_button = QPushButton("📧 Envoyer la Facture")
        self.send_button.clicked.connect(self.start_invoice_sending)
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
    
    def start_invoice_sending(self):
        """Démarre l'envoi de facture en arrière-plan"""
        self.send_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        
        self.add_log("🚀 Démarrage de l'envoi de facture...")
        
        # Créer et démarrer le thread d'envoi
        self.email_thread = InvoiceSenderThread(self.invoice_id, self.client_id)
        self.email_thread.progress.connect(self.add_log)
        self.email_thread.finished.connect(self.on_sending_finished)
        self.email_thread.start()
    
    def on_sending_finished(self, success, message):
        """Gestionnaire de fin d'envoi"""
        self.progress_bar.setVisible(False)
        self.send_button.setEnabled(True)
        
        if success:
            self.add_log(f"✅ SUCCÈS: {message}")
            self.send_button.setText("✅ Facture Envoyée")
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
        """Gestionnaire de fermeture"""
        if self.email_thread and self.email_thread.isRunning():
            self.email_thread.terminate()
            self.email_thread.wait()
        event.accept()


def send_invoice_email_dialog(invoice_id, client_id, invoice_number="", client_name="", parent=None):
    """
    Lance le dialog d'envoi de facture par email
    
    Args:
        invoice_id (int): ID de la facture
        client_id (int): ID du client
        invoice_number (str): Numéro de facture (optionnel)
        client_name (str): Nom du client (optionnel)
        parent (QWidget): Widget parent (optionnel)
    
    Returns:
        bool: True si l'utilisateur a choisi d'envoyer
    """
    dialog = InvoiceEmailDialog(invoice_id, client_id, invoice_number, client_name, parent)
    result = dialog.exec_()
    return result == QDialog.Accepted


if __name__ == "__main__":
    """Test du module en mode standalone"""
    
    # Créer l'application Qt si elle n'existe pas
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    # Test avec des données d'exemple
    test_invoice_id = 1
    test_client_id = 1
    test_invoice_number = "FACT-001"
    test_client_name = "Client Test"
    
    dialog = InvoiceEmailDialog(test_invoice_id, test_client_id, test_invoice_number, test_client_name)
    dialog.show()
    
    sys.exit(app.exec_())