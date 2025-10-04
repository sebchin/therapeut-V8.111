"""
Boîte de dialogue de configuration email avec aide intégrée
"""
import smtplib
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                             QLineEdit, QPushButton, QTextEdit, QComboBox, 
                             QGroupBox, QLabel, QTabWidget, QWidget, QMessageBox,
                             QCheckBox, QSpinBox, QScrollArea, QFrame)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap, QIcon
import ssl
import logging

class EmailTestThread(QThread):
    """Thread pour tester la connexion email en arrière-plan"""
    test_result = pyqtSignal(bool, str)
    
    def __init__(self, smtp_server, smtp_port, email, password, use_tls=True):
        super().__init__()
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.email = email
        self.password = password
        self.use_tls = use_tls
    
    def run(self):
        try:
            # Créer une connexion SMTP
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls() if self.use_tls else None
            server.login(self.email, self.password)
            server.quit()
            self.test_result.emit(True, "Connexion réussie !")
        except Exception as e:
            self.test_result.emit(False, f"Erreur de connexion : {str(e)}")

class EmailConfigDialog(QDialog):
    """Boîte de dialogue de configuration email avec aide intégrée"""
    
    def __init__(self, current_config=None, parent=None):
        super().__init__(parent)
        self.current_config = current_config or {}
        self.test_thread = None
        self.init_ui()
        self.load_current_config()
        
    def init_ui(self):
        self.setWindowTitle("Configuration Email")
        self.setModal(True)
        self.resize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # Onglets
        tab_widget = QTabWidget()
        
        # Onglet Configuration
        config_tab = self.create_config_tab()
        tab_widget.addTab(config_tab, "Configuration")
        
        # Onglet Aide
        help_tab = self.create_help_tab()
        tab_widget.addTab(help_tab, "Aide")
        
        # Onglet Test
        test_tab = self.create_test_tab()
        tab_widget.addTab(test_tab, "Test")
        
        layout.addWidget(tab_widget)
        
        # Boutons
        button_layout = QHBoxLayout()
        self.test_button = QPushButton("Tester la connexion")
        self.test_button.clicked.connect(self.test_connection)
        self.save_button = QPushButton("Sauvegarder")
        self.save_button.clicked.connect(self.accept)
        self.cancel_button = QPushButton("Annuler")
        self.cancel_button.clicked.connect(self.reject)
        
        button_layout.addWidget(self.test_button)
        button_layout.addStretch()
        button_layout.addWidget(self.save_button)
        button_layout.addWidget(self.cancel_button)
        
        layout.addLayout(button_layout)
        
    def create_config_tab(self):
        """Crée l'onglet de configuration"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Groupe serveur SMTP
        smtp_group = QGroupBox("Configuration Serveur SMTP")
        smtp_layout = QFormLayout(smtp_group)
        
        # Fournisseur email
        self.provider_combo = QComboBox()
        self.provider_combo.addItems([
            "Gmail",
            "Outlook/Hotmail", 
            "Yahoo",
            "Autre (configuration manuelle)"
        ])
        self.provider_combo.currentTextChanged.connect(self.on_provider_changed)
        smtp_layout.addRow("Fournisseur:", self.provider_combo)
        
        # Serveur SMTP
        self.smtp_server_input = QLineEdit()
        smtp_layout.addRow("Serveur SMTP:", self.smtp_server_input)
        
        # Port SMTP
        self.smtp_port_input = QSpinBox()
        self.smtp_port_input.setRange(1, 65535)
        self.smtp_port_input.setValue(587)
        smtp_layout.addRow("Port SMTP:", self.smtp_port_input)
        
        # Utiliser TLS
        self.use_tls_checkbox = QCheckBox("Utiliser TLS/STARTTLS")
        self.use_tls_checkbox.setChecked(True)
        smtp_layout.addRow("", self.use_tls_checkbox)
        
        layout.addWidget(smtp_group)
        
        # Groupe authentification
        auth_group = QGroupBox("Authentification")
        auth_layout = QFormLayout(auth_group)
        
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("votre.email@exemple.com")
        auth_layout.addRow("Adresse email:", self.email_input)
        
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("Mot de passe ou mot de passe d'application")
        auth_layout.addRow("Mot de passe:", self.password_input)
        
        layout.addWidget(auth_group)
        
        # Groupe expéditeur
        sender_group = QGroupBox("Informations Expéditeur")
        sender_layout = QFormLayout(sender_group)
        
        self.sender_name_input = QLineEdit()
        self.sender_name_input.setPlaceholderText("Votre nom")
        sender_layout.addRow("Nom expéditeur:", self.sender_name_input)
        
        self.cabinet_address_input = QTextEdit()
        self.cabinet_address_input.setMaximumHeight(80)
        self.cabinet_address_input.setPlaceholderText("Adresse de votre cabinet...")
        sender_layout.addRow("Adresse du cabinet:", self.cabinet_address_input)
        
        layout.addWidget(sender_group)
        
        # Groupe templates
        template_group = QGroupBox("Templates d'Emails")
        template_layout = QVBoxLayout(template_group)
        
        self.auto_send_checkbox = QCheckBox("Envoyer automatiquement les confirmations de rendez-vous")
        self.auto_send_checkbox.setChecked(True)
        template_layout.addWidget(self.auto_send_checkbox)
        
        template_layout.addWidget(QLabel("Template de confirmation:"))
        self.confirmation_template = QTextEdit()
        self.confirmation_template.setMaximumHeight(120)
        self.confirmation_template.setPlaceholderText("Template de confirmation de rendez-vous...")
        template_layout.addWidget(self.confirmation_template)
        
        # Champ de personnalisation
        template_layout.addWidget(QLabel("Message personnalisé (optionnel):"))
        self.custom_message = QTextEdit()
        self.custom_message.setMaximumHeight(80)
        self.custom_message.setPlaceholderText("Message personnalisé qui sera ajouté au template...")
        template_layout.addWidget(self.custom_message)
        
        # Aide sur les placeholders
        help_label = QLabel("Placeholders disponibles: {client_civility}, {client_name}, {appointment_date}, {appointment_time}, {appointment_duration}, {appointment_title}, {cabinet_address}, {therapist_name}")
        help_label.setStyleSheet("color: #666; font-size: 10px;")
        help_label.setWordWrap(True)
        template_layout.addWidget(help_label)
        
        layout.addWidget(template_group)
        
        return widget
        
    def create_help_tab(self):
        """Crée l'onglet d'aide"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        scroll = QScrollArea()
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        
        # Gmail
        gmail_group = self.create_provider_help_group(
            "Gmail",
            "smtp.gmail.com",
            "587",
            "TLS",
            [
                "1. Activez l'authentification à 2 facteurs sur votre compte Google",
                "2. Générez un mot de passe d'application :",
                "   - Allez dans Paramètres Google > Sécurité",
                "   - Cliquez sur 'Mots de passe des applications'",
                "   - Sélectionnez 'Autre' et donnez un nom (ex: 'Thérapeute App')",
                "   - Copiez le mot de passe généré",
                "3. Utilisez ce mot de passe dans la configuration"
            ]
        )
        scroll_layout.addWidget(gmail_group)
        
        # Outlook
        outlook_group = self.create_provider_help_group(
            "Outlook/Hotmail",
            "smtp-mail.outlook.com",
            "587",
            "TLS",
            [
                "1. Connectez-vous à votre compte Microsoft",
                "2. Allez dans Paramètres > Sécurité",
                "3. Activez l'authentification à 2 facteurs",
                "4. Générez un mot de passe d'application :",
                "   - Cliquez sur 'Créer un nouveau mot de passe d'application'",
                "   - Donnez un nom (ex: 'Thérapeute App')",
                "   - Copiez le mot de passe généré",
                "5. Utilisez ce mot de passe dans la configuration"
            ]
        )
        scroll_layout.addWidget(outlook_group)
        
        # Yahoo
        yahoo_group = self.create_provider_help_group(
            "Yahoo",
            "smtp.mail.yahoo.com",
            "587",
            "TLS",
            [
                "1. Connectez-vous à votre compte Yahoo",
                "2. Allez dans Paramètres de compte > Sécurité",
                "3. Activez l'authentification à 2 facteurs",
                "4. Générez un mot de passe d'application :",
                "   - Cliquez sur 'Générer un mot de passe d'application'",
                "   - Donnez un nom (ex: 'Thérapeute App')",
                "   - Copiez le mot de passe généré",
                "5. Utilisez ce mot de passe dans la configuration"
            ]
        )
        scroll_layout.addWidget(yahoo_group)
        
        # Conseils généraux
        tips_group = QGroupBox("Conseils Généraux")
        tips_layout = QVBoxLayout(tips_group)
        
        tips_text = """
        <h3>Conseils pour une configuration réussie :</h3>
        <ul>
        <li><b>Utilisez toujours un mot de passe d'application</b> plutôt que votre mot de passe principal</li>
        <li><b>Testez la connexion</b> avant de sauvegarder</li>
        <li><b>Vérifiez vos spams</b> après le premier envoi d'email</li>
        <li><b>Gardez vos identifiants sécurisés</b> et ne les partagez jamais</li>
        <li><b>En cas de problème</b>, vérifiez que l'authentification à 2 facteurs est activée</li>
        </ul>
        
        <h3>Variables disponibles dans les templates :</h3>
        <ul>
        <li><b>{client_name}</b> : Nom du client</li>
        <li><b>{appointment_date}</b> : Date du rendez-vous</li>
        <li><b>{appointment_time}</b> : Heure du rendez-vous</li>
        <li><b>{appointment_duration}</b> : Durée du rendez-vous</li>
        <li><b>{appointment_title}</b> : Titre du rendez-vous</li>
        <li><b>{cabinet_address}</b> : Adresse du cabinet</li>
        <li><b>{therapist_name}</b> : Nom du thérapeute</li>
        </ul>
        """
        
        tips_label = QLabel(tips_text)
        tips_label.setWordWrap(True)
        tips_layout.addWidget(tips_label)
        
        scroll_layout.addWidget(tips_group)
        
        scroll.setWidget(scroll_widget)
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)
        
        return widget
        
    def create_provider_help_group(self, name, server, port, security, steps):
        """Crée un groupe d'aide pour un fournisseur"""
        group = QGroupBox(f"Configuration {name}")
        layout = QVBoxLayout(group)
        
        # Informations de connexion
        info_layout = QHBoxLayout()
        info_layout.addWidget(QLabel(f"<b>Serveur:</b> {server}"))
        info_layout.addWidget(QLabel(f"<b>Port:</b> {port}"))
        info_layout.addWidget(QLabel(f"<b>Sécurité:</b> {security}"))
        layout.addLayout(info_layout)
        
        # Étapes
        steps_text = "<ol>"
        for step in steps:
            steps_text += f"<li>{step}</li>"
        steps_text += "</ol>"
        
        steps_label = QLabel(steps_text)
        steps_label.setWordWrap(True)
        layout.addWidget(steps_label)
        
        return group
        
    def create_test_tab(self):
        """Crée l'onglet de test"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Instructions
        instructions = QLabel("""
        <h3>Test de Configuration Email</h3>
        <p>Utilisez cet onglet pour tester votre configuration email avant de l'utiliser.</p>
        <p>Cliquez sur "Tester la connexion" pour vérifier que vos paramètres sont corrects.</p>
        """)
        instructions.setWordWrap(True)
        layout.addWidget(instructions)
        
        # Zone de test
        test_group = QGroupBox("Test de Connexion")
        test_layout = QVBoxLayout(test_group)
        
        self.test_email_input = QLineEdit()
        self.test_email_input.setPlaceholderText("Email de test (votre propre adresse)")
        test_layout.addWidget(QLabel("Email de test:"))
        test_layout.addWidget(self.test_email_input)
        
        self.test_result_label = QLabel("Aucun test effectué")
        self.test_result_label.setStyleSheet("padding: 10px; background-color: #f0f0f0; border-radius: 5px;")
        test_layout.addWidget(self.test_result_label)
        
        layout.addWidget(test_group)
        
        return widget
        
    def on_provider_changed(self, provider):
        """Met à jour la configuration selon le fournisseur sélectionné"""
        if provider == "Gmail":
            self.smtp_server_input.setText("smtp.gmail.com")
            self.smtp_port_input.setValue(587)
            self.use_tls_checkbox.setChecked(True)
        elif provider == "Outlook/Hotmail":
            self.smtp_server_input.setText("smtp-mail.outlook.com")
            self.smtp_port_input.setValue(587)
            self.use_tls_checkbox.setChecked(True)
        elif provider == "Yahoo":
            self.smtp_server_input.setText("smtp.mail.yahoo.com")
            self.smtp_port_input.setValue(587)
            self.use_tls_checkbox.setChecked(True)
        else:
            # Configuration manuelle
            self.smtp_server_input.clear()
            self.smtp_port_input.setValue(587)
            self.use_tls_checkbox.setChecked(True)
            
    def load_current_config(self):
        """Charge la configuration actuelle"""
        if self.current_config:
            self.email_input.setText(self.current_config.get('email', ''))
            self.password_input.setText(self.current_config.get('password', ''))
            self.sender_name_input.setText(self.current_config.get('sender_name', ''))
            self.cabinet_address_input.setPlainText(self.current_config.get('cabinet_address', ''))
            self.auto_send_checkbox.setChecked(self.current_config.get('auto_send', True))
            self.confirmation_template.setPlainText(self.current_config.get('confirmation_template', self.get_default_template()))
            self.custom_message.setPlainText(self.current_config.get('custom_message', ''))
            
            # Configuration SMTP
            smtp_server = self.current_config.get('smtp_server', '')
            if smtp_server == 'smtp.gmail.com':
                self.provider_combo.setCurrentText("Gmail")
                self.smtp_server_input.setText(smtp_server)
            elif smtp_server == 'smtp-mail.outlook.com':
                self.provider_combo.setCurrentText("Outlook/Hotmail")
                self.smtp_server_input.setText(smtp_server)
            elif smtp_server == 'smtp.mail.yahoo.com':
                self.provider_combo.setCurrentText("Yahoo")
                self.smtp_server_input.setText(smtp_server)
            else:
                self.provider_combo.setCurrentText("Autre (configuration manuelle)")
                self.smtp_server_input.setText(smtp_server)
                
            self.smtp_port_input.setValue(self.current_config.get('smtp_port', 587))
            self.use_tls_checkbox.setChecked(self.current_config.get('use_tls', True))
        else:
            # Configuration par défaut
            self.confirmation_template.setPlainText(self.get_default_template())
            
    def get_default_template(self):
        """Retourne le template par défaut"""
        return """{client_civility},

