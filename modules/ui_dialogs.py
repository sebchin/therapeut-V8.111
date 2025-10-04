# Fichier : modules/ui_dialogs.py
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QFormLayout, QLineEdit, 
                             QTextEdit, QDialogButtonBox, QListWidget, QListWidgetItem, 
                             QMessageBox, QWizard, QWizardPage, QLabel, QSpinBox,
                             QComboBox, QDateTimeEdit, QPushButton, QCheckBox, QDoubleSpinBox,
                             QCalendarWidget, QHBoxLayout, QTimeEdit, QTableWidget, QTableWidgetItem,
                             QGroupBox, QHeaderView, QDateEdit)
from PyQt5.QtCore import Qt, QDateTime, QDate, QUrl
from PyQt5.QtGui import QDesktopServices
from datetime import datetime

# Import du sélecteur d'heure graphique
# TimeSelectorWidget sera importé dynamiquement pour éviter les imports circulaires

class NewClientDialog(QDialog):
    def __init__(self, client_data=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nouveau Client" if client_data is None else "Modifier le Client")
        
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        
        self.name_input = QLineEdit()
        self.civility_combo = QComboBox()
        self.civility_combo.addItems(["Monsieur", "Madame"])
        self.address_input = QTextEdit()
        self.email_input = QLineEdit()
        self.phone_input = QLineEdit()
        self.initial_consultation_date_input = QLineEdit()
        self.notes_input = QTextEdit()
        
        form_layout.addRow("Civilité:", self.civility_combo)
        form_layout.addRow("Nom & Prénom:", self.name_input)
        form_layout.addRow("Adresse:", self.address_input)
        form_layout.addRow("Email:", self.email_input)
        form_layout.addRow("Téléphone:", self.phone_input)
        form_layout.addRow("Date consultation initiale:", self.initial_consultation_date_input)
        form_layout.addRow("Notes:", self.notes_input)
        
        if client_data:
            self.civility_combo.setCurrentText(client_data.get('civility', 'Monsieur'))
            self.name_input.setText(client_data.get('name', ''))
            self.address_input.setPlainText(client_data.get('address', ''))
            self.email_input.setText(client_data.get('email', ''))
            self.phone_input.setText(client_data.get('phone', ''))
            self.initial_consultation_date_input.setText(client_data.get('initial_consultation_date', ''))
            self.notes_input.setPlainText(client_data.get('notes', ''))
            
        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        
        layout.addLayout(form_layout)
        layout.addWidget(button_box)

    def get_data(self):
        return {
            "name": self.name_input.text().strip(),
            "address": self.address_input.toPlainText().strip(),
            "email": self.email_input.text().strip(),
            "phone": self.phone_input.text().strip(),
            "initial_consultation_date": self.initial_consultation_date_input.text().strip(),
            "notes": self.notes_input.toPlainText().strip()
        }

class SmtpWizard(QWizard):
    def __init__(self, email_manager, current_config, parent=None):
        super().__init__(parent)
        self.email_manager = email_manager
        self.config = current_config if current_config else {}
        
        self.addPage(IntroPage())
        self.addPage(ServerPage(self.config))
        self.addPage(CredentialsPage(self.config))
        self.addPage(TestPage(self))
        
        self.setWindowTitle("Assistant de Configuration SMTP")

    def get_final_config(self):
        config = {}
        config['host'] = self.field('server.host')
        config['port'] = self.field('server.port')
        config['username'] = self.field('credentials.username')
        config['sender_name'] = self.field('credentials.sender_name')
        config['password'] = self.field('credentials.password')
        return config

class IntroPage(QWizardPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTitle("Bienvenue dans l'assistant de configuration")
        self.setSubTitle("Cet assistant va vous guider pour configurer l'envoi d'e-mails.")
        
        layout = QVBoxLayout(self)
        label = QLabel("<b>Important :</b> Pour des raisons de sécurité, il est fortement recommandé d'utiliser un <b>mot de passe d'application</b> fourni par votre service de messagerie (Gmail, Outlook, etc.) plutôt que votre mot de passe principal.")
        label.setWordWrap(True)
        self.help_button = QPushButton("Comment créer un mot de passe d'application ?")
        self.help_button.clicked.connect(self.show_help)
        layout.addWidget(label)
        layout.addWidget(self.help_button)

    def show_help(self):
        HelpDialog(self).exec_()

class ServerPage(QWizardPage):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.setTitle("Étape 1 : Informations du Serveur")
        self.setSubTitle("Veuillez entrer les informations de votre serveur d'envoi (SMTP).")
        
        layout = QFormLayout(self)
        self.host_input = QLineEdit()
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        
        self.host_input.setText(config.get('host', ''))
        self.port_input.setValue(int(config.get('port', 587)))

        layout.addRow("Hôte SMTP (ex: smtp.gmail.com):", self.host_input)
        layout.addRow("Port (ex: 587):", self.port_input)
        
        self.registerField('server.host*', self.host_input)
        self.registerField('server.port*', self.port_input)

class CredentialsPage(QWizardPage):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.setTitle("Étape 2 : Identifiants de Connexion")
        
        layout = QFormLayout(self)
        self.username_input = QLineEdit()
        self.sender_name_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)

        self.username_input.setText(config.get('username', ''))
        self.sender_name_input.setText(config.get('sender_name', ''))
        self.password_input.setText(config.get('password', ''))

        layout.addRow("Adresse e-mail (Nom d'utilisateur):", self.username_input)
        layout.addRow("Nom de l'expéditeur (Votre nom):", self.sender_name_input)
        layout.addRow("Mot de passe d'application:", self.password_input)
        
        self.registerField('credentials.username*', self.username_input)
        self.registerField('credentials.sender_name*', self.sender_name_input)
        self.registerField('credentials.password*', self.password_input)

class TestPage(QWizardPage):
    def __init__(self, wizard, parent=None):
        super().__init__(parent)
        self.wizard = wizard
        self.setTitle("Étape 3 : Test de Connexion")
        
        layout = QVBoxLayout(self)
        self.status_label = QLabel("Prêt à tester la configuration.")
        self.test_button = QPushButton("Tester la Connexion")
        self.test_button.clicked.connect(self.run_test)
        layout.addWidget(self.status_label)
        layout.addWidget(self.test_button)
        
    def initializePage(self):
        self.status_label.setText("Prêt à tester la configuration.")
        self.status_label.setStyleSheet("")

    def run_test(self):
        config = self.wizard.get_final_config()
        self.status_label.setText("Test en cours...")
        success, message = self.wizard.email_manager.test_connection(config)
        self.status_label.setText(message)
        if success:
            self.status_label.setStyleSheet("color: green;")
        else:
            self.status_label.setStyleSheet("color: red;")

class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Aide sur les Mots de Passe d'Application")
        layout = QVBoxLayout(self)
        label = QLabel("Un mot de passe d'application est un code unique que vous donnez à une application pour lui permettre d'accéder à votre compte sans utiliser votre mot de passe principal. C'est beaucoup plus sécurisé.")
        label.setWordWrap(True)
        
        gmail_label = QLabel(" -> <a href='https://support.google.com/accounts/answer/185833'>Comment créer un mot de passe d'application pour Gmail</a>")
        gmail_label.setOpenExternalLinks(True)
        
        outlook_label = QLabel(" -> <a href='https://support.microsoft.com/fr-fr/account-billing/gérer-les-mots-de-passe-d-application-pour-la-vérification-en-deux-étapes-d6dc8c6d-4644-431c-8ca3-c43c4a9193b1'>Comment créer un mot de passe d'application pour Outlook/Microsoft</a>")
        outlook_label.setOpenExternalLinks(True)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok)
        button_box.accepted.connect(self.accept)

        layout.addWidget(label)
        layout.addWidget(gmail_label)
        layout.addWidget(outlook_label)
        layout.addWidget(button_box)

