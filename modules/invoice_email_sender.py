#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Module d'envoi de factures par email
Basé sur le modèle du module email_confirmation_module.py
"""

import os
import tempfile
from datetime import datetime
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTextEdit, QProgressBar, QGroupBox,
                             QLineEdit, QComboBox, QFormLayout, QMessageBox)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont

from modules.database import DatabaseManager
from modules.email_manager import EmailManager


class InvoiceEmailSenderThread(QThread):
    """Thread pour l'envoi de facture par email en arrière-plan"""
    progress = pyqtSignal(str)  # Signal pour les messages de progression
    finished = pyqtSignal(bool, str)  # Signal de fin (succès, message)
    
    def __init__(self, client_data, invoice_data, db_manager, template_content=None, parent=None):
        super().__init__(parent)
        self.client_data = client_data
        self.invoice_data = invoice_data
        self.db_manager = db_manager
        self.template_content = template_content
        
    def run(self):
        """Exécute l'envoi de facture par email en arrière-plan"""
        try:
            self.progress.emit("🔄 Initialisation de l'envoi...")
            
            # Initialiser l'email manager
            self.email_manager = EmailManager(self.db_manager)
            
            self.progress.emit("📄 Données de facture disponibles...")
            
            # Utiliser les données déjà fournies
            if not self.invoice_data:
                self.finished.emit(False, "Données de facture manquantes")
                return
            
            self.progress.emit("👤 Données du client disponibles...")
            
            if not self.client_data:
                self.finished.emit(False, "Données du client manquantes")
                return
                
            # Vérifier l'email du client
            if not self.client_data.get('email'):
                self.finished.emit(False, "Le client n'a pas d'adresse email renseignée")
                return
                
            self.progress.emit("🏥 Récupération des données thérapeute...")
            
            # Récupérer les informations du thérapeute
            therapist_info = self.db_manager.get_therapist_info()
            therapist_name = therapist_info.get('name', 'Thérapeute') if therapist_info else 'Thérapeute'
            cabinet_address = therapist_info.get('address', 'Adresse non renseignée') if therapist_info else 'Adresse non renseignée'
            
            # Vérifier la configuration email
            if not self.email_manager.is_email_configured():
                self.finished.emit(False, "Configuration email manquante - Vérifiez les paramètres SMTP")
                return
            
            self.progress.emit("📧 Préparation de l'email...")
            
            # Log détaillé des données avant envoi
            self.progress.emit(f"🔍 Données facture préparées:")
            self.progress.emit(f"   • Destinataire: {self.client_data['email']}")
            self.progress.emit(f"   • Client: {self.client_data['name']}")
            self.progress.emit(f"   • Facture N°: {self.invoice_data.get('invoice_number', f'N°{self.invoice_data['id']}')}")
            self.progress.emit(f"   • Montant: {self.invoice_data.get('amount', 0)} €")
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
            
            self.progress.emit("📨 Génération du PDF et envoi...")
            
            # Envoyer l'email avec facture PDF
            success, message = self.send_invoice_with_pdf(
                self.client_data,
                self.invoice_data,
                therapist_info,
                therapist_name,
                cabinet_address
            )
            
            # Log du résultat détaillé
            if success:
                self.progress.emit("✅ Email envoyé avec succès !")
                self.progress.emit("📝 Log de l'envoi enregistré dans la base de données")
            else:
                self.progress.emit(f"❌ Échec de l'envoi: {message}")
            
            self.finished.emit(success, message)
            
        except Exception as e:
            error_msg = f"Erreur lors de l'envoi de la facture: {str(e)}"
            self.progress.emit(f"💥 {error_msg}")
            self.finished.emit(False, error_msg)
            
    def _format_invoice_data_for_pdf(self, invoice_data, client_data, therapist_info):
        """Formate les données pour la génération PDF selon le format attendu"""
        
        # Données thérapeute
        therapist_data = {
            'name': therapist_info.get('name', ''),
            'legal_form': therapist_info.get('legal_form', ''),
            'address': therapist_info.get('address', ''),
            'siret': therapist_info.get('siret', ''),
            'vat_number': therapist_info.get('vat_number', 'Non applicable'),
            'tva_applicable': therapist_info.get('tva_applicable', False),
            'late_payment_mention': therapist_info.get('late_payment_mention', ''),
            'bank_info': therapist_info.get('bank_info', '')
        }
        
        # Données client
        formatted_client_data = {
            'name': client_data.get('name', ''),
            'address': client_data.get('address', ''),
            'email': client_data.get('email', '')
        }
        
        # Créer un élément de facture simple basé sur les données existantes
        # La base n'a pas de table invoice_items, on utilise les données de la facture
        items = [{
            'description': invoice_data.get('notes', 'Prestation de thérapie'),
            'service_date': invoice_data.get('date', invoice_data.get('created_at', '2025-09-25')),
            'quantity': 1,
            'unit_price': invoice_data.get('amount', 0),
            'vat_rate': 0.0  # Pas de TVA par défaut
        }]
        
        # Données de facture
        invoice_details = {
            'invoice': {
                'invoice_number': invoice_data.get('invoice_number', f"F{invoice_data['id']:04d}"),
                'issue_date': invoice_data.get('date', invoice_data.get('created_at', '2025-09-25')),
                'due_date': invoice_data.get('date', invoice_data.get('created_at', '2025-09-25')),
                'total_ht': invoice_data.get('amount', 0),
                'total_ttc': invoice_data.get('amount', 0)
            },
            'items': items
        }
        
        return {
            'therapist_data': therapist_data,
            'client_data': formatted_client_data,
            'invoice_details': invoice_details
        }

    def send_invoice_with_pdf(self, client_data, invoice_data, therapist_info, therapist_name, cabinet_address):
        """Envoie l'email avec la facture PDF en pièce jointe"""
        try:
            # Générer le PDF de la facture
            self.progress.emit("📄 Génération du PDF de la facture...")
            
            # Utiliser la fonction PDF existante
            from modules.pdf_generator import generate_invoice_pdf
            
            # Créer un fichier temporaire pour le PDF
            temp_dir = tempfile.gettempdir()
            invoice_number = invoice_data.get('invoice_number', f"facture_{invoice_data['id']}")
            pdf_filename = f"facture_{invoice_number.replace('/', '_')}.pdf"
            pdf_path = os.path.join(temp_dir, pdf_filename)
            
            # Récupérer les données formatées pour la génération PDF
            formatted_data = self._format_invoice_data_for_pdf(invoice_data, client_data, therapist_info)
            
            # Générer le PDF
            try:
                generate_invoice_pdf(
                    pdf_path,
                    formatted_data['therapist_data'],
                    formatted_data['client_data'],
                    formatted_data['invoice_details']
                )
            except Exception as e:
                return False, f"Erreur lors de la génération du PDF: {str(e)}"
                
            self.progress.emit(f"✅ PDF généré: {pdf_filename}")
            
            # Préparer le contenu de l'email
            subject = f"Facture {invoice_data.get('invoice_number', f'N°{invoice_data['id']}')} - {therapist_name}"
            
            # Utiliser le template fourni par l'utilisateur
            body = self.generate_email_body_from_template(
                self.client_data, 
                self.invoice_data, 
                therapist_name, 
                cabinet_address
            )
            
            self.progress.emit("📤 Envoi de l'email avec PDF...")
            
            # Envoyer l'email avec pièce jointe
            success, message = self.email_manager.send_email_with_attachment(
                client_data['email'],
                subject,
                body,
                pdf_path,
                pdf_filename
            )
            
            # Nettoyer le fichier temporaire
            try:
                if os.path.exists(pdf_path):
                    os.remove(pdf_path)
                    self.progress.emit("🗑️ Fichier temporaire supprimé")
            except Exception:
                pass  # Non critique
            
            if success:
                # Enregistrer l'envoi dans les logs
                try:
                    self.log_invoice_email(client_data['email'], invoice_data['id'], 'success')
                except Exception:
                    pass  # Non critique
                    
            return success, message
            
        except Exception as e:
            return False, f"Erreur lors de l'envoi: {str(e)}"
    
    def get_invoice_email_template(self, client_data, invoice_data, therapist_name, cabinet_address):
        """Génère le template d'email pour la facture"""
        try:
            # Formater la date
            try:
                invoice_date = datetime.fromisoformat(invoice_data['date'])
                formatted_date = invoice_date.strftime('%d/%m/%Y')
            except:
                formatted_date = invoice_data.get('date', 'Date inconnue')
            
            # Utiliser le template personnalisé ou par défaut
            template = self.get_saved_custom_template()
            if template:
                self.progress.emit(f"📧 Utilisation template personnalisé ({len(template)} car.)")
            else:
                template = self.get_default_template()
                self.progress.emit(f"📧 Utilisation template par défaut ({len(template)} car.)")

            # Préparer les données de remplacement
            template_data = {
                'client_civility': client_data.get('civility', 'Monsieur/Madame'),
                'client_name': client_data.get('name', 'Client'),
                'invoice_number': invoice_data.get('invoice_number', f"N°{invoice_data['id']}"),
                'invoice_date': formatted_date,
                'invoice_amount': invoice_data.get('amount', 0),
                'prestation': invoice_data.get('notes', 'Consultation'),  # Utiliser notes au lieu de prestation
                'therapist_name': therapist_name,
                'cabinet_address': cabinet_address
            }
            
            # Log des données pour debug
            self.progress.emit(f"📋 Données: {client_data.get('name')} - {invoice_data.get('invoice_number')}")
            
            # Remplacer les placeholders
            return template.format(**template_data)
            
        except Exception as e:
            # Log l'erreur pour debug
            self.progress.emit(f"⚠️ Erreur template: {str(e)}")
            
            # Utiliser template par défaut simple en cas d'erreur
            try:
                simple_template = """{client_civility} {client_name},

Veuillez trouver ci-joint votre facture N° {invoice_number} d'un montant de {invoice_amount} €.

Cordialement,
{therapist_name}"""
                
                return simple_template.format(
                    client_civility=client_data.get('civility', 'Monsieur/Madame'),
                    client_name=client_data.get('name', 'Client'),
                    invoice_number=invoice_data.get('invoice_number', f"N°{invoice_data['id']}"),
                    invoice_amount=invoice_data.get('amount', 0),
                    therapist_name=therapist_name
                )
            except:
                # Dernier recours - template ultra simple
                return f"""Bonjour {client_data.get('name', 'Client')},

Veuillez trouver ci-joint votre facture.

Cordialement,
{therapist_name}"""
    
    def log_invoice_email(self, client_email, invoice_id, status):
        """Enregistre l'envoi d'email dans les logs"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO email_logs (email, type, reference_id, status, sent_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (client_email, 'invoice', invoice_id, status, datetime.now().isoformat()))
            conn.commit()
        except Exception:
            pass  # Non critique
            
    def generate_email_body_from_template(self, client_data, invoice_data, therapist_name, cabinet_address):
        """Génère le contenu email à partir du template fourni"""
        template_text = self.template_content if self.template_content else self.get_default_template()
        
        # Variables à remplacer
        variables = {
            '{client_name}': client_data.get('name', 'Client'),
            '{client_civility}': 'Madame' if client_data.get('name', '').lower().startswith(('mme', 'madame')) else 'Monsieur',
            '{invoice_number}': invoice_data.get('invoice_number', f"N°{invoice_data['id']}"),
            '{invoice_date}': invoice_data.get('date', invoice_data.get('created_at', '2025-09-25')),
            '{invoice_amount}': str(invoice_data.get('amount', 0)),
            '{prestation}': invoice_data.get('notes', 'Consultation de thérapie'),
            '{therapist_name}': therapist_name,
            '{cabinet_address}': cabinet_address
        }
        
        # Remplacer les variables dans le template
        email_body = template_text
        for placeholder, value in variables.items():
            email_body = email_body.replace(placeholder, str(value))
            
        return email_body
        
    def get_default_template(self):
        """Template par défaut pour le thread"""
        return """{client_civility} {client_name},