Je vous confirme notre rendez-vous du {appointment_date} à {appointment_time}.

Détails du rendez-vous :
- Date : {appointment_date}
- Heure : {appointment_time}
- Durée : {appointment_duration} minutes
- Type : {appointment_title}

Adresse du cabinet :
{cabinet_address}

En cas d'empêchement, merci de me contacter au plus tôt.

Cordialement,
{therapist_name}

---
Ce message a été envoyé automatiquement. Merci de ne pas répondre à cette adresse."""
        
    def test_connection(self):
        """Teste la connexion email"""
        if not self.email_input.text() or not self.password_input.text():
            QMessageBox.warning(self, "Erreur", "Veuillez remplir l'email et le mot de passe.")
            return
            
        self.test_button.setEnabled(False)
        self.test_button.setText("Test en cours...")
        self.test_result_label.setText("Test de connexion en cours...")
        
        # Lancer le test en arrière-plan
        self.test_thread = EmailTestThread(
            self.smtp_server_input.text(),
            self.smtp_port_input.value(),
            self.email_input.text(),
            self.password_input.text(),
            self.use_tls_checkbox.isChecked()
        )
        self.test_thread.test_result.connect(self.on_test_result)
        self.test_thread.start()
        
    def on_test_result(self, success, message):
        """Gère le résultat du test"""
        self.test_button.setEnabled(True)
        self.test_button.setText("Tester la connexion")
        
        if success:
            self.test_result_label.setText(f"✅ {message}")
            self.test_result_label.setStyleSheet("padding: 10px; background-color: #d4edda; color: #155724; border-radius: 5px;")
        else:
            self.test_result_label.setText(f"❌ {message}")
            self.test_result_label.setStyleSheet("padding: 10px; background-color: #f8d7da; color: #721c24; border-radius: 5px;")
            
    def get_config(self):
        """Retourne la configuration email"""
        config = {
            'email': self.email_input.text(),
            'password': self.password_input.text(),
            'sender_name': self.sender_name_input.text(),
            'cabinet_address': self.cabinet_address_input.toPlainText(),
            'smtp_server': self.smtp_server_input.text(),
            'smtp_port': self.smtp_port_input.value(),
            'use_tls': self.use_tls_checkbox.isChecked(),
            'auto_send': self.auto_send_checkbox.isChecked(),
            'confirmation_template': self.confirmation_template.toPlainText(),
            'custom_message': self.custom_message.toPlainText()
        }
        
        # Debug spécifique pour Gmail
        if self.provider_combo.currentText() == "Gmail":
            print(f"DEBUG GMAIL - Provider: {self.provider_combo.currentText()}")
            print(f"DEBUG GMAIL - SMTP Server: '{self.smtp_server_input.text()}'")
            print(f"DEBUG GMAIL - Email: '{self.email_input.text()}'")
            print(f"DEBUG GMAIL - Config complète: {config}")
        
        return config