class ServiceDialog(QDialog):
    def __init__(self, service_data=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nouvelle Prestation" if service_data is None else "Modifier la Prestation")
        
        layout = QFormLayout(self)
        
        self.description_input = QLineEdit()
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 9999.99)
        self.price_input.setDecimals(2)
        self.price_input.setSuffix(" €")
        self.duration_input = QSpinBox()
        self.duration_input.setRange(15, 480)
        self.duration_input.setSuffix(" minutes")
        
        layout.addRow("Description:", self.description_input)
        layout.addRow("Prix par défaut:", self.price_input)
        layout.addRow("Durée:", self.duration_input)
        
        if service_data:
            self.description_input.setText(service_data.get('description', ''))
            self.price_input.setValue(service_data.get('default_price', 0))
            self.duration_input.setValue(service_data.get('duration_minutes', 60))
        
        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        
        layout.addRow(button_box)

    def get_data(self):
        return {
            "description": self.description_input.text().strip(),
            "default_price": self.price_input.value(),
            "duration_minutes": self.duration_input.value()
        }

class SelectServiceDialog(QDialog):
    def __init__(self, services, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sélectionner une prestation")
        layout = QVBoxLayout(self)
        
        # Sélecteur de date
        date_layout = QFormLayout()
        self.date_edit = QDateTimeEdit(QDateTime.currentDateTime())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd/MM/yyyy HH:mm")
        date_layout.addRow("Date de la prestation:", self.date_edit)
        layout.addLayout(date_layout)
        
        # Liste des prestations
        self.list_widget = QListWidget()
        for svc in services:
            item = QListWidgetItem(f"{svc['description']} — {svc['default_price']:.2f} € ({svc.get('duration_minutes', 60)} min)")
            item.setData(Qt.UserRole, svc)
            self.list_widget.addItem(item)
        layout.addWidget(self.list_widget)
        
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def get_selected_service(self):
        item = self.list_widget.currentItem()
        return item.data(Qt.UserRole) if item else None
    
    def get_selected_date(self):
        return self.date_edit.dateTime()

class TherapistInfoDialog(QDialog):
    def __init__(self, therapist_info, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Informations du Cabinet")
        
        layout = QFormLayout(self)
        
        self.name_input = QLineEdit(therapist_info.get('name', ''))
        self.address_input = QTextEdit(therapist_info.get('address', ''))
        self.legal_form_input = QLineEdit(therapist_info.get('legal_form', ''))
        self.siret_input = QLineEdit(therapist_info.get('siret', ''))
        self.vat_number_input = QLineEdit(therapist_info.get('vat_number', ''))
        self.rcp_input = QLineEdit(therapist_info.get('rcp_info', ''))
        self.bank_input = QTextEdit(therapist_info.get('bank_info', ''))
        self.late_payment_mention_input = QTextEdit(therapist_info.get('late_payment_mention', "En cas de retard de paiement, une pénalité égale à trois fois le taux de l'intérêt légal sera appliquée, ainsi qu'une indemnité forfaitaire pour frais de recouvrement de 40 €."))
        self.tva_checkbox = QCheckBox("Le thérapeute est assujetti à la TVA")
        self.tva_checkbox.setChecked(bool(therapist_info.get('tva_applicable', 0)))

        layout.addRow("Nom & Prénom / Raison Sociale:", self.name_input)
        layout.addRow("Adresse professionnelle:", self.address_input)
        layout.addRow("Forme Juridique (ex: EI):", self.legal_form_input)
        layout.addRow("N° SIRET:", self.siret_input)
        layout.addRow("N° TVA Intracommunautaire:", self.vat_number_input)
        layout.addRow("Infos RCP (assurance):", self.rcp_input)
        layout.addRow("Informations bancaires (RIB/IBAN):", self.bank_input)
        layout.addRow("Mention Pénalités de Retard:", self.late_payment_mention_input)
        layout.addRow(self.tva_checkbox)

        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addRow(button_box)

    def get_data(self):
        return {
            "name": self.name_input.text(),
            "address": self.address_input.toPlainText(),
            "siret": self.siret_input.text(),
            "rcp": self.rcp_input.text(),
            "bank": self.bank_input.toPlainText(),
            "tva_app": self.tva_checkbox.isChecked(),
            "legal_form": self.legal_form_input.text(),
            "vat_number": self.vat_number_input.text(),
            "late_payment_mention": self.late_payment_mention_input.toPlainText()
        }

class AppointmentDialog(QDialog):
    def __init__(self, client_name, services=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Prendre un rendez-vous - {client_name}")
        self.setMinimumSize(500, 400)
        self.services = services or []
        
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        
        # Sélection de prestation
        self.service_combo = QComboBox()
        self.service_combo.setEditable(True)
        self.service_combo.addItem("Consultation")  # Valeur par défaut
        
        # Ajouter les prestations disponibles
        for service in self.services:
            self.service_combo.addItem(service['description'])
        
        form_layout.addRow("Prestation:", self.service_combo)
        
        # Titre du rendez-vous (maintenant en lecture seule, basé sur la prestation)
        self.title_input = QLineEdit()
        self.title_input.setText("Consultation")
        self.title_input.setReadOnly(True)
        form_layout.addRow("Titre du rendez-vous:", self.title_input)
        
        # Connecter le changement de prestation au titre
        self.service_combo.currentTextChanged.connect(self.update_title)
        
        # Date et heure avec sélecteur graphique
        datetime_layout = QHBoxLayout()
        
        # Date
        self.date_edit = QDateEdit()
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        datetime_layout.addWidget(QLabel("Date:"))
        datetime_layout.addWidget(self.date_edit)
        
        # Sélection d'heure graphique
        from modules.ui_time_grid_agenda import TimeSelectorWidget
        self.time_selector = TimeSelectorWidget()
        datetime_layout.addWidget(self.time_selector)
        
        form_layout.addRow("Date et heure:", datetime_layout)
        
        # Durée
        self.duration_input = QSpinBox()
        self.duration_input.setRange(15, 240)  # 15 minutes à 4 heures
        self.duration_input.setValue(60)  # 1 heure par défaut
        self.duration_input.setSuffix(" minutes")
        form_layout.addRow("Durée:", self.duration_input)
        
        # Notes
        self.notes_input = QTextEdit()
        self.notes_input.setMaximumHeight(100)
        form_layout.addRow("Notes:", self.notes_input)
        
        layout.addLayout(form_layout)
        
        # Boutons
        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
    def update_title(self, service_text):
        """Met à jour le titre du rendez-vous basé sur la prestation sélectionnée"""
        self.title_input.setText(service_text)
        
    def get_data(self):
        """Retourne les données du rendez-vous"""
        # Utiliser le nouveau sélecteur d'heure
        start_datetime = self.time_selector.get_selected_datetime(self.date_edit.date())
        duration_minutes = self.duration_input.value()
        
        # Calculer l'heure de fin
        end_datetime = start_datetime.addSecs(duration_minutes * 60)
        
        # Trouver la prestation sélectionnée
        selected_service = None
        service_text = self.service_combo.currentText()
        for service in self.services:
            if service['description'] == service_text:
                selected_service = service
                break
        
        return {
            "title": self.title_input.text().strip(),
            "start_time": start_datetime.toString("yyyy-MM-dd hh:mm:ss"),
            "end_time": end_datetime.toString("yyyy-MM-dd hh:mm:ss"),
            "notes": self.notes_input.toPlainText().strip(),
            "service": selected_service
        }

class InvoiceStatusDialog(QDialog):
    def __init__(self, invoice_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Modifier le Statut de la Facture")
        self.setMinimumSize(300, 200)
        
        layout = QVBoxLayout(self)
        form_layout = QFormLayout()
        
        # Informations de la facture
        self.invoice_number_label = QLabel(invoice_data.get('invoice_number', ''))
        self.amount_label = QLabel(f"{invoice_data.get('amount', 0):.2f} €")
        self.current_status_label = QLabel()
        
        # Traduire le statut actuel
        status_translation = {
            'pending': 'En attente',
            'paid': 'Payée',
            'cancelled': 'Annulée',
            'overdue': 'En retard'
        }
        current_status = invoice_data.get('status', 'pending')
        self.current_status_label.setText(status_translation.get(current_status, current_status))
        
        form_layout.addRow("Numéro de facture:", self.invoice_number_label)
        form_layout.addRow("Montant:", self.amount_label)
        form_layout.addRow("Statut actuel:", self.current_status_label)
        
        # Sélection du nouveau statut
        self.status_combo = QComboBox()
        self.status_combo.addItems([
            "En attente",
            "Payée", 
            "Annulée",
            "En retard"
        ])
        
        # Sélectionner le statut actuel
        status_index = list(status_translation.values()).index(status_translation.get(current_status, current_status))
        self.status_combo.setCurrentIndex(status_index)
        
        form_layout.addRow("Nouveau statut:", self.status_combo)
        
        layout.addLayout(form_layout)
        
        # Boutons
        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
    def get_selected_status(self):
        """Retourne le statut sélectionné (format base de données)"""
        status_mapping = {
            "En attente": "pending",
            "Payée": "paid",
            "Annulée": "cancelled",
            "En retard": "overdue"
        }
        selected_text = self.status_combo.currentText()
        return status_mapping.get(selected_text, "pending")

class DateSelectionDialog(QDialog):
    """Dialogue de sélection de date avec calendrier"""
    
    def __init__(self, parent=None, initial_date=None):
        super().__init__(parent)
        self.setWindowTitle("Sélectionner une date")
        self.setMinimumSize(400, 300)
        
        layout = QVBoxLayout(self)
        
        # Calendrier
        self.calendar = QCalendarWidget()
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
        if initial_date:
            self.calendar.setSelectedDate(initial_date)
        layout.addWidget(self.calendar)
        
        # Sélection de l'heure
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("Heure:"))
        self.time_edit = QTimeEdit()
        self.time_edit.setTime(QDateTime.currentDateTime().time())
        time_layout.addWidget(self.time_edit)
        time_layout.addStretch()
        layout.addLayout(time_layout)
        
        # Boutons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def get_selected_datetime(self):
        """Retourne la date et heure sélectionnées"""
        selected_date = self.calendar.selectedDate()
        selected_time = self.time_edit.time()
        return QDateTime(selected_date, selected_time)


class URSSAFManagerDialog(QDialog):
    """Dialogue de gestion des cotisations URSSAF"""
    
    def __init__(self, db_manager, financial_manager, parent=None):
        super().__init__(parent)
        self.db_manager = db_manager
        self.financial_manager = financial_manager
        self.setWindowTitle("Gestion des Cotisations URSSAF")
        self.setModal(True)
        self.resize(900, 600)
        self.init_ui()
        self.load_contributions()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # En-tête avec boutons d'action
        header_layout = QHBoxLayout()
        
        # Calcul automatique URSSAF
        self.calculate_btn = QPushButton("🔄 Calculer URSSAF depuis les factures")
        self.calculate_btn.clicked.connect(self.calculate_urssaf_from_invoices)
        header_layout.addWidget(self.calculate_btn)
        
        # Ajouter manuellement
        self.add_manual_btn = QPushButton("➕ Ajouter manuellement")
        self.add_manual_btn.clicked.connect(self.add_manual_contribution)
        header_layout.addWidget(self.add_manual_btn)
        
        # Supprimer sélectionné
        self.delete_btn = QPushButton("🗑️ Supprimer sélectionné")
        self.delete_btn.clicked.connect(self.delete_selected_contribution)
        header_layout.addWidget(self.delete_btn)
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Tableau des cotisations
        self.contributions_table = QTableWidget()
        self.contributions_table.setColumnCount(6)
        self.contributions_table.setHorizontalHeaderLabels([
            "Période", "Montant (€)", "Date de paiement", "Statut", "Source", "Actions"
        ])
        self.contributions_table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.contributions_table)
        
        # Résumé
        summary_group = QGroupBox("Résumé")
        summary_layout = QHBoxLayout(summary_group)
        
        self.total_paid_label = QLabel("Total payé: 0.00 €")
        self.total_unpaid_label = QLabel("Total dû: 0.00 €")
        self.estimated_label = QLabel("Estimation: 0.00 €")
        
        summary_layout.addWidget(self.total_paid_label)
        summary_layout.addWidget(self.total_unpaid_label)
        summary_layout.addWidget(self.estimated_label)
        summary_layout.addStretch()
        
        layout.addWidget(summary_group)
        
        # Boutons de fermeture
        button_layout = QHBoxLayout()
        self.close_btn = QPushButton("Fermer")
        self.close_btn.clicked.connect(self.accept)
        button_layout.addStretch()
        button_layout.addWidget(self.close_btn)
        layout.addLayout(button_layout)
        
    def load_contributions(self):
        """Charge les cotisations depuis la base de données"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, period, amount, payment_date, calculated_from_invoices, created_at
                FROM social_contributions 
                ORDER BY period DESC, created_at DESC
            """)
            contributions = cursor.fetchall()
            
            self.contributions_table.setRowCount(len(contributions))
            
            total_paid = 0.0
            total_unpaid = 0.0
            
            for row, contribution in enumerate(contributions):
                period = contribution['period']
                amount = contribution['amount']
                payment_date = contribution['payment_date']
                calculated_from_invoices = contribution['calculated_from_invoices']
                status = "Payé" if payment_date else "Dû"
                source = "Calculé automatiquement" if calculated_from_invoices else "Saisi manuellement"
                
                # Calculer les totaux
                if payment_date:
                    total_paid += amount
                else:
                    total_unpaid += amount
                
                # Afficher dans le tableau
                self.contributions_table.setItem(row, 0, QTableWidgetItem(period))
                self.contributions_table.setItem(row, 1, QTableWidgetItem(f"{amount:.2f}"))
                self.contributions_table.setItem(row, 2, QTableWidgetItem(payment_date or "Non payé"))
                self.contributions_table.setItem(row, 3, QTableWidgetItem(status))
                self.contributions_table.setItem(row, 4, QTableWidgetItem(source))
                
                # Bouton d'action
                action_btn = QPushButton("Modifier")
                action_btn.clicked.connect(lambda checked, cid=contribution['id']: self.edit_contribution(cid))
                self.contributions_table.setCellWidget(row, 5, action_btn)
            
            # Mettre à jour le résumé
            self.total_paid_label.setText(f"Total payé: {total_paid:.2f} €")
            self.total_unpaid_label.setText(f"Total dû: {total_unpaid:.2f} €")
            
            # Calculer l'estimation basée sur les factures
            current_year = datetime.now().year
            estimated = self.financial_manager.estimate_urssaf_contributions(current_year)
            self.estimated_label.setText(f"Estimation {current_year}: {estimated:.2f} €")
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du chargement: {str(e)}")
    
    def calculate_urssaf_from_invoices(self):
        """Calcule automatiquement les cotisations URSSAF depuis les factures"""
        try:
            current_year = datetime.now().year
            
            # Récupérer toutes les factures payées de l'année
            paid_invoices = self.db_manager.get_annual_paid_invoices(current_year)
            
            if not paid_invoices:
                QMessageBox.information(self, "Information", "Aucune facture payée trouvée pour cette année.")
                return
            
            # Calculer les cotisations pour chaque trimestre
            for quarter in range(1, 5):
                # Déterminer les dates du trimestre
                quarter_start_month = (quarter - 1) * 3 + 1
                quarter_end_month = quarter * 3
                
                # Filtrer les factures du trimestre
                quarter_invoices = []
                for invoice in paid_invoices:
                    invoice_date = datetime.fromisoformat(invoice['date'])
                    if quarter_start_month <= invoice_date.month <= quarter_end_month:
                        quarter_invoices.append(invoice)
                
                # Calculer le CA du trimestre
                quarter_revenue = sum(invoice['amount'] for invoice in quarter_invoices)
                
                if quarter_revenue > 0:
                    # Calculer l'URSSAF (24.6% pour les services)
                    urssaf_rate = 0.246
                    urssaf_amount = quarter_revenue * urssaf_rate
                    
                    period = f"{current_year}-Q{quarter}"
                    
                    # Vérifier si cette cotisation existe déjà
                    conn = self.db_manager.get_connection()
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT id, amount FROM social_contributions 
                        WHERE period = ? AND payment_date IS NULL
                    """, (period,))
                    
                    existing_contribution = cursor.fetchone()
                    
                    if not existing_contribution:
                        # Ajouter la cotisation
                        self.db_manager.add_social_contribution(urssaf_amount, period, None)
                        
                        # Marquer comme calculée automatiquement
                        cursor.execute("""
                            UPDATE social_contributions 
                            SET calculated_from_invoices = 1 
                            WHERE period = ? AND payment_date IS NULL
                        """, (period,))
                        conn.commit()
                    else:
                        # Mettre à jour la cotisation existante si elle a été calculée depuis les factures
                        existing_id = existing_contribution['id']
                        existing_amount = existing_contribution['amount']
                        
                        # Vérifier si c'est une cotisation calculée depuis les factures
                        cursor.execute("""
                            SELECT calculated_from_invoices FROM social_contributions 
                            WHERE id = ?
                        """, (existing_id,))
                        
                        is_calculated = cursor.fetchone()['calculated_from_invoices']
                        
                        if is_calculated and abs(existing_amount - urssaf_amount) > 0.01:
                            # Mettre à jour le montant
                            cursor.execute("""
                                UPDATE social_contributions 
                                SET amount = ?, updated_at = ?
                                WHERE id = ?
                            """, (urssaf_amount, datetime.now().isoformat(), existing_id))
                            conn.commit()
                            print(f"✅ Cotisation {period} mise à jour: {existing_amount:.2f} € → {urssaf_amount:.2f} €")
            
            QMessageBox.information(self, "Succès", 
                f"Cotisations URSSAF calculées et ajoutées pour {current_year}.\n"
                f"Basées sur {len(paid_invoices)} factures payées.")
            self.load_contributions()
            
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du calcul: {str(e)}")
    
    def add_manual_contribution(self):
        """Ajoute une cotisation manuellement"""
        dialog = AccountingDialog("Cotisation URSSAF", self)
        if dialog.exec_() == QDialog.Accepted:
            data = dialog.get_data()
            if self.db_manager.add_social_contribution(data['amount'], data['period'], data['date']):
                QMessageBox.information(self, "Succès", "Cotisation ajoutée avec succès.")
                self.load_contributions()
            else:
                QMessageBox.critical(self, "Erreur", "Échec de l'ajout de la cotisation.")
    
    def edit_contribution(self, contribution_id):
        """Modifie une cotisation existante"""
        try:
            conn = self.db_manager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT period, amount, payment_date FROM social_contributions 
                WHERE id = ?
            """, (contribution_id,))
            contribution = cursor.fetchone()
            
            if contribution:
                dialog = AccountingDialog("Cotisation URSSAF", self, edit_mode=True)
                dialog.amount_input.setText(str(contribution['amount']))
                dialog.period_input.setText(contribution['period'])
                dialog.date_input.setText(contribution['payment_date'] or "")
                
                if dialog.exec_() == QDialog.Accepted:
                    data = dialog.get_data()
                    # Mettre à jour la cotisation
                    cursor.execute("""
                        UPDATE social_contributions 
                        SET amount = ?, period = ?, payment_date = ?
                        WHERE id = ?
                    """, (data['amount'], data['period'], data['date'], contribution_id))
                    conn.commit()
                    QMessageBox.information(self, "Succès", "Cotisation modifiée avec succès.")
                    self.load_contributions()
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la modification: {str(e)}")
    
    def delete_selected_contribution(self):
        """Supprime la cotisation sélectionnée"""
        current_row = self.contributions_table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Aucune sélection", "Veuillez sélectionner une cotisation à supprimer.")
            return
        
        try:
            # Récupérer l'ID de la cotisation
            period = self.contributions_table.item(current_row, 0).text()
            amount = self.contributions_table.item(current_row, 1).text()
            
            reply = QMessageBox.question(
                self, "Confirmer suppression",
                f"Voulez-vous vraiment supprimer la cotisation {period} de {amount} € ?",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                conn = self.db_manager.get_connection()
                cursor = conn.cursor()
                cursor.execute("""
                    DELETE FROM social_contributions 
                    WHERE period = ? AND amount = ?
                """, (period, float(amount)))
                conn.commit()
                
                QMessageBox.information(self, "Succès", "Cotisation supprimée avec succès.")
                self.load_contributions()
                
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors de la suppression: {str(e)}")


class AccountingDialog(QDialog):
    """Dialogue pour saisir des données comptables"""
    
    def __init__(self, dialog_type, parent=None, edit_mode=False):
        super().__init__(parent)
        self.dialog_type = dialog_type
        self.edit_mode = edit_mode
        title = f"Modifier {dialog_type}" if edit_mode else f"Ajouter {dialog_type}"
        self.setWindowTitle(title)
        self.setModal(True)
        self.init_ui()
        
    def init_ui(self):
        layout = QFormLayout(self)
        
        if self.dialog_type == "Cotisation URSSAF":
            self.amount_input = QLineEdit()
            self.period_input = QLineEdit()
            self.date_input = QLineEdit()
            self.date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            
            layout.addRow("Montant (€):", self.amount_input)
            layout.addRow("Période (ex. 2025-Q1):", self.period_input)
            layout.addRow("Date de paiement:", self.date_input)
            
        elif self.dialog_type == "Dépense":
            self.description_input = QLineEdit()
            self.amount_input = QLineEdit()
            self.date_input = QLineEdit()
            self.date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            self.category_combo = QComboBox()
            self.category_combo.addItems(["Fournitures", "Déplacements", "Frais généraux", "Formation", "Autres"])
            
            layout.addRow("Description:", self.description_input)
            layout.addRow("Montant (€):", self.amount_input)
            layout.addRow("Date:", self.date_input)
            layout.addRow("Catégorie:", self.category_combo)
            
        elif self.dialog_type == "Solde Bancaire":
            self.amount_input = QLineEdit()
            self.date_input = QLineEdit()
            self.date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            
            layout.addRow("Solde (€):", self.amount_input)
            layout.addRow("Date:", self.date_input)
            
        elif self.dialog_type == "Immobilisation":
            self.description_input = QLineEdit()
            self.amount_input = QLineEdit()
            self.date_input = QLineEdit()
            self.date_input.setText(datetime.now().strftime("%Y-%m-%d"))
            
            layout.addRow("Description:", self.description_input)
            layout.addRow("Valeur (€):", self.amount_input)
            layout.addRow("Date d'achat:", self.date_input)
        
        # Boutons
        button_layout = QHBoxLayout()
        self.ok_button = QPushButton("OK")
        self.cancel_button = QPushButton("Annuler")
        
        self.ok_button.clicked.connect(self.accept)
        self.cancel_button.clicked.connect(self.reject)
        
        button_layout.addWidget(self.ok_button)
        button_layout.addWidget(self.cancel_button)
        layout.addRow(button_layout)
        
    def get_data(self):
        """Retourne les données saisies"""
        data = {}
        
        if hasattr(self, 'amount_input'):
            data['amount'] = float(self.amount_input.text()) if self.amount_input.text() else 0.0
        if hasattr(self, 'description_input'):
            data['description'] = self.description_input.text()
        if hasattr(self, 'date_input'):
            data['date'] = self.date_input.text()
        if hasattr(self, 'period_input'):
            data['period'] = self.period_input.text()
        if hasattr(self, 'category_combo'):
            data['category'] = self.category_combo.currentText()
            
        return data