J'espère que vous allez bien.

Veuillez trouver ci-joint votre facture pour la consultation réalisée :

📄 Détails de la facture :
• Numéro : {invoice_number}
• Date : {invoice_date}  
• Montant : {invoice_amount} €
• Prestation : {prestation}
• Statut : Payée ✅

Merci pour votre confiance et pour le règlement de cette facture.

Cordialement,
{therapist_name}

📍 {cabinet_address}"""


class InvoiceEmailDialog(QDialog):
    """Dialog pour l'envoi de facture par email"""
    
    def __init__(self, invoice_data, client_data, db_manager, parent=None):
        super().__init__(parent)
        
        # Gérer les deux cas : IDs ou données complètes
        if isinstance(invoice_data, dict) and 'id' in invoice_data:
            # Cas où on reçoit les données directement
            self.invoice_data = invoice_data
            self.client_data = client_data
            self.invoice_id = invoice_data['id']
            self.client_id = client_data['id']
        else:
            # Cas où on reçoit des IDs
            self.invoice_id = invoice_data
            self.client_id = client_data
            self.invoice_data = None
            self.client_data = None
            
        self.db_manager = db_manager
        
        self.init_ui()
        # Note: load_data() sera appelé après init_ui() complet
        
    def init_ui(self):
        """Initialise l'interface utilisateur"""
        self.setWindowTitle("Envoi de Facture par Email")
        self.setModal(True)
        self.resize(600, 500)
        
        # S'assurer que le dialogue ne ferme pas l'application principale
        self.setAttribute(Qt.WA_DeleteOnClose, True)  # Permet la fermeture normale
        self.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        
        layout = QVBoxLayout(self)
        
        # Titre
        title = QLabel("📧 Envoi de Facture par Email")
        title.setFont(QFont("Arial", 14, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Groupe informations
        info_group = QGroupBox("Informations")
        info_layout = QFormLayout(info_group)
        
        self.client_label = QLabel()
        self.email_label = QLabel()
        self.invoice_label = QLabel()
        self.amount_label = QLabel()
        
        info_layout.addRow("Client:", self.client_label)
        info_layout.addRow("Email:", self.email_label)
        info_layout.addRow("Facture:", self.invoice_label)
        info_layout.addRow("Montant:", self.amount_label)
        
        layout.addWidget(info_group)
        
        # Groupe template d'email personnalisable
        template_group = QGroupBox("📧 Message Email")
        template_layout = QVBoxLayout(template_group)
        
        # Choix du style de template
        style_layout = QHBoxLayout()
        style_layout.addWidget(QLabel("Style :"))
        
        self.formal_button = QPushButton("📋 Formel")
        self.formal_button.setStyleSheet("QPushButton { background-color: #6c757d; color: white; padding: 8px; }")
        self.formal_button.clicked.connect(self.load_formal_template)
        
        self.friendly_button = QPushButton("😊 Amical")
        self.friendly_button.setStyleSheet("QPushButton { background-color: #28a745; color: white; padding: 8px; }")
        self.friendly_button.clicked.connect(self.load_friendly_template)
        
        style_layout.addWidget(self.formal_button)
        style_layout.addWidget(self.friendly_button)
        style_layout.addStretch()
        template_layout.addLayout(style_layout)
        
        # Template éditable directement
        template_layout.addWidget(QLabel("Message qui sera envoyé (modifiable) :"))
        self.template_editor = QTextEdit()
        self.template_editor.setMaximumHeight(200)
        self.template_editor.setFont(QFont("Arial", 10))
        self.template_editor.setPlaceholderText("Le message qui sera envoyé au client...")
        template_layout.addWidget(self.template_editor)
        
        layout.addWidget(template_group)
        
        # Zone de log
        log_group = QGroupBox("Progression de l'envoi")
        log_layout = QVBoxLayout(log_group)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        self.log_text.setStyleSheet("background-color: #f8f9fa; font-family: monospace; font-size: 10px;")
        log_layout.addWidget(self.log_text)
        
        # Barre de progression
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Mode indéterminé
        self.progress_bar.setVisible(False)
        log_layout.addWidget(self.progress_bar)
        
        layout.addWidget(log_group)
        
        # Boutons
        buttons_layout = QHBoxLayout()
        
        self.send_button = QPushButton("📤 Envoyer la Facture")
        self.send_button.setStyleSheet("QPushButton { background-color: #28a745; color: white; font-weight: bold; padding: 10px; }")
        self.send_button.clicked.connect(self.start_email_sending)
        
        self.close_button = QPushButton("← Retour")
        self.close_button.setStyleSheet("QPushButton { background-color: #6c757d; color: white; font-weight: bold; padding: 10px; }")
        self.close_button.clicked.connect(self.close_dialog)
        
        buttons_layout.addWidget(self.send_button)
        buttons_layout.addWidget(self.close_button)
        
        layout.addLayout(buttons_layout)
        
        # Charger le template actuel après création complète de l'interface
        self.load_current_template()
        
        # Connecter la sauvegarde automatique
        self.template_editor.textChanged.connect(self.save_current_template)
        
        # Charger les données après initialisation complète
        self.load_data()
        
    def load_data(self):
        """Charge les données de la facture et du client"""
        try:
            # Utiliser les données existantes ou les charger
            if self.invoice_data is None:
                # Charger les données de la facture
                invoice_data = self.db_manager.get_invoice_by_id(self.invoice_id)
                if not invoice_data:
                    QMessageBox.critical(self, "Erreur", "Facture non trouvée")
                    self.close()
                    return
                self.invoice_data = invoice_data
            
            if self.client_data is None:
                # Charger les données du client
                client_data = self.db_manager.get_client_by_id(self.client_id)
                if not client_data:
                    QMessageBox.critical(self, "Erreur", "Client non trouvé")
                    self.close()
                    return
                self.client_data = client_data
            
            # Mettre à jour l'interface
            self.client_label.setText(self.client_data.get('name', 'Client inconnu'))
            self.email_label.setText(self.client_data.get('email', 'Email non renseigné'))
            
            invoice_number = self.invoice_data.get('invoice_number', f"N°{self.invoice_data['id']}")
            self.invoice_label.setText(invoice_number)
            self.amount_label.setText(f"{self.invoice_data.get('amount', 0)} €")
            
            # Vérifier l'email
            if not self.client_data.get('email'):
                self.send_button.setEnabled(False)
                self.email_label.setStyleSheet("color: red;")
                self.add_log("❌ Le client n'a pas d'adresse email renseignée")
            else:
                self.add_log("✅ Prêt à envoyer la facture par email")
                
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du chargement des données: {str(e)}")
            self.close()
            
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
        
        self.add_log("🚀 Démarrage de l'envoi de facture...")
        
        # Sauvegarder le template actuel avant envoi
        self.save_current_template()
        
        # Récupérer le contenu du template
        template_content = self.template_editor.toPlainText()
        
        # Créer et démarrer le thread d'envoi
        self.email_thread = InvoiceEmailSenderThread(
            self.client_data, 
            self.invoice_data, 
            self.db_manager,
            template_content
        )
        self.email_thread.progress.connect(self.add_log)
        self.email_thread.finished.connect(self.on_email_finished)
        self.email_thread.start()
        
    def on_email_finished(self, success, message):
        """Gestionnaire de fin d'envoi d'email"""
        self.progress_bar.setVisible(False)
        
        if success:
            self.add_log("🎉 Facture envoyée avec succès !")
            QMessageBox.information(self, "Succès", "La facture a été envoyée par email avec succès !")
            self.close_button.setText("✅ Retour")
        else:
            self.add_log(f"❌ Échec de l'envoi: {message}")
            QMessageBox.warning(self, "Erreur", f"Erreur lors de l'envoi:\n{message}")
            self.send_button.setEnabled(True)
            
        # Nettoyer le thread
        try:
            if hasattr(self, 'email_thread') and self.email_thread is not None:
                self.email_thread.deleteLater()
                self.email_thread = None  # Éviter les références pendantes
        except (RuntimeError, AttributeError):
            # Thread déjà supprimé
            pass
            
    def close_dialog(self):
        """Ferme le dialogue et retourne au programme principal"""
        # Arrêter le thread s'il est en cours (avec protection contre suppression)
        try:
            if hasattr(self, 'email_thread') and self.email_thread is not None:
                if self.email_thread.isRunning():
                    self.email_thread.terminate()
                    self.email_thread.wait(1000)  # Attendre 1 seconde max
        except (RuntimeError, AttributeError):
            # Thread déjà supprimé, ignorer l'erreur
            pass
        
        # Fermer le dialogue proprement
        self.accept()  # Pour un dialogue modal
        
    def load_current_template(self):
        """Charge le template actuel dans l'éditeur"""
        current_template = self.get_saved_custom_template()
        if not current_template:
            current_template = self.get_default_template()
        self.template_editor.setPlainText(current_template)
        
    def load_formal_template(self):
        """Charge un template formel"""
        template = """{client_name},

Veuillez trouver ci-joint votre facture pour la consultation réalisée :

📄 Détails de la facture :
• Numéro : {invoice_number}
• Date : {invoice_date}  
• Montant : {invoice_amount} €
• Prestation : {prestation}

Nous vous remercions de procéder au règlement dans les délais habituels.

Cordialement,
{therapist_name}

📍 {cabinet_address}"""
        self.template_editor.setPlainText(template)
        self.save_current_template()
        
    def load_friendly_template(self):
        """Charge un template amical"""
        template = """Bonjour {client_name},

J'espère que vous allez bien !

Vous trouverez ci-joint votre facture pour notre dernière séance :

📄 Récapitulatif :
• Facture N° : {invoice_number}
• Date : {invoice_date}  
• Montant : {invoice_amount} €
• Prestation : {prestation}
• Statut : Réglée ✅

Merci pour votre confiance ! 😊

Bien à vous,
{therapist_name}

📍 {cabinet_address}"""
        self.template_editor.setPlainText(template)
        self.save_current_template()
        
    def save_current_template(self):
        """Sauvegarde le template actuel"""
        try:
            template_text = self.template_editor.toPlainText()
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO app_settings (key, value) 
                VALUES ('invoice_email_template', ?)
            """, (template_text,))
            
            conn.commit()
        except Exception as e:
            print(f"Erreur sauvegarde template: {e}")
            
    def get_invoice_email_template_from_editor(self, client_data, invoice_data, therapist_name, cabinet_address):
        """Génère le contenu email à partir du template de l'éditeur"""
        template_text = self.template_editor.toPlainText() if hasattr(self, 'template_editor') else self.get_default_template()
        
        # Variables à remplacer
        variables = {
            '{client_name}': client_data.get('name', 'Client'),
            '{client_civility}': 'Madame' if client_data.get('name', '').lower().startswith(('mme', 'madame')) else 'Monsieur',
            '{invoice_number}': invoice_data.get('invoice_number', f"N°{invoice_data['id']}"),
            '{invoice_date}': invoice_data.get('date', invoice_data.get('created_at', '2025-09-25')),
            '{invoice_amount}': str(invoice_data.get('amount', 0)),
            '{prestation}': invoice_data.get('notes', 'Consultation de thérapie'),
            '{therapist_name}': therapist_name,
            '{cabinet_address}': cabinet_address
        }
        
        # Remplacer les variables dans le template
        email_body = template_text
        for placeholder, value in variables.items():
            email_body = email_body.replace(placeholder, str(value))
            
        return email_body
            
    def get_saved_custom_template(self):
        """Récupère le template personnalisé sauvegardé"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT value FROM app_settings 
                WHERE key = 'invoice_email_template'
            """)
            
            result = cursor.fetchone()
            return result['value'] if result else None
            
        except Exception:
            return None
            
    def get_default_template(self):
        """Retourne le template par défaut"""
        return """{client_civility} {client_name},

J'espère que vous allez bien.

Veuillez trouver ci-joint votre facture pour la consultation réalisée :

📄 Détails de la facture :
• Numéro : {invoice_number}
• Date : {invoice_date}  
• Montant : {invoice_amount} €
• Prestation : {prestation}
• Statut : Payée ✅

Merci pour votre confiance et pour le règlement de cette facture.

Cordialement,
{therapist_name}

📍 {cabinet_address}"""

    def closeEvent(self, event):
        """Gestionnaire de fermeture de la fenêtre"""
        # Arrêter le thread s'il est en cours (avec protection contre suppression)
        try:
            if hasattr(self, 'email_thread') and self.email_thread is not None:
                if self.email_thread.isRunning():
                    self.email_thread.terminate()
                    self.email_thread.wait(1000)  # Attendre 1 seconde max
        except (RuntimeError, AttributeError):
            # Thread déjà supprimé, ignorer l'erreur
            pass
        
        # Accepter la fermeture normale
        event.accept()