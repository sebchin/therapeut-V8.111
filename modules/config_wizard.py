# modules/config_wizard.py
"""
Assistant pas-à-pas de configuration initiale (wizard).
- Saisie des infos thérapeute
- Configuration email
- Modèles de notes personnalisées
- Chaque étape est skippable (bouton "Passer")
- Audit log de chaque action
"""
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QStackedWidget, QMessageBox, QTextEdit, QComboBox)
from PyQt5.QtCore import Qt
import logging
from modules.database import DatabaseManager

class ConfigWizard(QDialog):
    def __init__(self, db_manager: DatabaseManager, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.setWindowTitle("Assistant de configuration initiale")
        self.setModal(True)
        self.resize(500, 350)
        self.audit_log = []
        self.init_ui()

    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.stack = QStackedWidget()
        self.steps = []
        self.current_step = 0

        # Step 1: Infos thérapeute
        self.step_therapist = self.create_therapist_step()
        self.stack.addWidget(self.step_therapist)
        self.steps.append('therapist')

        # Step 2: Email config
        self.step_email = self.create_email_step()
        self.stack.addWidget(self.step_email)
        self.steps.append('email')

        # Step 3: Modèles de notes
        self.step_notes = self.create_notes_step()
        self.stack.addWidget(self.step_notes)
        self.steps.append('notes')

        # Step 4: Fin
        self.step_finish = self.create_finish_step()
        self.stack.addWidget(self.step_finish)
        self.steps.append('finish')

        self.layout.addWidget(self.stack)
        self.setLayout(self.layout)
        self.show_step(0)

    def create_therapist_step(self):
        w = QDialog()
        l = QVBoxLayout(w)
        l.addWidget(QLabel("Informations du thérapeute"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Nom du thérapeute")
        l.addWidget(self.name_edit)
        self.siret_edit = QLineEdit()
        self.siret_edit.setPlaceholderText("SIRET")
        l.addWidget(self.siret_edit)
        self.address_edit = QLineEdit()
        self.address_edit.setPlaceholderText("Adresse")
        l.addWidget(self.address_edit)
        btns = QHBoxLayout()
        self.therapist_next = QPushButton("Suivant")
        self.therapist_next.clicked.connect(self.save_therapist)
        btns.addWidget(self.therapist_next)
        self.therapist_skip = QPushButton("Passer")
        self.therapist_skip.clicked.connect(lambda: self.log_and_next('therapist', skipped=True))
        btns.addWidget(self.therapist_skip)
        l.addLayout(btns)
        return w

    def create_email_step(self):
        w = QDialog()
        l = QVBoxLayout(w)
        l.addWidget(QLabel("Configuration email (SMTP)"))
        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText("Adresse email")
        l.addWidget(self.email_edit)
        self.smtp_edit = QLineEdit()
        self.smtp_edit.setPlaceholderText("Serveur SMTP")
        l.addWidget(self.smtp_edit)
        self.smtp_port_edit = QLineEdit()
        self.smtp_port_edit.setPlaceholderText("Port SMTP")
        l.addWidget(self.smtp_port_edit)
        btns = QHBoxLayout()
        self.email_next = QPushButton("Suivant")
        self.email_next.clicked.connect(self.save_email)
        btns.addWidget(self.email_next)
        self.email_skip = QPushButton("Passer")
        self.email_skip.clicked.connect(lambda: self.log_and_next('email', skipped=True))
        btns.addWidget(self.email_skip)
        l.addLayout(btns)
        return w

    def create_notes_step(self):
        w = QDialog()
        l = QVBoxLayout(w)
        l.addWidget(QLabel("Modèles de notes personnalisées"))
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Exemple: Bilan, Suivi, etc. (un par ligne)")
        l.addWidget(self.notes_edit)
        btns = QHBoxLayout()
        self.notes_next = QPushButton("Suivant")
        self.notes_next.clicked.connect(self.save_notes)
        btns.addWidget(self.notes_next)
        self.notes_skip = QPushButton("Passer")
        self.notes_skip.clicked.connect(lambda: self.log_and_next('notes', skipped=True))
        btns.addWidget(self.notes_skip)
        l.addLayout(btns)
        return w

    def create_finish_step(self):
        w = QDialog()
        l = QVBoxLayout(w)
        l.addWidget(QLabel("Configuration terminée !"))
        btns = QHBoxLayout()
        self.finish_btn = QPushButton("Fermer")
        self.finish_btn.clicked.connect(self.accept)
        btns.addWidget(self.finish_btn)
        l.addLayout(btns)
        return w

    def show_step(self, idx):
        self.current_step = idx
        self.stack.setCurrentIndex(idx)

    def save_therapist(self):
        name = self.name_edit.text().strip()
        siret = self.siret_edit.text().strip()
        address = self.address_edit.text().strip()
        self.db.save_therapist_info(name=name, siret=siret, address=address)
        self.log_and_next('therapist', skipped=False)

    def save_email(self):
        email = self.email_edit.text().strip()
        smtp = self.smtp_edit.text().strip()
        port = self.smtp_port_edit.text().strip()
        # Save minimal email config (extend as needed)
        self.db.save_smtp_settings({'host': smtp, 'port': port, 'username': email, 'password': '', 'sender_email': email, 'use_tls': True})
        self.log_and_next('email', skipped=False)

    def save_notes(self):
        notes = self.notes_edit.toPlainText().strip().splitlines()
        for n in notes:
            if n.strip():
                self.db.add_note_template(n.strip(), structure="")
        self.log_and_next('notes', skipped=False)

    def log_and_next(self, step, skipped):
        self.audit_log.append({'step': step, 'skipped': skipped})
        if self.current_step + 1 < len(self.steps):
            self.show_step(self.current_step + 1)
        else:
            self.accept()

    def get_audit_log(self):
        return self.audit_log
