#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Éditeur de template d'email pour factures
Permet au thérapeute de personnaliser le message par défaut
"""

from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTextEdit, QGroupBox, QMessageBox,
                             QSplitter, QListWidget, QListWidgetItem)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

class TemplateEditorDialog(QDialog):
    """Éditeur de template personnalisable pour emails de facture"""
    
    def __init__(self, current_template, db_manager, parent=None):
        super().__init__(parent)
        self.current_template = current_template
        self.db_manager = db_manager
        self.init_ui()
        self.load_template()
        
    def init_ui(self):
        """Initialise l'interface utilisateur"""
        self.setWindowTitle("📧 Personnaliser Template Email Facture")
        self.setModal(True)
        self.resize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # En-tête explicatif
        header_label = QLabel("Personnalisez le template d'email pour vos factures")
        header_label.setFont(QFont("Arial", 12, QFont.Bold))
        header_label.setStyleSheet("color: #2c3e50; padding: 10px;")
        layout.addWidget(header_label)
        
        # Splitter principal
        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter)
        
        # Panel gauche : Variables disponibles
        variables_group = QGroupBox("🔧 Variables Disponibles")
        variables_layout = QVBoxLayout(variables_group)
        
        variables_info = QLabel("Cliquez sur une variable pour l'ajouter au template :")
        variables_info.setStyleSheet("font-style: italic; color: #666;")
        variables_layout.addWidget(variables_info)
        
        self.variables_list = QListWidget()
        self.variables_list.itemDoubleClicked.connect(self.insert_variable)
        
        # Liste des variables disponibles
        variables = [
            ("{client_name}", "Nom du client"),
            ("{client_civility}", "Civilité (M./Mme)"),
            ("{invoice_number}", "Numéro de facture"),
            ("{invoice_date}", "Date de facture"),
            ("{invoice_amount}", "Montant facture"),
            ("{prestation}", "Type de prestation"),
            ("{therapist_name}", "Nom du thérapeute"),
            ("{cabinet_address}", "Adresse du cabinet")
        ]
        
        for var, desc in variables:
            item = QListWidgetItem(f"{var}\n{desc}")
            item.setData(Qt.UserRole, var)
            item.setToolTip(f"Double-cliquez pour insérer : {var}")
            self.variables_list.addItem(item)
            
        variables_layout.addWidget(self.variables_list)
        
        # Boutons d'exemple
        examples_layout = QVBoxLayout()
        examples_layout.addWidget(QLabel("📝 Templates d'exemple :"))
        
        self.formal_button = QPushButton("Formel")
        self.formal_button.clicked.connect(self.load_formal_template)
        
        self.friendly_button = QPushButton("Amical")
        self.friendly_button.clicked.connect(self.load_friendly_template)
        
        self.reset_button = QPushButton("↻ Réinitialiser")
        self.reset_button.clicked.connect(self.reset_template)
        
        examples_layout.addWidget(self.formal_button)
        examples_layout.addWidget(self.friendly_button)
        examples_layout.addWidget(self.reset_button)
        examples_layout.addStretch()
        
        variables_layout.addLayout(examples_layout)
        
        splitter.addWidget(variables_group)
        
        # Panel droit : Éditeur de template
        editor_group = QGroupBox("✏️ Template Email")
        editor_layout = QVBoxLayout(editor_group)
        
        editor_info = QLabel("Modifiez le template ci-dessous (les variables seront remplacées automatiquement) :")
        editor_info.setStyleSheet("font-style: italic; color: #666;")
        editor_layout.addWidget(editor_info)
        
        self.template_editor = QTextEdit()
        self.template_editor.setFont(QFont("Courier New", 10))
        self.template_editor.setPlaceholderText("Votre template d'email personnalisé...")
        editor_layout.addWidget(self.template_editor)
        
        # Aperçu
        preview_label = QLabel("📖 Aperçu (avec données d'exemple) :")
        preview_label.setStyleSheet("font-weight: bold; margin-top: 10px;")
        editor_layout.addWidget(preview_label)
        
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setMaximumHeight(150)
        self.preview_text.setStyleSheet("background-color: #f8f9fa; color: #495057;")
        editor_layout.addWidget(self.preview_text)
        
        # Connecter la mise à jour en temps réel
        self.template_editor.textChanged.connect(self.update_preview)
        
        splitter.addWidget(editor_group)
        
        # Définir les proportions du splitter
        splitter.setSizes([300, 500])
        
        # Boutons de contrôle
        buttons_layout = QHBoxLayout()
        
        self.save_button = QPushButton("💾 Sauvegarder Template")
        self.save_button.setStyleSheet("QPushButton { background-color: #28a745; color: white; font-weight: bold; padding: 10px; }")
        self.save_button.clicked.connect(self.save_template)
        
        self.cancel_button = QPushButton("❌ Annuler")
        self.cancel_button.setStyleSheet("QPushButton { background-color: #dc3545; color: white; font-weight: bold; padding: 10px; }")
        self.cancel_button.clicked.connect(self.reject)
        
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.save_button)
        buttons_layout.addWidget(self.cancel_button)
        
        layout.addLayout(buttons_layout)
        
    def load_template(self):
        """Charge le template actuel dans l'éditeur"""
        if self.current_template:
            self.template_editor.setPlainText(self.current_template)
        else:
            self.reset_template()
        
    def insert_variable(self, item):
        """Insert une variable dans l'éditeur"""
        variable = item.data(Qt.UserRole)
        cursor = self.template_editor.textCursor()
        cursor.insertText(variable)
        self.template_editor.setFocus()
        
    def update_preview(self):
        """Met à jour l'aperçu avec des données d'exemple"""
        template_text = self.template_editor.toPlainText()
        
        # Données d'exemple
        sample_data = {
            'client_name': 'Martin Dupont',
            'client_civility': 'Monsieur',
            'invoice_number': 'FAC-2025-001',
            'invoice_date': '25/09/2025',
            'invoice_amount': '100.00',
            'prestation': 'Séance de thérapie',
            'therapist_name': 'Dr. Thérapeute',
            'cabinet_address': '123 Rue de la Santé, 75000 Paris'
        }
        
        try:
            preview = template_text.format(**sample_data)
            self.preview_text.setPlainText(preview)
        except Exception as e:
            self.preview_text.setPlainText(f"Erreur dans le template : {str(e)}")
            
    def load_formal_template(self):
        """Charge un template formel"""
        formal_template = """Monsieur/Madame {client_name},

Nous vous remercions pour votre consultation.

Veuillez trouver ci-joint la facture correspondante :

Facture N° : {invoice_number}
Date : {invoice_date}
Montant : {invoice_amount} €
Prestation : {prestation}

Cette facture a été réglée avec succès.

Nous vous remercions pour votre confiance.

Cordialement,
{therapist_name}

{cabinet_address}"""
        
        self.template_editor.setPlainText(formal_template)
        
    def load_friendly_template(self):
        """Charge un template amical"""
        friendly_template = """Bonjour {client_name} ! 😊

J'espère que vous allez bien depuis notre dernière séance.

Voici votre facture en pièce jointe :

📋 Récapitulatif :
• N° : {invoice_number}
• Date : {invoice_date}
• Montant : {invoice_amount} €
• Prestation : {prestation}
• Statut : ✅ Réglée

Merci beaucoup pour le règlement ! 

N'hésitez pas si vous avez des questions.

À bientôt,
{therapist_name}

📍 {cabinet_address}"""
        
        self.template_editor.setPlainText(friendly_template)
        
    def reset_template(self):
        """Remet le template par défaut"""
        default_template = """{client_civility} {client_name},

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
        
        self.template_editor.setPlainText(default_template)
        
    def save_template(self):
        """Sauvegarde le template personnalisé"""
        template_text = self.template_editor.toPlainText().strip()
        
        if not template_text:
            QMessageBox.warning(self, "Template vide", "Le template ne peut pas être vide.")
            return
            
        # Tester le template avec des données d'exemple
        sample_data = {
            'client_name': 'Test', 'client_civility': 'Monsieur',
            'invoice_number': 'TEST', 'invoice_date': '01/01/2025',
            'invoice_amount': '100', 'prestation': 'Test',
            'therapist_name': 'Test', 'cabinet_address': 'Test'
        }
        
        try:
            template_text.format(**sample_data)
        except Exception as e:
            QMessageBox.critical(self, "Erreur Template", 
                               f"Le template contient des erreurs :\n{str(e)}")
            return
            
        # Sauvegarder dans la base de données
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            
            # Insérer ou mettre à jour le template (la table existe déjà)
            cursor.execute("""
                INSERT OR REPLACE INTO app_settings (key, value, updated_at)
                VALUES (?, ?, datetime('now'))
            """, ('invoice_email_template', template_text))
            
            conn.commit()
            
            QMessageBox.information(self, "Template Sauvegardé", 
                                  "Le template personnalisé a été sauvegardé avec succès !")
            
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur Sauvegarde", 
                               f"Impossible de sauvegarder le template :\n{str(e)}")